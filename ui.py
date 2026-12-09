"""Terminal presentation: colours, welcome screen, menus, and help.

Colour is used only on an interactive terminal. It is turned off when output is piped
or redirected, when NO_COLOR is set, when TERM=dumb, or with --no-color.
The artwork uses ASCII when terminal block characters are unavailable.
"""
from __future__ import annotations

import os
import shutil
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from itertools import cycle
from textwrap import fill
from threading import Event, Thread

APP_NAME = "Educ'k"
MASCOT_NAME = "Smart Duck"
TAGLINE = "Education powered by knowledge"
VERSION = "1.2.0"
THINKING_PREVIEW_SECONDS = 1.1
ENABLED = False      # colour on stdout
ERR_ENABLED = False  # colour on stderr
READLINE = False     # GNU readline/libedit active: prompt colour codes must be wrapped

_CODES = {
    "bold": "1", "dim": "2", "red": "31", "green": "32",
    "yellow": "33", "gray": "90",
    "blush": "38;2;255;192;220",
    "pink": "38;2;239;118;174",
    "rose": "38;2;211;96;156",
    "peach": "38;2;255;171;119",
    "gold": "38;2;255;213;139",
}

# The dots form a one-cell shadow behind the block letters.
LOGO = (
    ("###### #####  ##  ##  ##### ## ##  ##", "blush"),
    ("##.....##..## ##. ##.##..... #.##.##..", "blush"),
    ("##.    ##. ##.##. ##.##.    # .####..", "pink"),
    ("#####  ##. ##.##. ##.##.     . ###..", "pink"),
    ("##.... ##. ##.##. ##.##.       ####", "pink"),
    ("##.    ##. ##.##. ##.##.       ##.##", "rose"),
    ("###### #####.. ####.. #####    ##. ##", "rose"),
    (" ...... .....   ....   .....    ..  ..", "rose"),
)

DUCK_ART = (
    ("                     ####", "gold"),
    ("                    #######", "gold"),
    ("                    ####o##>>>", "peach"),
    ("                    #######>>", "peach"),
    ("              ##      #####", "gold"),
    ("  _     _     #############", "gold"),
    (" (o>   (o>     ###########", "gold"),
    (" /_)   /_)     ~ ~ ~ ~ ~", "blush"),
)

SMALL_DUCK_ART = (
    ("              __", "gold"),
    ("             /o )___", "gold"),
    (r" (o>  (o>    \_ ___>", "peach"),
    (" /_)  /_)      ~ ~", "blush"),
)

ROLE_MENU = (
    ("Teacher", "lesson ideas, classroom activities, quick checks", "blush"),
    ("Principal", "rolling ideas out across a school, supporting staff", "pink"),
    ("Superintendent", "district plans, fair resources, big decisions", "rose"),
)

EXAMPLES = (
    "Plan a lesson on fractions for my class",
    "Plan a message to families about reading week",
    "Plan a staff workshop on giving feedback",
    "Decide how to spend a small classroom budget",
)

COMMANDS = (
    ("examples", "show example questions you can pick by number"),
    ("compare", "compare plans for your last request across all three roles"),
    ("role", "switch between teacher, principal and superintendent"),
    ("history", "list recent requests or use /history 1 to reopen an answer"),
    ("about", "what this tool is, and what it is not"),
    ("status", "technical details of the last answer"),
    ("clear", "redraw the welcome screen"),
    ("help", "show this list"),
    ("quit", "leave (exit and Ctrl+D also work)"),
)
COMMAND_WORDS = tuple(name for name, _ in COMMANDS)

def _stream_is_tty(stream) -> bool:
    return bool(getattr(stream, "isatty", None)) and stream.isatty()


def _windows_vt(handle_id: int) -> bool:
    """Turn on ANSI escape handling in the Windows console. True if colour is usable."""
    if os.name != "nt":
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(handle_id)
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
    except (AttributeError, OSError):
        return False


