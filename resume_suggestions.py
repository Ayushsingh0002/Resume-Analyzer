def generate_suggestions(skills, github_data, match_data):
    suggestions = []

    if match_data["missing"]:
        suggestions.append(f"Add projects for skills: {', '.join(match_data['missing'])}")

    if match_data["extra"]:
        suggestions.append(f"Add these skills to resume: {', '.join(match_data['extra'])}")

    if github_data["repo_count"] < 5:
        suggestions.append("Increase number of projects")

    if github_data["activity"] < 3:
        suggestions.append("Be more active on GitHub")

    if not suggestions:
        suggestions.append("Excellent profile 🚀")

    return suggestions