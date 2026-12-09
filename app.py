"""Educator AI assessment CLI with a standard-library entry point."""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import uuid
from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import ui
from providers import (AIResult, AnthropicProvider, MockProvider, OpenAIProvider,
                       Provider, ProviderError, ROLE_INSTRUCTIONS)

MAX_INPUT_CHARS = 4000
MAX_ATTEMPTS = 3
MAX_RETRY_DELAY = 5.0
SESSION_CACHE_SIZE = 20
SESSION_HISTORY_SIZE = 20
LOG_PATH = Path(__file__).resolve().parent / ".logs" / "events.jsonl"
ERROR_MESSAGES = {
    "configuration": "Missing or placeholder configuration. Use mock mode for this assessment.",
    "live_disabled": "Live requests require --live and configured environment variables. Mock needs neither.",
    "authentication": "Provider access was rejected. Check credentials and permissions; do not retry blindly.",
    "quota_exceeded": "Provider quota is exhausted. Review the account and budget before trying again.",
    "rate_limited": "The provider is rate limiting requests. Retry later after checking the account limits.",
    "provider_unavailable": "The provider is temporarily unavailable. Retry later or contact the operator.",
    "timeout": "The request timed out. It was not retried because provider processing may already have occurred.",
    "network": "A network error occurred. Check connectivity; no automatic retry was performed.",
    "request_rejected": "The provider rejected the request. Check the model and API configuration.",
    "bad_response": "The provider returned an unexpected or empty response. No raw payload was logged.",
    "incomplete_response": "The provider did not complete the response. Review output limits and provider status.",
    "internal_error": "An unexpected application error occurred. Refer to the request ID, not sensitive content.",
}

SessionCache = OrderedDict[tuple[str, str], AIResult]


@dataclass(frozen=True)
class HistoryEntry:
    perspective: str
    request: str
    outcomes: tuple[dict, ...]


def call_with_retries(provider: Provider, role: str, request: str) -> tuple[AIResult, int]:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return provider.generate(role, request), attempt
        except ProviderError as exc:
            exc.attempts = attempt
            if not exc.retryable or attempt == MAX_ATTEMPTS:
                raise
            delay = exc.retry_after
            if delay is None:
                delay = min(MAX_RETRY_DELAY, 2 ** (attempt - 1) + random.uniform(0, 0.25))
            # Never retry earlier than Retry-After. Long waits are left to the operator/queue.
            if delay > MAX_RETRY_DELAY:
                raise
            time.sleep(delay)
    raise AssertionError("Unreachable")


def write_log(event: dict) -> None:
    """Write only a fixed metadata allowlist, not prompts, responses, keys, or exception bodies."""
    allowed = ("timestamp", "request_id", "provider", "model", "role", "status", "error_code",
               "attempts", "latency_ms", "input_tokens", "output_tokens", "usage_scope", "cache_hit")
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    safe = {key: event.get(key) for key in allowed}
    fd = os.open(LOG_PATH, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(safe) + "\n")


ROLES = tuple(ROLE_INSTRUCTIONS)
ROLE_FOCUS = {
    "teacher": "What to teach and check in class",
    "principal": "How to run a small school pilot",
    "superintendent": "What to review before expanding across schools",
}
WIDTH = 70
CLI_DESCRIPTION = "Fictional-data educator assistant. Defaults to the offline mock."
EXAMPLES = """examples:
  python app.py                                     interactive session (recommended)
  python app.py --role teacher --request "Plan a fictional fractions lesson"
  python app.py --compare --request "Plan a fictional fractions lesson"
  python app.py --role principal --request "Plan a fictional staff workshop" --json
  python app.py --role teacher --request "Plan a fictional lesson" --simulate rate-limit-once

In a session, type a request or a /command (/help lists them).
Use python3 instead of python on macOS/Linux. Fictional data only.
exit codes: 0 success, 1 provider/configuration failure, 2 invalid input, 130 cancelled"""


def normalize_role(text: str) -> str | None:
    """Accept a full role name, its first letter (t/p/s), or its menu number (1/2/3)."""
    text = text.strip().lower()
    return next((role for number, role in enumerate(ROLES, 1)
                 if text in (role, role[0], str(number))), None)


