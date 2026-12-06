# Design: Migrate "Resume Analyzer" from Streamlit to Flask

## Overview

The app today is a single Streamlit file (`app.py`) that uploads a PDF resume,
asks for a GitHub username, and only when **both** are present runs a fixed
pipeline: `extract_text` → `extract_skills` → `get_github_data` → `match_skills`
→ `calculate_score` → `generate_suggestions`, then renders results with Streamlit
widgets and a Plotly bar chart.

This design replaces the Streamlit UI with a Flask application factory that serves
a server-rendered Jinja2 page plus a small vanilla-JS layer that calls JSON
endpoints. The six analysis modules are reused as-is wherever possible; only
`app.py` is rewritten (it is the sole file that imports `streamlit`). Two modules
get small, behavior-preserving robustness fixes (`skill_extractor` path
resolution, `github_analyzer` error handling) because the current code is
fragile and would break under the new entry point. A new optional "job
description" input is added to deliver the job/resume matching the task asks for,
while the original resume+GitHub flow produces identical results to the Streamlit
app when both inputs are supplied.

## Resolving the ambiguities

**"Upgrade the feature" interpretation.** I interpret this as: modernize the app
by moving to Flask with a cleaner, more usable, responsive web UI, and wire up
every existing feature in the new UI — plus complete the half-finished parts.
Concretely this means (a) a modern Bootstrap-based single-page UI replacing the
Streamlit widgets, (b) removing the hard "both file and username required" gate
so the app is usable with a resume alone, resume+GitHub, resume+job, or all
three, (c) adding the job-description / job-resume matching the task narrative
expects, and (d) fixing the two fragile spots noted below. No analysis logic is
invented from scratch; the existing extract/match/score/suggest functions drive
everything.

**Half-finished / obvious gaps to complete (recommended):**
1. `github_analyzer.get_github_data` does not check `resp.status_code` and
   assumes the JSON is a list. A 404 (user not found) returns a dict, so
   `len(repos)` / iterating `repos` raises. Must add status + type checks and
   raise typed, discriminable exceptions (see Analysis modules). (Required — the
   app crashes today on a bad username.)
2. `skill_extractor.extract_skills` opens `data/skills_list.json` via a relative
   path, so it breaks unless the process cwd is the project root. Must resolve the
   path relative to the module file. (Required for `python app.py` to be robust.)
3. The Streamlit app only works when both inputs are present. Making GitHub and
   the job description optional (see below) is the UX upgrade. (Recommended.)
4. `requirement.txt` carries unused heavy deps (`pandas`, `numpy`,
   `scikit-learn`, `statsmodels`) and is missing `plotly`. Drop the unused ones;
   the new frontend replaces the Plotly chart with CSS bars, so Plotly is gone
   too. (Recommended — aligns with "keep dependencies minimal.")

**Visual style / layout.** Bootstrap 5 via CDN for the responsive grid,
typography, cards, and form controls — no build step, fast to a modern look. A
small custom `static/css/style.css` adds app-specific touches (score gauge,
section cards, spacing, color accents). The page is a single-page form with
sections — upload resume, GitHub username, job description — and an AJAX-driven
results area with cards for score (+ breakdown), extracted skills, GitHub
profile, resume-vs-GitHub matching, job match, and suggestions. Chosen over pure
custom CSS because Bootstrap gives a polished responsive result with far less
effort and no tooling.

**Results display: AJAX JSON vs. page reload.** AJAX to a JSON endpoint,
rendered client-side. Reasons: smooth UX (no full reload), progressive section
rendering, clean separation between Flask (JSON) and the UI (rendering), and
simpler automated smoke testing (hit the JSON endpoint directly). A single
primary endpoint `/api/analyze` runs the coupled pipeline and returns one
payload; standalone `/api/parse-resume` and `/api/github/<username>` expose the
resume-only and GitHub-only features independently and are independently
testable. Page reload is not used for results.

## Technology stack (locked once approved)

- **Backend:** Python 3.10+, Flask 3.0.x (app factory pattern), Werkzeug/Jinja2
  pulled in transitively by Flask. Dev server via `app.run(debug=True)`; no
  production WSGI server (out of scope).
- **Resume parsing:** `pdfplumber` (unchanged).
- **HTTP client:** `requests` for the GitHub API (unchanged).
- **Frontend:** Jinja2 templates, Bootstrap 5 CDN, custom CSS, vanilla JS
  (`fetch` + DOM rendering). No SPA framework, no bundler.
