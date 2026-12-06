def score_breakdown(skills, github_data, match_data):
    """Calculate the three component scores and the total (capped at 100).

    * **Resume score** – up to 30 points, 5 points per extracted skill.
    * **GitHub score** – up to 40 points, weighted by repo count, stars and activity.
    * **Match score** – up to 30 points, 5 points per matched skill.
    The sum is limited to a maximum of 100 to keep the final score in range.
    """
    # Resume Score (max 30)
    resume_score = min(len(skills) * 5, 30)

    # GitHub Score (max 40)
    github_score = min(
        github_data["repo_count"] * 2 +
        github_data["stars"] * 1 +
        github_data["activity"] * 1,
        40,
    )

    # Matching Score (max 30)
    match_score = min(len(match_data.get("matched", [])) * 5, 30)

    # Total score capped at 100
    total = min(resume_score + github_score + match_score, 100)

    return {
        "resume": resume_score,
        "github": github_score,
        "match": match_score,
        "total": total,
    }


def calculate_score(skills, github_data, match_data):
    return score_breakdown(skills, github_data, match_data)["total"]