def request_problem(request: str) -> str | None:
    if not request or len(request) > MAX_INPUT_CHARS:
        return f"Please type a question between 1 and {MAX_INPUT_CHARS:,} characters."
    return None


def warn(text: str) -> None:
    print(ui.paint_err(ui.wrap_text(text), "red"), file=sys.stderr)


def run_request(args: argparse.Namespace, role: str, request: str, *, cache: SessionCache | None = None,
                animate: bool = False) -> dict:
    """Run or reuse one role-specific request, with progress feedback for interactive calls."""
    started = time.monotonic()
    event = {"timestamp": datetime.now(timezone.utc).isoformat(), "request_id": str(uuid.uuid4()),
             "provider": args.provider, "role": role, "status": "error", "attempts": 0,
             "model": None, "usage_scope": "unavailable", "cache_hit": False}
    outcome = {"event": event, "text": None, "message": None, "exit_code": 1}
    if args.provider != "mock" or args.simulate != "none":
        cache = None
    cache_key = (role, request)
    try:
        if cache is not None and cache_key in cache:
            cache.move_to_end(cache_key)
            event.update(status="success", model=MockProvider.model, cache_hit=True,
                         input_tokens=0, output_tokens=0, usage_scope="no_provider_call")
            outcome.update(text=cache[cache_key].text, exit_code=0)
            return outcome

        if args.provider != "mock" and not args.live:
            raise ProviderError("live_disabled")
        if args.provider == "mock":
            provider = MockProvider(args.simulate)
        else:
            provider = OpenAIProvider() if args.provider == "openai" else AnthropicProvider()
        event["model"] = provider.model
        with ui.thinking(enabled=animate, preview=args.provider == "mock" and args.simulate == "none"):
            try:
                result, attempts = call_with_retries(provider, role, request)
            finally:
                event["latency_ms"] = round((time.monotonic() - started) * 1000)
        if cache is not None:
            cache[cache_key] = result
            if len(cache) > SESSION_CACHE_SIZE:
                cache.popitem(last=False)
        event.update(status="success", attempts=attempts, input_tokens=result.input_tokens,
                     output_tokens=result.output_tokens, usage_scope="final_response_only")
        outcome.update(text=result.text, exit_code=0)
    except ProviderError as exc:
        event.update(error_code=exc.code, attempts=exc.attempts)
        outcome["message"] = f"Error [{exc.code}]: {ERROR_MESSAGES[exc.code]}"
    except KeyboardInterrupt:
        event.update(status="cancelled", error_code="cancelled")
        outcome.update(message="Request cancelled. Any in-flight provider processing may still complete.",
                       exit_code=130)
    except Exception:
        event["error_code"] = "internal_error"
        outcome["message"] = f"Error: {ERROR_MESSAGES['internal_error']}"
    finally:
        event.setdefault("latency_ms", round((time.monotonic() - started) * 1000))
        try:
            write_log(event)
        except OSError:
            warn("Warning: metadata logging failed; check local file permissions.")
    return outcome


def failure_reference(event: dict) -> str:
    reference = f"Request ID: {event['request_id']}"
    if event["error_code"] in {"cancelled", "internal_error"}:
        return reference
    return f"{reference} | attempts: {event['attempts']}"


def as_record(outcome: dict) -> dict:
    """Machine-readable result for --json. Same allowlist idea as the log, plus the answer text."""
    event = outcome["event"]
    keys = ("request_id", "role", "provider", "model", "status", "error_code", "attempts",
            "latency_ms", "input_tokens", "output_tokens")
    record = {key: event.get(key) for key in keys}
    message = outcome["message"]
    if event["status"] == "error":
        message = f"{message} {failure_reference(event)}"
    record.update(text=outcome["text"], message=message)
    return record


def friendly_line(event: dict) -> str:
    """Plain-language footer under each answer."""
    attempts = event["attempts"]
    source = "Practice mode" if event["provider"] == "mock" else f"Live: {event['provider']}"
    tries = "Reused this session | 0 provider calls" if event["cache_hit"] else (
        "1 try" if attempts == 1 else f"{attempts} tries"
    )
    return f"{source} | {tries} | {event['latency_ms'] / 1000:.1f}s | ref {event['request_id'][:8]}"


ANSWER_NOTES = ("[Practice mode", "You asked:", "Topic:", "No district records")


