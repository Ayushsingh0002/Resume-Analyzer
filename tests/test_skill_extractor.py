from skill_extractor import extract_skills


def test_extract_skills_basic():
    result = extract_skills("python sql")
    assert "Python" in result
    assert "SQL" in result


def test_extract_skills_case_insensitive():
    # Uppercase input must still match now that extract_skills lowercases internally.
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
