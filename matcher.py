def match_skills(resume_skills, github_languages):
    matched = set(resume_skills).intersection(set(github_languages))
    missing = set(resume_skills) - set(github_languages)
    extra = set(github_languages) - set(resume_skills)

    return {
        "matched": list(matched),
        "missing": list(missing),
        "extra": list(extra)
    }