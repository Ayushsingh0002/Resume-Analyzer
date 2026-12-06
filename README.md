<div align="center">

# Resume Analyzer

**Understand your resume. Identify skill gaps. Improve your job readiness.**

A full-stack Flask web application that evaluates PDF resumes, analyzes GitHub profiles, and compares technical skills against job descriptions — all through a single responsive dashboard.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0.x-000000?logo=flask&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)
![GitHub API](https://img.shields.io/badge/GitHub-REST_API-181717?logo=github&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-26_unit_tests-blue)

[Features](#features) · [Installation](#installation) · [Usage](#usage) · [API Reference](#api-reference) · [Testing](#testing)

</div>

---

## Overview

Preparing a resume for a technical role involves more than listing skills. Candidates also need to understand how their resume aligns with job requirements and whether their GitHub profile reflects the skills they mention.

Resume Analyzer brings these checks together in one application. It extracts technical skills from a PDF resume, calculates a resume score with a detailed breakdown, and optionally compares the extracted skills with a GitHub profile and a job description.

The project demonstrates practical experience with Python backend development, PDF processing, REST API integration, skill matching, modular software design, and responsive web development.

## Features

| Feature | Description |
| --- | --- |
| PDF resume parsing | Extracts text using `pdfplumber` from PDF files up to 10 MB. |
| Technical skill extraction | Identifies skills using a curated vocabulary in `data/skills_list.json`. |
| Resume scoring | Generates an overall score and a breakdown of resume, GitHub, and matching components. |
| GitHub profile analysis | Optionally retrieves repository count, stars, programming languages, and activity. |
| Resume–GitHub comparison | Identifies matched, missing, and extra skills when GitHub information is available. |
| Job description matching | Optionally compares resume skills with skills extracted from a job description. |
| Improvement suggestions | Provides actionable suggestions when GitHub analysis succeeds. |
| Responsive dashboard | Displays results using Bootstrap, score bars, skill chips, and asynchronous AJAX requests. |
| Graceful error handling | Keeps resume analysis available if GitHub lookup fails or optional inputs are omitted. |

## How It Works

```mermaid
flowchart TD
    A[Upload PDF Resume] --> B[Extract PDF Text]
    B --> C[Extract Technical Skills]
    C --> D[Calculate Resume Score]
    E[Optional GitHub Username] --> F[Fetch GitHub Profile Data]
    C --> G[Resume vs GitHub Skill Matching]
    F --> G
    H[Optional Job Description] --> I[Extract Job Skills]
    C --> J[Job Skill Matching]
    I --> J
    G --> D
    G --> K[Improvement Suggestions]
    D --> L[Results Dashboard]
    J --> L
    K --> L
    F --> L
```

Only the PDF resume is required. GitHub and job-description analysis run when their respective optional inputs are supplied. Improvement suggestions depend on successful GitHub analysis.

## Tech Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python 3.10+, Flask 3.0.x |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 (CDN) |
| Template engine | Jinja2 |
| PDF processing | pdfplumber |
| External integration | GitHub REST API, requests |
| Skill matching | Curated JSON skill vocabulary, Python set operations |
| Testing | pytest, mocked HTTP requests |

## Installation

### Prerequisites

- Python 3.10 or newer
- pip
- Internet access for GitHub analysis and the Bootstrap CDN

Download or clone this repository, then open a terminal in the project root (the folder containing `app.py`).

### Windows (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirement.txt
python app.py
```

If PowerShell blocks virtual environment activation, use the environment's Python interpreter directly:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirement.txt
.\venv\Scripts\python.exe app.py
```

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirement.txt
python app.py
```

Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser.

> The application uses Flask's local development server in debug mode. Do not expose this server publicly as a production deployment.
>
> The dependency filename in this project is `requirement.txt` (singular). If you rename it to the conventional `requirements.txt`, update the installation commands accordingly.

## Usage

1. Open the application in your browser.
2. Upload a PDF resume (required, maximum 10 MB).
3. Enter a GitHub username (optional).
4. Paste a job description (optional).
5. Click **Analyze** to view the results.

### Analysis Modes

| Input | What you get |
| --- | --- |
| Resume only | Extracted skills, resume score and score breakdown. |
| Resume + GitHub | Resume analysis, GitHub metrics, skill comparison and suggestions on successful GitHub lookup. |
| Resume + Job Description | Resume analysis and job-specific skill matching. |
| All three inputs | The complete analysis, including GitHub insights, job matching and suggestions when GitHub lookup succeeds. |

### Understanding the Results

- **Resume score:** A project-specific score with a component breakdown, intended as a guide for improvement rather than a hiring decision.
- **Skill comparison:** Highlights similarities and differences between the resume and GitHub-derived skills.
- **Job match:** Highlights overlap and gaps between resume skills and the supplied job description.
- **Suggestions:** Helps identify improvements when GitHub analysis succeeds.

If a GitHub username is invalid, an API rate limit is reached, or a network error occurs, the resume analysis and optional job match remain available. The interface displays the GitHub error and skips suggestions. If the job description is blank, job matching is disabled.

## API Reference

**Base URL:** `http://127.0.0.1:5000`

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Render the single-page web interface. |
| `GET` | `/api/health` | Check application availability. |
| `POST` | `/api/parse-resume` | Extract resume skills and text statistics. |
| `GET` | `/api/github/<username>` | Retrieve GitHub profile analysis. |
| `POST` | `/api/analyze` | Run the complete analysis. |

### Request Parameters

The `/api/analyze` endpoint accepts `multipart/form-data`:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `resume` | PDF file | Yes | Resume file, up to 10 MB. |
| `github_username` | String | No | GitHub username to analyze. |
| `job_description` | String | No | Job description text for skill matching. |

### Example API Requests

Health check:

```bash
curl http://127.0.0.1:5000/api/health
```

Expected health response:

```json
{"status": "ok"}
```

Resume analysis (replace the example PDF path with your own):

```bash
curl -X POST -F "resume=@resume.pdf" http://127.0.0.1:5000/api/analyze
```

On Windows PowerShell, use `curl.exe` instead of `curl` if needed.

The analysis response includes these fields:

| Field | Description |
| --- | --- |
| `score` | Overall analysis score. |
| `score_breakdown` | Individual scoring components. |
| `skills` | Extracted resume skills. |
| `github` | GitHub profile analysis or relevant error information. |
| `match` | Resume–GitHub skill comparison. |
| `job_match` | Job-description matching result; `null` when omitted. |
| `suggestions` | Improvement suggestions when GitHub analysis succeeds. |

The `/api/parse-resume` endpoint accepts the `resume` PDF field and returns `skills`, `skill_count`, and `text_length`. The GitHub endpoint returns HTTP `404` for an unknown user or `502` for a rate-limit or network failure.

## Project Structure

```text
resume-analyzer/
├── app.py                    # Flask app factory and API routes
├── resume_parser.py          # PDF text extraction
├── skill_extractor.py        # Technical skill identification
├── github_analyzer.py        # GitHub API client and exceptions
├── matcher.py                # Set-based skill matching
├── resume_scoring.py         # Scoring logic and score breakdown
├── resume_suggestions.py     # Improvement recommendations
├── data/
│   └── skills_list.json      # Curated technical skill vocabulary
├── templates/
│   ├── base.html             # Shared page layout
│   └── index.html            # Main application interface
├── static/                   # Custom CSS and JavaScript
├── tests/                    # Automated unit tests
├── requirement.txt           # Pinned Python dependencies
└── README.md                 # Project documentation
```

The application separates parsing, skill extraction, external API integration, scoring, matching and suggestions into individual modules, making the codebase easier to maintain and extend.

## Testing

The documented test suite contains **26 unit tests** covering skill extraction, matching, scoring, suggestions, and GitHub analysis with mocked HTTP requests.

Run the suite from the project root after installing the dependencies:

```bash
python -m pytest tests/ -v
```

On Windows, without activating the virtual environment:

```powershell
.\venv\Scripts\python.exe -m pytest tests/ -v
```

If pytest is not installed, install it with `python -m pip install pytest` in your virtual environment.

## Limitations and Privacy

- Skill recognition depends on the configured skill vocabulary; it may not identify every technology or equivalent spelling.
- PDF text extraction may be limited for scanned or image-only resumes. OCR support is not documented.
- GitHub metrics do not necessarily reflect a candidate's entire experience or ability.
- Scores and skill matches are informational and are not a verified ATS score, hiring recommendation, or guarantee of selection.
- Use fictional or anonymized resumes for public demos. Do not commit private resumes, credentials, or API tokens to GitHub.

## Future Enhancements

Potential extensions (not currently claimed as implemented):

- Semantic skill matching and recognition of skill synonyms.
- OCR support for scanned resumes.
- Downloadable PDF analysis reports.
- Role-specific scoring and recommendations.
- Improved dashboard visualizations and dark mode.
- Docker configuration and production-ready cloud deployment.
- Continuous integration for automated testing.

## Contributing

Suggestions, bug reports, and pull requests are welcome. For code changes, keep the modules focused, update the documentation, and run the test suite before submitting a pull request.

---

<div align="center">

Built with Python, Flask, and a focus on practical resume analysis.

If you find this project useful, consider giving the repository a star.

</div>