- **No:** Streamlit, Plotly, pandas, numpy, scikit-learn, statsmodels (all
  removed — see requirement.txt).

## Project structure

```
d:\Desktop\resume analyzer\
  app.py                  # Flask app factory + routes (REPLACES Streamlit)
  resume_parser.py        # unchanged
  skill_extractor.py      # robustness fix: __file__-relative data path + lowercase text internally
  github_analyzer.py      # robustness fix: status/type checks + typed exceptions
  matcher.py              # unchanged
  resume_scoring.py       # add score_breakdown(); calculate_score unchanged
  resume_suggestions.py   # optional polish: join lists with ", " instead of list repr
  requirement.txt         # updated: Flask, pdfplumber, requests
  data/skills_list.json   # unchanged
  templates/
    base.html             # layout: <head> with Bootstrap CDN + custom CSS, block content
    index.html            # single-page form + results cards, extends base
  static/
    css/style.css         # cards, score gauge, spacing, accents
    js/app.js             # fetch, validation, render results into DOM, error display
```

## Flask app structure & routes

`app.py` exposes `create_app()` (app factory) returning a configured Flask app.
Routes are defined directly inside the factory (the app is small; a blueprint is
unnecessary). `create_app()` sets `app.config['MAX_CONTENT_LENGTH'] = 10 * 1024
* 1024` (the explicit 10 MB cap) so Werkzeug raises 413 before reading oversized
bodies. `if __name__ == "__main__":` builds the app and runs it on
`127.0.0.1:5000` with `debug=True`.

Routes:

- `GET /` → renders `index.html`. (No business logic.)
- `GET /api/health` → `{"status": "ok"}`. Liveness check for smoke tests.
- `POST /api/parse-resume` → multipart `resume` (PDF). Returns
  `{"skills": [...], "skill_count": N, "text_length": N}`. Exposes resume parsing
  + skill extraction standalone (testable without GitHub).
- `GET /api/github/<username>` → the GitHub profile object
  `{"username","repo_count","stars","languages":[...],"activity":N}`, or 404 on
  unknown user, 502 on rate-limit/network. `get_github_data` returns only
  `repo_count`/`stars`/`languages`/`activity`; the Flask layer **adds `username`**
  (from the path param) to the response object. Exposes GitHub analysis standalone.
- `POST /api/analyze` → multipart `resume` (required), `github_username`
  (optional), `job_description` (optional). The primary endpoint the form calls;
  runs the full coupled pipeline and returns one JSON payload (shape below).

Why one combined `/api/analyze` plus two standalone feature endpoints, instead
of six endpoints: scoring, matching, and suggestions are *coupled* to upstream
results (they need `skills`, `github_data`, `match_data`). Splitting them would
force the frontend to round-trip intermediate JSON back to the server (e.g.,
posting `github_data` to `/api/score`), which is fragile and pointless because
the server already held that data. So parsing/skill-extraction and GitHub
analysis get their own JSON surfaces (genuinely useful standalone), while
scoring/matching/suggestions live inside `/api/analyze`. Each analysis feature
still has a JSON surface and remains unit-testable directly through its module.

`/api/analyze` response shape (HTTP 200 on success even if GitHub degraded):

```json
{
  "score": 65,
  "score_breakdown": {"resume": 25, "github": 20, "match": 20},
  "skills": ["Python", "SQL", "..."],
  "github": {"username":"octocat","repo_count":8,"stars":12,
             "languages":["Python","JavaScript"],"activity":5},
  "match": {"matched":[...], "missing":[...], "extra":[...]},
  "job_match": {"matched":[...], "missing":[...], "extra":[...]},
  "suggestions": ["Add projects for skills: Python, SQL", "..."],
  "resume_text_length": 1234,
  "errors": []
}
```

Notes on the response shape:
- `github.username` is **added by the Flask layer** (from the form field / path
  param); `get_github_data` returns only `repo_count`/`stars`/`languages`/
  `activity`. Both `/api/github/<username>` and `/api/analyze` add it the same way.
- `score_breakdown` in the response contains only `resume`/`github`/`match`. The
  module's `score_breakdown()` does return `total`, but the Flask layer **drops
  `total`** from the response because the top-level `score` carries the same
  value. Integration tests should assert `resume`/`github`/`match` in
  `score_breakdown` plus top-level `score`.

