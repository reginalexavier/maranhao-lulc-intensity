from pathlib import Path

import numpy as np
import pytest
import rasterio
from conftest import ROOT, csv_rows

from floresta_plantada.classes import load_crosswalk
from floresta_plantada.provenance import file_hash, read_json, write_json
from floresta_plantada.transitions import aggregate
from floresta_plantada.workflows import analyze, reclassify, results, run_paths


def test_full_pipeline_common_mask_and_csv_contract(study):
    config = study["config"]
    prepared = reclassify(config, "test")
    record = prepared["record"]
    assert record["state"] == "COMPLETE"
    assert record["common_support"]["QtPixel"] == 29
    assert record["diagnostics"]["1993"]["zero"][0] == 1
    assert record["diagnostics"]["1998"]["unobserved"][0] == 1
    assert record["diagnostics"]["2003"]["source_mask"][0] == 1
    folder = run_paths(config, "test")["processed"]
    with rasterio.open(folder / "common_mask.tif") as source:
        actual = source.read(1)
    assert (actual == 1).sum() == 29
    assert (actual == 0).sum() == 3
    # 1994 é integralmente NoData, mas não pertence às datas selecionadas.
    assert 1994 not in record["years"]
    output = analyze(config, "test")
    tables = Path(output["manifest"]).parent / "tables"
    legend = csv_rows(tables / "tb_legend.csv")
    assert {int(row["categoryValue"]): row["longName"] for row in legend} == {
        1: "Forest",
        2: "Herbaceous or Shrubby Vegetation",
        3: "Pasture",
        4: "Agriculture",
        5: "Forest Plantation",
        6: "Mosaic of Uses",
        7: "Non vegetated area",
        8: "Water",
    }
    assert legend[4]["categoryName"] == "FP"
    areas = csv_rows(tables / "multiStep_df_area.csv")
    multi = csv_rows(tables / "multistep_contingency_results.csv")
    one = csv_rows(tables / "oneStep_contingency_results.csv")
    assert (len(areas), len(multi), len(one)) == (24, 128, 64)
    assert all(int(r["interval"]) == 5 for r in multi)
    assert all(int(r["interval"]) == 10 for r in one)
    assert sum(int(r["QtPixel"]) for r in one) == 29
    assert any(int(r["QtPixel"]) == 0 for r in one)
    assert any(r["from"] == r["to"] for r in one)
    assert results(config, "test", verify=True)["integrity_checked"]
    with pytest.raises(FileExistsError):
        reclassify(config, "test")
    with pytest.raises(FileExistsError):
        analyze(config, "test")
    for year in (1993, 1998, 2003):
        assert (
            sum(int(r["QtPixel"]) for r in areas if r["band_name"] == f"classification_{year}")
            == 29
        )


def test_windowed_equals_integral_and_independent_pixel_reference(study):
    from pyproj import Geod

    config = study["config"]
    record = reclassify(config, "windows")["record"]
    folder = run_paths(config, "windows")["processed"]
    whole = aggregate(folder, record, window_size=100)
    chunks = aggregate(folder, record, window_size=2)
    mapping = load_crosswalk(ROOT / "config/crosswalk_col11.csv")["lookup"]
    arrays = [study["arrays"][y] for y in record["years"]]
    common = np.logical_and.reduce([~np.isin(a, [0, 27, 255]) for a in arrays])
    geod = Geod(ellps="WGS84")
    # Referência por célula, independente dos acumuladores por janela e por linha.
    expected = np.zeros((9, 9))
    expected_pixels = np.zeros((9, 9), dtype=int)
    for row, col in zip(*np.where(common), strict=True):
        x = -45 + col * 0.001
        y = -2 - row * 0.001
        area = (
            abs(
                geod.polygon_area_perimeter(
                    [x, x + 0.001, x + 0.001, x], [y, y, y - 0.001, y - 0.001]
                )[0]
            )
            / 1e6
        )
        origin = mapping[arrays[0][row, col]]
        target = mapping[arrays[-1][row, col]]
        expected[origin, target] += area
        expected_pixels[origin, target] += 1
    pair = (1993, 2003)
    np.testing.assert_allclose(whole["matrices"][pair], expected, rtol=1e-10, atol=1e-12)
    np.testing.assert_array_equal(whole["pixels"][pair], expected_pixels)
    for key in whole:
        for pair in whole[key]:
            if key in ("counts", "pixels"):
                np.testing.assert_array_equal(whole[key][pair], chunks[key][pair])
            else:
                np.testing.assert_allclose(
                    whole[key][pair], chunks[key][pair], rtol=1e-12, atol=1e-12
                )