def print_outcome(outcome: dict, *, compared: bool = False) -> None:
    event = outcome["event"]
    role = event["role"].title()
    width = ui.terminal_width()
    rule_width = min(WIDTH, width)
    if outcome["text"] is None:
        status = "CANCELLED" if outcome["exit_code"] == 130 else "FAILED"
        message = ui.wrap_text(outcome["message"], rule_width, indent="  ")
        reference = ui.wrap_text(failure_reference(event), width, indent="  ")
        warn(f"[{status}] {role}\n{message}\n{reference}")
        return
    focus = ROLE_FOCUS[event["role"]]
    if compared and event["cache_hit"]:
        focus += "\nReused this session (0 provider calls)"
    steps = outcome["text"].splitlines()
    if event["provider"] == "mock":
        if not compared:
            topic = next((line for line in steps if line.startswith("Topic:")), "")
            if topic:
                focus += "\n" + topic
        steps = [line for line in steps if line and not line.startswith(ANSWER_NOTES)]
        if compared:  # side by side, show each role's headline points; the full plan is one /history away
            steps = [line for line in steps if not line.startswith(" ") and not line.endswith(":")]
    print(ui.plan_panel(f"{role}'s plan", focus, steps, compared=compared))
    if not compared:
        status = "[RECOVERED]" if event["attempts"] > 1 else "[SUCCESS]"
        if event["cache_hit"]:
            status = "[CACHED]"
        footer = friendly_line(event)
        separator = " " if len(status) + len(footer) + 1 <= width else "\n"
        print(ui.paint(status, "green", "bold") + separator + ui.paint(ui.wrap_text(footer, width), "gray"))
    print()


def process(args: argparse.Namespace, roles: tuple[str, ...], request: str,
            sink: list | None = None, *, cache: SessionCache | None = None, animate: bool = False) -> int:
    """Answer one request for one or more roles. Each role is a separate, separately logged request."""
    compared = len(roles) > 1
    practice = args.provider == "mock"
    if compared and not args.json:
        print(ui.result_heading(request, compared=True, practice=practice))
        print()
    outcomes = []
    for role in roles:
        outcome = run_request(args, role, request, cache=cache, animate=animate and not args.json)
        outcomes.append(outcome)
        if not args.json:
            if not compared and outcome["text"] is not None:
                print(ui.result_heading(request, compared=False, practice=practice))
                print()
            print_outcome(outcome, compared=compared)
        if outcome["exit_code"] == 130:
            break
    if sink is not None:
        sink[:] = outcomes
    if args.json:
        records = [as_record(outcome) for outcome in outcomes]
        print(json.dumps(records if args.compare else records[0], indent=2))
    elif compared:
        succeeded = sum(outcome["exit_code"] == 0 for outcome in outcomes)
        label = "SUCCESS" if succeeded == len(roles) else "INCOMPLETE"
        print(ui.paint(ui.wrap_text(f"[{label}] {succeeded} of {len(roles)} role plans ready."),
                       "green" if label == "SUCCESS" else "yellow", "bold"))
    codes = [outcome["exit_code"] for outcome in outcomes]
    return 130 if 130 in codes else next((code for code in codes if code), 0)


def ask_role(*, show_hint: bool = False) -> str:
    print(ui.role_menu(show_hint=show_hint))
    while True:
        role = normalize_role(ui.boxed_input("Pick 1, 2 or 3", "Or type teacher, principal or superintendent"))
        if role:
            print(ui.paint(ui.wrap_text(f"Perspective set to {role}."), "blush"))
            print()
            return role
        warn("Please type 1, 2 or 3 (or teacher, principal, superintendent).")


