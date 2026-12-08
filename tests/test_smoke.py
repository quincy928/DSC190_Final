"""Smoke test: the package imports and the CLI help renders."""

from typer.testing import CliRunner

import onboard
from onboard.cli import app


def test_cli_help() -> None:
    assert onboard.__doc__
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "clean" in result.output