def test_unknown_code_fails_without_complete_products(study):
    path = study["raw_folder"] / "classification_1993.tif"
    with rasterio.open(path, "r+") as source:
        values = source.read(1)
        values[1, 1] = 99
        source.write(values, 1)
    manifest_path = study["raw_folder"] / "manifest.json"
    manifest = read_json(manifest_path)
    manifest["files"]["1993"]["sha256"] = file_hash(path)
    write_json(manifest_path, manifest)
    with pytest.raises(ValueError, match="99"):
        reclassify(study["config"], "unknown")
    processed = run_paths(study["config"], "unknown")["processed"]
    assert read_json(processed / "manifest.json")["state"] == "FAILED"
    assert not (processed / "classification_1993.tif").exists()


def test_corrupt_raw_and_reclassified_are_rejected(study):
    reclassify(study["config"], "corrupt")
    path = run_paths(study["config"], "corrupt")["processed"] / "classification_1993.tif"
    with path.open("ab") as stream:
        stream.write(b"modified")
    with pytest.raises(ValueError, match="Integridade"):
        analyze(study["config"], "corrupt")
    path = study["raw_folder"] / "classification_1993.tif"
    with path.open("ab") as stream:
        stream.write(b"modified")
    with pytest.raises(ValueError, match="Hash"):
        reclassify(study["config"], "corrupt-raw")


def test_grid_mismatch_rejected(study):
    from affine import Affine

    path = study["raw_folder"] / "classification_1998.tif"
    with rasterio.open(path, "r+") as source:
        source.transform = source.transform @ Affine.translation(1, 0)
    manifest_path = study["raw_folder"] / "manifest.json"
    manifest = read_json(manifest_path)
    manifest["files"]["1998"]["sha256"] = file_hash(path)
    write_json(manifest_path, manifest)
    with pytest.raises(ValueError, match="desalinhado"):
        reclassify(study["config"], "shifted")


def test_all_official_classes_have_rules():
    mapping = load_crosswalk(ROOT / "config/crosswalk_col11.csv")
    official = csv_rows(ROOT / "config/legend_col11.csv")
    assert all(mapping["known"][int(r["class_id"])] for r in official)
    assert mapping["lookup"][9] == 5
    assert mapping["lookup"][4] == 1
    assert mapping["lookup"][0] == mapping["lookup"][27] == 255
    assert mapping["lookup"][75] == mapping["lookup"][91] == 7


def test_bad_crosswalk_duplicate_is_rejected(tmp_path):
    source = (ROOT / "config/crosswalk_col11.csv").read_text()
    path = tmp_path / "crosswalk.csv"
    path.write_text(source + source.splitlines()[1] + "\n")
    with pytest.raises(ValueError, match="duplicado"):
        load_crosswalk(path)


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [("Forest", "", "nomes não vazios"), ("Forest", "Savanna", "conflitantes")],
)
def test_bad_crosswalk_long_name_is_rejected(tmp_path, old, new, error):
    source = (ROOT / "config/crosswalk_col11.csv").read_text()
    path = tmp_path / "crosswalk.csv"
    path.write_text(source.replace(f",{old},", f",{new},", 1))
    with pytest.raises(ValueError, match=error):
        load_crosswalk(path)
