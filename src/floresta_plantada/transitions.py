"""Áreas e matrizes de transição ponderadas na mesma máscara temporal."""

import csv
import shutil
from contextlib import ExitStack
from pathlib import Path

import numpy as np

from floresta_plantada.progress import report
from floresta_plantada.provenance import (
    environment,
    exclusive_lock,
    file_hash,
    inventory,
    now,
    read_json,
    verify_inventory,
    write_json,
)
from floresta_plantada.raster import read_valid, row_areas_km2, validate_raster, windows

AREA_ATOL = 1e-6
AREA_RTOL = 1e-10


def _check_area(actual, expected, label):
    if not np.allclose(actual, expected, atol=AREA_ATOL, rtol=AREA_RTOL):
        raise ValueError(f"Balanço de áreas inconsistente: {label}")


def aggregate(folder, record, *, window_size=512):
    """Varra por janelas; cada par usa somente dois mapas já lidos na janela."""
    import rasterio

    folder = Path(folder)
    years, grid = record["years"], record["grid"]
    classes = [row["categoryValue"] for row in record["legend"]]
    pairs = list(dict.fromkeys([*zip(years[:-1], years[1:], strict=True), (years[0], years[-1])]))
    area = {year: np.zeros(9) for year in years}
    counts = {year: np.zeros(9, dtype="int64") for year in years}
    matrices = {pair: np.zeros((9, 9)) for pair in pairs}
    pixels = {pair: np.zeros((9, 9), dtype="int64") for pair in pairs}
    weights = row_areas_km2(grid["transform"], grid["height"])
    total = ((grid["height"] + window_size - 1) // window_size) * (
        (grid["width"] + window_size - 1) // window_size
    )
    with ExitStack() as stack:
        sources = {}
        for year in years:
            path = folder / f"classification_{year}.tif"
            validate_raster(path, grid, f"classification_{year}")
            sources[year] = stack.enter_context(rasterio.open(path))
        mask_path = folder / "common_mask.tif"
        validate_raster(mask_path, grid, "common_mask")
        mask_source = stack.enter_context(rasterio.open(mask_path))
        for index, window in enumerate(windows(grid["width"], grid["height"], window_size), 1):
            mask = mask_source.read(1, window=window) == 1
            row_weights = weights[int(window.row_off) : int(window.row_off + window.height)]
            w = np.broadcast_to(row_weights[:, None], mask.shape)[mask]
            data = {}
            for year, source in sources.items():
                values, valid = read_valid(source, window)
                if np.any(mask & (~valid | ~np.isin(values, classes))):
                    raise ValueError("Máscara comum inclui pixel inválido ou classe desconhecida.")
                selected = values[mask]
                data[year] = selected
                area[year] += np.bincount(selected, weights=w, minlength=9)
                counts[year] += np.bincount(selected, minlength=9)
            for before, after in pairs:
                encoded = data[before].astype("int16") * 9 + data[after]
                matrices[(before, after)] += np.bincount(encoded, weights=w, minlength=81).reshape(
                    9, 9
                )
                pixels[(before, after)] += np.bincount(encoded, minlength=81).reshape(9, 9)
            report("Áreas e contingências", index, total)
    support = record["common_support"]
    for year in years:
        if counts[year].sum() != support["QtPixel"]:
            raise ValueError("Contagem de pixels não conserva o suporte comum.")
        _check_area(area[year].sum(), support["area_km2"], f"suporte {year}")
    for pair in pairs:
        before, after = pair
        _check_area(matrices[pair].sum(axis=1), area[before], f"marginal inicial {pair}")
        _check_area(matrices[pair].sum(axis=0), area[after], f"marginal final {pair}")
        if not np.array_equal(pixels[pair].sum(axis=1), counts[before]) or not np.array_equal(
            pixels[pair].sum(axis=0), counts[after]
        ):
            raise ValueError(f"Contagens marginais inconsistentes: {pair}")
    return {"area": area, "counts": counts, "matrices": matrices, "pixels": pixels}


