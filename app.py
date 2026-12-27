import io
import os
import secrets
import re

from flask import Flask, request, jsonify, render_template

from resume_parser import extract_text
from skill_extractor import extract_skills
from github_analyzer import (
    get_github_data,
    GithubUserNotFound,
    GithubRateLimit,
    GithubUnavailable,
)
from matcher import match_skills
from resume_scoring import score_breakdown
from resume_suggestions import generate_suggestions


# GitHub username rules: alphanumeric or hyphen, max 39 chars, no leading/trailing hyphen.
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")

# Zero-default structures used when GitHub is omitted or fails, so scoring is resume-only.
ZERO_GITHUB_DATA = {"repo_count": 0, "stars": 0, "activity": 0, "languages": []}
ZERO_MATCH_DATA = {"matched": [], "missing": [], "extra": []}

MAX_JOB_DESCRIPTION = 20000


def create_app():
    """Application factory: configures and returns the Flask app with all routes."""
    app = Flask(__name__)
    max_mb = 4 if os.getenv("VERCEL") else 10
    app.config["MAX_CONTENT_LENGTH"] = max_mb * 1024 * 1024
    app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    # ------------------------------------------------------------------ helpers
    def validate_resume():
        """Validate the uploaded resume.

        Returns (file_storage, error) where error is a (response, status) tuple
        when invalid, or None when valid. Validation order: missing/empty
        filename first, then PDF check.
        """
        if "resume" not in request.files or request.files["resume"].filename == "":
            app.logger.warning("Resume upload missing or empty filename")
            return None, (jsonify({"error": "No resume file provided"}), 400)
        resume = request.files["resume"]
        # Accept when filename ends in .pdf OR content-type is application/pdf.
        if not (resume.filename.lower().endswith(".pdf")
                or resume.mimetype == "application/pdf"):
            app.logger.warning("Resume upload is not a PDF")
            return None, (jsonify({"error": "Resume must be a PDF"}), 400)
        header = resume.stream.read(5)
        resume.stream.seek(0)
        if header != b'%PDF-':
            return None, (jsonify({'error': 'Invalid PDF content'}), 422)
        return resume, None

    # ------------------------------------------------------------------- routes
    @app.route("/")
    def index():
        return render_template("index.html", max_upload_mb=max_mb)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/api/parse-resume", methods=["POST"])
    def parse_resume():
        resume, error = validate_resume()
        if error:
            return error
        try:
            text = extract_text(io.BytesIO(resume.read()))
        except Exception:
            app.logger.exception("Failed to parse PDF")
            return jsonify({"error": "Could not parse PDF"}), 422
        skills = extract_skills(text)
        return jsonify({
            "skills": skills,
            "skill_count": len(skills),
            "text_length": len(text),
        })

    @app.route("/api/github/<username>")
    def github(username):
        if not USERNAME_RE.match(username):
            app.logger.warning("Invalid GitHub username format: %s", username)
            return jsonify({"error": "Invalid GitHub username"}), 400
        try:
            data = get_github_data(username)
        except GithubUserNotFound:
            app.logger.info("GitHub user not found: %s", username)
            return jsonify({"error": "GitHub user not found"}), 404
        except (GithubRateLimit, GithubUnavailable):
            app.logger.warning("GitHub unreachable for user: %s", username)
            return jsonify({"error": "Could not reach GitHub"}), 502
        data["username"] = username
        return jsonify(data)

    @app.route("/api/analyze", methods=["POST"])
    def analyze():
        errors = []

        # Resume (required)
        resume, error = validate_resume()
        if error:
            return error

        # GitHub username (optional)
        github_username = (request.form.get("github_username") or "").strip()
        if github_username and not USERNAME_RE.match(github_username):
            app.logger.warning("Invalid GitHub username: %s", github_username)
            return jsonify({"error": "Invalid GitHub username"}), 400

        # Job description (optional)
        job_description = (request.form.get("job_description") or "").strip()
        if job_description and len(job_description) > MAX_JOB_DESCRIPTION:
            app.logger.warning("Job description too long")
            return jsonify(
                {"error": "Job description too long (max 20000 chars)"}
            ), 400

        # Resume text + skills
        try:
            text = extract_text(io.BytesIO(resume.read()))
        except Exception:
            app.logger.exception("Failed to parse PDF")
            return jsonify({"error": "Could not parse PDF"}), 422
        skills = extract_skills(text)
        resume_text_length = len(text)

        # GitHub analysis (degrade on any failure)
        github_result = None
        match = None
        github_data = ZERO_GITHUB_DATA
        match_data = ZERO_MATCH_DATA
        suggestions = []

        if github_username:
            try:
                data = get_github_data(github_username)
                github_result = {**data, "username": github_username}
                match = match_skills(skills, github_result["languages"])
                github_data = data
                match_data = match
                suggestions = generate_suggestions(skills, github_data, match_data)
            except GithubUserNotFound:
                github_result = {"error": f"GitHub user '{github_username}' not found"}
                errors.append(github_result["error"])
                app.logger.info("GitHub user not found: %s", github_username)
            except GithubRateLimit:
                github_result = {"error": "GitHub API rate limit reached, try later"}
                errors.append(github_result["error"])
                app.logger.warning("GitHub rate limited for user: %s", github_username)
            except GithubUnavailable:
                github_result = {"error": "Could not reach GitHub"}
                errors.append(github_result["error"])
                app.logger.error("GitHub unavailable for user: %s", github_username)

        # Job description matching
        if job_description:
            job_skills = extract_skills(job_description)
            job_match = match_skills(skills, job_skills)
        else:
            job_match = None

        # Score (drop 'total' from the response; top-level 'score' carries it)
        breakdown = score_breakdown(skills, github_data, match_data)
        score = breakdown["total"]

        return jsonify({
            "score": score,
            "score_breakdown": {
                "resume": breakdown["resume"],
                "github": breakdown["github"],
                "match": breakdown["match"],
            },
            "skills": skills,
            "github": github_result,
            "match": match,
            "job_match": job_match,
            "suggestions": suggestions,
            "resume_text_length": resume_text_length,
            "errors": errors,
        })

    # ---------------------------------------------------------- error handlers
    @app.errorhandler(413)
    def too_large(e):
        app.logger.warning("Upload exceeded MAX_CONTENT_LENGTH")
        return jsonify({"error": f"File too large (max {max_mb} MB)"}), 413

    @app.errorhandler(500)
    def internal_error(e):
        app.logger.error("Unhandled server error", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

    @app.after_request
    def privacy_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


app = create_app()

if __name__ == "__main__":
    print("Resume Analyzer running at http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
