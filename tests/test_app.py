"""Offline tests only. No real accounts, API calls, or student records."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import app
import providers as p


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.log = Path(self.temp.name) / "events.jsonl"
        patcher = patch.object(app, "LOG_PATH", self.log)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = app.main(list(args))
        return result, out.getvalue(), err.getvalue()

    def test_three_roles_have_distinct_output(self):
        expected = {"teacher": "Hook (5 min)", "principal": "Rollout plan", "superintendent": "Board update"}
        for role, text in expected.items():
            with self.subTest(role=role):
                code, out, err = self.run_cli("--role", role, "--request", "Plan a fictional spirit week")
                self.assertEqual(code, 0)
                self.assertIn(text, out)
                self.assertIn("Practice mode", out)
                self.assertEqual(err, "")

    def test_full_plan_shows_details_and_compare_shows_headlines(self):
        code, out, _ = self.run_cli("--role", "teacher", "--request", "Plan a fictional fractions lesson")
        self.assertEqual(code, 0)
        for detail in ("Lesson outline", "Warm-up (5 min)", "Quick quiz", "(Answer: 6)"):
            self.assertIn(detail, out)
        code, out, _ = self.run_cli("--compare", "--request", "Plan a fictional fractions lesson")
        self.assertEqual(code, 0)
        self.assertIn("Learning goal", out)
        self.assertNotIn("Warm-up (5 min)", out)

    def test_interactive_role_and_request(self):
        with patch("builtins.input", side_effect=["principal", "Plan a fictional staff workshop", "/quit"]):
            code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("Session plan (45 min)", out)

    def test_invalid_interactive_role_reprompts(self):
        with patch("builtins.input", side_effect=["administrator", "teacher", "Plan a fictional lesson", "/quit"]):
            code, out, err = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("Please type 1, 2 or 3", err)
        self.assertIn("Lesson outline", out)

    def test_invalid_role_with_request_still_exits_2(self):
        with patch("builtins.input", return_value="administrator"):
            code, _, _ = self.run_cli("--request", "Fictional example")
        self.assertEqual(code, 2)

    def test_bad_interactive_request_reprompts(self):
        with patch("builtins.input", side_effect=["t", "  ", "x" * 4001, "Plan a fictional lesson", "/quit"]):
            code, out, err = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("between 1 and", err)
        self.assertIn("Teacher's plan", out)

    def test_session_compare_then_change_role(self):
        inputs = ["teacher", "Plan a fictional lesson", "/compare", "/role s", "Write a fictional parent newsletter", "/quit"]
        with patch("builtins.input", side_effect=inputs):
            code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(out.count("Teacher's plan"), 2)
        self.assertEqual(out.count("Principal's plan"), 1)
        self.assertEqual(out.count("Superintendent's plan"), 2)
        self.assertIn("Dear families and staff", out)
        self.assertEqual(len(self.log.read_text().splitlines()), 5)

    def test_session_end_of_input_at_menu_keeps_result(self):
        with patch("builtins.input", side_effect=["teacher", "Plan a fictional lesson", EOFError]):
            code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("Lesson outline", out)

    def session(self, *inputs, args=()):
        with patch("builtins.input", side_effect=list(inputs)):
            return self.run_cli(*args)

    def test_banner_and_help(self):
        with patch.dict("os.environ", {"COLUMNS": "80"}):
            code, out, _ = self.session("teacher", "/role", "principal", "/help", "/quit")
        self.assertEqual(code, 0)
        self.assertIn("###### #####  ##  ##  ##### ## ##  ##", out)
        self.assertIn("Educ'k", out)
        self.assertIn('"Education powered by knowledge"', out)
        self.assertIn("I'm Smart Duck.", out)
        self.assertEqual(out.count("First time? Choose Teacher, then type 1 to try the fractions lesson."), 1)
        self.assertIn("####o##>>>", out)
        self.assertEqual(out.count("(o>"), 2)
        self.assertIn("practice mode", out)
        for command in ("examples", "compare", "role", "status", "history", "about", "clear", "quit"):
            self.assertIn(command, out)

    def test_plain_output_has_no_colour_codes_when_not_a_terminal(self):
        _, out, err = self.session("teacher", "Plan a fictional lesson", "/quit")
        self.assertNotIn("\033[", out + err)
        self.assertNotIn("Smart Duck is thinking", out)

    def test_thinking_animation_appears_for_fresh_answers_only(self):
        class Terminal(io.StringIO):
            def isatty(self):
                return True

        output = Terminal()
        with (contextlib.redirect_stdout(output), patch.dict("os.environ", {"TERM": "xterm", "COLUMNS": "80"}),
              patch("builtins.input", side_effect=["teacher", "1", "1", "/history 1", "/quit"])):
            code = app.main(["--no-color"])

        self.assertEqual(code, 0)
        before, after = output.getvalue().split("Result | Your plan", 1)
        self.assertIn("Smart Duck is thinking.", before)
        self.assertIn("\r[ Smart Duck is thinking... ]", before)
        self.assertIn("\r" + " " * len("[ Smart Duck is thinking... ]") + "\r", before)
        self.assertIn("[CACHED]", after)
        self.assertIn("History | Earlier answer", after)
        self.assertNotIn("Smart Duck is thinking", after)

    def test_one_off_request_animates_on_a_narrow_terminal(self):
        class Terminal(io.StringIO):
            def isatty(self):
                return True

        output = Terminal()
        with contextlib.redirect_stdout(output), patch.dict("os.environ", {"TERM": "dumb", "COLUMNS": "24"}):
            code = app.main(["--no-color", "--role", "teacher", "--request", "Fictional lesson"])

        self.assertEqual(code, 0)
        self.assertIn("\r[ Thinking... ]", output.getvalue())

    def test_narrow_session_wraps_menus_and_comparison_details(self):
        with patch.dict("os.environ", {"COLUMNS": "40"}):
            code, out, err = self.session("teacher", "1", "/compare", "/status", "/help", "/about", "/history", "/quit")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn('"Education powered by knowledge"', out)
        self.assertIn("Superintendent's plan", out)
        self.assertIn("Tokens in/out:", out)
        for heading in ("Request status | Teacher", "Requests and answers", "About and controls", "About Educ'k"):
            self.assertTrue(any(line.startswith("|") and line.endswith("|") and heading in line
                                for line in out.splitlines()), heading)
        for event in self.log.read_text().splitlines()[1:]:
            self.assertIn(json.loads(event)["request_id"], out)
        self.assertTrue(all(len(line) <= 40 for line in out.splitlines()))
        self.assertTrue(all(len(line) == 40 for line in out.splitlines() if line.startswith("|")))

    def test_status_before_and_after_request(self):
        code, out, _ = self.session("teacher", "/status", "Plan a fictional lesson", "/status", "/quit")
        self.assertEqual(code, 0)
        self.assertIn("No requests yet.", out)
        request_id = json.loads(self.log.read_text())["request_id"]
        self.assertIn(request_id, out)

    def test_history_lists_requests_in_order(self):
        _, out, _ = self.session("teacher", "Plan a fictional lesson", "/compare Fictional budget", "/history", "exit")
        self.assertRegex(out, r"1  teacher\s+Plan a fictional lesson")
        self.assertRegex(out, r"2  all roles\s+Fictional budget")

    def test_repeated_mock_request_reuses_only_the_same_role_in_the_same_session(self):
        with patch.object(app, "call_with_retries", wraps=app.call_with_retries) as calls:
            code, out, err = self.session("teacher", "1", "1", "/status", "principal", "1", "/quit")
            self.assertEqual(calls.call_count, 2)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("[CACHED]", out)
        self.assertIn("Session cache (0 provider calls)", out)
        code, _, _ = self.session("teacher", "1", "/quit")
        self.assertEqual(code, 0)
        events = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual([event["cache_hit"] for event in events], [False, True, False, False])
        self.assertEqual([event["attempts"] for event in events], [1, 0, 1, 1])
        self.assertEqual(events[1]["usage_scope"], "no_provider_call")
        self.assertEqual(len({event["request_id"] for event in events}), 4)

    def test_history_reopens_a_comparison_without_creating_requests(self):
        code, out, err = self.session("teacher", "1", "/compare", "/history 2", "/quit")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        reopened = out.split("History | Earlier answer", 1)[1]
        for role in ("Teacher", "Principal", "Superintendent"):
            self.assertIn(f"{role}'s plan", reopened)
        self.assertNotIn("Plan a lesson on fractions for my class", self.log.read_text())
        self.assertEqual(len(self.log.read_text().splitlines()), 4)

    def test_mock_failure_simulations_bypass_the_cache(self):
        code, out, _ = self.session("teacher", "1", "1", "/quit", args=("--simulate", "rate-limit-once"))
        self.assertEqual(code, 0)
        self.assertEqual(out.count("[RECOVERED]"), 2)
        events = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual([event["cache_hit"] for event in events], [False, False])
        self.assertEqual([event["attempts"] for event in events], [2, 2])

    def test_cache_and_history_have_separate_session_limits(self):
        with patch.object(app, "SESSION_CACHE_SIZE", 2), patch.object(app, "SESSION_HISTORY_SIZE", 2):
            code, out, _ = self.session("teacher", "1", "2", "1", "3", "2", "/history", "/quit")
        self.assertEqual(code, 0)
        events = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual([event["cache_hit"] for event in events], [False, False, True, False, False])
        listing = out.split("Session history", 1)[1]
        self.assertNotIn("fractions", listing)
        self.assertIn("staff workshop", listing)

    def test_unknown_command_and_bad_role(self):
        code, _, err = self.session("teacher", "/dance", "/role admin", "/compare", "/quit")
        self.assertEqual(code, 0)
        self.assertIn("I don't know the command dance", err)
        self.assertIn("I don't know that role", err)
        self.assertIn("Ask a question first", err)

    def test_role_command_without_name_asks(self):
        _, out, _ = self.session("teacher", "/role", "principal", "Plan a fictional lesson", "/quit")
        self.assertIn("Principal's plan", out)

    def test_compare_flag_session_asks_every_role(self):
        code, out, _ = self.session("Fictional example", "/quit", args=("--compare",))
        self.assertEqual(code, 0)
        for heading in ("Teacher's plan", "Principal's plan", "Superintendent's plan"):
            self.assertIn(heading, out)

    def test_about_and_version(self):
        _, out, _ = self.session("teacher", "/about", "/quit")
        self.assertIn("not a real AI", out)
        with self.assertRaises(SystemExit) as exit_:
            self.run_cli("--version")
        self.assertEqual(exit_.exception.code, 0)

    def test_pick_role_and_example_by_number(self):
        code, out, _ = self.session("2", "1", "quit")
        self.assertEqual(code, 0)
        self.assertIn("Perspective set to principal.", out)
        self.assertIn("Using example: Plan a lesson on fractions for my class", out)
        self.assertIn("Principal's plan", out)
        self.assertIn("Two-week pilot:", out)

    def test_command_words_alone_but_questions_still_work(self):
        _, out, _ = self.session("teacher", "help", "help me plan a fictional lesson", "role principal",
                                 "Fictional example", "quit")
        self.assertIn("Help | Things you can type", out)
        self.assertIn("Your request: help me plan a fictional lesson", out)
        self.assertIn("Principal's plan", out)

    def test_numbers_outside_examples_are_questions(self):
        _, out, _ = self.session("teacher", "9", "quit")
        self.assertIn("Your request: 9", out)

    def test_bare_role_name_switches_without_submitting_a_request(self):
        code, out, err = self.session("teacher", "principal", "1", "/quit")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("Perspective set to principal.", out)
        self.assertNotIn("Your request: principal", out)
        events = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual([event["role"] for event in events], ["principal"])

    def test_next_actions_and_goodbye(self):
        _, out, _ = self.session("teacher", "Plan a fictional lesson", "Plan a fictional budget", "quit")
        self.assertEqual(out.count("What would you like to do next?"), 2)
        self.assertEqual(out.count("See this request from all three roles"), 2)
        self.assertIn("Change your role", out)
        self.assertIn("Smart Duck: Thanks for stopping by", out)

    def test_interactive_compare_prints_shared_context_once_and_retains_status(self):
        code, out, err = self.session("teacher", "/compare Plan a fictional fractions lesson", "/status", "quit")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out.count("Your request: Plan a fictional fractions lesson"), 1)
        self.assertNotIn("You asked:", out)
        self.assertIn("Result | Compare roles", out)
        comparison = out.split("Result | Compare roles", 1)[1].split("What would you like to do next?", 1)[0]
        borders = [line for line in comparison.splitlines() if line.startswith("+-") and line.endswith("-+")]
        self.assertEqual(len(borders), 6)
        self.assertIn("1/2 and 2/4", out)
        self.assertIn("equal-fractions lesson", out)
        self.assertIn("Board update", out)
        self.assertIn("See request details", out)
        for line in self.log.read_text().splitlines():
            self.assertIn(json.loads(line)["request_id"], out)

    def test_compare_shows_all_roles_and_logs_each(self):
        code, out, err = self.run_cli("--compare", "--request", "Plan a fictional reading initiative")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        for heading in ("Teacher's plan", "Principal's plan", "Superintendent's plan"):
            self.assertIn(heading, out)
        events = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual([event["role"] for event in events], ["teacher", "principal", "superintendent"])
        self.assertEqual(len({event["request_id"] for event in events}), 3)

    def test_compare_with_role_is_rejected(self):
        with self.assertRaises(SystemExit) as exit_:
            self.run_cli("--compare", "--role", "teacher", "--request", "Fictional example")
        self.assertEqual(exit_.exception.code, 2)

    def test_json_single_result(self):
        code, out, err = self.run_cli("--role", "principal", "--request", "Plan a fictional staff workshop", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        record = json.loads(out)
        self.assertEqual(record["status"], "success")
        self.assertEqual(record["role"], "principal")
        self.assertEqual(record["attempts"], 1)
        self.assertIn("Practice mode", record["text"])
        self.assertIsNone(record["message"])

    def test_json_compare_is_a_list(self):
        code, out, _ = self.run_cli("--compare", "--request", "Fictional example", "--json")
        self.assertEqual(code, 0)
        self.assertEqual([record["role"] for record in json.loads(out)], list(app.ROLES))

    def test_json_error_is_structured(self):
        code, out, err = self.run_cli("--role", "teacher", "--request", "Fictional example", "--json", "--simulate", "timeout")
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        record = json.loads(out)
        self.assertEqual(record["status"], "error")
        self.assertEqual(record["error_code"], "timeout")
        self.assertIsNone(record["text"])
        self.assertIn("not retried", record["message"])

    def test_json_requires_request(self):
        with self.assertRaises(SystemExit) as exit_:
            self.run_cli("--role", "teacher", "--json")
        self.assertEqual(exit_.exception.code, 2)

    def test_footer_reports_attempts(self):
        code, out, _ = self.run_cli("--role", "teacher", "--request", "Fictional example", "--simulate", "rate-limit-once")
        self.assertEqual(code, 0)
        self.assertIn("[RECOVERED]", out)
        self.assertIn("Practice mode | 2 tries |", out)

    def test_persistent_failure_reports_attempts(self):
        with patch.object(app.time, "sleep"):
            code, _, err = self.run_cli("--role", "teacher", "--request", "Fictional example", "--simulate", "rate-limit")
        self.assertEqual(code, 1)
        self.assertIn("attempts: 3", err)

    def test_help_shows_examples(self):
        with self.assertRaises(SystemExit) as exit_:
            self.run_cli("--help")
        self.assertEqual(exit_.exception.code, 0)

    def test_role_shortcuts(self):
        self.assertEqual(app.normalize_role(" S "), "superintendent")
        self.assertEqual(app.normalize_role("teacher"), "teacher")
        self.assertIsNone(app.normalize_role("admin"))
        self.assertIsNone(app.normalize_role(""))

    def test_empty_request(self):
        code, _, _ = self.run_cli("--role", "teacher", "--request", " ")
        self.assertEqual(code, 2)

    def test_oversized_request(self):
        code, _, _ = self.run_cli("--role", "teacher", "--request", "x" * 4001)
        self.assertEqual(code, 2)

    def test_input_cancellation(self):
        with patch("builtins.input", side_effect=EOFError):
            code, _, _ = self.run_cli()
        self.assertEqual(code, 130)

    def test_cancelling_a_provider_request_exits_the_session(self):
        with patch.object(app.MockProvider, "generate", side_effect=KeyboardInterrupt):
            code, out, err = self.session("teacher", "1")
        self.assertEqual(code, 130)
        self.assertIn("[CANCELLED] Teacher", err)
        self.assertIn("Thanks for stopping by", out)
        self.assertNotIn("What would you like to do next?", out)

    def test_mock_never_uses_network(self):
        with patch.object(p.OPENER, "open", side_effect=AssertionError("Network forbidden")) as network:
            code, _, _ = self.run_cli("--role", "teacher", "--request", "Fictional example")
        self.assertEqual(code, 0)
        network.assert_not_called()

    def test_live_requires_explicit_opt_in(self):
        code, _, err = self.run_cli("--role", "teacher", "--request", "Fictional example", "--provider", "openai")
        self.assertEqual(code, 1)
        self.assertIn("live_disabled", err)

    def test_live_placeholder_configuration_is_rejected(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "PLACEHOLDER_DO_NOT_USE"}, clear=True):
            code, _, err = self.run_cli("--role", "teacher", "--request", "Fictional example", "--provider", "openai", "--live")
        self.assertEqual(code, 1)
        self.assertIn("configuration", err)

    def test_metadata_log_contains_no_content(self):
        marker = "FICTIONAL_PRIVATE_TEXT_DO_NOT_LOG"
        code, _, _ = self.run_cli("--role", "teacher", "--request", marker)
        self.assertEqual(code, 0)
        raw = self.log.read_text()
        event = json.loads(raw)
        self.assertNotIn(marker, raw)
        self.assertNotIn("Learning goal", raw)
        self.assertEqual(event["status"], "success")
        self.assertEqual(event["input_tokens"], 0)
        self.assertEqual(event["attempts"], 1)

    def test_simulated_timeout_is_friendly_and_not_retried(self):
        code, out, err = self.run_cli("--role", "teacher", "--request", "Fictional example", "--simulate", "timeout")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("[FAILED] Teacher", err)
        self.assertIn("not retried", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(json.loads(self.log.read_text())["attempts"], 1)

    def test_simulated_transient_error_recovers(self):
        code, out, err = self.run_cli("--role", "principal", "--request", "Fictional example", "--simulate", "rate-limit-once")
        self.assertEqual(code, 0)
        self.assertIn("Rollout plan", out)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(self.log.read_text())["attempts"], 2)

    def test_log_failure_does_not_hide_response(self):
        with patch.object(app, "write_log", side_effect=PermissionError):
            code, out, err = self.run_cli("--role", "teacher", "--request", "Fictional example")
        self.assertEqual(code, 0)
        self.assertIn("Practice mode", out)
        self.assertIn("logging failed", err)

    def test_log_allowlist_removes_unexpected_fields(self):
        app.write_log({"status": "success", "request": "DO_NOT_LOG", "api_key": "DO_NOT_LOG"})
        raw = self.log.read_text()
        self.assertNotIn("DO_NOT_LOG", raw)
        self.assertNotIn("api_key", raw)


@unittest.skipUnless(importlib.util.find_spec("typer"), "Optional Typer package is absent.")
class TyperCLITests(unittest.TestCase):
    def setUp(self):
        from typer.testing import CliRunner

        from typer_cli import build_cli

        self.runner = CliRunner()
        self.cli = build_cli(app.execute, app.option_problem, app.CLI_DESCRIPTION)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patcher = patch.object(app, "LOG_PATH", Path(temp.name) / "events.jsonl")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_help_groups_options_and_invalid_combinations_exit_two(self):
        help_result = self.runner.invoke(self.cli, ["--help"])
        self.assertEqual(help_result.exit_code, 0)
        self.assertIn("Request", help_result.stdout)
        self.assertIn("Provider", help_result.stdout)
        self.assertIn("Output", help_result.stdout)

        invalid = self.runner.invoke(self.cli, ["--compare", "--role", "teacher"])
        self.assertEqual(invalid.exit_code, 2)
        self.assertIn("omit --role", invalid.stderr)

    def test_recovery_and_timeout_use_shared_exit_codes_and_json(self):
        base = ["--role", "teacher", "--request", "Fictional lesson"]
        recovered = self.runner.invoke(self.cli, [*base, "--simulate", "rate-limit-once"])
        self.assertEqual(recovered.exit_code, 0)
        self.assertIn("[RECOVERED]", recovered.stdout)

        timeout = self.runner.invoke(self.cli, [*base, "--simulate", "timeout", "--json"])
        self.assertEqual(timeout.exit_code, 1)
        self.assertEqual(timeout.stderr, "")
        self.assertEqual(json.loads(timeout.stdout)["error_code"], "timeout")


class UITests(unittest.TestCase):
    def tearDown(self):
        app.ui.ENABLED = app.ui.ERR_ENABLED = False

    def test_paint_only_when_enabled(self):
        app.ui.ENABLED = False
        self.assertEqual(app.ui.paint("hi", "green"), "hi")
        app.ui.ENABLED = True
        self.assertEqual(app.ui.paint("hi", "green"), "\033[32mhi\033[0m")

    def test_no_color_settings_disable_colour(self):
        with patch.dict("os.environ", {"NO_COLOR": "1"}):
            app.ui.configure()
        self.assertFalse(app.ui.ENABLED)
        app.ui.configure(no_color=True)
        self.assertFalse(app.ui.ENABLED)

    @patch.dict("os.environ", {"COLUMNS": "80"})
    def test_banner_columns_line_up_with_and_without_colour(self):
        app.ui.ENABLED = False
        plain = app.ui.banner("mock")
        app.ui.ENABLED = True
        with patch.object(app.ui.sys, "stdout", MagicMock(encoding="utf-8")):
            coloured = app.ui.banner("mock")
        self.assertIn("\033[38;2;255;192;220;1m██████", coloured)
        self.assertIn("\033[38;2;239;118;174;1mI'm Smart Duck.", coloured)
        strip = __import__("re").compile(r"\033\[[0-9;]*m")
        self.assertEqual(strip.sub("", coloured).translate(str.maketrans("█░", "#.")), plain)
        self.assertTrue(all(len(line) <= 80 for line in plain.splitlines()))

    def test_coloured_banner_uses_ascii_if_blocks_are_unavailable(self):
        app.ui.ENABLED = True
        with patch.object(app.ui.sys, "stdout", MagicMock(encoding="ascii")):
            self.assertTrue(app.ui.banner("mock").isascii())

    def test_banner_reflows_at_each_terminal_width(self):
        widths = (80, 44, 24)
        banners = {}
        for width in widths:
            with self.subTest(width=width), patch.dict("os.environ", {"COLUMNS": str(width)}):
                banner = app.ui.banner("mock")
                banners[width] = banner
                self.assertIn("Educ'k", banner)
                self.assertEqual(banner.count("(o>"), 2)
                self.assertIn("Education powered by knowledge", " ".join(banner.split()))
                self.assertTrue(all(len(line) <= width for line in banner.splitlines()))
        self.assertIn("#####", banners[80])
        self.assertIn("#####", banners[44])
        self.assertIn("/o )___", banners[44])
        self.assertNotIn("#####", banners[24])

    def test_greeting(self):
        from datetime import datetime
        self.assertEqual(app.ui.greeting(datetime(2026, 1, 1, 9)), "Good morning!")
        self.assertEqual(app.ui.greeting(datetime(2026, 1, 1, 15)), "Good afternoon!")
        self.assertEqual(app.ui.greeting(datetime(2026, 1, 1, 20)), "Good evening!")


class MockTopicTests(unittest.TestCase):
    def test_topic_detection(self):
        cases = {
            "Plan a fictional lesson on fractions": "fractions",
            "Plan a fictional lesson on plants": "lesson",
            "Draft a fictional email to parents": "communication",
            "Design professional development for staff": "training",
            "Plan the fictional grant budget": "budget",
            "Plan a fictional reading initiative": "reading",
            "Create a quiz on the water cycle with answers": "assessment",
            "Help my class settle down after lunch": "behavior",
            "Plan a fictional science experiment": "science",
            "Ideas to support student well-being": "wellbeing",
            "Decide how to spend a small classroom budget": "budget",
            "Plan a fictional spirit week": "general",
        }
        for request, intent in cases.items():
            with self.subTest(request=request):
                self.assertEqual(p.detect_intent(request)[0], intent)

    def test_keywords_match_whole_words_only(self):
        self.assertEqual(p.detect_intent("Build community unity")[0], "general")

    def test_every_topic_has_distinct_text_for_every_role(self):
        for intent, by_role in p.MOCK_GUIDANCE.items():
            with self.subTest(intent=intent):
                self.assertEqual(set(by_role), set(p.ROLE_INSTRUCTIONS))
                self.assertEqual(len(set(by_role.values())), 3)

    def test_mock_output_names_the_topic(self):
        text = p.MockProvider().generate("teacher", "Plan a fictional lesson").text
        self.assertIn('Topic: lesson planning (you mentioned "lesson")', text)
        self.assertIn("Practice mode", text)


class RetryTests(unittest.TestCase):
    def test_permanent_rate_limit_stops_after_three_attempts(self):
        provider = p.MockProvider("rate-limit")
        with patch.object(app.time, "sleep"), self.assertRaises(p.ProviderError) as error:
            app.call_with_retries(provider, "teacher", "Fictional example")
        self.assertEqual(provider.calls, 3)
        self.assertEqual(error.exception.attempts, 3)

    def test_auth_failure_is_not_retried(self):
        provider = p.MockProvider("auth")
        with self.assertRaises(p.ProviderError):
            app.call_with_retries(provider, "teacher", "Fictional example")
        self.assertEqual(provider.calls, 1)

    def test_long_retry_after_is_not_shortened(self):
        provider = MagicMock()
        provider.generate.side_effect = p.ProviderError("rate_limited", True, 60)
        with patch.object(app.time, "sleep") as sleep, self.assertRaises(p.ProviderError):
            app.call_with_retries(provider, "teacher", "Fictional example")
        self.assertEqual(provider.generate.call_count, 1)
        sleep.assert_not_called()

    def test_retry_after_numeric_and_invalid(self):
        self.assertEqual(p.retry_after_seconds("2"), 2)
        self.assertIsNone(p.retry_after_seconds("invalid"))
        self.assertIsNone(p.retry_after_seconds("nan"))
        self.assertIsNone(p.retry_after_seconds("-1"))


class AdapterTests(unittest.TestCase):
    def setUp(self):
        env = {"OPENAI_API_KEY": "fictional-test-key", "ANTHROPIC_API_KEY": "fictional-test-key", "AI_MODEL": "fictional-test-model"}
        patcher = patch.dict("os.environ", env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    @patch.object(p, "post_json")
    def test_openai_request_and_response_contract(self, post):
        post.return_value = {"status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": "Fictional classroom response"}]}], "usage": {"input_tokens": 12, "output_tokens": 8}}
        result = p.OpenAIProvider().generate("teacher", "Fictional request")
        url, headers, payload = post.call_args.args
        self.assertTrue(url.endswith("/v1/responses"))
        self.assertEqual(headers["Authorization"], "Bearer fictional-test-key")
        self.assertFalse(payload["store"])
        self.assertEqual(payload["max_output_tokens"], 400)
        self.assertIn("classroom", payload["instructions"])
        self.assertEqual(result.input_tokens, 12)
        self.assertEqual(result.text, "Fictional classroom response")

    @patch.object(p, "post_json")
    def test_anthropic_request_and_response_contract(self, post):
        post.return_value = {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Fictional district response"}], "usage": {"input_tokens": 10, "output_tokens": 7}}
        result = p.AnthropicProvider().generate("superintendent", "Fictional request")
        url, headers, payload = post.call_args.args
        self.assertTrue(url.endswith("/v1/messages"))
        self.assertEqual(headers["Authorization"], "Bearer fictional-test-key")
        self.assertEqual(headers["anthropic-version"], "2026-10-21")
        self.assertIn("district", payload["system"])
        self.assertEqual(payload["max_tokens"], 400)
        self.assertEqual(result.output_tokens, 7)

    @patch.object(p, "post_json", return_value={"status": "completed", "output": []})
    def test_empty_openai_output_fails_safely(self, _):
        with self.assertRaises(p.ProviderError) as error:
            p.OpenAIProvider().generate("teacher", "Fictional request")
        self.assertEqual(error.exception.code, "bad_response")

    @patch.object(p, "post_json", return_value={"status": "incomplete", "output": []})
    def test_incomplete_openai_output_is_not_success(self, _):
        with self.assertRaises(p.ProviderError) as error:
            p.OpenAIProvider().generate("teacher", "Fictional request")
        self.assertEqual(error.exception.code, "incomplete_response")

    @patch.object(p, "post_json", return_value={"stop_reason": "max_tokens", "content": []})
    def test_truncated_anthropic_output_is_not_success(self, _):
        with self.assertRaises(p.ProviderError) as error:
            p.AnthropicProvider().generate("principal", "Fictional request")
        self.assertEqual(error.exception.code, "incomplete_response")

    def test_missing_configuration(self):
        with patch.dict("os.environ", {}, clear=True), self.assertRaises(p.ProviderError):
            p.OpenAIProvider()


class TransportTests(unittest.TestCase):
    def request(self):
        return p.post_json("https://example.invalid/test", {}, {"input": "FICTIONAL_CONTENT"})

    def http_error(self, status, body=b"{}", headers=None):
        return HTTPError("https://example.invalid/test", status, "test", headers or {}, io.BytesIO(body))

    def test_http_auth_error_does_not_expose_body(self):
        with patch.object(p.OPENER, "open", side_effect=self.http_error(401, b'{"secret":"DO_NOT_LEAK"}')):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(str(error.exception), "authentication")
        self.assertNotIn("DO_NOT_LEAK", str(error.exception))

    def test_http_quota_is_not_retried(self):
        body = b'{"error":{"code":"insufficient_quota"}}'
        with patch.object(p.OPENER, "open", side_effect=self.http_error(429, body)):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(error.exception.code, "quota_exceeded")
        self.assertFalse(error.exception.retryable)

    def test_http_rate_limit_carries_retry_after(self):
        with patch.object(p.OPENER, "open", side_effect=self.http_error(429, headers={"Retry-After": "2"})):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertTrue(error.exception.retryable)
        self.assertEqual(error.exception.retry_after, 2)

    def test_server_error_is_retryable(self):
        with patch.object(p.OPENER, "open", side_effect=self.http_error(503)):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(error.exception.code, "provider_unavailable")
        self.assertTrue(error.exception.retryable)

    def test_timeout_is_not_retryable(self):
        with patch.object(p.OPENER, "open", side_effect=TimeoutError):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(error.exception.code, "timeout")
        self.assertFalse(error.exception.retryable)

    def test_network_error_is_sanitized(self):
        with patch.object(p.OPENER, "open", side_effect=URLError("DO_NOT_LEAK")):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(str(error.exception), "network")

    def test_invalid_json_is_safe(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"not JSON DO_NOT_LEAK"
        with patch.object(p.OPENER, "open", return_value=response):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(str(error.exception), "bad_response")

    def test_non_object_json_is_safe(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"[]"
        with patch.object(p.OPENER, "open", return_value=response):
            with self.assertRaises(p.ProviderError) as error:
                self.request()
        self.assertEqual(str(error.exception), "bad_response")

    def test_missing_usage_stays_unknown(self):
        result = p.normalized_result(["Fictional answer"], {})
        self.assertIsNone(result.input_tokens)
        self.assertIsNone(result.output_tokens)


if __name__ == "__main__":
    unittest.main()
