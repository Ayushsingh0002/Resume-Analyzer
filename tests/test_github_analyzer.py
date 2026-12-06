import pytest
import requests
import github_analyzer
from github_analyzer import (
    get_github_data,
    GithubUserNotFound,
    GithubRateLimit,
    GithubUnavailable,
)


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def fake_get(status_code, payload):
    return lambda url, timeout=10: FakeResponse(status_code, payload)


def test_404_raises_user_not_found(monkeypatch):
    monkeypatch.setattr(github_analyzer.requests, "get", fake_get(404, {}))
    with pytest.raises(GithubUserNotFound):
        get_github_data("ghost")


def test_403_raises_rate_limit(monkeypatch):
    monkeypatch.setattr(github_analyzer.requests, "get", fake_get(403, {}))
    with pytest.raises(GithubRateLimit):
        get_github_data("octocat")


def test_request_exception_raises_unavailable(monkeypatch):
    def raise_exc(url, timeout=10):
        raise requests.RequestException("boom")
    monkeypatch.setattr(github_analyzer.requests, "get", raise_exc)
    with pytest.raises(GithubUnavailable):
        get_github_data("octocat")


def test_500_raises_unavailable(monkeypatch):
    monkeypatch.setattr(github_analyzer.requests, "get", fake_get(500, {}))
    with pytest.raises(GithubUnavailable):
        get_github_data("octocat")


def test_200_dict_payload_raises_unavailable(monkeypatch):
    monkeypatch.setattr(
        github_analyzer.requests, "get",
        fake_get(200, {"message": "Unexpected error object"}),
    )
    with pytest.raises(GithubUnavailable):
        get_github_data("octocat")


def test_200_empty_list(monkeypatch):
    monkeypatch.setattr(github_analyzer.requests, "get", fake_get(200, []))
    result = get_github_data("octocat")
    assert result == {"repo_count": 0, "stars": 0, "languages": [], "activity": 0}
    assert "username" not in result


def test_200_two_repos(monkeypatch):
    repos = [
        {"language": "Python", "stargazers_count": 3, "updated_at": "2023-01-01"},
        {"language": "JavaScript", "stargazers_count": 5, "updated_at": "2023-01-02"},
    ]
    monkeypatch.setattr(github_analyzer.requests, "get", fake_get(200, repos))
    result = get_github_data("octocat")
    assert result["repo_count"] == 2
    assert result["stars"] == 8
    assert set(result["languages"]) == {"Python", "JavaScript"}
    assert result["activity"] == 2
    assert "username" not in result
