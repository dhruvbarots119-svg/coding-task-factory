"""Minimal LLM client (standard library only).

Supports Anthropic's Messages API and any OpenAI-compatible chat endpoint
(OpenAI, Gemini's OpenAI-compatible endpoint, Groq, local vLLM/Ollama, ...).
Configured with environment variables so no key ever lands in a file:

    TF_LLM_PROVIDER   anthropic | openai          (default: auto-detect)
    TF_LLM_MODEL      model name
    ANTHROPIC_API_KEY / OPENAI_API_KEY
    OPENAI_BASE_URL   e.g. https://generativelanguage.googleapis.com/v1beta/openai
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request


class LLMUnavailable(RuntimeError):
    pass


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY"))


def _post(url, headers, payload, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                 headers={"content-type": "application/json", **headers})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < 3:
                time.sleep(2 ** attempt * 3)
                continue
            raise LLMUnavailable(f"HTTP {e.code}: {e.read()[:300]!r}") from None
        except urllib.error.URLError as e:
            raise LLMUnavailable(str(e)) from None
    raise LLMUnavailable("retries exhausted")


def complete(system: str, prompt: str, *, max_tokens=8000, temperature=0.2) -> str:
    provider = os.environ.get("TF_LLM_PROVIDER") or (
        "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "openai")
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise LLMUnavailable("ANTHROPIC_API_KEY not set")
        model = os.environ.get("TF_LLM_MODEL", "claude-sonnet-5-5")
        data = _post("https://api.anthropic.com/v1/messages",
                     {"x-api-key": key, "anthropic-version": "2023-06-01"},
                     {"model": model, "max_tokens": max_tokens, "temperature": temperature,
                      "system": system, "messages": [{"role": "user", "content": prompt}]})
        return "".join(b.get("text", "") for b in data.get("content", []))
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise LLMUnavailable("no LLM key set (ANTHROPIC_API_KEY or OPENAI_API_KEY)")
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("TF_LLM_MODEL", "gpt-4o-mini")
    data = _post(f"{base}/chat/completions", {"authorization": f"Bearer {key}"},
                 {"model": model, "max_tokens": max_tokens, "temperature": temperature,
                  "messages": [{"role": "system", "content": system},
                               {"role": "user", "content": prompt}]})
    return data["choices"][0]["message"]["content"]


def extract_json(text: str) -> dict:
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(raw)


def extract_code(text: str) -> str:
    blocks = re.findall(r"```(?:python|py|diff)?\n(.*?)```", text, re.S)
    return max(blocks, key=len) if blocks else text
