def match_skills(resume_skills, github_languages):
    """Compare normalized names, retaining the original display labels."""
    resume = {s.casefold(): s for s in resume_skills}
    other = {s.casefold(): s for s in github_languages}
    return {
        "matched": sorted(resume[k] for k in resume.keys() & other.keys()),
        "missing": sorted(resume[k] for k in resume.keys() - other.keys()),
        "extra": sorted(other[k] for k in other.keys() - resume.keys()),
    }
