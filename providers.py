"""Small provider adapters. Mock mode never opens a network connection."""
from __future__ import annotations

import json
import os
import re
import socket
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from mock_answers import MOCK_GUIDANCE, MOCK_INTENTS

MAX_OUTPUT_TOKENS = 400
TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 1_000_000

ROLE_INSTRUCTIONS = {
    "teacher": "Focus on classroom activities, differentiation, and a practical learning check.",
    "principal": "Focus on school implementation, staff support, accountability, and school-level measures.",
    "superintendent": "Focus on district strategy, equitable resources, governance, and aggregate measures.",
}


class ProviderError(Exception):
    """Safe error category, never a raw provider response or credential."""

    def __init__(self, code: str, retryable: bool = False, retry_after: float | None = None):
        super().__init__(code)
        self.code = code
        self.retryable = retryable
        self.retry_after = retry_after
        self.attempts = 0


@dataclass(frozen=True)
class AIResult:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class Provider(Protocol):
    name: str
    model: str

    def generate(self, role: str, request: str) -> AIResult: ...


def system_prompt(role: str) -> str:
    return (
        "You are an educator-support assistant. " + ROLE_INSTRUCTIONS[role]
        + " Use concise, practical language. Use fictional or non-sensitive information only."
        " Do not invent district policies, data, citations, or access to records."
        " No knowledge-base resources are connected in this prototype."
        " Ask for clarification when necessary and do not make high-stakes decisions."
    )


class MockProvider:
    name = "mock"
    model = "deterministic-demo-v1"

    def __init__(self, simulate: str = "none"):
        self.simulate = simulate
        self.calls = 0

    def generate(self, role: str, request: str) -> AIResult:
        self.calls += 1
        if self.simulate == "rate-limit" or (self.simulate == "rate-limit-once" and self.calls == 1):
            raise ProviderError("rate_limited", retryable=True, retry_after=0)
        if self.simulate in {"timeout", "auth", "malformed"}:
            code = {"timeout": "timeout", "auth": "authentication", "malformed": "bad_response"}
            raise ProviderError(code[self.simulate])
        intent, label, keyword = detect_intent(request)
        topic = f'{label} (you mentioned "{keyword}")' if keyword else f"{label} (no specific topic spotted)"
        return AIResult(
            f"[Practice mode: a ready-made sample answer, not live AI]\n"
            f"You asked: {request}\nTopic: {topic}\n\n{MOCK_GUIDANCE[intent][role]}\n"
            "No district records or policies were consulted.", 0, 0
        )


def detect_intent(request: str) -> tuple[str, str, str | None]:
    """Return (intent, label, matched keyword). Falls back to a general template."""
    words = f" {' '.join(re.findall(r'[a-z]+', request.lower()))} "
    for intent, label, keywords in MOCK_INTENTS:
        for keyword in keywords:
            if f" {keyword} " in words:
                return intent, label, keyword
    return "general", "general planning", None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Do not forward an authorization header to another destination.


OPENER = build_opener(NoRedirect())


def retry_after_seconds(value: str | None) -> float | None:
    if not value:
        return None
    try:
        result = float(value)
        return result if 0 <= result < float("inf") else None
    except ValueError:
        try:
            when = parsedate_to_datetime(value)
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return None


def post_json(url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    request = Request(url, json.dumps(payload).encode("utf-8"),
                      {"Content-Type": "application/json", **headers}, method="POST")
    try:
        with OPENER.open(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ProviderError("bad_response")
        data = json.loads(body)
        if not isinstance(data, dict):
            raise ProviderError("bad_response")
        return data
    except HTTPError as exc:
        status = exc.code
        wait = retry_after_seconds(exc.headers.get("Retry-After") if exc.headers else None)
        # Inspect only the error code in memory; never print or persist the body.
        code = None
        try:
            raw = json.loads(exc.read(65536))
            error = raw.get("error", {}) if isinstance(raw, dict) else {}
            if isinstance(error, dict):
                code = error.get("code") or error.get("type")
        except (ValueError, OSError, HTTPException):
            pass
        finally:
            exc.close()
        if status in {401, 403}:
            raise ProviderError("authentication") from None
        if status == 429 and code == "insufficient_quota":
            raise ProviderError("quota_exceeded") from None
        if status == 429:
            raise ProviderError("rate_limited", True, wait) from None
        if status in {500, 502, 503, 504, 529}:
            raise ProviderError("provider_unavailable", True, wait) from None
        raise ProviderError("request_rejected") from None
    except (TimeoutError, socket.timeout):
        # A timeout may already have consumed billable work. No automatic retry.
        raise ProviderError("timeout") from None
    except URLError as exc:
        code = "timeout" if isinstance(exc.reason, (TimeoutError, socket.timeout)) else "network"
        raise ProviderError(code) from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ProviderError("bad_response") from None
    except (OSError, HTTPException):
        raise ProviderError("network") from None


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or any(marker in value.lower() for marker in ("placeholder", "replace_me", "your_")):
        raise ProviderError("configuration")
    return value


def normalized_result(texts: list[str], usage: Any) -> AIResult:
    text = "\n".join(texts).strip()
    if not text:
        raise ProviderError("bad_response")
    usage = usage if isinstance(usage, dict) else {}
    def count(name: str) -> int | None:
        value = usage.get(name)
        return value if type(value) is int and value >= 0 else None
    return AIResult(text, count("input_tokens"), count("output_tokens"))


class OpenAIProvider:
    name = "openai"

    def __init__(self):
        self.key = required_env("OPENAI_API_KEY")
        self.model = required_env("AI_MODEL")

    def generate(self, role: str, request: str) -> AIResult:
        data = post_json("https://api.openai.com/v1/responses",
                         {"Authorization": f"Bearer {self.key}"},
                         {"model": self.model, "instructions": system_prompt(role),
                          "input": request, "max_output_tokens": MAX_OUTPUT_TOKENS, "store": False})
        if data.get("status") != "completed":
            raise ProviderError("incomplete_response")
        try:
            texts = [block["text"] for item in data["output"] if item.get("type") == "message"
                     for block in item["content"] if block.get("type") == "output_text"
                     and isinstance(block.get("text"), str)]
        except (KeyError, TypeError, AttributeError):
            raise ProviderError("bad_response") from None
        return normalized_result(texts, data.get("usage"))


class AnthropicProvider:
    name = "anthropic"

    def __init__(self):
        self.key = required_env("ANTHROPIC_API_KEY")
        self.model = required_env("AI_MODEL")

    def generate(self, role: str, request: str) -> AIResult:
        headers = {"Authorization": f"Bearer {self.key}",
                   "anthropic-version": os.getenv("ANTHROPIC_VERSION", "2026-10-21")}
        if os.getenv("ANTHROPIC_WORKSPACE_ID"):
            headers["anthropic-workspace-id"] = os.environ["ANTHROPIC_WORKSPACE_ID"]
        data = post_json("https://api.anthropic.com/v1/messages", headers,
                         {"model": self.model, "system": system_prompt(role),
                          "messages": [{"role": "user", "content": request}],
                          "max_tokens": MAX_OUTPUT_TOKENS})
        if data.get("stop_reason") not in {"end_turn", "stop_sequence"}:
            raise ProviderError("incomplete_response")
        try:
            texts = [block["text"] for block in data["content"]
                     if block.get("type") == "text" and isinstance(block.get("text"), str)]
        except (KeyError, TypeError, AttributeError):
            raise ProviderError("bad_response") from None
        return normalized_result(texts, data.get("usage"))
