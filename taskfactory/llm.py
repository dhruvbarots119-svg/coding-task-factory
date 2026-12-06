"""Model access, with every reply recorded so a run can be replayed without a model.

Provider (TF_PROVIDER, default: first one available):
    claude-cli   the Claude Code command line tool, using its own login
    anthropic    ANTHROPIC_API_KEY
    openai       OPENAI_API_KEY, any compatible endpoint through OPENAI_BASE_URL
Model: TF_MODEL. Keys are only ever read from the environment.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_MODEL = {"claude-cli": "claude-sonnet-5-5", "anthropic": "claude-sonnet-5-5",
                 "openai": "gpt-4o"}


class ModelError(RuntimeError):
    """A call failed in a way that another try may fix."""


class ModelUnavailable(ModelError):
    """No further call can work now: usage limit, bad key, or no model access at all."""


OUT_OF_REACH = ("hit your", "usage limit", "credit balance", "log in", "/login", "api key",
                "authentication")


def provider() -> str:
    if os.environ.get("TF_PROVIDER"):
        return os.environ["TF_PROVIDER"]
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if shutil.which("claude"):
        return "claude-cli"
    raise ModelUnavailable("no model access: install the Claude Code CLI or set an API key "
                     "(or use --replay to rebuild a recorded run)")


def model() -> str:
    return os.environ.get("TF_MODEL") or DEFAULT_MODEL[provider()]


def _claude_cli(system: str, prompt: str) -> tuple[str, dict]:
    p = subprocess.run(
        ["claude", "-p", "--restricted", "--strict-mcp-config", "--tools", "",
         "--disable-slash-commands", "--no-session-persistence", "--model", model(),
         "--system-prompt", system, "--output-format", "json"],
        input=prompt, capture_output=True, text=True, timeout=1500,
        cwd=tempfile.gettempdir())      # the CLI tells the model its folder, so use a neutral one
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        data = {"is_error": True, "result": (p.stderr or p.stdout)[-500:]}
    if data.get("is_error"):
        message = str(data.get("result"))[:500]
        lost = any(text in message.lower() for text in OUT_OF_REACH)
        raise (ModelUnavailable if lost else ModelError)(message)
    u = data.get("usage", {})
    tokens_in = sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                          "cache_read_input_tokens"))
    return data["result"], {"input_tokens": tokens_in, "output_tokens": u.get("output_tokens", 0)}


def _anthropic(system: str, prompt: str) -> tuple[str, dict]:
    import anthropic

    try:
        with anthropic.Anthropic(max_retries=4).beta.messages.stream(
                model=model(), max_tokens=64000, system=system,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                messages=[{"role": "user", "content": prompt}]) as stream:
            reply = stream.get_final_message()
    except (anthropic.RateLimitError, anthropic.APIConnectionError) as e:
        raise ModelError(str(e)) from e
    except anthropic.APIStatusError as e:
        raise (ModelError if e.status_code >= 500 else ModelUnavailable)(e.message) from e
    if reply.stop_reason != "end_turn":
        raise ModelError(f"reply stopped early: {reply.stop_reason}")
    return ("".join(b.text for b in reply.content if b.type == "text"),
            {"input_tokens": reply.usage.input_tokens, "output_tokens": reply.usage.output_tokens})


def _openai(system: str, prompt: str) -> tuple[str, dict]:
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = {"model": model(), "messages": [{"role": "system", "content": system},
                                           {"role": "user", "content": prompt}]}
    request = urllib.request.Request(
        f"{base}/chat/completions", data=json.dumps(body).encode(), method="POST",
        headers={"content-type": "application/json",
                 "authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}"})
    try:
        with urllib.request.urlopen(request, timeout=1500) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        retry = e.code in (408, 409, 429) or e.code >= 500
        raise (ModelError if retry else ModelUnavailable)(
            f"HTTP {e.code}: {e.read()[:300].decode(errors='replace')}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise ModelError(str(e)) from e
    choice, usage = data["choices"][0], data.get("usage", {})
    if choice.get("finish_reason") not in ("stop", None):
        raise ModelError(f"reply stopped early: {choice['finish_reason']}")
    return choice["message"]["content"], {"input_tokens": usage.get("prompt_tokens", 0),
                                          "output_tokens": usage.get("completion_tokens", 0)}


CALLS = {"claude-cli": _claude_cli, "anthropic": _anthropic, "openai": _openai}
RETRY_SECONDS = 10


def call(system: str, prompt: str, tries: int = 4) -> tuple[str, dict]:
    """One model reply. Retries what may pass, and gives up at once on what cannot."""
    for attempt in range(1, tries + 1):
        try:
            return CALLS[provider()](system, prompt)
        except ModelUnavailable:
            raise
        except (ModelError, subprocess.TimeoutExpired) as e:
            if attempt == tries:
                raise ModelUnavailable(f"still failing after {tries} tries: {e}") from e
            time.sleep(RETRY_SECONDS * 2 ** (attempt - 1))
    raise AssertionError("unreachable")


class Session:
    """The numbered model calls made for one task. Records, or replays a recording."""

    def __init__(self, folder: Path, replay: bool = False):
        self.folder, self.replay, self.n = folder, replay, 0
        if not replay:
            folder.mkdir(parents=True, exist_ok=True)

    def remember(self, step: str, produce):
        """Run `produce` once and record its result, for steps that use a model in another way."""
        self.n += 1
        path = self.folder / f"{self.n:02d}-{step}.json"
        if not path.exists():
            if self.replay:
                raise ModelUnavailable(f"replay has no result for {path.name}")
            path.write_text(json.dumps({"step": step, "usage": {}, "reply": produce()}, indent=1))
        return json.loads(path.read_text())["reply"]

    def ask(self, step: str, system: str, prompt: str) -> str:
        self.n += 1
        path = self.folder / f"{self.n:02d}-{step}.json"
        if path.exists():           # replaying, or resuming an interrupted run
            return json.loads(path.read_text())["reply"]
        if self.replay:
            raise ModelUnavailable(f"replay has no reply for {path.name}")
        start = time.time()
        reply, usage = call(system, prompt)
        path.write_text(json.dumps({
            "step": step, "provider": provider(), "model": model(),
            "prompt_sha256": hashlib.sha256((system + prompt).encode()).hexdigest(),
            "seconds": round(time.time() - start, 1), "usage": usage, "reply": reply,
        }, indent=1))
        return reply
