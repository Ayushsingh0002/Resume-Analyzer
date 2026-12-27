// Resume Analyzer frontend: vanilla JS that POSTs /api/analyze and renders cards.
(function () {
    "use strict";

    var form = document.getElementById("analyze-form");
    var analyzeBtn = document.getElementById("analyze-btn");
    var results = document.getElementById("results");
    var spinner = document.getElementById("spinner");
    var errorBanner = document.getElementById("error-banner");
    var analyzeAgainBtn = document.getElementById("analyze-again-btn");
    var downloadJsonBtn = document.getElementById("download-json-btn");

    var lastResponse = null; // last /api/analyze JSON payload (for download)

    // --- tiny DOM helpers -----------------------------------------------------
    function el(id) {
        return document.getElementById(id);
    }

    function clear(node) {
        while (node.firstChild) {
            node.removeChild(node.firstChild);
        }
    }

    function show(node) {
        if (node.hasAttribute("hidden")) {
            node.removeAttribute("hidden");
        }
    }

    function hide(node) {
        node.setAttribute("hidden", "");
    }

    function text(t) {
        return document.createTextNode(t);
    }

    // --- renderers ------------------------------------------------------------
    function renderSkills(skills) {
        var list = el("skills-list");
        clear(list);
        if (!skills || skills.length === 0) {
            var note = document.createElement("p");
            note.className = "empty-note";
            note.appendChild(text("No recognized skills found in the resume."));
            list.appendChild(note);
            return;
        }
        skills.forEach(function (skill) {
            var chip = document.createElement("span");
            chip.className = "skill-chip";
            chip.appendChild(text(skill));
            list.appendChild(chip);
        });
    }

    function renderScore(score, breakdown) {
        // Update numeric score
        el("score-value").textContent = String(score);
        // Update progress bar (0‑100%)
        var prog = el("score-progress");
        if (prog) {
            prog.style.width = score + "%";
            prog.setAttribute("aria-valuenow", String(score));
        }
        el("bd-resume").textContent = String(breakdown.resume);
        el("bd-github").textContent = String(breakdown.github);
        el("bd-match").textContent = String(breakdown.match);
    }


    function renderMatch(container, data, labelA, labelB) {
        clear(container);
        if (!data) {
            return;
        }
        var groups = [
            { title: "Matched", items: data.matched, cls: "bg-success" },
            { title: "Only in " + labelA, items: data.missing, cls: "bg-warning text-dark" },
            { title: "Only in " + labelB, items: data.extra, cls: "bg-secondary" },
        ];
        var anyItems = false;
        groups.forEach(function (g) {
            var group = document.createElement("div");
            group.className = "match-group";
            var h = document.createElement("h4");
            h.appendChild(text(g.title));
            group.appendChild(h);
            var items = document.createElement("div");
            items.className = "match-items";
            if (g.items && g.items.length) {
                anyItems = true;
                g.items.forEach(function (item) {
                    var badge = document.createElement("span");
                    badge.className = "badge " + g.cls;
                    badge.appendChild(text(item));
                    items.appendChild(badge);
                });
            } else {
                var empty = document.createElement("span");
                empty.className = "empty-note";
                empty.appendChild(text("none"));
                items.appendChild(empty);
            }
            group.appendChild(items);
            container.appendChild(group);
        });
        if (!anyItems) {
            var note = document.createElement("p");
            note.className = "empty-note";
            note.appendChild(text("No overlapping skills found."));
            container.appendChild(note);
        }
    }

    function renderGithub(github) {
        var card = el("github-card");
        var content = el("github-content");
        clear(content);

        if (github === null || github === undefined) {
            hide(card);
            return;
        }
        show(card);

        if (github.error) {
            var p = document.createElement("p");
            p.className = "github-error";
            p.appendChild(text(github.error));
            content.appendChild(p);
            return;
        }

        var stats = document.createElement("div");
        stats.className = "github-stats";
        var rows = [
            { label: "User", value: github.username || "" },
            { label: "Repos", value: github.repo_count },
            { label: "Stars", value: github.stars },
            { label: "Activity", value: github.activity },
        ];
        rows.forEach(function (r) {
            var stat = document.createElement("div");
            stat.className = "github-stat";
            var val = document.createElement("div");
            val.className = "stat-value";
            val.appendChild(text(String(r.value)));
            var lab = document.createElement("div");
            lab.className = "stat-label";
            lab.appendChild(text(r.label));
            stat.appendChild(val);
            stat.appendChild(lab);
            stats.appendChild(stat);
        });
        content.appendChild(stats);

        if (github.languages && github.languages.length) {
            var langTitle = document.createElement("h4");
            langTitle.className = "h6 mt-3";
            langTitle.appendChild(text("Languages"));
            content.appendChild(langTitle);
            var langWrap = document.createElement("div");
            langWrap.className = "match-items";
            github.languages.forEach(function (lang) {
                var badge = document.createElement("span");
                badge.className = "badge bg-info text-dark";
                badge.appendChild(text(lang));
                langWrap.appendChild(badge);
            });
            content.appendChild(langWrap);
        }
    }

    function renderSuggestions(suggestions) {
        var list = el("suggestions-list");
        var card = el("suggestions-card");
        clear(list);
        if (!suggestions || suggestions.length === 0) {
            var note = document.createElement("p");
            note.className = "empty-note";
            note.appendChild(text("No suggestions available (e.g. GitHub not provided)."));
            list.appendChild(note);
            return;
        }
        suggestions.forEach(function (s) {
            var li = document.createElement("li");
            li.appendChild(text(s));
            list.appendChild(li);
        });
        show(card);
    }

    function renderErrors(errors) {
        clear(errorBanner);
        if (!errors || errors.length === 0) {
            hide(errorBanner);
            return;
        }
        show(errorBanner);
        errorBanner.appendChild(text(errors.join(" ")));
    }

    // --- main render ----------------------------------------------------------
    function render(data) {
        lastResponse = data;

        renderScore(data.score, data.score_breakdown);
        renderSkills(data.skills);

        // GitHub + matching (resume vs GitHub): show only when GitHub present.
        renderGithub(data.github);
        if (data.github && !data.github.error) {
            show(el("match-card"));
            renderMatch(el("match-content"), data.match, "resume", "GitHub");
        } else {
            hide(el("match-card"));
        }

        // Job match: only when a job description was given.
        if (data.job_match) {
            show(el("job-match-card"));
            renderMatch(el("job-match-content"), data.job_match, "resume", "job");
        } else {
            hide(el("job-match-card"));
        }

        renderSuggestions(data.suggestions);
        renderErrors(data.errors);

        hide(spinner);
        show(results);
    }

    function renderApiError(message) {
        hide(spinner);
        hide(results);
        show(errorBanner);
        clear(errorBanner);
        errorBanner.appendChild(text(message || "An error occurred during analysis."));
    }

    // Theme toggle handling
var themeToggle = document.getElementById("theme-toggle");
if (themeToggle) {
    // Load saved preference
    var saved = localStorage.getItem("theme");
    if (saved === "dark") {
        document.documentElement.setAttribute("data-theme", "dark");
    }
    themeToggle.addEventListener("click", function () {
        var current = document.documentElement.getAttribute("data-theme");
        var next = current === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem("theme", next);
    });
}

    form.addEventListener("submit", function (e) {
        e.preventDefault();

        var fileInput = el("resume");
        if (!fileInput.files || fileInput.files.length === 0) {
            renderApiError("Please select a PDF resume to analyze.");
            return;
        }
        var filename = fileInput.files[0].name.toLowerCase();
        if (!filename.endsWith(".pdf") && fileInput.files[0].type !== "application/pdf") {
            renderApiError("Resume must be a PDF file.");
            return;
        }

        hide(results);
        hide(errorBanner);
        show(spinner);

        var fd = new FormData(form);
        // Ensure empty optionals are sent as empty strings, not omitted.
        if (!fd.get("github_username")) {
            fd.set("github_username", "");
        }
        if (!fd.get("job_description")) {
            fd.set("job_description", "");
        }

        fetch("/api/analyze", { method: "POST", body: fd })
            .then(function (resp) {
                return resp.json().then(function (body) {
                    return { ok: resp.ok, status: resp.status, body: body };
                });
            })
            .then(function (res) {
                if (!res.ok) {
                    var msg = (res.body && res.body.error) || ("Request failed (" + res.status + ")");
                    renderApiError(msg);
                    return;
                }
                render(res.body);
            })
            .catch(function () {
                renderApiError("Network error: could not reach the server.");
            });
    });

    // --- Analyze again --------------------------------------------------------
    analyzeAgainBtn.addEventListener("click", function () {
        form.reset();
        lastResponse = null;
        hide(results);
        hide(errorBanner);
        hide(spinner);
        form.scrollIntoView({ behavior: "smooth" });
    });

    // --- Download JSON --------------------------------------------------------
    downloadJsonBtn.addEventListener("click", function () {
        if (!lastResponse) {
            return;
        }
        var blob = new Blob([JSON.stringify(lastResponse, null, 2)], { type: "application/json" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = "analysis.json";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    });
})();