def configure(no_color: bool = False) -> None:
    """Decide once per run whether to use colour on stdout and stderr."""
    global ENABLED, ERR_ENABLED
    allowed = not no_color and not os.getenv("NO_COLOR") and os.getenv("TERM") != "dumb"
    ENABLED = allowed and _stream_is_tty(sys.stdout) and _windows_vt(-11)
    ERR_ENABLED = allowed and _stream_is_tty(sys.stderr) and _windows_vt(-12)


def _codes(styles: tuple[str, ...]) -> str:
    return f"\033[{';'.join(_CODES[s] for s in styles)}m"


def paint(text: str, *styles: str) -> str:
    return f"{_codes(styles)}{text}\033[0m" if ENABLED and styles else text


def paint_err(text: str, *styles: str) -> str:
    return f"{_codes(styles)}{text}\033[0m" if ERR_ENABLED and styles else text


def paint_prompt(text: str, *styles: str) -> str:
    """Like paint, but marks escape codes as zero-width so readline measures the prompt correctly."""
    if not ENABLED or not styles:
        return text
    start, end = _codes(styles), "\033[0m"
    if READLINE:
        start, end = f"\001{start}\002", f"\001{end}\002"
    return start + text + end


def column(text: str, width: int, *styles: str) -> str:
    """Paint text and pad it so the visible part fills `width` columns."""
    return paint(text, *styles) + " " * max(1, width - len(text))


def terminal_width() -> int:
    return shutil.get_terminal_size(fallback=(80, 24)).columns


@contextmanager
def thinking(*, enabled: bool, preview: bool = False):
    """Show one temporary status line while the interactive provider runs."""
    stream = sys.stdout
    if not enabled or not _stream_is_tty(stream):
        yield
        return

    stopped = Event()
    started = time.monotonic()
    available = max(1, terminal_width() - 1)
    full_label = f"{MASCOT_NAME} is thinking"
    framed = available >= len("Thinking...") + 4
    frame_width = 4 if framed else 0
    label = full_label if len(full_label) + 3 + frame_width <= available else "Thinking"
    inner = min(len(label) + 3, available - frame_width)
    width = inner + frame_width

    def animate() -> None:
        for dots in cycle((".", "..", "...")):
            if stopped.is_set():
                return
            frame = paint(f"{label}{dots}"[:inner].ljust(inner), "pink", "bold")
            if framed:
                frame = paint("[ ", "rose") + frame + paint(" ]", "rose")
            stream.write("\r" + frame)
            stream.flush()
            if stopped.wait(0.22):
                return

    worker = Thread(target=animate, name="thinking-indicator", daemon=True)
    try:
        worker.start()
        yield
        if preview:
            stopped.wait(max(0, THINKING_PREVIEW_SECONDS - (time.monotonic() - started)))
    finally:
        stopped.set()
        if worker.ident is not None:
            worker.join()
        stream.write("\r" + " " * width + "\r")
        stream.flush()


def wrap_text(text: str, width: int | None = None, *, indent: str = "") -> str:
    if width is None:
        width = terminal_width()
    indent = indent[:width - 1]
    return "\n".join(
        indent + line if len(indent) + len(line) <= width
        else fill(line, width=width, initial_indent=indent, subsequent_indent=indent, break_on_hyphens=False)
        for line in text.split("\n")
    )


def greeting(now: datetime | None = None) -> str:
    hour = (now or datetime.now()).hour
    return "Good morning!" if hour < 12 else "Good afternoon!" if hour < 18 else "Good evening!"


def terminal_glyphs(fancy: str, fallback: str) -> str:
    if ENABLED:
        try:
            fancy.encode(sys.stdout.encoding or "ascii")
        except UnicodeEncodeError:
            pass
        else:
            return fancy
    return fallback


def banner_art(width: int) -> list[str]:
    glyphs = str.maketrans("#.", terminal_glyphs("█░", "#."))
    logo_width = max(len(row) for row, _ in LOGO)
    duck_width = max(len(row) for row, _ in DUCK_ART)
    side_by_side = logo_width + 8
    if width >= side_by_side + duck_width:
        return [
            column(left.translate(glyphs), side_by_side, brand_color, "bold")
            + paint(duck.translate(glyphs), duck_color)
            for (left, brand_color), (duck, duck_color) in zip(LOGO, DUCK_ART, strict=True)
        ]

    rows = []
    if width >= logo_width:
        rows = [paint(row.translate(glyphs), color, "bold") for row, color in LOGO] + [""]
    return rows + [paint(wrap_text(row, width), color) for row, color in SMALL_DUCK_ART]


