from resume_scoring import calculate_score, score_breakdown


def _inputs():
    skills = ["Python", "SQL"]
    github_data = {"repo_count": 1, "stars": 2, "activity": 3, "languages": ["Python"]}
    match_data = {"matched": ["Python"], "missing": ["SQL"], "extra": ["JS"]}
    return skills, github_data, match_data


def test_calculate_score_returns_int():
    score = calculate_score(*_inputs())
    assert isinstance(score, int)


def test_score_breakdown_keys():
    bd = score_breakdown(*_inputs())
    assert set(bd.keys()) == {"resume", "github", "match", "total"}


def test_total_equals_calculate_score():
    skills, github_data, match_data = _inputs()
    bd = score_breakdown(skills, github_data, match_data)
    assert bd["total"] == calculate_score(skills, github_data, match_data)


def test_resume_caps_at_30():
    # 7 skills * 5 = 35, capped at 30.
    skills = ["Python", "SQL", "JS", "React", "NLP", "Data Analysis", "Machine Learning"]
    github_data = {"repo_count": 0, "stars": 0, "activity": 0, "languages": []}
    match_data = {"matched": [], "missing": [], "extra": []}
    assert score_breakdown(skills, github_data, match_data)["resume"] == 30


def test_github_caps_at_40():
    # 30*2 + 50 + 20 = 130, capped at 40.
    skills = []
    github_data = {"repo_count": 30, "stars": 50, "activity": 20, "languages": []}
    match_data = {"matched": [], "missing": [], "extra": []}
    assert score_breakdown(skills, github_data, match_data)["github"] == 40


def test_match_caps_at_30():
    # 7 matched * 5 = 35, capped at 30.
    skills = []
    github_data = {"repo_count": 0, "stars": 0, "activity": 0, "languages": []}
    match_data = {"matched": ["a", "b", "c", "d", "e", "f", "g"], "missing": [], "extra": []}
    assert score_breakdown(skills, github_data, match_data)["match"] == 30
