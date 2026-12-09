# Educ'k | Educator AI recruitment assessment

One fictional fractions request produces a classroom activity for a teacher, a grade-level pilot for a principal, and a rollout review for a superintendent. The Python CLI runs offline with fixed sample responses. It requires Python 3.10 or later.

**Loom walkthrough:** Recording pending.

## Try the prototype

On Windows, double-click [Run Educator AI.cmd](Run%20Educator%20AI.cmd) or run `python app.py` from the project folder. On macOS and Linux, run `python3 app.py`.

| Enter in the app | What happens |
| --- | --- |
| `teacher` | Select the classroom perspective. |
| `1` | Run the fractions lesson example. |
| `/compare` | See the same request in three separate plan boxes, one per role. |
| `/status` | See a status card with the result, provider, attempts, and request ID. |
| `/history` | List recent requests in this session. Enter `/history 1` to reopen the first result shown. |
| `/quit` | End the session. |

To change perspective, type `principal`, `superintendent`, or `/role`. Use `/help` for grouped command cards, `/about` for the prototype overview, or `python app.py --help` for command-line options.
After resizing your terminal, type `/clear` to redraw the welcome screen at the new width.

In Practice mode, enter `1` twice with the same role to see **[CACHED]** and **0 provider calls** on the second request. The cache keeps up to 20 role-specific answers in memory. History keeps the last 20 requests and their results in memory and can reopen an answer without running it again. Both end when you quit. Simulated failures and live providers bypass the cache.

In a terminal window, a fresh Practice mode answer shows Smart Duck's animated status for about a second. Repeated requests show the cached answer immediately.

## Verify error handling

From the project folder, run these commands. Use `python3` on macOS/Linux.

```sh
python app.py --role teacher --request "Plan a fictional fractions lesson" --simulate timeout
python app.py --role teacher --request "Plan a fictional fractions lesson" --simulate rate-limit-once
python -m unittest discover -s tests -v
```

The timeout shows **[FAILED]** with a request ID after one attempt. The temporary rate limit shows **[RECOVERED]** on attempt two. A first-attempt result shows **[SUCCESS]**. Request metadata is written to the Git-ignored `.logs/events.jsonl` file without request or response text. Exit codes are `0` for success or recovery, `1` for a request failure, `2` for invalid input, and `130` for cancellation.

### Optional Typer help

The offline demo works with Python alone. To add Typer's grouped option help and argument errors on Windows, run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-typer.txt
.\.venv\Scripts\python.exe app.py --help
```

The Windows launcher uses the project virtual environment when present. On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python`. Both entry paths use the same request handler and JSON output. [Typer CLI help](https://typer.tiangolo.com/tutorial/commands/help/).

## Review the submission

- [Written answers for all six sections](ANSWERS.md)
- [Proposed architecture diagram](docs/diagram.png)
- [Offline verification results](docs/verification.txt)
- [Offline test suite](tests/test_app.py)

Practice mode needs no credentials. The optional OpenAI and Anthropic adapters use environment variables and have offline fixture coverage. [Placeholder configuration](.env.example) · [CLI and adapter details](ANSWERS.md#2-ai-integration-prototype).