Degradation rules:
- GitHub omitted → `github: null`, `match: null`, `score_breakdown.github=0`,
  `score_breakdown.match=0`, `suggestions: []`.
- GitHub provided but failed (404 / rate limit / network) → `github: {"error":
  "..."}`, `match: null`, `suggestions: []`. The Flask layer treats a GitHub
  failure exactly like GitHub-omitted for all downstream calls: it passes the
  zero-default `github_data = {"repo_count":0,"stars":0,"activity":0,
  "languages":[]}` and `match_data = {"matched":[],"missing":[],"extra":[]}` to
  `score_breakdown` (so the score is resume-only with github=0, match=0), and it
  does **not** call `generate_suggestions` (so `suggestions` is `[]`). The
  warning message is carried in `errors`; resume + (optional) job results are
  still returned (HTTP 200). (This is what makes "GitHub failures never abort the
  resume analysis" hold: the error-structured `github` dict is never handed to
  `score_breakdown` or `generate_suggestions`, which would `KeyError` on
  `repo_count`.)
- Job description omitted (or whitespace-only — see Input validation) →
  `job_match: null`.
- Both omitted (resume only) → `github: null`, `match: null`, `job_match: null`,
  `suggestions: []`; `score` = resume portion only.

## Analysis modules: reuse, refactoring, and gap fixes

`app.py` is the only file that imports `streamlit` (and `plotly`). None of the
six modules use `st.*`, so no Streamlit-decoupling refactor is needed in them.
The Flask layer calls them as plain functions. Per module:

