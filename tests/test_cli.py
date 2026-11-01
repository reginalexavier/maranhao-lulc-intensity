import builtins
import json

import pytest

from floresta_plantada import cli


def test_cli_local_commands_work_without_gee(study, monkeypatch, capsys):
    original = builtins.__import__

    def guarded(name, *args, **kwargs):
        if name.split(".")[0] in ("ee", "geedim"):
            pytest.fail(f"Importação remota indevida: {name}")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    monkeypatch.setattr(cli, "load_config", lambda path: study["config"])
    for command in (
        ["audit", "--json"],
        ["reclassify", "--run-id", "cli", "--json"],
        ["analyze", "--run-id", "cli", "--json"],
        ["results", "--run-id", "cli", "--verify", "--json"],
    ):
        assert cli.main(command) == 0
        captured = capsys.readouterr()
        assert isinstance(json.loads(captured.out), dict)
        assert "log:" in captured.err
    assert len(list((study["tmp"] / "logs").glob("*.log"))) == 4


def test_help_has_no_io(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as result:
        cli.main(["--help"])
    assert result.value.code == 0
    assert not list(tmp_path.iterdir())


def test_missing_domain_returns_actionable_error(study, monkeypatch, capsys):
    study["config"]["roi"]["path"] = str(study["tmp"] / "missing.gpkg")
    monkeypatch.setattr(cli, "load_config", lambda path: study["config"])
    assert cli.main(["audit"]) == 2
    assert "GeoPackage" in capsys.readouterr().err
