"""Command line interface of DocuMind."""

from importlib.metadata import version as package_version

import typer

app = typer.Typer(help="DocuMind: document assistant.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """DocuMind command line interface."""
    # The callback keeps "version" a subcommand while it is the only command.


@app.command()
def version() -> None:
    """Print the installed DocuMind version."""
    typer.echo(package_version("documind"))
