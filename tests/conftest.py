"""Insumos pequenos e independentes de credenciais GEE."""

import csv
import shutil
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from affine import Affine
from shapely.geometry import box

from floresta_plantada.config import normalize_config
from floresta_plantada.domains import read_domain
from floresta_plantada.gee import dataset_folder
from floresta_plantada.provenance import file_hash, write_json
from floresta_plantada.raster import profile

ROOT = Path(__file__).resolve().parents[1]


def write_raster(path, data, grid, year, *, nodata=255):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    settings = profile(grid)
    settings["nodata"] = nodata
    with rasterio.open(path, "w", **settings) as output:
        output.write(np.asarray(data, dtype="uint8"), 1)
        output.set_band_description(1, f"classification_{year}")


def csv_rows(path):
    with Path(path).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


@pytest.fixture
def study(tmp_path):
    transform = Affine(0.001, 0, -45, 0, -0.001, -2)
    grid = {"crs": "EPSG:4326", "transform": list(transform)[:6], "width": 8, "height": 4}
    roi = tmp_path / "state.gpkg"
    gpd.GeoDataFrame(geometry=[box(-45, -2.004, -44.992, -2)], crs=4326).to_file(roi, layer="state")
    shutil.copyfile(ROOT / "config/crosswalk_col11.csv", tmp_path / "crosswalk.csv")
    raw = {
        "source": {
            "collection": "11",
            "version": "v3",
            "asset_id": "synthetic",
            "band_template": "classification_{year}",
        },
        "roi": {"path": "state.gpkg", "layer": "state"},
        "earth_engine": {"project": "unused"},
        "acquisition": {"start": 1993, "end": 2003},
        "analysis": {"years": [1993, 1998, 2003], "crosswalk": "crosswalk.csv"},
        "paths": {key: key for key in ("raw", "processed", "outputs", "logs")},
    }
    config = normalize_config(raw, tmp_path / "study.toml")
    _, record = read_domain(roi, "state")
    folder = dataset_folder(config, record)
    folder.mkdir(parents=True)
    base = np.tile([3, 11, 15, 39, 9, 21, 24, 33], (4, 1)).astype("uint8")
    arrays = {
        1993: base.copy(),
        1998: np.roll(base, 1, axis=1),
        2003: np.roll(base, 2, axis=1),
        1994: np.full_like(base, 255),
    }
    arrays[1993][0, 0] = 0
    arrays[1998][0, 1] = 27
    arrays[2003][0, 2] = 255
    files = {}
    for year, data in arrays.items():
        path = folder / f"classification_{year}.tif"
        write_raster(path, data, grid, year)
        files[str(year)] = {
            "path": str(path),
            "sha256": file_hash(path),
            "bytes": path.stat().st_size,
            "state": "COMPLETE",
        }
    plan = {
        "source": config["source"],
        "roi": record,
        "native_grid": {"crs": "EPSG:4326", "transform": grid["transform"]},
        "grid": grid,
        "nodata": 255,
        "years": [1993, 1998, 2003],
        "folder": str(folder),
    }
    write_json(folder / "manifest.json", {**plan, "state": "COMPLETE", "files": files})
    return {
        "config": config,
        "raw_config": raw,
        "grid": grid,
        "arrays": arrays,
        "plan": plan,
        "tmp": tmp_path,
        "raw_folder": folder,
    }
