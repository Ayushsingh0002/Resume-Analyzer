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
    if resp.status_code == 403:
        raise GithubRateLimit
    if resp.status_code != 200:
        raise GithubUnavailable

    repos = resp.json()
    if not isinstance(repos, list):
        raise GithubUnavailable

    repo_count = len(repos)
    stars = sum(r["stargazers_count"] for r in repos)

    languages = set()
    recent_activity = 0

    for repo in repos:
        if repo["language"]:
            languages.add(repo["language"])
        if repo["updated_at"]:
            recent_activity += 1

    return {
        "repo_count": repo_count,
        "stars": stars,
        "languages": list(languages),
        "activity": recent_activity
    }