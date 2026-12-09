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


# Mock topic detection: plain keyword matching, first match wins. It is a
# deterministic demo aid, not semantic understanding.
MOCK_INTENTS = (
    ("fractions", "fractions lesson planning", ("fractions", "fraction")),
    ("lesson", "lesson planning", ("lesson", "lessons", "unit", "activity", "activities", "classroom", "homework", "quiz")),
    ("communication", "a message to families or staff", ("email", "letter", "newsletter", "parent", "parents",
                                                     "family", "families", "announcement", "message")),
    ("training", "staff training", ("training", "workshop", "professional development", "pd", "coaching", "onboarding")),
    ("budget", "budget and resources", ("budget", "funding", "grant", "cost", "costs", "spending", "resources")),
)


def detect_intent(request: str) -> tuple[str, str, str | None]:
    """Return (intent, label, matched keyword). Falls back to a general template."""
    words = f" {' '.join(re.findall(r'[a-z]+', request.lower()))} "
    for intent, label, keywords in MOCK_INTENTS:
        for keyword in keywords:
            if f" {keyword} " in words:
                return intent, label, keyword
    return "general", "general planning", None


MOCK_GUIDANCE = {
    "fractions": {
        "teacher": (
            "Lesson outline: use equal paper strips to show why 1/2 and 2/4 match.\n"
            "Student practice: pairs build 3/4 and 6/8 and explain why they match.\n"
            "Learning check: ask students to draw 1/3 and 2/6 on equal-size bars."
        ),
        "principal": (
            "Two-week pilot: share the lesson with one grade-level team.\n"
            "Staff support: give teachers fraction strips and plan one exit ticket.\n"
            "School-level check: compare exit-ticket results across pilot classrooms."
        ),
        "superintendent": (
            "District strategy: have the math curriculum lead review the pilot lesson.\n"
            "Access to resources: check materials and planning time by school.\n"
            "Before expanding: review overall results and resource gaps."
        ),
    },
    "general": {
        "teacher": (
            "Classroom approach: define one learning objective, model an example, and give a short activity.\n"
            "Differentiation: offer sentence starters and an optional extension.\n"
            "Learning check: use a brief exit ticket and adjust the next lesson."
        ),
        "principal": (
            "School implementation: agree on a shared goal and pilot the approach with one staff team.\n"
            "Staff support: assign an owner, provide planning time, and collect teacher feedback.\n"
            "School-level measure: review an appropriate aggregate measure before expanding."
        ),
        "superintendent": (
            "District strategy: align the initiative with an approved district priority.\n"
            "Equity and resources: compare access across schools using approved aggregate information.\n"
            "Governance: set an owner, a budget boundary, and a review point before a wider rollout."
        ),
    },
    "lesson": {
        "teacher": (
            "Lesson outline: state one objective, model it, then move to guided and independent practice.\n"
            "Differentiation: provide a worked example, sentence starters, and an extension task.\n"
            "Learning check: finish with a 3-question exit ticket and regroup for the next lesson."
        ),
        "principal": (
            "School implementation: share the lesson structure with one grade-level team first.\n"
            "Staff support: schedule a short planning block and a peer observation.\n"
            "School-level measure: review aggregate exit-ticket trends, not individual student records."
        ),
        "superintendent": (
            "District strategy: confirm the lesson approach fits the approved curriculum framework.\n"
            "Equity and resources: check that every school has the materials and planning time it needs.\n"
            "Governance: name a curriculum owner and a review date before scaling."
        ),
    },
    "communication": {
        "teacher": (
            "Message draft: open with the purpose, give two practical details, and end with one clear next step.\n"
            "Tone: plain language, short sentences, and no student-identifying details.\n"
            "Follow-up: offer a contact window and keep a copy of what was sent."
        ),
        "principal": (
            "School message: state what is changing, why, and when, in under 150 words.\n"
            "Staff support: brief staff first so they can answer family questions consistently.\n"
            "School-level check: track the questions received and update a short FAQ."
        ),
        "superintendent": (
            "District message: align the wording with approved district communications guidance.\n"
            "Equity and access: plan translations and accessible formats for all families.\n"
            "Governance: route the final text through the communications owner before release."
        ),
    },
    "training": {
        "teacher": (
            "Session focus: pick one strategy you can try in class the next day.\n"
            "Practice: rehearse it with a colleague using a fictional scenario.\n"
            "Reflection: note one adjustment and share the result at the next team meeting."
        ),
        "principal": (
            "School implementation: run a 45-minute session with a model, practice, and planning time.\n"
            "Staff support: pair staff for follow-up coaching and protect time for it.\n"
            "School-level measure: collect short anonymous feedback and hold a 4-week check-in."
        ),
        "superintendent": (
            "District strategy: tie the training to one approved district priority.\n"
            "Equity and resources: make sure every school can release staff, with cover or schedule time.\n"
            "Governance: set an owner, a calendar, and aggregate measures for completion and impact."
        ),
    },
    "budget": {
        "teacher": (
            "Classroom needs: list the materials required and the lowest-cost option for each.\n"
            "Prioritize: separate must-have items from nice-to-have ones.\n"
            "Evidence: describe how you will know the purchase helped students learn."
        ),
        "principal": (
            "School plan: rank requests against the school improvement goals.\n"
            "Staff input: ask each team for one priority with a cost estimate.\n"
            "Accountability: report spending and outcomes at the next review point."
        ),
        "superintendent": (
            "District strategy: link the spending to approved priorities and allowable funding sources.\n"
            "Equity and resources: compare per-school allocations using approved aggregate information.\n"
            "Governance: confirm finance review, a budget ceiling, and a mid-year check."
        ),
    },
}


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