def show_status(outcomes: list) -> None:
    if not outcomes:
        print(ui.card("Request status", ["No requests yet."]))
        return
    for outcome in outcomes:
        event = outcome["event"]
        if event["cache_hit"]:
            subtitle = ("[CACHED] Session cache (0 provider calls)", "green")
        elif outcome["exit_code"] == 130:
            subtitle = ("[CANCELLED]", "yellow")
        elif error_code := event.get("error_code"):
            subtitle = (f"[FAILED] {error_code}", "red")
        elif event["attempts"] > 1:
            subtitle = ("[RECOVERED] Plan ready after retry", "green")
        else:
            subtitle = ("[SUCCESS] Plan ready", "green")
        tokens = [event.get(field) for field in ("input_tokens", "output_tokens")]
        usage = "/".join("unknown" if count is None else str(count) for count in tokens)
        details = [
            f"Provider: {event['provider']} / {event['model'] or 'unavailable'}",
            f"Attempts: {event['attempts']}  |  Time: {event['latency_ms']} ms",
            f"Tokens in/out: {usage}",
            "",
            "Request ID",
            event["request_id"],
        ]
        print(ui.card(f"Request status | {event['role'].title()}", details, subtitle=subtitle, padding=1))
        print()


def show_history(history: deque[HistoryEntry], selection: str) -> None:
    if not history:
        print(ui.paint("You have not asked anything yet.", "gray"))
        return
    if selection:
        try:
            number = int(selection)
        except ValueError:
            number = 0
        if not 1 <= number <= len(history):
            warn(f"Enter /history followed by a number from 1 to {len(history)}.")
            return
        entry = history[number - 1]
        compared = entry.perspective == "all roles"
        practice = entry.outcomes[0]["event"]["provider"] == "mock"
        print(ui.result_heading(entry.request, compared=compared, practice=practice, from_history=True))
        print()
        for outcome in entry.outcomes:
            print_outcome(outcome, compared=compared)
        return

    width = ui.terminal_width()
    print(ui.paint("Session history", "pink", "bold"))
    for number, entry in enumerate(history, 1):
        request = entry.request
        short = request if len(request) <= 60 else request[:57] + "..."
        if 20 + len(short) <= width:
            print(f"{ui.paint(str(number).rjust(3), 'gray')}  {ui.column(entry.perspective, 15, 'green')}{short}")
        else:
            print(ui.paint(ui.wrap_text(f"{number:3}  {entry.perspective}", width), "green"))
            print(ui.wrap_text(short, width, indent="  "))
    print(ui.wrap_text("Type /history 1 to reopen the first answer shown here.", width))
    print()


BARE_COMMANDS = set(ui.COMMAND_WORDS) | {"exit", "q", "menu"}


def session(args: argparse.Namespace) -> int:
    """Interactive prompt: plain text is a question, single command words control the session."""
    ui.setup_completion()
    ui.show_banner(args.provider)
    compare, last_code = args.compare, 0
    last_request: str | None = None
    last_outcomes: list = []
    history: deque[HistoryEntry] = deque(maxlen=SESSION_HISTORY_SIZE)
    cache: SessionCache = OrderedDict()

    def ask(roles: tuple[str, ...], request: str, label: str) -> int:
        nonlocal last_request
        last_request = request
        print()
        compared = len(roles) > 1
        code = process(args, roles, request, last_outcomes, cache=cache, animate=True)
        history.append(HistoryEntry(label, request, tuple(last_outcomes)))
        if code != 130:
            if compared or code != 0:
                print()
            print(ui.next_actions(compared, failed=code != 0))
            print()
        return code

    def leave(code: int) -> int:
        print(ui.goodbye())
        return code

    try:
        role = args.role or (None if compare else ask_role(show_hint=True))
    except (EOFError, KeyboardInterrupt):
        warn("\nInput cancelled.")
        return 130
    print(ui.examples_text())
    print()
    try:
        while True:
            label = "all roles" if compare else role
            prompt_text = f"Request ({label})"
            if len(prompt_text) + 3 > ui.terminal_width():
                prompt_text = label
            try:
                line = ui.boxed_input(prompt_text, "Enter to send | / for commands | /quit to leave").strip()
            except EOFError:
                print()
                return leave(last_code)
            if not line:
                continue
            words = line.lstrip("/").split(maxsplit=1)
            if not words:
                warn("Type /help to see the available commands.")
                continue
            command = words[0].lower()
            rest = words[1].strip() if len(words) > 1 else ""
            # A question is anything else. Words like "help" count as commands only on their own
            # (or as "role <name>"), so a question such as "help me plan a lesson" still works.
            role_shortcut = not rest and command in ROLES
            is_command = (role_shortcut or line.startswith("/")
                          or (not rest and command in BARE_COMMANDS)
                          or (command == "role" and normalize_role(rest) is not None)
                          or (command == "history" and rest.isdecimal()))

            if not is_command:
                if line.isdigit() and 1 <= int(line) <= len(ui.EXAMPLES):
                    line = ui.EXAMPLES[int(line) - 1]
                    print(ui.paint(ui.wrap_text(f"Using example: {line}"), "gray"))
                problem = request_problem(line)
                if problem:
                    warn(problem)
                    continue
                last_code = ask(ROLES if compare else (role,), line, label)
                if last_code == 130:
                    return leave(last_code)
                continue

            if command in ("quit", "exit", "q"):
                return leave(last_code)
            elif command in ("help", "menu"):
                print(ui.help_text())
                print()
            elif command == "examples":
                print(ui.examples_text())
                print()
            elif command == "role" or role_shortcut:
                new_role = normalize_role(rest or command) if rest or role_shortcut else ask_role()
                if not new_role:
                    warn("I don't know that role. Try: role teacher, role principal or role superintendent.")
                    continue
                if role_shortcut or rest:
                    print(ui.paint(ui.wrap_text(f"Perspective set to {new_role}."), "blush"))
                role, compare = new_role, False
                print(ui.examples_text())
                print()
            elif command == "compare":
                request = rest or last_request
                if not request:
                    warn("Ask a question first, then type /compare. Or type /compare <your question>.")
                    continue
                problem = request_problem(request)
                if problem:
                    warn(problem)
                    continue
                last_code = ask(ROLES, request, "all roles")
                if last_code == 130:
                    return leave(last_code)
            elif command == "status":
                show_status(last_outcomes)
            elif command == "history":
                show_history(history, rest)
            elif command == "about":
                print(ui.about_text())
                print()
            elif command == "clear":
                if ui.ENABLED:
                    print("\033[2J\033[H", end="")
                ui.show_banner(args.provider)
            else:
                warn(f"I don't know the command {command}. Type help to see what you can do.")
    except KeyboardInterrupt:
        warn("\nInput cancelled.")
        return 130