def write_csv(path, fields, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _write_tables(folder, record, values):
    years = record["years"]
    classes = [r["categoryValue"] for r in record["legend"]]
    area_rows = [
        {
            "class": category,
            "area_km2": float(values["area"][year][category]),
            "band_name": f"classification_{year}",
            "QtPixel": int(values["counts"][year][category]),
        }
        for year in years
        for category in classes
    ]
    write_csv(
        folder / "multiStep_df_area.csv", ["class", "area_km2", "band_name", "QtPixel"], area_rows
    )
    for name, pairs in (
        ("multistep_contingency_results.csv", zip(years[:-1], years[1:], strict=True)),
        ("oneStep_contingency_results.csv", [(years[0], years[-1])]),
    ):
        rows = []
        for before, after in pairs:
            for origin in classes:
                for destination in classes:
                    rows.append(
                        {
                            "from": origin,
                            "to": destination,
                            "area_km2": float(
                                values["matrices"][(before, after)][origin, destination]
                            ),
                            "yearFrom": before,
                            "yearTo": after,
                            "interval": after - before,
                            "QtPixel": int(values["pixels"][(before, after)][origin, destination]),
                        }
                    )
        write_csv(
            folder / name,
            ["from", "to", "area_km2", "yearFrom", "yearTo", "interval", "QtPixel"],
            rows,
        )
    write_csv(
        folder / "tb_legend.csv",
        ["categoryValue", "categoryName", "longName", "color"],
        record["legend"],
    )
    diagnostics = []
    common = record["common_support"]
    for year in years:
        totals = record["diagnostics"][str(year)]
        entries = {
            **totals,
            "common_valid": [common["QtPixel"], common["area_km2"]],
            "excluded_union": [
                totals["state"][0] - common["QtPixel"],
                totals["state"][1] - common["area_km2"],
            ],
            "valid_excluded_by_other_years": [
                totals["valid"][0] - common["QtPixel"],
                totals["valid"][1] - common["area_km2"],
            ],
        }
        for reason, (count, area) in entries.items():
            diagnostics.append({"year": year, "reason": reason, "QtPixel": count, "area_km2": area})
    write_csv(
        folder / "coverage_diagnostics.csv", ["year", "reason", "QtPixel", "area_km2"], diagnostics
    )


def analyze_run(processed_folder, output_folder):
    processed, output = Path(processed_folder), Path(output_folder)
    source_manifest = processed / "manifest.json"
    source_manifest_hash = file_hash(source_manifest)
    record = read_json(source_manifest)
    if record.get("state") != "COMPLETE":
        raise ValueError("Conclua reclassify antes de analyze.")
    verify_inventory(record["inventory"])
    if environment()["source_hash"] != record["signature"]["code"]:
        raise ValueError("Código mudou desde a reclassificação; utilize um novo run-id.")
    with exclusive_lock(output):
        manifest_path = output / "manifest.json"
        previous = read_json(manifest_path) if manifest_path.exists() else None
        if previous and previous.get("state") == "COMPLETE":
            raise FileExistsError("Análise já concluída; consulte results ou use outro run-id.")
        if (output / "tables").exists():
            raise FileExistsError(
                "Tabelas já publicadas sem conclusão; investigue antes de retomar."
            )
        running = {
            "schema_version": 1,
            "run_id": record["run_id"],
            "state": "RUNNING",
            "created_at": now(),
            "reclassification_manifest": str(source_manifest.resolve()),
            "config": record["config"],
            "signature": record["signature"],
            "environment": environment(),
            "years": record["years"],
            "grid": record["grid"],
            "common_support": record["common_support"],
            "area_tolerance": {"atol_km2": AREA_ATOL, "rtol": AREA_RTOL},
        }
        write_json(manifest_path, running)
        staging = output / ".tables.partial"
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir()
        try:
            values = aggregate(processed, record)
            _write_tables(staging, record, values)
            verify_inventory(record["inventory"])
            if file_hash(source_manifest) != source_manifest_hash:
                raise ValueError("Manifesto de entrada alterado.")
            staging.replace(output / "tables")
            running["inventory"] = inventory(sorted((output / "tables").glob("*.csv")))
            running["summary"] = {
                "years": record["years"],
                "classes": len(record["legend"]),
                "multistep_pairs": len(record["years"]) - 1,
                "onestep_pair": [record["years"][0], record["years"][-1]],
                **record["common_support"],
            }
            running.update(state="COMPLETE", completed_at=now())
            write_json(manifest_path, running)
        except BaseException as error:
            running.update(
                state="INTERRUPTED" if isinstance(error, KeyboardInterrupt) else "FAILED",
                error=str(error),
                updated_at=now(),
            )
            write_json(manifest_path, running)
            raise
    return {"manifest": str(manifest_path), "record": running}
