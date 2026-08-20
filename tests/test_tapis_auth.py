import time

import pytest

from patra_augment.config import TapisConfig
from patra_augment.llm.tapis_auth import TapisAuthError, TapisTokenManager


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, text=""):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text

    def json(self):
        return self._json_data


class _FakeSession:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, json=None, timeout=None):
        self.calls.append((url, json))
        return self.response


def _manager_with_response(response, **config_kwargs):
    manager = TapisTokenManager(TapisConfig(username="u", password="p", **config_kwargs))
    manager._session = _FakeSession(response)
    return manager


def test_mint_parses_nested_access_token_shape():
    response = _FakeResponse(
        200, {"result": {"access_token": {"access_token": "jwt-abc", "expires_in": 14400}}}
    )
    manager = _manager_with_response(response)
    token = manager.mint()
    assert token == "jwt-abc"
    assert manager.token == "jwt-abc"  # cached, no second mint needed


def test_mint_sends_password_grant_body():
    response = _FakeResponse(
        200, {"result": {"access_token": {"access_token": "jwt-abc", "expires_in": 14400}}}
    )
    manager = _manager_with_response(response)
    manager.mint()
    url, body = manager._session.calls[0]
    assert url == manager.config.token_url
    assert body == {"username": "u", "password": "p", "grant_type": "password"}


def test_mint_raises_on_non_200():
    response = _FakeResponse(401, {}, "bad credentials")
    manager = _manager_with_response(response)
    with pytest.raises(TapisAuthError):
        manager.mint()


def test_mint_raises_on_unexpected_shape():
    response = _FakeResponse(200, {"result": {"unexpected": "shape"}})
    manager = _manager_with_response(response)
    with pytest.raises(TapisAuthError):
        manager.mint()


def test_token_property_remints_when_expired():
    response = _FakeResponse(
        200, {"result": {"access_token": {"access_token": "jwt-1", "expires_in": 14400}}}
    )
    manager = _manager_with_response(response)
    manager.mint()
    manager._token.expires_at = time.time() - 1  # force expiry
    manager._session.response = _FakeResponse(
        200, {"result": {"access_token": {"access_token": "jwt-2", "expires_in": 14400}}}
    )
    assert manager.token == "jwt-2"


def test_invalidate_forces_remint():
    response = _FakeResponse(
        200, {"result": {"access_token": {"access_token": "jwt-1", "expires_in": 14400}}}
    )
    manager = _manager_with_response(response)
    manager.mint()
    manager.invalidate()
    assert manager._token is None
    manager._session.response = _FakeResponse(
        200, {"result": {"access_token": {"access_token": "jwt-2", "expires_in": 14400}}}
    )
    assert manager.token == "jwt-2"


def test_noninteractive_without_credentials_raises_cleanly():
    manager = TapisTokenManager(TapisConfig(username=None, password=None), interactive=False)
    with pytest.raises(TapisAuthError):
        manager.mint()
