"""Orquestração local compartilhada por CLI e notebooks."""

import logging
import shutil
from contextlib import ExitStack
from pathlib import Path

import numpy as np

from floresta_plantada.classes import load_crosswalk, reclassify_values
from floresta_plantada.config import validate_run_id
from floresta_plantada.domains import domain_mask, read_domain
from floresta_plantada.gee import band_name, dataset_folder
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
from floresta_plantada.raster import profile, read_valid, row_areas_km2, validate_raster, windows

logger = logging.getLogger(__name__)


def run_paths(config, run_id):
    validate_run_id(run_id)
    return {
        "processed": Path(config["paths"]["processed"]) / run_id,
        "output": Path(config["paths"]["outputs"]) / run_id,
    }


def audit(config):
    geometry, roi = read_domain(config["roi"]["path"], config["roi"]["layer"])
    mapping = load_crosswalk(config["analysis"]["crosswalk"])
    names = {row["categoryName"] for row in mapping["legend"]}
    for key in ("category_n", "category_m"):
        if config["analysis"][key] not in names:
            raise ValueError(f"{key} ausente da legenda analítica.")
    folder = dataset_folder(config, roi)
    path = folder / "manifest.json"
    cached = read_json(path).get("files", {}) if path.is_file() else {}
    return {
        "roi": roi,
        "bounds": list(geometry.bounds),
        "analysis_years": config["analysis"]["selected_years"],
        "acquisition_years": list(
            range(config["acquisition"]["start"], config["acquisition"]["end"] + 1)
        ),
        "legend": mapping["legend"],
        "raw_folder": str(folder),
        "cached_years": sorted(int(y) for y, r in cached.items() if r.get("state") == "COMPLETE"),
        "cache_integrity_checked": False,
        "missing_policy": "interseção de observações válidas nas datas selecionadas",
        "area_method": "WGS84 four-corner cells; km²; centro do pixel na ROI",
    }


def _context(config):
    audit(config)
    geometry, roi = read_domain(config["roi"]["path"], config["roi"]["layer"])
    mapping = load_crosswalk(config["analysis"]["crosswalk"])
    folder = dataset_folder(config, roi)
    acquisition = read_json(folder / "manifest.json")
    if acquisition.get("source") != config["source"] or acquisition.get("roi") != roi:
        raise ValueError("Fonte ou limite divergentes do manifesto de aquisição.")
    years = config["analysis"]["selected_years"]
    raw = {}
    for year in years:
        record = acquisition["files"].get(str(year), {})
        expected = folder / f"{band_name(config, year)}.tif"
        if record.get("state") != "COMPLETE" or record.get("path") != str(expected):
            raise ValueError(f"Ano {year} não adquirido integralmente; execute gee download.")
        validate_raster(expected, acquisition["grid"], band_name(config, year))
        if file_hash(expected) != record["sha256"]:
            raise ValueError(f"Hash do insumo divergente: {expected}")
        raw[year] = record
    env = environment()
    signature = {
        "source": config["source"],
        "roi": roi,
        "years": years,
        "raw": {str(year): record for year, record in raw.items()},
        "grid": acquisition["grid"],
        "crosswalk_sha256": file_hash(config["analysis"]["crosswalk"]),
        "code": env["source_hash"],
        "mask_policy": "common_selected_years",
        "area_method": "WGS84 four-corner cells; km²",
    }
    return geometry, roi, mapping, raw, acquisition["grid"], signature, env


