CREATE DATABASE IF NOT EXISTS resume_analyzer CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE resume_analyzer;

CREATE TABLE IF NOT EXISTS analyses (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    job_title VARCHAR(150) NOT NULL DEFAULT 'Untitled role',
    score TINYINT UNSIGNED NOT NULL,
    skills_found TEXT NOT NULL,
    matched_keywords TEXT NOT NULL,
    suggestions TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_analyses_created_at (created_at),
    INDEX idx_analyses_score (score)
) ENGINE=InnoDB;
