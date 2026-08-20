from patra_augment.config import LiteLLMConfig, TapisConfig
from patra_augment.llm.client import LiteLLMClient, extract_json_object
from patra_augment.llm.tapis_auth import TapisTokenManager


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, text=""):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text or str(json_data)

    def json(self):
        return self._json_data


class _FakeSession:
    def __init__(self):
        self.requests = []  # (method, url, kwargs)
        self.next_response = _FakeResponse()

    def post(self, url, headers=None, json=None, timeout=None):
        self.requests.append(("POST", url, {"headers": headers, "json": json}))
        return self.next_response

    def get(self, url, headers=None, timeout=None):
        self.requests.append(("GET", url, {"headers": headers}))
        return self.next_response


def _client_with_fake_session(auth_header="X-Tapis-Token"):
    config = LiteLLMConfig(base_url="https://litellm.example", auth_header=auth_header)
    if auth_header.lower() == "x-tapis-token":
        token_manager = TapisTokenManager(TapisConfig(username="u", password="p"), interactive=False)
        token_manager._session = _FakeSession()
        token_manager._session.next_response = _FakeResponse(
            200, {"result": {"access_token": {"access_token": "jwt-123", "expires_in": 14400}}}
        )
        client = LiteLLMClient(config, token_manager=token_manager)
    else:
        client = LiteLLMClient(config, static_api_key="static-key-123")
    client._session = _FakeSession()
    return client


def test_chat_request_targets_chat_completions_endpoint_and_emits_tapis_header():
    client = _client_with_fake_session()
    client._session.next_response = _FakeResponse(
        200, {"choices": [{"message": {"content": '{"augmented_fields": {}}'}}]}
    )
    content = client.chat([{"role": "user", "content": "hi"}], extra={"enable_thinking": False})

    method, url, kwargs = client._session.requests[-1]
    assert method == "POST"
    assert url == "https://litellm.example/v1/chat/completions"
    assert kwargs["headers"]["X-Tapis-Token"] == "jwt-123"
    assert "Authorization" not in kwargs["headers"]
    assert kwargs["json"]["enable_thinking"] is False  # passthrough key survives
    assert content == '{"augmented_fields": {}}'


def test_chat_request_uses_configured_alternate_auth_header():
    client = _client_with_fake_session(auth_header="x-litellm-api-key")
    client._session.next_response = _FakeResponse(
        200, {"choices": [{"message": {"content": "ok"}}]}
    )
    client.chat([{"role": "user", "content": "hi"}])
    _, _, kwargs = client._session.requests[-1]
    assert kwargs["headers"]["x-litellm-api-key"] == "static-key-123"
    assert "X-Tapis-Token" not in kwargs["headers"]


def test_401_triggers_one_token_remint_and_retry():
    client = _client_with_fake_session()
    unauthorized = _FakeResponse(401, {}, "unauthorized")
    ok = _FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]})

    responses = iter([unauthorized, ok])

    def fake_post(url, headers=None, json=None, timeout=None):
        client._session.requests.append(("POST", url, {"headers": headers}))
        return next(responses)

    client._session.post = fake_post
    content = client.chat([{"role": "user", "content": "hi"}])
    assert content == "ok"
    assert len(client._session.requests) == 2


def test_list_models_parses_data_ids():
    client = _client_with_fake_session()
    client._session.next_response = _FakeResponse(
        200, {"data": [{"id": "llama4-17b"}, {"id": "qwen3-32b"}]}
    )
    assert client.list_models() == ["llama4-17b", "qwen3-32b"]


def test_health_liveliness_true_on_200():
    client = _client_with_fake_session()
    client._session.next_response = _FakeResponse(200, {})
    assert client.health_liveliness() is True


def test_health_liveliness_unauthenticated_no_header_sent():
    client = _client_with_fake_session()
    client._session.next_response = _FakeResponse(200, {})
    client.health_liveliness()
    _, _, kwargs = client._session.requests[-1]
    assert kwargs["headers"] == {}


def test_health_liveliness_false_on_failure():
    client = _client_with_fake_session()
    client._session.next_response = _FakeResponse(503, {}, "down")
    assert client.health_liveliness() is False


# -- defensive JSON extraction --------------------------------------------


def test_extract_json_object_plain():
    assert extract_json_object('{"a": 1}') == {"a": 1}


def test_extract_json_object_fenced_markdown():
    text = 'Here you go:\n```json\n{"a": 1, "b": [1, 2]}\n```\nHope that helps!'
    assert extract_json_object(text) == {"a": 1, "b": [1, 2]}


def test_extract_json_object_nested_braces_and_strings_with_braces():
    text = '{"reasoning": "the model uses {curly} braces in prose", "value": 1}'
    assert extract_json_object(text) == {
        "reasoning": "the model uses {curly} braces in prose",
        "value": 1,
    }


def test_extract_json_object_garbage_returns_none():
    assert extract_json_object("I cannot help with that.") is None
    assert extract_json_object("") is None
    assert extract_json_object("{not: valid, json[") is None


def test_extract_json_object_non_object_json_returns_none():
    assert extract_json_object("[1, 2, 3]") is None
