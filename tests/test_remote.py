"""Smoke real pequeno. Nunca é executado pela suíte padrão."""

import os

import geopandas as gpd
import pytest
from shapely.geometry import box

from floresta_plantada.config import load_config
from floresta_plantada.gee import download, plan_download


@pytest.mark.remote
@pytest.mark.skipif(os.environ.get("FLORESTA_RUN_REMOTE") != "1", reason="Smoke GEE opt-in")
def test_small_real_download(tmp_path):
    config = load_config(os.environ.get("FLORESTA_REMOTE_CONFIG", "config/estudo.toml"))
    roi = tmp_path / "smoke.gpkg"
    gpd.GeoDataFrame(geometry=[box(-45.01, -5.01, -45, -5)], crs=4326).to_file(roi, layer="smoke")
    config["roi"] = {"path": str(roi), "layer": "smoke"}
    config["acquisition"].update(start=1993, end=1994)
    config["paths"]["raw"] = str(tmp_path / "raw")
    plan = plan_download(config)
    assert plan["grid"]["width"] * plan["grid"]["height"] < 1_000_000
    assert len(plan["years"]) == 2
    assert download(config, plan=plan)["record"]["state"] == "COMPLETE"
