import requests


class GithubUserNotFound(Exception):
    pass


class GithubRateLimit(Exception):
    pass


class GithubUnavailable(Exception):
    pass


def get_github_data(username):
    url = f"https://api.github.com/users/{username}/repos"
    try:
        resp = requests.get(url, timeout=10)
    except requests.RequestException:
        raise GithubUnavailable

    if resp.status_code == 404:
        raise GithubUserNotFound
    if resp.status_code in (403, 429):
        raise GithubRateLimit
    if resp.status_code != 200:
        raise GithubUnavailable

    try:
        repos = resp.json()
    except ValueError as exc:
        raise GithubUnavailable from exc
    if not isinstance(repos, list):
        raise GithubUnavailable

    if any(not isinstance(r, dict) for r in repos):
        raise GithubUnavailable
    repo_count = len(repos)
    stars = sum((r.get("stargazers_count") or 0) for r in repos)

    languages = set()
    recent_activity = 0

    for repo in repos:
        if repo.get("language"):
            languages.add(repo.get("language"))
        if repo.get("updated_at"):
            recent_activity += 1

    return {
        "repo_count": repo_count,
        "stars": stars,
        "languages": sorted(languages),
        "activity": recent_activity
    }