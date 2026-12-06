from matcher import match_skills


def test_match_skills_basic():
    result = match_skills(["Python", "SQL"], ["Python", "JS"])
    assert sorted(result["matched"]) == ["Python"]
    assert sorted(result["missing"]) == ["SQL"]
    assert sorted(result["extra"]) == ["JS"]


def test_match_skills_disjoint():
    result = match_skills(["Python"], ["JavaScript"])
    assert sorted(result["matched"]) == []
    assert sorted(result["missing"]) == ["Python"]
    assert sorted(result["extra"]) == ["JavaScript"]


def test_match_skills_identical():
    result = match_skills(["Python", "SQL"], ["Python", "SQL"])
    assert sorted(result["matched"]) == ["Python", "SQL"]
    assert result["missing"] == []
    assert result["extra"] == []
