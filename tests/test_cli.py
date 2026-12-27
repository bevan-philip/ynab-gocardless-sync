from click.testing import CliRunner

from ynab_sync import cli


def test_help_lists_every_command():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    for command in ("configure", "list-institutions", "add-connection", "map-accounts", "sync"):
        assert command in result.output
