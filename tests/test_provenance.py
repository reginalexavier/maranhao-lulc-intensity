import json
import os

import pytest

from floresta_plantada.provenance import exclusive_lock, file_hash, read_json
from floresta_plantada.workflows import analyze, reclassify, results, run_paths


def test_lock_released_after_exception(tmp_path):
    with pytest.raises(RuntimeError), exclusive_lock(tmp_path):
        raise RuntimeError("interrupted")
    assert not (tmp_path / ".lock").exists()


def test_failed_reclassification_resumes_completed_years(study, monkeypatch):
    from floresta_plantada import workflows

    original = workflows._reclassify_year
    calls = []

    def interrupted(source, *args):
        calls.append(str(source))
        if "1998" in str(source):
            raise KeyboardInterrupt
        return original(source, *args)

    monkeypatch.setattr(workflows, "_reclassify_year", interrupted)
    with pytest.raises(KeyboardInterrupt):
        reclassify(study["config"], "resume")
    folder = run_paths(study["config"], "resume")["processed"]
    digest = file_hash(folder / "classification_1993.tif")
    assert read_json(folder / "manifest.json")["state"] == "INTERRUPTED"
    monkeypatch.setattr(workflows, "_reclassify_year", original)
    assert reclassify(study["config"], "resume")["record"]["state"] == "COMPLETE"
    assert file_hash(folder / "classification_1993.tif") == digest


def test_changed_dates_require_new_run(study):
    reclassify(study["config"], "dates")
    study["config"]["analysis"]["selected_years"] = [1993, 2003]
    with pytest.raises(ValueError, match="run-id"):
        reclassify(study["config"], "dates")
    with pytest.raises(ValueError, match="Datas"):
        analyze(study["config"], "dates")


def test_results_verify_detects_modified_table_and_reads_without_inputs(study):
    reclassify(study["config"], "results")
    analyze(study["config"], "results")
    (study["tmp"] / "state.gpkg").unlink()
    assert results(study["config"], "results")["record"]["state"] == "COMPLETE"
    path = (
        run_paths(study["config"], "results")["output"] / "tables/oneStep_contingency_results.csv"
    )
    with path.open("a") as stream:
        stream.write("modified\n")
    with pytest.raises(ValueError, match="Integridade"):
        results(study["config"], "results", verify=True)


@pytest.mark.local
@pytest.mark.skipif(
    os.environ.get("FLORESTA_CHECK_LOCAL_HISTORY") != "1",
    reason="Auditoria histórica local opt-in; materiais não acompanham o Git",
)
def test_historical_sources_are_preserved():
    from conftest import ROOT

    record = json.loads((ROOT / "revisao/preservacao_review.json").read_text())
    for source in record["files"]:
        path = source["destination"]
        if path.startswith("docs/legacy/") or path == "revisao/achados.md":
            assert file_hash(ROOT / path) == source["sha256"]
