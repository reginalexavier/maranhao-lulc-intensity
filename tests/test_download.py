from types import SimpleNamespace

import numpy as np
import pytest
from conftest import write_raster

from floresta_plantada.gee import download, fetch_year, plan_download
from floresta_plantada.provenance import read_json


def clear_acquisition(study):
    for path in study["raw_folder"].glob("*"):
        path.unlink()


def test_download_retry_and_resume_completed_years(study):
    clear_acquisition(study)
    calls = []
    delays = []

    def fetch(config, plan, year, destination):
        calls.append(year)
        if len(calls) == 1:
            raise TimeoutError("timeout")
        write_raster(destination, study["arrays"][year], study["grid"], year)

    result = download(study["config"], plan=study["plan"], fetch=fetch, sleep=delays.append)
    assert result["record"]["state"] == "COMPLETE"
    assert calls == [1993, 1993, 1998, 2003]
    assert delays == [5]
    download(study["config"], plan=study["plan"], fetch=lambda *a: pytest.fail("redownload"))


def test_interruption_keeps_only_completed_years_and_restarts_partial(study):
    clear_acquisition(study)

    def interrupted(config, plan, year, destination):
        if year == 1998:
            destination.write_bytes(b"incomplete")
            raise KeyboardInterrupt
        write_raster(destination, study["arrays"][year], study["grid"], year)

    with pytest.raises(KeyboardInterrupt):
        download(study["config"], plan=study["plan"], fetch=interrupted)
    record = read_json(study["raw_folder"] / "manifest.json")
    assert record["state"] == "INTERRUPTED"
    assert set(record["files"]) == {"1993"}
    assert not (study["raw_folder"] / ".lock").exists()
    calls = []

    def resume(config, plan, year, destination):
        assert not destination.exists()
        calls.append(year)
        write_raster(destination, study["arrays"][year], study["grid"], year)

    download(study["config"], plan=study["plan"], fetch=resume)
    assert calls == [1998, 2003]


def test_download_rejects_corrupt_completed_file(study):
    path = study["raw_folder"] / "classification_1993.tif"
    with path.open("ab") as stream:
        stream.write(b"modified")
    with pytest.raises(ValueError, match="Hash"):
        download(study["config"], plan=study["plan"], fetch=lambda *a: pytest.fail("fetch"))


def test_permanent_error_no_retry_or_complete_state(study):
    clear_acquisition(study)
    calls = []

    def fetch(*args):
        calls.append(1)
        raise ValueError("403 permission denied")

    with pytest.raises(ValueError, match="403"):
        download(study["config"], plan=study["plan"], fetch=fetch)
    assert len(calls) == 1
    assert read_json(study["raw_folder"] / "manifest.json")["state"] == "FAILED"


def test_truncated_download_not_published(study):
    clear_acquisition(study)

    def fetch(config, plan, year, destination):
        destination.write_bytes(b"not a raster")

    with pytest.raises(Exception, match="format"):
        download(study["config"], plan=study["plan"], fetch=fetch)
    assert not (study["raw_folder"] / "classification_1993.tif").exists()


def test_plan_checks_band_availability_and_grid_without_download(study, monkeypatch):
    import sys

    bands = [
        {
            "id": f"classification_{year}",
            "crs": "EPSG:4326",
            "crs_transform": study["grid"]["transform"],
            "data_type": {"precision": "int"},
        }
        for year in range(1993, 2004)
    ]
    fake = SimpleNamespace(
        Initialize=lambda **k: None,
        Image=lambda asset: SimpleNamespace(getInfo=lambda: {"bands": bands}),
    )
    monkeypatch.setitem(sys.modules, "ee", fake)
    assert plan_download(study["config"])["years"] == list(range(1993, 2004))
    bands[-1]["crs_transform"] = np.array(study["grid"]["transform"]).tolist()
    bands[-1]["crs_transform"][2] += 0.001
    with pytest.raises(ValueError, match="incompatível"):
        plan_download(study["config"])
    bands.pop()
    with pytest.raises(ValueError, match="indisponíveis"):
        plan_download(study["config"])


def test_exclusive_download_lock(study):
    (study["raw_folder"] / ".lock").write_text("other process")
    with pytest.raises(ValueError, match="bloqueada"):
        download(study["config"], plan=study["plan"])
    assert (study["raw_folder"] / ".lock").read_text() == "other process"


def test_geedim_adapter_preserves_grid_codes_and_limits(study, monkeypatch, tmp_path):
    import sys
    from unittest.mock import MagicMock

    image = MagicMock()
    image.select.return_value = image
    image.unmask.return_value = image
    image.toUint8.return_value = image
    prepared = MagicMock()
    image.gd.prepareForExport.return_value = prepared
    monkeypatch.setitem(sys.modules, "ee", SimpleNamespace(Image=lambda asset: image))
    monkeypatch.setitem(sys.modules, "geedim", SimpleNamespace())
    destination = tmp_path / "year.tif"
    fetch_year(study["config"], study["plan"], 1993, destination)
    image.select.assert_called_once_with(["classification_1993"])
    image.unmask.assert_called_once_with(255, sameFootprint=False)
    image.gd.prepareForExport.assert_called_once_with(
        crs="EPSG:4326",
        crs_transform=study["grid"]["transform"],
        shape=(4, 8),
        dtype="uint8",
        bands=["classification_1993"],
        scale_offset=False,
    )
    prepared.gd.toGeoTIFF.assert_called_once_with(
        str(destination),
        nodata=255,
        max_requests=2,
        max_cpus=1,
        max_tile_size=4,
    )
