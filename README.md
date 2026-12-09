# Educ'k

*Education powered by knowledge*

An educator-planning demo for an EdTech technical assessment. Ask one fictional question and see what a teacher, principal, and superintendent would each need to decide.

**Loom walkthrough (3 parts, watch in order):**

1. [Part 1](https://www.loom.com/share/597ac29cd5454ae1841aa84f73810781)
2. [Part 2](https://www.loom.com/share/81047acdc2b5470cb14321feee3bc54f)
3. [Part 3](https://www.loom.com/share/f992d9daca8d4317a851de0e1ffcb292)

> **Note:** The walkthrough is split into three videos because Loom's free plan stops each recording at 5 minutes. Together they cover the full walkthrough.

## Screenshots

**1. Welcome screen.** Pick a role in the input box.

![Welcome screen with the Educ'k logo, the duck, and the role menu](docs/screenshots/1-welcome.png)

**2. Example requests.** Type a number to try one, or write your own fictional question.

![Teacher role selected, with six example requests](docs/screenshots/2-examples.png)

**3. A full teacher plan.** Learning goal, timed lesson outline, materials, extra help and challenge, a quick quiz with answers, and a discussion prompt.

![Teacher's full fractions plan](docs/screenshots/3-teacher-plan.png)

**4. Compare roles.** /compare shows a short version of the same request for the teacher, principal, and superintendent.

![Compare view with teacher, principal, and superintendent plans](docs/screenshots/4-compare-roles.png)

![Compare view continued, ending with the success line and next options](docs/screenshots/5-compare-roles-continued.png)

**5. Request status.** /status shows whether each request worked, how many tries it took, and its reference ID. The teacher's answer was reused from earlier in the session, so it made 0 provider calls.

![Request status cards for all three roles](docs/screenshots/6-request-status.png)

## Try the prototype

You’ll need **Python 3.10 or newer**. The demo runs offline in **Practice mode** with fixed sample answers.

1. **Open Educ'k.** On Windows, double-click [Run Educator AI.cmd](Run%20Educator%20AI.cmd) or run `python app.py` from the project folder. On macOS or Linux, run `python3 app.py`.
2. **Try the fractions lesson.** In the app, enter `teacher`, then `1`. Press Enter after each.
3. **Compare the roles.** Type `/compare` to see the same request from three perspectives.

| Role | What the sample plan helps you do |
| --- | --- |
| Teacher | Teach equivalent fractions and check what students learned. |
| Principal | Run a grade-level pilot and review results across classrooms. |
| Superintendent | Review curriculum fit and resources before expanding the pilot. |

Each answer is a full plan you could use right away. A teacher gets a learning goal, a timed lesson outline, materials, extra help and challenge, and a quiz with answers. Practice mode covers fractions, general lessons, family messages, staff training, budgets, quizzes and grading, classroom behavior, reading and writing, science, and student well-being. `/compare` shows a short version of each plan so all three roles fit on screen.

### While you’re in the app

| Type | What happens |
| --- | --- |
| Your own fictional question | Get a sample plan for your current role. |
| `/role` | Switch perspectives and try another request. |
| `/history` | List recent requests. Use `/history 1` to reopen the first result listed. |
| `/status` | See whether the latest request succeeded, how many attempts it took, and its reference ID. |
| `/help` | See the full command guide. |
| `/quit` | End the session. |

Try `1` twice as the same role to see **[CACHED]** on the repeat. Educ'k reuses the answer from this session with zero provider calls. Recent requests, answers, and cached results stay in memory until you quit.

## See a failure and a recovery

After leaving the app, run these commands from the project folder. Use `python3` on macOS or Linux.

```sh
python app.py --role teacher --request "Plan a fictional fractions lesson" --simulate timeout
python app.py --role teacher --request "Plan a fictional fractions lesson" --simulate rate-limit-once
```

| Scenario | What to look for |
| --- | --- |
| Timeout | **[FAILED]** with a request ID and one attempt. |
| Temporary rate limit | **[RECOVERED]** on the second attempt. |

Both are offline simulations. The local log records request IDs, timings, and outcomes. It excludes the text of requests and answers.

## Review the assessment

- [Written answers](ANSWERS.md) covering all six sections.
- [Architecture diagram](docs/diagram.png) for the proposed production flow.
- [Offline test suite](tests/test_app.py) and [verification results](docs/verification.txt).

<details>
<summary>Developer setup and optional Typer help</summary>

Run the offline tests with `python -m unittest discover -s tests -v`. Use `python3` on macOS or Linux.

On Windows, run these commands to enable Typer's grouped help.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-typer.txt
.\.venv\Scripts\python.exe app.py --help
```

The Windows launcher uses the project virtual environment when present. On macOS or Linux, use `python3 -m venv .venv` and `.venv/bin/python` for the install and run commands.

Use `--json` for one-off requests from scripts. Exit codes are `0` for success or recovery, `1` for a request failure, `2` for invalid input, and `130` for cancellation. The Git-ignored metadata log is at `.logs/events.jsonl`. Type `/clear` in the app to redraw the welcome screen after resizing.

Optional OpenAI and Anthropic adapters use environment variables and were tested with offline fixtures. [Placeholder configuration](.env.example) · [Adapter details](ANSWERS.md#2-ai-integration-prototype).

</details>