- **resume_parser.py** — unchanged. `extract_text(file)` already takes a
  file-like object and returns lowercased text. The Flask layer reads the upload
  into `io.BytesIO(request.files['resume'].read())` and passes that (decouples
  the file's lifetime from the web request; BytesIO is accepted by pdfplumber).
- **skill_extractor.py** — robustness fix (required). Two changes, both
  behavior-preserving: (1) resolve `skills_list.json` relative to the module:
  `os.path.join(os.path.dirname(__file__), "data", "skills_list.json")` so the
  app works regardless of cwd; (2) lowercase the input text inside
  `extract_skills` so it no longer depends on the caller having pre-lowered it
  (the resume path already lowers via `resume_parser`; for the job-description
  path the Flask layer relies on this so it doesn't have to remember). Matching
  remains case-insensitive with identical results.
- **github_analyzer.py** — robustness fix (required). The Flask layer must be
  able to distinguish a missing user (404) from a rate limit (403) from a network
  failure so it can emit 404 vs 502, so this module uses **typed exceptions**
  (one chosen mechanism — not error dicts). The success path always returns the
  data dict; the failure path raises one of:
  ```python
  class GithubUserNotFound(Exception): pass   # API 404
  class GithubRateLimit(Exception): pass      # API 403 (rate-limited body)
  class GithubUnavailable(Exception): pass     # network error / other non-200
  ```
  `get_github_data(username)` issues `requests.get(url, timeout=10)` inside a
  try/except, then: on `requests.RequestException` raise `GithubUnavailable`; on
  HTTP 404 raise `GithubUserNotFound`; on HTTP 403 raise `GithubRateLimit`; on
  any other non-200 raise `GithubUnavailable`; then guard
  `isinstance(repos, list)` (else raise `GithubUnavailable`) before iterating.
  Success return shape unchanged: `{"repo_count","stars","languages",
  "activity"}` — note it intentionally does **not** include `username`; the Flask
  layer adds that (see response-shape notes). The Flask layer maps each exception
  to the status codes in the error-handling table.
- **matcher.py** — unchanged. `match_skills(a, b)` is generic over two lists, so
  it serves both resume-vs-GitHub (`match_skills(skills, github["languages"])`)
  and the new resume-vs-job (`match_skills(skills, job_skills)`) with no change.
- **resume_scoring.py** — small enhancement (recommended). Add
  `score_breakdown(skills, github_data, match_data) -> {"resume","github",
  "match","total"}` using the same weights/caps, and reimplement
  `calculate_score(...)` as `return score_breakdown(...)["total"]`. The int return
  value of `calculate_score` is byte-identical to today, so existing callers and
  behavior are preserved; the UI additionally gets the breakdown to render. When
  GitHub is omitted **or failed**, the Flask layer passes the same zero-default
  `github_data = {"repo_count":0,"stars":0,"activity":0,"languages":[]}` and
  `match_data = {"matched":[],"missing":[],"extra":[]}`, so the existing formula
  yields the resume-only score with no code change. The Flask layer drops `total`
  from the response's `score_breakdown` (top-level `score` carries it — see
  response-shape notes).
- **resume_suggestions.py** — optional polish (recommended). Replace
  `f"...{match_data['missing']}"` (which renders a Python list repr like
  `['Python','SQL']`) with a comma-joined string, e.g. `"Add projects for skills:
  Python, SQL"`. Semantics unchanged; wording is cleaner. `generate_suggestions`
  is called by the Flask layer **only when GitHub was successfully fetched** —
  not when omitted and not when it failed (see degradation rules) — so it never
  receives misleading empty-GitHub defaults; when GitHub is omitted or failed,
  `suggestions` is `[]`.

## Error handling (concrete)

For `/api/analyze` and `/api/parse-resume`:

| Failure | Condition | Recoverable? | Caller receives | Logged |
|---|---|---|---|---|
| Resume missing | no `resume` field | recoverable (client) | 400 `{"error":"No resume file provided"}` | WARNING |
| Not a PDF | filename does **not** end in `.pdf` **and** content-type is **not** `application/pdf` | recoverable | 400 `{"error":"Resume must be a PDF"}` | WARNING |
| File too large | `Content-Length` > 10 MB | recoverable | 413 `{"error":"File too large (max 10 MB)"}` | WARNING |
| PDF unreadable | `pdfplumber`/pdfminer raises | recoverable for request | 422 `{"error":"Could not parse PDF"}` | ERROR |
| Invalid GitHub username | non-empty but fails `^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?$` | recoverable | 400 `{"error":"Invalid GitHub username"}` | WARNING |
| Job description too long | stripped length > 20000 chars | recoverable | 400 `{"error":"Job description too long (max 20000 chars)"}` | WARNING |
| GitHub user not found | `get_github_data` raises `GithubUserNotFound` (API 404) | recoverable (degrade) | in `/api/analyze`: `github:{"error":"GitHub user 'x' not found"}`, HTTP 200; standalone `/api/github/<u>`: 404 `{"error":"GitHub user not found"}` | INFO |
| GitHub rate limited | raises `GithubRateLimit` (API 403) | recoverable (degrade) | `github:{"error":"GitHub API rate limit reached, try later"}`, HTTP 200; standalone: 502 | WARNING |
| GitHub network/unavailable | raises `GithubUnavailable` (`RequestException`/other non-200) | recoverable (degrade) | `github:{"error":"Could not reach GitHub"}`, HTTP 200; standalone: 502 | ERROR |
| Unexpected server error | uncaught exception | fatal | 500 `{"error":"Internal server error"}` | ERROR |

Degradation policy: GitHub failures never abort the resume analysis — resume
skills, (optional) job match, and resume score are still returned, and
`generate_suggestions` is skipped (so `suggestions` is `[]`). The frontend shows
the GitHub card in an error state and surfaces the message in `errors`. The
standalone `GET /api/github/<username>` route does **not** degrade: it catches
`GithubUserNotFound` → 404, and `GithubRateLimit`/`GithubUnavailable` → 502, each
returning `{"error": ...}`.

## Input validation (external inputs)

- **resume** (file): required for `/api/analyze` and `/api/parse-resume`. Accept
  when the filename ends in `.pdf` **or** the content-type is `application/pdf`;
  reject (400 `{"error":"Resume must be a PDF"}`) only when **neither** matches.
  Max 10 MB enforced via `MAX_CONTENT_LENGTH` (set explicitly to
  `10 * 1024 * 1024` in `create_app`); oversize → 413 before the body is read.
- **github_username** (string): optional. Stripped of whitespace. If non-empty,
  validated against `^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?$` (GitHub's
  username rules). Invalid → 400. Empty/omitted → GitHub analysis skipped (not an
  error).
- **job_description** (string): optional. Stripped of leading/trailing
  whitespace, mirroring the `github_username` rule. If the stripped value is
  empty/whitespace-only, job matching is skipped (`job_match: null`, not an
  error). Otherwise max 20000 chars (on the stripped value); longer → 400. When
  provided, the Flask layer calls `extract_skills(job_description)` (now
  lowercases internally) to derive the required skills, then
  `match_skills(resume_skills, job_skills)` for `job_match`.

## Invariants & ownership

- **Lowercasing before skill matching** — owned by `skill_extractor.extract_skills`
  (after the fix), not by callers. Removes a hidden contract.
- **PDF-only resumes** — owned by the Flask route (pdfplumber only reads PDFs);
  enforced at upload validation (accept if filename ends in `.pdf` OR content-type
  is `application/pdf`).
- **Skill vocabulary** — owned by `skill_extractor` via `data/skills_list.json`;
  path resolution owned by `skill_extractor` (module-relative).
- **Set-based matching** — owned by `matcher.match_skills` (generic, two lists).
- **Score weights/caps (5 per skill cap 30; 2/1/1 per repo/star/activity cap 40;
  5 per matched skill cap 30)** — owned by `resume_scoring`; unchanged.
- **GitHub failure discrimination** — owned by `github_analyzer` (raises typed
  `GithubUserNotFound`/`GithubRateLimit`/`GithubUnavailable`); the Flask layer
  owns the exception→status-code mapping and the degrade-vs-propagate decision.
- **`github.username` in responses** — owned by the Flask layer; `get_github_data`
  does not return it, the Flask layer injects it in both GitHub endpoints.
- **JSON-serializability of the response** — owned by the Flask layer. All
  modules already return lists/ints/strings/dicts; `matcher` and
  `skill_extractor` convert sets to lists. The Flask layer must never let a
  `set`/`tuple` reach `jsonify` (none do today).
- **Upload size** — owned by Flask `MAX_CONTENT_LENGTH` (413 before reading).

## Frontend: templates, CSS, JS, single-page layout

**`templates/base.html`** — HTML5 skeleton: `<head>` with Bootstrap 5 CDN
(css + bundle JS), `static/css/style.css`, page title, a simple top navbar with
the app name, and `{% block content %}{% endblock %}`. Flash-free; static assets
served by Flask's `static` folder.

**`templates/index.html`** (extends `base`) — two regions:

1. A form card with three sections: file input for the resume (accept=".pdf"),
   GitHub username text input, and a job-description textarea, plus an "Analyze"
   button and a small "results are shown below" hint. Inputs are clearly labeled
   with "optional" on GitHub and job description.
2. A results region (initially hidden) populated by JS: a score card (overall
   number + a breakdown bar for resume/github/match), a skills card (chips + a
   simple CSS bar per skill), a GitHub card (repo count, stars, languages,
   activity), a matching card (resume vs GitHub: matched / missing / extra), a
   job-match card (only when a job description was given), and a suggestions
   list. Each card shows a friendly error state when its data is missing/failed.

**`static/css/style.css`** — variables for colors, card styling, the score gauge,
skill chips/bars, spacing, and responsive tweaks on small screens.

**`static/js/app.js`** — on submit: client-side validate that a PDF is selected;
build `FormData` with `resume`, `github_username`, `job_description`; `fetch`
`POST /api/analyze`; on non-2xx show the error message; on 200 render each card
from the JSON (hiding null sections), and expose a download/again button. No
framework; plain DOM helpers. A small spinner state while waiting.

Accessibility: form controls have associated `<label>`s, the score is also
conveyed as text (not color alone), buttons are real `<button>`s, and the results
region uses semantic headings/regions.

## Running on Windows / PowerShell

```
cd "d:\Desktop\resume analyzer"
python -m venv venv
.\venv\Scripts\Activate.ps1          # if Execution Policy blocks this, see fallback
pip install -r requirement.txt
python app.py
# open http://127.0.0.1:5000
```

PowerShell execution policy commonly blocks `.ps1` activation. Fallback that
avoids activation entirely (recommended for the implementer's smoke test):

```
cd "d:\Desktop\resume analyzer"
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirement.txt
.\venv\Scripts\python.exe app.py
```

`python app.py` starts the Flask dev server (`host="127.0.0.1"`, `port=5000`,
`debug=True`) and prints the URL. `flask run` is also possible after
`$env:FLASK_APP="app.py"; $env:FLASK_DEBUG="1"` but `python app.py` is the
documented primary command. `app.py` must `print` a clear startup line with the
URL so the user knows where to open.

## Updated requirement.txt

```
Flask==3.0.3
pdfplumber==0.11.4
requests==2.32.3
```

Removed: `streamlit` (replaced by Flask), `plotly` (imported in old `app.py` but
not even pinned; replaced by CSS bars in the new frontend), and `pandas`,
`numpy`, `scikit-learn`, `statsmodels` (no module imports them — verified by
reading every `.py` file). Flask pulls in Werkzeug, Jinja2, MarkupSafe,
itsdangerous, click, and blinker transitively; no need to list them. If a pinned
version fails to resolve during install, the implementer may relax that single
pin (e.g. to `>=3.0,<3.1`); the others should stay pinned.

## Edge cases

- **PDF with no extractable text** (scanned/image-only) → `extract_text` returns
  `""` → `skills` is `[]` → resume score portion 0; not an error; results still
  render with empty skills.
- **GitHub user with zero repos** → `repos` is `[]` → `repo_count=0`, `stars=0`,
  `languages=[]`, `activity=0` → github score 0, match empty; suggestions say
  "Increase number of projects" / "Be more active". Valid empty profile, not an
  error.
- **GitHub API returns an error object instead of a list** (the crash case
  today) → now handled by the status/type check raising a typed exception; no
  exception escapes to crash the request, and `/api/analyze` degrades to a
  resume-only result.
- **Job description yields no recognized skills** → `job_match` is all-empty
  lists; card renders "no overlapping required skills found".
- **Both GitHub and job description provided** → both `match` (resume vs
  GitHub) and `job_match` (resume vs job) render.
- **Resume only (no GitHub, no job)** → score is resume-only, all optional cards
  hidden; the app is still useful (this is the upgrade over the old hard gate).
- **Whitespace-only job description** → treated as omitted (`job_match: null`),
  not an error.
- **Concurrent uploads** — each request is stateless and independent; no shared
  mutable state.

## Testability

- **Unit (pure functions):** `skill_extractor.extract_skills`,
  `matcher.match_skills`, `resume_scoring.calculate_score` /
  `score_breakdown`, `resume_suggestions.generate_suggestions` — feed known
  inputs, assert outputs. Trivial; no mocks.
- **Unit (networked):** `github_analyzer.get_github_data` with
  `monkeypatch`ed `requests.get` returning a 404 body, a rate-limit 403, a
  `RequestException`, an empty list, and a normal list — assert
  `GithubUserNotFound`, `GithubRateLimit`, `GithubUnavailable` are raised for the
  error cases and the correct data dict is returned on success.
- **Integration (Flask test client):** `app.test_client()` against `GET /api/health`
  (200), `GET /` (200, contains expected markers), `POST /api/parse-resume` with a
  small sample PDF (200 + well-formed JSON), `GET /api/github/<u>` with mocked
  requests (404 path → 404, network path → 502), and `POST /api/analyze` with a
  sample PDF + mocked GitHub → assert the full payload shape and that resume
  results still return when GitHub is mocked to 404 (degradation). Assert
  `score_breakdown` has exactly `resume`/`github`/`match` (no `total`) and
  top-level `score` equals the sum; assert `github.username` equals the supplied
  username.
- **`resume_parser.extract_text`** depends on pdfplumber → integration test with a
  tiny real PDF fixture (or skip the PDF path in the smoke test and call
  `extract_skills` on literal text).
- **UI** is not unit-testable; verified manually in a browser (preferred) per the
  verification plan.

## Verification plan (for the implementer)

1. Create a venv and `pip install -r requirement.txt`; confirm no errors.
2. `python app.py` starts without import errors and prints the URL.
3. Smoke test with the Flask test client (no browser needed): `GET /api/health`
   → 200; `GET /` → 200 and HTML contains the form; `POST /api/parse-resume` with
   a sample PDF → 200 and JSON has `skills`/`skill_count`; `POST /api/analyze`
   with a sample PDF + mocked GitHub → 200 and the payload matches the shape
   (`score_breakdown` has `resume`/`github`/`match` only, top-level `score`
   present, `github.username` present); `POST /api/analyze` with GitHub mocked
   to 404 → 200 with `github.error`, `suggestions: []`, `match: null`, and resume
   skills still present.
4. Browser check (strongly preferred): open `http://127.0.0.1:5000`, upload a
   sample PDF, enter a GitHub username, optionally paste a job description, click
   Analyze, and confirm score/breakdown, skills, GitHub, matching, job match, and
   suggestions render. Repeat with resume-only and resume+job to confirm the
   optional-input paths.
5. Confirm `grep -r streamlit .` and `grep -r plotly .` find nothing in `.py` files
   except possibly this design doc; `app.py` is the Flask entry point.
6. Report exactly what was verified (which routes returned 200, which payloads
   were well-formed, whether a real browser check was done) and what could not be
   verified (e.g. if no browser was available, state that UI rendering was only
   smoke-tested via the JSON shape, not visually).

Sample PDF: if the workspace has no resume PDF, generate a minimal one (e.g. a
short text-as-PDF fixture) or use any small PDF; for the pure-logic smoke test,
call `extract_skills` on literal text so the PDF dependency is isolated.

## Out of scope

- Production WSGI deployment (gunicorn/waitress, reverse proxy).
- Authentication, multi-user sessions, persistence/database, history.
- DOCX/TXT resume formats (PDF only, matching current behavior).
- Authenticated GitHub API tokens (use unauthenticated API; subject to rate
  limits, handled gracefully).
- Charts beyond simple CSS skill bars; no charting library.
- Automated browser tests (manual browser check only).

## Review findings addressed (revision pass)

This is a revision of a CHANGES_REQUESTED design (verdict in
`.agents/tasks/design-verdict.json`). Each finding is addressed below.

1. **MEDIUM — GitHub-failed downstream inputs (score_breakdown / generate_suggestions).**
   Addressed. The "Degradation rules" now state that on GitHub failure the Flask
   layer passes zero-default `github_data={"repo_count":0,"stars":0,"activity":0,
   "languages":[]}` and `match_data={"matched":[],"missing":[],"extra":[]}` to
   `score_breakdown` (resume-only score), does **not** call
   `generate_suggestions` (so `suggestions: []`), and sets `github: {"error":...}`
   + `match: null`. The error-structured `github` dict is never passed to
   `score_breakdown`/`generate_suggestions`, so the "GitHub failures never abort
   the resume analysis" guarantee holds. The `resume_scoring` and
   `resume_suggestions` module bullets were updated to say "omitted **or
   failed**" and "only when GitHub was successfully fetched," respectively.

2. **MEDIUM — github_analyzer error contract ambiguity.**
   Addressed by choosing **one mechanism**: typed, discriminable exceptions
   (`GithubUserNotFound` / `GithubRateLimit` / `GithubUnavailable`) raised by
   `get_github_data`. The Flask layer maps each kind to status codes (404 for
   not-found; 502 for rate-limit and network) in the standalone route, and
   uniformly degrades in `/api/analyze`. The error-handling table's Condition
   column now names the exception, and the Degradation policy spells out the
   standalone route's try/except → status mapping. The success path still returns
   the unchanged data dict.

3. **MEDIUM — PDF validation rule ambiguity.**
   Addressed. One rule stated explicitly and made consistent across both sections:
   accept when the filename ends in `.pdf` **or** the content-type is
   `application/pdf`; reject (400 `{"error":"Resume must be a PDF"}`) only when
   **neither** matches. The error-table "Not a PDF" condition was rewritten to
   match (`does not end in .pdf **and** content-type is not application/pdf`),
   and Input validation + the PDF-only invariant use the same wording.

4. **LOW — job_description empty/whitespace handling.**
   Addressed. `job_description` is now stripped and empty/whitespace-only is
   treated as omitted (`job_match: null`), mirroring the `github_username` rule.
   Stated in Input validation, the Degradation rules, and the Edge cases
   ("Whitespace-only job description").

5. **LOW — `username` field missing from `get_github_data`.**
   Addressed. Stated once (response-shape notes) and reinforced in the
   `/api/github/<username>` route bullet and the Invariants section: the Flask
   layer **adds `username`** (from the path param / form field) to the github
   response object in both endpoints; `get_github_data` returns only the other
   four fields and is otherwise unchanged.

6. **LOW — `score_breakdown` `total` in the response.**
   Addressed. Stated explicitly: `score_breakdown()` returns
   `{resume, github, match, total}`, but the Flask layer **drops `total`** from
   the `/api/analyze` response because the top-level `score` carries the same
   value. Integration tests should assert `resume`/`github`/`match` in
   `score_breakdown` plus top-level `score`. Reflected in the response-shape
   notes, the `resume_scoring` bullet, and the Testability/Verification sections.

7. **LOW — `MAX_CONTENT_LENGTH` numeric value.**
   Addressed. Stated explicitly: `create_app()` sets
   `app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024`. Reflected in the
   Flask app structure paragraph and the Input validation bullet.
