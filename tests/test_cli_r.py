import builtins
import json
import shutil
import subprocess

import pytest
from conftest import ROOT

from floresta_plantada import cli
from floresta_plantada.workflows import analyze, reclassify, run_paths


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


@pytest.mark.skipif(not shutil.which("Rscript"), reason="Rscript ausente")
def test_r_adapter_validates_csvs_and_rejects_wrong_marginals(study):
    reclassify(study["config"], "r")
    analyze(study["config"], "r")
    output = run_paths(study["config"], "r")["output"]
    command = [
        "Rscript",
        str(ROOT / "r/gee2OpenLand.r"),
        "--input",
        str(output / "tables"),
        "--output",
        str(output / "intensity"),
        "--validate-only",
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert not (output / "intensity").exists()
    path = output / "tables/multiStep_df_area.csv"
    text = path.read_text().splitlines()
    fields = text[1].split(",")
    fields[1] = str(float(fields[1]) + 1)
    text[1] = ",".join(fields)
    path.write_text("\n".join(text) + "\n")
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0
    assert "Balanço" in result.stderr


@pytest.mark.skipif(not shutil.which("Rscript"), reason="Rscript ausente")
def test_openland_actual_execution(study):
    probe = subprocess.run(
        ["Rscript", "-e", 'quit(status=if(requireNamespace("OpenLand",quietly=TRUE)) 0 else 1)'],
        capture_output=True,
    )
    if probe.returncode:
        pytest.skip("OpenLand não instalado; adaptador validado separadamente")
    reclassify(study["config"], "openland")
    analyze(study["config"], "openland")
    result = cli.run_intensity(study["config"], "openland")
    assert result["record"]["state"] == "COMPLETE"
    output = run_paths(study["config"], "openland")["output"] / "intensity"
    for name in (
        "dataset.rds",
        "intensity.rds",
        "intensity-levels.pdf",
        "changes.pdf",
        "sessionInfo.txt",
    ):
        assert (output / name).stat().st_size > 0
    with pytest.raises(FileExistsError):
        cli.run_intensity(study["config"], "openland")
