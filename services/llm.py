"""Local Ollama integration."""

import json
from socket import timeout as SocketTimeout
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import OLLAMA_HOST, OLLAMA_MODEL_NAME, OLLAMA_TIMEOUT_SECONDS

DEFAULT_TIMEOUT_SECONDS = OLLAMA_TIMEOUT_SECONDS


class LLMError(RuntimeError):
    """Raised when the local LLM request fails."""


def _clean_host(host: str) -> str:
    return host.rstrip("/")


def _parse_http_error(error: HTTPError) -> str:
    try:
        body = error.read().decode("utf-8")
    except Exception:
        body = ""
    if "not found" in body.lower() or error.code == 404:
        return "Ollama model was not found. Pull the configured model before retrying."
    return f"Ollama HTTP error {error.code}: {body or error.reason}"


def generate_response(
    prompt: str,
    model_name: str | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    host: str = OLLAMA_HOST,
) -> str:
    """Generate text from a local Ollama model."""
    cleaned_prompt = prompt.strip()
    if not cleaned_prompt:
        raise LLMError("Prompt cannot be empty.")

    model = (model_name or OLLAMA_MODEL_NAME).strip()
    if not model:
        raise LLMError("Model name cannot be empty.")

    payload = json.dumps(
        {"model": model, "prompt": cleaned_prompt, "stream": False}
    ).encode("utf-8")
    request = Request(
        f"{_clean_host(host)}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            raw_body = response.read().decode("utf-8")
    except HTTPError as exc:
        raise LLMError(_parse_http_error(exc)) from exc
    except (SocketTimeout, TimeoutError) as exc:
        raise LLMError(
            f"Ollama response timed out after {timeout_seconds} seconds. "
            "Try again with a narrower request or increase OLLAMA_TIMEOUT_SECONDS."
        ) from exc
    except (URLError, ConnectionError) as exc:
        raise LLMError("Ollama is not running or is unreachable.") from exc
    except OSError as exc:
        raise LLMError("Failed to connect to Ollama.") from exc

    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise LLMError("Ollama returned invalid JSON.") from exc

    if not isinstance(data, dict) or "response" not in data:
        raise LLMError("Ollama returned an invalid response format.")

    text = data["response"]
    if not isinstance(text, str):
        raise LLMError("Ollama response text is not a string.")

    text = text.strip()
    if not text:
        raise LLMError("Ollama returned an empty response.")

    return text
