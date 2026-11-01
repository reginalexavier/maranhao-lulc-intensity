from copy import deepcopy

import geopandas as gpd
import numpy as np
import pytest
from affine import Affine
from shapely.geometry import Polygon, box

from floresta_plantada.config import analysis_years, normalize_config, validate_run_id
from floresta_plantada.domains import domain_mask, read_domain
from floresta_plantada.raster import aligned_grid, row_areas_km2, validate_grid


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ({"start": 1993, "end": 2023}, [1993, 1998, 2003, 2008, 2013, 2018, 2023]),
        ({"start": 1993, "end": 2023, "step": 10}, [1993, 2003, 2013, 2023]),
        ({"start": 1993, "end": 2025, "step": 5}, [1993, 1998, 2003, 2008, 2013, 2018, 2023, 2025]),
        ({"years": [1993, 2023]}, [1993, 2023]),
    ],
)
def test_dates(settings, expected):
    assert analysis_years(settings) == expected


@pytest.mark.parametrize(
    "settings",
    [
        {"years": [1993]},
        {"years": [2003, 1993]},
        {"years": [1993, 1993]},
        {"years": [1993, 2003], "step": 5},
        {"start": 1993, "end": 2003, "step": 0},
        {"start": 2003, "end": 1993},
        {"years": [True, 2003]},
    ],
)
def test_invalid_dates(settings):
    with pytest.raises(ValueError):
        analysis_years(settings)


def test_paths_relative_to_config_and_unavailable_dates(study, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path.parent)
    config = normalize_config(study["raw_config"], tmp_path / "study.toml")
    assert config["roi"]["path"] == str(tmp_path / "state.gpkg")
    raw = deepcopy(study["raw_config"])
    raw["analysis"]["years"] = [1993, 2025]
    with pytest.raises(ValueError, match="fora"):
        normalize_config(raw, tmp_path / "study.toml")
    raw = deepcopy(study["raw_config"])
    raw["paths"]["outputs"] = "raw/outputs"
    with pytest.raises(ValueError, match="separados"):
        normalize_config(raw, tmp_path / "study.toml")


@pytest.mark.parametrize("run_id", ["../escape", "", "x/y", ".hidden", "a" * 101])
def test_invalid_run_id(run_id):
    with pytest.raises(ValueError):
        validate_run_id(run_id)


def test_domain_preserves_hole_island_and_center_rule(tmp_path):
    hole = box(1, 1, 2, 2)
    main = Polygon(box(0, 0, 3, 3).exterior.coords, holes=[hole.exterior.coords])
    path = tmp_path / "domain.gpkg"
    gpd.GeoDataFrame(geometry=[main, box(4, 0, 5, 1)], crs=4326).to_file(path, layer="state")
    geometry, record = read_domain(path, "state")
    assert geometry.equals(main.union(box(4, 0, 5, 1)))
    mask = domain_mask(geometry, (3, 5), Affine(1, 0, 0, 0, -1, 3))
    assert mask.sum() == 9
    assert not mask[1, 1]
    assert mask[2, 4]
    assert record["all_touched"] is False
    with pytest.raises(ValueError, match="Camada"):
        read_domain(path, "missing")
    path2 = tmp_path / "invalid.gpkg"
    invalid = Polygon([(0, 0), (1, 1), (0, 1), (1, 0), (0, 0)])
    gpd.GeoDataFrame(geometry=[invalid], crs=4326).to_file(path2, layer="state")
    with pytest.raises(ValueError, match="válidos"):
        read_domain(path2, "state")


def test_domain_missing_crs(tmp_path):
    path = tmp_path / "nocrs.gpkg"
    with pytest.warns(UserWarning, match="crs"):
        gpd.GeoDataFrame(geometry=[box(0, 0, 1, 1)]).to_file(path, layer="state")
    with pytest.raises(ValueError, match="CRS"):
        read_domain(path, "state")


def test_aligned_native_bounds_and_geodesic_area():
    from pyproj import Geod

    transform = Affine(0.001, 0, -45, 0, -0.001, -2)
    grid = aligned_grid("EPSG:4326", transform, (-44.9998, -2.0018, -44.9981, -2.0002))
    assert grid == {"crs": "EPSG:4326", "transform": list(transform)[:6], "width": 2, "height": 2}
    expected = (
        abs(
            Geod(ellps="WGS84").polygon_area_perimeter(
                [-45, -44.999, -44.999, -45], [-2, -2, -2.001, -2.001]
            )[0]
        )
        / 1e6
    )
    areas = row_areas_km2(transform, 2)
    assert areas[0] == pytest.approx(expected, rel=1e-12)
    assert not np.isclose(areas[0], 0.0009)
    with pytest.raises(ValueError, match="rotação"):
        validate_grid("EPSG:4326", transform @ Affine.rotation(1))
    with pytest.raises(ValueError, match="EPSG:4326"):
        validate_grid("EPSG:31983", transform)