def option_problem(args: argparse.Namespace) -> str | None:
    if args.provider != "mock" and args.simulate != "none":
        return "--simulate works only with --provider mock"
    if args.compare and args.role:
        return "--compare already covers every role; omit --role"
    if args.json and (args.request is None or not (args.role or args.compare)):
        return "--json needs --request plus --role or --compare"
    return None


def execute(args: argparse.Namespace) -> int:
    ui.configure(no_color=args.no_color or args.json)

    if args.request is None:
        return session(args)

    request = args.request.strip()
    problem = request_problem(request)
    if problem:
        warn(problem)
        return 2

    try:
        roles = ROLES
        if not args.compare:
            role = args.role or normalize_role(input("Choose role (teacher/principal/superintendent): "))
            if not role:
                warn("Invalid role. Choose teacher, principal, or superintendent.")
                return 2
            roles = (role,)
    except (EOFError, KeyboardInterrupt):
        warn("\nInput cancelled.")
        return 130
    return process(args, roles, request, animate=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=CLI_DESCRIPTION, epilog=EXAMPLES,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--role", choices=ROLES)
    parser.add_argument("--request", help="Fictional request. Omit to start an interactive session.")
    parser.add_argument("--compare", action="store_true", help="Answer from all three perspectives.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON (needs --request).")
    parser.add_argument("--provider", choices=("mock", "openai", "anthropic"), default="mock")
    parser.add_argument("--simulate", choices=("none", "rate-limit-once", "rate-limit", "timeout", "auth", "malformed"), default="none")
    parser.add_argument("--live", action="store_true", help="Explicitly allow a real provider request.")
    parser.add_argument("--no-color", action="store_true", help="Plain output without colours (also: NO_COLOR=1).")
    parser.add_argument("--version", action="version", version=f"{ui.APP_NAME} {ui.VERSION}")
    args = parser.parse_args(argv)
    if problem := option_problem(args):
        parser.error(problem)
    return execute(args)


if __name__ == "__main__":
    try:
        from typer_cli import build_cli
    except ModuleNotFoundError as exc:
        if exc.name != "typer":
            raise
        raise SystemExit(main())
    build_cli(execute, option_problem, CLI_DESCRIPTION)(prog_name="python app.py")