def _reclassify_year(source_path, destination, geometry, mapping, grid, name):
    import rasterio

    totals = {
        key: [0, 0.0]
        for key in ("state", "source_mask", "zero", "unobserved", "other_excluded", "valid")
    }
    weights = row_areas_km2(grid["transform"], grid["height"])
    total = ((grid["height"] + 511) // 512) * ((grid["width"] + 511) // 512)
    with (
        rasterio.open(source_path) as source,
        rasterio.open(destination, "w", **profile(grid)) as output,
    ):
        output.set_band_description(1, name)
        for index, window in enumerate(windows(source.width, source.height), 1):
            inside = domain_mask(
                geometry, (int(window.height), int(window.width)), source.window_transform(window)
            )
            values, valid = read_valid(source, window)
            result = reclassify_values(values, valid, inside, mapping)
            output.write(result, 1, window=window)
            masks = {
                "state": inside,
                "source_mask": inside & ~valid,
                "zero": inside & valid & (values == 0),
                "unobserved": inside & valid & (values == 27),
                "other_excluded": inside
                & valid
                & np.isin(values, sorted(mapping["excluded"] - {0, 27})),
                "valid": inside & (result != 255),
            }
            w = weights[int(window.row_off) : int(window.row_off + window.height)]
            for key, mask in masks.items():
                counts = mask.sum(axis=1)
                totals[key][0] += int(counts.sum())
                totals[key][1] += float(counts @ w)
            report(name, index, total)
    return totals


def _common_mask(folder, years, grid, geometry):
    import rasterio

    destination = folder / "common_mask.tif"
    temporary = folder / ".common_mask.partial.tif"
    weights = row_areas_km2(grid["transform"], grid["height"])
    counts, area = 0, 0.0
    total = ((grid["height"] + 511) // 512) * ((grid["width"] + 511) // 512)
    with ExitStack() as stack:
        sources = [
            stack.enter_context(rasterio.open(folder / f"classification_{year}.tif"))
            for year in years
        ]
        output = stack.enter_context(rasterio.open(temporary, "w", **profile(grid)))
        output.set_band_description(1, "common_mask")
        for index, window in enumerate(windows(grid["width"], grid["height"]), 1):
            shape = (int(window.height), int(window.width))
            inside = domain_mask(geometry, shape, sources[0].window_transform(window))
            common = inside.copy()
            for source in sources:
                values, valid = read_valid(source, window)
                common &= valid & (values != 255)
            output.write(np.where(inside, common.astype("uint8"), 255), 1, window=window)
            row_counts = common.sum(axis=1)
            counts += int(row_counts.sum())
            area += float(
                row_counts @ weights[int(window.row_off) : int(window.row_off + window.height)]
            )
            report("Máscara comum", index, total)
    if counts == 0:
        raise ValueError("Nenhum pixel com observação válida em todas as datas selecionadas.")
    temporary.replace(destination)
    return {"QtPixel": counts, "area_km2": area}


def reclassify(config, run_id):
    geometry, roi, mapping, raw, grid, signature, env = _context(config)
    folder = run_paths(config, run_id)["processed"]
    manifest_path = folder / "manifest.json"
    with exclusive_lock(folder):
        if manifest_path.exists():
            record = read_json(manifest_path)
            if record.get("signature") != signature:
                raise ValueError("run-id já associado a outra configuração, insumos ou código.")
            if record.get("state") == "COMPLETE":
                raise FileExistsError("Reclassificação já concluída; use analyze ou outro run-id.")
        else:
            record = {
                "schema_version": 1,
                "run_id": run_id,
                "signature": signature,
                "config": config,
                "environment": env,
                "roi": roi,
                "grid": grid,
                "years": config["analysis"]["selected_years"],
                "created_at": now(),
                "rasters": {},
                "diagnostics": {},
            }
        record.update(state="RUNNING", updated_at=now())
        write_json(manifest_path, record)
        try:
            shutil.copyfile(config["analysis"]["crosswalk"], folder / "crosswalk.csv")
            write_json(folder / "domain.geojson", roi["geometry"])
            for year in record["years"]:
                final = folder / f"classification_{year}.tif"
                previous = record["rasters"].get(str(year))
                if previous:
                    verify_inventory({str(final): previous})
                    continue
                if final.exists():
                    raise FileExistsError(
                        f"Arquivo sem registro: {final}; investigue antes de retomar."
                    )
                temporary = folder / f".classification_{year}.partial.tif"
                totals = _reclassify_year(
                    raw[year]["path"], temporary, geometry, mapping, grid, f"classification_{year}"
                )
                validate_raster(temporary, grid, f"classification_{year}", scan=True)
                # Registra somente após publicação; não confundir TIFF incompleto com válido.
                temporary.replace(final)
                record["rasters"][str(year)] = inventory([final])[str(final.resolve())]
                record["diagnostics"][str(year)] = totals
                record["updated_at"] = now()
                write_json(manifest_path, record)
            record["common_support"] = _common_mask(folder, record["years"], grid, geometry)
            record["legend"] = mapping["legend"]
            verify_inventory({r["path"]: {"sha256": r["sha256"]} for r in raw.values()})
            if (
                file_hash(config["roi"]["path"]) != roi["sha256"]
                or file_hash(config["analysis"]["crosswalk"]) != signature["crosswalk_sha256"]
            ):
                raise ValueError("Limite ou crosswalk mudou durante o processamento.")
            record["inventory"] = inventory(
                [
                    folder / "common_mask.tif",
                    folder / "crosswalk.csv",
                    folder / "domain.geojson",
                    *folder.glob("classification_*.tif"),
                ]
            )
            record.update(state="COMPLETE", updated_at=now())
            write_json(manifest_path, record)
        except BaseException as error:
            record.update(
                state="INTERRUPTED" if isinstance(error, KeyboardInterrupt) else "FAILED",
                error=str(error),
                updated_at=now(),
            )
            write_json(manifest_path, record)
            raise
    return {"manifest": str(manifest_path), "record": record}


def analyze(config, run_id):
    from floresta_plantada.transitions import analyze_run

    paths = run_paths(config, run_id)
    record = read_json(paths["processed"] / "manifest.json")
    # Impede confundir uma execução existente com opções de uma configuração nova.
    if config["analysis"]["selected_years"] != record["years"]:
        raise ValueError("Datas atuais diferem da reclassificação; escolha a configuração correta.")
    for section, key in (("roi", "path"), ("analysis", "crosswalk")):
        expected = (
            record["roi"]["sha256"] if section == "roi" else record["signature"]["crosswalk_sha256"]
        )
        if file_hash(config[section][key]) != expected:
            raise ValueError("Limite/crosswalk atual difere da reclassificação.")
    if (
        config["source"] != record["signature"]["source"]
        or config["roi"]["layer"] != record["roi"]["layer"]
    ):
        raise ValueError("Fonte ou camada atual difere da reclassificação.")
    return analyze_run(paths["processed"], paths["output"])


def results(config, run_id, *, verify=False):
    path = run_paths(config, run_id)["output"] / "manifest.json"
    record = read_json(path)
    if record.get("state") != "COMPLETE":
        raise ValueError("A execução ainda não está concluída.")
    if verify:
        verify_inventory(record["inventory"])
    return {"manifest": str(path), "record": record, "integrity_checked": verify}
