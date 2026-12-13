import json
import os
from urllib import request
from urllib.error import HTTPError, URLError

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


if load_dotenv:
    load_dotenv()


class LLMError(RuntimeError):
    pass


def call_llm(system, user):
    """Call an OpenAI-compatible chat completions API.

    Returns (answer_text, input_tokens, output_tokens).
    """
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        raise LLMError(
            "LLM_API_KEY is not set. Copy .env.example to .env and add a provider key."
        )

    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "300")),
        "temperature": 0.2,
    }
    req = request.Request(
        base_url + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise LLMError("Provider returned HTTP {}: {}".format(exc.code, detail)) from exc
    except URLError as exc:
        raise LLMError("Could not reach provider: {}".format(exc.reason)) from exc

    answer = data["choices"][0]["message"]["content"].strip()
    usage = data.get("usage") or {}
    return answer, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))
