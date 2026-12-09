"""Optional Typer argument parsing and help for the shared CLI workflow."""
from argparse import Namespace
from collections.abc import Callable
from enum import Enum
from typing import Annotated, Optional

import typer

from ui import APP_NAME, VERSION


class Role(str, Enum):
    TEACHER = "teacher"
    PRINCIPAL = "principal"
    SUPERINTENDENT = "superintendent"


class Provider(str, Enum):
    MOCK = "mock"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class Simulation(str, Enum):
    NONE = "none"
    RATE_LIMIT_ONCE = "rate-limit-once"
    RATE_LIMIT = "rate-limit"
    TIMEOUT = "timeout"
    AUTH = "auth"
    MALFORMED = "malformed"


def show_version(value: bool) -> None:
    if value:
        typer.echo(f"{APP_NAME} {VERSION}")
        raise typer.Exit()


def build_cli(
    execute: Callable[[Namespace], int],
    option_problem: Callable[[Namespace], str | None],
    description: str,
) -> typer.Typer:
    cli = typer.Typer(
        add_completion=False,
        context_settings={"help_option_names": ["-h", "--help"]},
        pretty_exceptions_enable=False,
    )

    @cli.command(help=description, epilog="Exit codes: 0 success, 1 request failure, 2 invalid input, 130 cancelled.")
    def run(
        role: Annotated[Optional[Role], typer.Option(
            metavar="ROLE", help="Choose teacher, principal, or superintendent.", rich_help_panel="Request"
        )] = None,
        request: Annotated[Optional[str], typer.Option(
            help="Fictional request. Omit for the interactive session.", rich_help_panel="Request"
        )] = None,
        compare: Annotated[bool, typer.Option(
            "--compare", help="Answer from all three perspectives.", rich_help_panel="Request"
        )] = False,
        provider: Annotated[Provider, typer.Option(
            metavar="NAME", help="Choose mock, openai, or anthropic.", rich_help_panel="Provider"
        )] = Provider.MOCK,
        simulate: Annotated[Simulation, typer.Option(
            metavar="CASE", help="Try timeout, rate-limit-once, rate-limit, auth, or malformed.",
            rich_help_panel="Provider",
        )] = Simulation.NONE,
        live: Annotated[bool, typer.Option(
            "--live", help="Explicitly allow a real provider request.", rich_help_panel="Provider"
        )] = False,
        json_output: Annotated[bool, typer.Option(
            "--json", help="Write JSON for a one-off request.", rich_help_panel="Output"
        )] = False,
        no_color: Annotated[bool, typer.Option(
            "--no-color", help="Use plain text for request output.", rich_help_panel="Output"
        )] = False,
        version: Annotated[bool, typer.Option(
            "--version", callback=show_version, is_eager=True, help="Show the app version."
        )] = False,
    ) -> None:
        args = Namespace(
            role=role.value if role else None,
            request=request,
            compare=compare,
            provider=provider.value,
            simulate=simulate.value,
            live=live,
            json=json_output,
            no_color=no_color,
        )
        if problem := option_problem(args):
            raise typer.BadParameter(problem)
        raise typer.Exit(code=execute(args))

    return cli
