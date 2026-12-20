import os
import re
from datetime import datetime
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

load_dotenv()

try:
    import mysql.connector
except ImportError:
    mysql = None
else:
    mysql = mysql.connector

app = Flask(__name__)
debug_mode = os.getenv("FLASK_DEBUG", "1" if __name__ == "__main__" else "0") == "1"
production = not debug_mode
app.secret_key = os.getenv("SECRET_KEY") or (None if production else "local-development-key-change-me")
if not app.secret_key:
    raise RuntimeError("Set SECRET_KEY before running in production.")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = Path(__file__).parent / "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
SKILLS = ["python", "java", "javascript", "typescript", "react", "flask", "django", "sql", "mysql", "postgresql", "aws", "azure", "docker", "kubernetes", "git", "html", "css", "bootstrap", "machine learning", "data analysis", "excel", "communication", "leadership", "project management", "rest api", "api", "linux", "pandas", "tensorflow", "node.js"]


def db_connection():
    if mysql is None or not os.getenv("MYSQL_HOST"):
        return None
    return mysql.connect(
        host=os.getenv("MYSQL_HOST"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "resume_analyzer"),
    )


def extract_text(path):
    ext = path.suffix.lower()
    if ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    if ext == ".docx":
        from docx import Document
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    return ""


def analyze_resume(text, job_description):
    resume = text.lower()
    job = job_description.lower()
    skills_found = [skill for skill in SKILLS if re.search(r"(?<![\w])" + re.escape(skill) + r"(?![\w])", resume)]
    required = list(dict.fromkeys(re.findall(r"[a-z][a-z0-9+#.]{2,}", job)))
    stop = {"with", "from", "that", "this", "have", "will", "your", "work", "years", "role", "team", "using", "the", "and", "for", "are", "you", "our", "who", "all", "can", "job", "jobdescription"}
    keywords = [word for word in required if word not in stop and word not in SKILLS]
    matched = [word for word in keywords if re.search(r"(?<![\w])" + re.escape(word) + r"(?![\w])", resume)]
    job_skills = [skill for skill in SKILLS if re.search(r"(?<![\w])" + re.escape(skill) + r"(?![\w])", job)]
    skill_score = round(50 * len(set(skills_found) & set(job_skills)) / max(1, len(job_skills))) if job_skills else min(50, len(skills_found) * 8)
    keyword_score = round(30 * len(matched) / max(1, min(12, len(keywords)))) if keywords else (15 if job_description.strip() else 0)
    sections = {"Contact details": bool(re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", text, re.I)), "Experience": any(x in resume for x in ["experience", "employment", "work history"]), "Education": "education" in resume, "Skills": "skill" in resume}
    completeness = round(20 * sum(sections.values()) / len(sections))
    score = min(100, skill_score + keyword_score + completeness)
    missing_skills = [s for s in SKILLS if s in job and s not in skills_found][:8]
    suggestions = []
    if missing_skills:
        suggestions.append("If accurate, add relevant skills such as " + ", ".join(missing_skills) + ".")
    if keywords:
        suggestions.append(f"Your resume matches {len(matched)} of {len(keywords)} job-description keywords. Use relevant terms naturally in your experience bullets.")
    if not sections["Contact details"]:
        suggestions.append("Add a professional email address and a clear way to contact you.")
    for section, present in sections.items():
        if not present:
            suggestions.append(f"Add a clearly labeled {section.lower()} section.")
    if not suggestions:
        suggestions.append("Good coverage. Tailor your strongest achievement bullets to the specific role and quantify the results.")
    return {"score": score, "skills": skills_found, "matched": matched[:20], "missing_skills": missing_skills, "sections": sections, "suggestions": suggestions}


def save_result(filename, job_title, result):
    conn = db_connection()
    if conn is None:
        return False
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO analyses (filename, job_title, score, skills_found, matched_keywords, suggestions) VALUES (%s,%s,%s,%s,%s,%s)", (filename, job_title[:150], result["score"], ", ".join(result["skills"]), ", ".join(result["matched"]), "\n".join(result["suggestions"])))
        conn.commit()
        return True
    finally:
        conn.close()


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        uploaded = request.files.get("resume")
        job_title = request.form.get("job_title", "").strip() or "Untitled role"
        job_description = request.form.get("job_description", "").strip()
        if not uploaded or not uploaded.filename:
            flash("Choose a resume file to analyze.", "error")
            return redirect(url_for("index"))
        filename = secure_filename(uploaded.filename)
        if "." not in filename or filename.rsplit(".", 1)[1].lower() not in ALLOWED_EXTENSIONS:
            flash("Upload a PDF, DOCX, or TXT file.", "error")
            return redirect(url_for("index"))
        app.config["UPLOAD_FOLDER"].mkdir(exist_ok=True)
        path = app.config["UPLOAD_FOLDER"] / (datetime.now().strftime("%Y%m%d%H%M%S%f") + "_" + filename)
        uploaded.save(path)
        try:
            text = extract_text(path)
            if not text.strip():
                flash("We couldn't read text from that file. Try a text-based PDF, DOCX, or TXT file.", "error")
                return redirect(url_for("index"))
            result = analyze_resume(text, job_description)
            result["filename"] = filename
            result["job_title"] = job_title
            try:
                result["saved"] = save_result(filename, job_title, result)
            except Exception:
                result["saved"] = False
            return render_template("result.html", result=result)
        except Exception as exc:
            app.logger.exception("Resume analysis failed")
            flash("We couldn't read this file. Check that it is a valid, non-password-protected document.", "error")
            return redirect(url_for("index"))
        finally:
            path.unlink(missing_ok=True)
    return render_template("index.html")


@app.errorhandler(413)
def too_large(_error):
    flash("The file is too large. Maximum upload size is 8 MB.", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=debug_mode)
