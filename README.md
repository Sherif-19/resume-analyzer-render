# ResumeLens — AI-Powered Resume Analyzer

A beginner-friendly Flask project that reads PDF, DOCX, and TXT resumes, compares them with an optional job description, and provides a transparent ATS-style score with practical suggestions. The first version uses keyword and section matching; it does not call an AI service or predict hiring outcomes.

## Requirements

- Python 3.10+
- MySQL 8.0+ (optional for a first run; required to persist analyses)

## Run locally

1. Open a terminal in this folder and create a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Create the database and table by running `schema.sql` in MySQL Workbench or:

   ```powershell
   mysql -u root -p < schema.sql
   ```

3. Copy `.env.example` to `.env` and set your MySQL credentials. The app loads this file when it starts. For a quick session, PowerShell variables can also be set with `$env:MYSQL_HOST="127.0.0.1"`, `$env:MYSQL_USER="root"`, `$env:MYSQL_PASSWORD="your-password"`, `$env:MYSQL_DATABASE="resume_analyzer"`.

4. Start the app:

   ```powershell
   python app.py
   ```

5. Visit <http://127.0.0.1:5000>.

Without MySQL configured, analysis still works and results are shown in the browser but are not saved.

## Database

`analyses` stores the uploaded filename, target role, score, matched skills/keywords, suggestions, and timestamp. Resume document contents are not stored; uploads are deleted after each analysis.

## Deploy on Render

The included `render.yaml` defines a free Python web service. Python 3.12.11 is selected by `.python-version`.

### Using a Blueprint

1. Push the project files to a GitHub repository.
2. In the [Render dashboard](https://dashboard.render.com/), choose **New → Blueprint**.
3. Connect the repository and select the branch containing `render.yaml`.
4. Review the free web service and deploy the Blueprint.
5. Open the service's `onrender.com` URL after deployment succeeds.

Render generates the Flask secret for the Blueprint. MySQL is optional. Without it, resume analysis works in the browser and results are not saved to a database.

### Manual web service setup

Choose **New → Web Service**, connect the repository, and select the free instance. Use these settings if you prefer manual setup.

| Setting | Value |
| --- | --- |
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 120 app:app` |
| Environment | `FLASK_DEBUG=0`, `SECRET_KEY` set to a generated value |

Render supplies `PORT`. To save results, provide the `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` environment variables for an external MySQL database with `schema.sql` applied. Render's free web service can sleep after inactivity.

To use `www.resumeanalyzer.com`, add it under the Render service's **Settings → Custom Domains** and follow the DNS instructions shown by Render at your domain provider. A domain registration is separate from hosting.

## Scoring (100 points)

- Skills relevance: up to 50 points
- Job description keyword overlap: up to 30 points
- Resume sections and contact details: up to 20 points

This is an educational heuristic, not a real ATS or an employment recommendation. Scanned PDFs need OCR and are not supported in this first version.

