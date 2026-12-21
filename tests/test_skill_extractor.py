from skill_extractor import extract_skills


def test_extract_skills_basic():
    result = extract_skills("python sql")
    assert "Python" in result
    assert "SQL" in result


def test_extract_skills_case_insensitive():
    result = extract_skills("PYTHON SQL")
    assert "Python" in result
    assert "SQL" in result


def test_extract_skills_empty():
    assert extract_skills("") == []


def test_extract_skills_works_outside_project_root(monkeypatch, tmp_path):
    # The data path must resolve relative to the module, not the current cwd.
    monkeypatch.chdir(tmp_path)
    result = extract_skills("python sql")
    assert "Python" in result
    assert "SQL" in result


def test_ignores_skills_embedded_in_words():
    assert extract_skills("Reaction time, NoSQL, CPython, SQLAlchemy") == []


def test_matches_skills_next_to_punctuation_once():
    result = extract_skills("React.js (REACT), Python/SQL")
    assert sorted(result) == ["Python", "React", "SQL"]


def test_matches_complete_multiword_skills():
    assert extract_skills("Machine learning, metadata analysis") == ["Machine Learning"]
