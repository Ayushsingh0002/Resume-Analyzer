from resume_suggestions import generate_suggestions


def test_missing_skills_suggestion_is_comma_joined():
    github_data = {"repo_count": 10, "stars": 50, "activity": 5, "languages": []}
    match_data = {"matched": [], "missing": ["Python", "SQL"], "extra": []}
    suggestions = generate_suggestions(["Python", "SQL"], github_data, match_data)
    assert "Add projects for skills: Python, SQL" in suggestions


def test_missing_skills_suggestion_not_list_repr():
    github_data = {"repo_count": 10, "stars": 50, "activity": 5, "languages": []}
    match_data = {"matched": [], "missing": ["Python", "SQL"], "extra": []}
    suggestions = generate_suggestions(["Python", "SQL"], github_data, match_data)
    for s in suggestions:
        assert "['Python'" not in s


def test_extra_skills_suggestion_is_comma_joined():
    github_data = {"repo_count": 10, "stars": 50, "activity": 5, "languages": []}
    match_data = {"matched": [], "missing": [], "extra": ["JS", "React"]}
    suggestions = generate_suggestions([], github_data, match_data)
    assert "Add these skills to resume: JS, React" in suggestions


def test_repo_count_under_five():
    github_data = {"repo_count": 3, "stars": 5, "activity": 5, "languages": ["Python"]}
    match_data = {"matched": ["Python"], "missing": [], "extra": []}
    suggestions = generate_suggestions(["Python"], github_data, match_data)
    assert "Increase number of projects" in suggestions


def test_activity_under_three():
    github_data = {"repo_count": 10, "stars": 50, "activity": 2, "languages": ["Python"]}
    match_data = {"matched": ["Python"], "missing": [], "extra": []}
    suggestions = generate_suggestions(["Python"], github_data, match_data)
    assert "Be more active on GitHub" in suggestions


def test_excellent_profile():
    github_data = {"repo_count": 10, "stars": 50, "activity": 5, "languages": ["Python"]}
    match_data = {"matched": ["Python"], "missing": [], "extra": []}
    suggestions = generate_suggestions(["Python"], github_data, match_data)
    assert suggestions == ["Excellent profile 🚀"]