def banner(provider: str) -> str:
    width = terminal_width()
    practice = provider == "mock"
    mode = "practice mode" if practice else f"live: {provider}"
    brand = f"{APP_NAME} | v{VERSION}"
    title = f"{brand} | {mode}"
    if len(title) > width:
        title = f"{brand}\n{mode}"
    lines = [
        "",
        paint(wrap_text(title, width), "pink", "bold"),
        paint(wrap_text(f'"{TAGLINE}"', width), "blush"),
        "",
        *banner_art(width),
    ]
    introduction = f"I'm {MASCOT_NAME}."
    hello = greeting()
    greeting_line = paint(hello, "bold") + " " + paint(introduction, "pink", "bold")
    if len(hello) + len(introduction) + 1 > width:
        greeting_line = paint(wrap_text(hello, width), "bold") + "\n"
        greeting_line += paint(wrap_text(introduction, width), "pink", "bold")
    lines += [
        "",
        paint("-" * min(width, 76), "rose"),
        "",
        greeting_line,
        wrap_text("Get a planning example from a classroom, school, or district perspective.", width),
    ]
    if practice:
        lines += [paint(wrap_text("Practice mode: answers are ready-made samples, not live AI.", width), "blush"),
                  wrap_text("Please use made-up examples only. Nothing you type is sent anywhere.", width)]
    else:
        lines += [paint(wrap_text(f"Live mode: questions are sent to {provider}. Use made-up examples only.", width),
                        "yellow")]
    lines.append("")
    return "\n".join(lines)


def menu_rows(items: list[tuple[str, str, str]], label_width: int, width: int) -> list[str]:
    columns_fit = all(label_width + len(description) <= width for _, description, _ in items)
    if columns_fit:
        return [column(label, label_width, color, "bold") + description for label, description, color in items]
    return [
        paint(wrap_text(label, width), color, "bold") + "\n" + wrap_text(description, width, indent="  ")
        for label, description, color in items
    ]


def role_menu(*, show_hint: bool = False) -> str:
    width = terminal_width()
    lines = [paint(wrap_text("Who are you today?", width), "pink", "bold")]
    items = [(f"  {number}  {title}", description, color)
             for number, (title, description, color) in enumerate(ROLE_MENU, 1)]
    lines += menu_rows(items, 21, width)
    if show_hint:
        hint = "First time? Choose Teacher, then type 1 to try the fractions lesson."
        lines += ["", paint(wrap_text(hint, width), "blush")]
    return "\n".join(lines)


def examples_text() -> str:
    width = terminal_width()
    lines = [paint(wrap_text("Choose an example or type your own fictional request.", width), "pink", "bold")]
    for number, example in enumerate(EXAMPLES, 1):
        label = f"  {number}  "
        wrapped = wrap_text(example, max(1, width - len(label))).replace("\n", "\n" + " " * len(label))
        lines.append(paint(label, "blush") + wrapped)
    lines.append(paint(wrap_text("Commands: /role to switch perspective | /help for options | /quit to exit", width),
                       "blush"))
    return "\n".join(lines)


def help_text() -> str:
    help_by_command = dict(COMMANDS)
    cards = [
        card("Help | Things you can type", ["A fictional question for your current role", "1 to 4: Pick an example"]),
        card("Requests and answers",
             [f"/{name}: {help_by_command[name]}" for name in ("examples", "compare", "role", "history", "status")]),
        card("About and controls", [f"/{name}: {help_by_command[name]}" for name in ("about", "clear", "help", "quit")]),
    ]
    return "\n\n".join(cards)


def result_heading(request: str, *, compared: bool, practice: bool, from_history: bool = False) -> str:
    width = terminal_width()
    title = "Result | Compare roles" if compared else "Result | Your plan"
    if from_history:
        title = "History | Earlier answer"
    lines = [
        paint(wrap_text(title, width), "pink", "bold"),
        wrap_text(f"Your request: {request}", width),
    ]
    if practice:
        scope = "Practice mode: Sample guidance. No district resources were used."
        lines.append(paint(wrap_text(scope, width), "blush"))
    return "\n".join(lines)


