from io import BytesIO
from socket import timeout as SocketTimeout
from urllib.error import URLError

import pytest

from services import llm
from services.llm import LLMError, generate_response


class FakeResponse:
    def __init__(self, body: bytes):
        self.body = BytesIO(body)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return self.body.read()


def test_successful_response(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["body"] = request.data
        return FakeResponse(b'{"response": "  Clear answer.  "}')

    monkeypatch.setattr(llm, "urlopen", fake_urlopen)

    response = generate_response("Explain variables", model_name="test-model")

    assert response == "Clear answer."
    assert captured["url"].endswith("/api/generate")
    assert captured["timeout"] == llm.DEFAULT_TIMEOUT_SECONDS
    assert b'"model": "test-model"' in captured["body"]


def test_default_model_uses_configured_qwen_model(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["body"] = request.data
        return FakeResponse(b'{"response": "Configured model used."}')

    monkeypatch.setattr(llm, "urlopen", fake_urlopen)
    monkeypatch.setattr(llm, "OLLAMA_MODEL_NAME", "qwen3:4b")

    response = generate_response("Explain variables")

    assert response == "Configured model used."
    assert b'"model": "qwen3:4b"' in captured["body"]


def test_empty_prompt_rejected():
    with pytest.raises(LLMError, match="Prompt cannot be empty"):
        generate_response("   ")


def test_ollama_connection_failure(monkeypatch):
    def fake_urlopen(request, timeout):
        raise URLError("connection refused")

    monkeypatch.setattr(llm, "urlopen", fake_urlopen)

    with pytest.raises(LLMError, match="not running or is unreachable"):
        generate_response("Explain variables")


def test_ollama_timeout_has_specific_message(monkeypatch):
    def fake_urlopen(request, timeout):
        raise SocketTimeout("timed out")

    monkeypatch.setattr(llm, "urlopen", fake_urlopen)

    with pytest.raises(LLMError, match="timed out after 7 seconds"):
        generate_response("Explain variables", timeout_seconds=7)


def test_bad_response_format(monkeypatch):
    def fake_urlopen(request, timeout):
        return FakeResponse(b'{"message": "missing response field"}')

    monkeypatch.setattr(llm, "urlopen", fake_urlopen)

    with pytest.raises(LLMError, match="invalid response format"):
        generate_response("Explain variables")


def test_empty_model_response(monkeypatch):
    def fake_urlopen(request, timeout):
        return FakeResponse(b'{"response": "   "}')

    monkeypatch.setattr(llm, "urlopen", fake_urlopen)

    with pytest.raises(LLMError, match="empty response"):
        generate_response("Explain variables")
