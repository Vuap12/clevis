"""Tests for analytics_service.get_token_login: whose history a token belongs to (#2244).

The router tests only ever mock this function, so its body -- the 401/403
installation-token case in particular -- needs direct coverage.
"""

import httpx
import pytest

from src.core.config import settings
from src.services import analytics_service
from src.services.analytics_service import get_token_login


def _stub_github(monkeypatch, status=200, payload=None):
    """Route the service's httpx.Client through a MockTransport; return the requests seen."""
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(status, json=payload if payload is not None else {})

    real_client = httpx.Client
    monkeypatch.setattr(
        analytics_service.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    return seen


def test_a_user_token_returns_its_login_and_honours_base_url(monkeypatch):
    seen = _stub_github(monkeypatch, payload={"login": "octocat", "id": 1})

    assert get_token_login("gho_token", base_url="https://ghe.example.com/api/v3") == "octocat"

    (request,) = seen
    assert str(request.url) == "https://ghe.example.com/api/v3/user"
    assert request.headers["Authorization"] == "Bearer gho_token"
    assert request.headers["Accept"] == "application/vnd.github+json"
    assert request.headers["X-GitHub-Api-Version"] == "2022-11-28"


def test_without_a_base_url_the_configured_github_api_is_used(monkeypatch):
    monkeypatch.setattr(settings, "github_api_base", "https://ghe.acme.com/api/v3")
    seen = _stub_github(monkeypatch, payload={"login": "octocat"})

    assert get_token_login("gho_token") == "octocat"
    assert str(seen[0].url) == "https://ghe.acme.com/api/v3/user"


@pytest.mark.parametrize("payload", [{}, {"login": None}, {"login": 123}, {"login": ["octocat"]}])
def test_a_missing_or_non_string_login_is_none(monkeypatch, payload):
    _stub_github(monkeypatch, payload=payload)

    assert get_token_login("gho_token", base_url="https://api.github.com") is None


@pytest.mark.parametrize("status", [401, 403])
def test_an_installation_token_refused_by_user_is_none(monkeypatch, status):
    # A GitHub App installation token has no user: /user refuses it, and that is
    # an expected answer (None), not an error to propagate.
    _stub_github(monkeypatch, status=status, payload={"message": "Resource not accessible by integration"})

    assert get_token_login("ghs_installation", base_url="https://api.github.com") is None


def test_a_server_error_propagates(monkeypatch):
    _stub_github(monkeypatch, status=500, payload={"message": "boom"})

    with pytest.raises(httpx.HTTPStatusError) as excinfo:
        get_token_login("gho_token", base_url="https://api.github.com")
    assert excinfo.value.response.status_code == 500