def card(title: str, body: list[str], *, subtitle: tuple[str, str] | None = None, padding: int = 2) -> str:
    width = min(terminal_width(), 84)
    content = [(title, ("pink", "bold"))]
    if subtitle:
        text, tone = subtitle
        content.append((text, (tone, "bold")))
    content.append(("", ()))
    content.extend((line, ()) for line in body)

    if width < 18:
        return "\n".join(paint(wrap_text(text, width), *styles) for text, styles in content)

    top_left, top_right, bottom_left, bottom_right, across, side = terminal_glyphs("╭╮╰╯─│", "++++-|")
    inner = width - 2 - padding * 2
    border = across * (width - 2)
    lines = [paint(top_left + border + top_right, "rose")]
    rail = paint(side, "rose")
    for text, styles in content:
        for index, line in enumerate(wrap_text(text.expandtabs(4), inner).split("\n")):
            styled = paint(line, *styles)
            if not styles and index == 0 and ": " in line:
                label, _, detail = line.partition(": ")
                styled = paint(label + ":", "blush", "bold") + " " + detail
            lines.append(rail + " " * padding + styled + " " * (inner - len(line) + padding) + rail)
    lines.append(paint(bottom_left + border + bottom_right, "rose"))
    return "\n".join(lines)


def plan_panel(title: str, focus: str, steps: list[str], *, compared: bool = False) -> str:
    body = []
    for index, step in enumerate(steps):
        if not compared and index and step and steps[index - 1]:
            body.append("")
        body.append(step)
    return card(title, body, subtitle=(focus, "blush"))


def next_actions(compared: bool, *, failed: bool = False) -> str:
    width = terminal_width()
    heading = paint(wrap_text("What would you like to do next?", width), "pink", "bold")
    if compared or failed:
        primary = ("  /status", "See what happened" if failed else "See request details", "blush")
    else:
        primary = ("  /compare", "See this request from all three roles", "blush")
    options = menu_rows([primary, ("  /history", "Reopen a recent answer", "blush"),
                         ("  /role", "Change your role", "blush"),
                         ("  /quit", "End the session", "blush")], 13, width)
    return "\n".join([heading, wrap_text("Type a new request, or choose an option below.", width), *options])


def goodbye() -> str:
    return paint(wrap_text(f"{MASCOT_NAME}: Thanks for stopping by. Good luck with your plans!"), "pink")


ABOUT = (
    f"{APP_NAME} is a small prototype built for a job assessment. It shows how one "
    "question gets a different answer depending on who is asking:\n"
    "  - a teacher gets classroom ideas\n"
    "  - a principal gets a school-wide plan\n"
    "  - a superintendent gets a district view\n"
    "\n"
    "In practice mode the answers are ready-made samples picked by keywords in your "
    "question. It is not a real AI and it does not look at any school records."
    "\n\n"
    "Picking a role only changes the style of the answer; it is not a login."
)


def about_text() -> str:
    return card(f"About {APP_NAME}", ABOUT.splitlines())


def setup_completion() -> bool:
    """Enable Tab completion of commands where readline exists (macOS/Linux). No history file is written."""
    global READLINE
    if not (_stream_is_tty(sys.stdin) and _stream_is_tty(sys.stdout)):
        return False
    try:
        import readline
    except ImportError:  # Windows: the console already offers Up/Down history.
        return False

    def complete(text: str, state: int) -> str | None:
        options = COMMAND_WORDS + tuple("/" + word for word in COMMAND_WORDS)
        matches = [option for option in options if option.startswith(text)]
        return matches[state] if state < len(matches) else None

    readline.set_completer(complete)
    readline.set_completer_delims(" ")
    if "libedit" in (readline.__doc__ or ""):
        readline.parse_and_bind("bind ^I rl_complete")
    else:
        readline.parse_and_bind("tab: complete")
    READLINE = True
    return True
