"""Acesso explícito ao GEE e download direto por ano com Geedim."""

import logging
import time
from pathlib import Path

import numpy as np

from floresta_plantada.domains import read_domain
from floresta_plantada.provenance import (
    environment,
    exclusive_lock,
    file_hash,
    identity,
    now,
    read_json,
    write_json,
)
from floresta_plantada.raster import aligned_grid, validate_grid, validate_raster

logger = logging.getLogger(__name__)


def initialize(project):
    if not isinstance(project, str) or not project.strip():
        raise ValueError("Configure earth_engine.project antes de acessar o GEE.")
    import ee

    ee.Initialize(project=project)


def band_name(config, year):
    return config["source"]["band_template"].format(year=year)


def dataset_folder(config, roi_record):
    # Intervalo e crosswalk não fazem parte da chave: permitem reutilizar anuais.
    key = identity(
        {
            "source": config["source"],
            "roi_sha256": roi_record["sha256"],
            "layer": roi_record["layer"],
        }
    )
    return Path(config["paths"]["raw"]) / key[:24]


def plan_download(config):
    import ee

    geometry, roi = read_domain(config["roi"]["path"], config["roi"]["layer"])
    initialize(config["earth_engine"].get("project"))
    image = ee.Image(config["source"]["asset_id"])
    years = list(range(config["acquisition"]["start"], config["acquisition"]["end"] + 1))
    names = [band_name(config, year) for year in years]
    # Apenas metadados; não avalia pixels nem cria tarefas de exportação.
    metadata = image.getInfo()
    bands = {band["id"]: band for band in metadata.get("bands", [])}
    missing = sorted(set(names) - bands.keys())
    if missing:
        raise ValueError(f"Bandas indisponíveis no asset: {missing}")
    first = bands[names[0]]
    native = {"crs": first["crs"], "transform": first["crs_transform"]}
    validate_grid(native["crs"], native["transform"])
    for name in names:
        candidate = bands[name]
        validate_grid(candidate["crs"], candidate["crs_transform"])
        if candidate["crs"] != native["crs"] or not np.array_equal(
            candidate["crs_transform"], native["transform"]
        ):
            raise ValueError(f"Grade nativa incompatível na banda {name}.")
        if candidate.get("data_type", {}).get("precision") not in ("int", "integer"):
            raise ValueError(f"Banda categórica não inteira: {name}")
    grid = aligned_grid(native["crs"], native["transform"], geometry.bounds)
    folder = dataset_folder(config, roi)
    return {
        "schema_version": 1,
        "source": config["source"],
        "roi": roi,
        "native_grid": native,
        "grid": grid,
        "years": years,
        "bands": names,
        "folder": str(folder),
        "estimated_uncompressed_bytes": grid["width"] * grid["height"] * len(years),
        "extent": "retângulo envolvente; máscara estadual aplicada localmente",
        "nodata": 255,
    }


def fetch_year(config, plan, year, destination):
    """Transferência sem Drive; Geedim controla blocos, concorrência e progresso."""
    import ee
    import geedim  # noqa: F401 -- registra o accessor .gd

    name = band_name(config, year)
    grid = plan["grid"]
    image = ee.Image(config["source"]["asset_id"]).select([name])
    image = image.unmask(255, sameFootprint=False).toUint8()
    prepared = image.gd.prepareForExport(
        crs=grid["crs"],
        crs_transform=grid["transform"],
        shape=(grid["height"], grid["width"]),
        dtype="uint8",
        bands=[name],
        scale_offset=False,
    )
    prepared.gd.toGeoTIFF(
        str(destination),
        nodata=255,
        max_requests=config["acquisition"]["max_requests"],
        max_cpus=1,
        max_tile_size=config["acquisition"]["max_tile_size_mb"],
    )


def _transient(error):
    import re

    if isinstance(error, (TimeoutError, ConnectionError)):
        return True
    code = getattr(error, "status_code", None) or getattr(error, "code", None)
    if code in (408, 429, 500, 502, 503, 504):
        return True
    return bool(
        re.search(
            r"\b(408|429|500|502|503|504)\b|timed?\s*out|temporar|connection reset",
            str(error),
            re.IGNORECASE,
        )
    )


def download(config, *, plan=None, fetch=None, sleep=time.sleep):
    """Retome anuais íntegros; mantenha temporários e erro para investigação."""
    if plan is None:
        plan = plan_download(config)
    fetch = fetch or fetch_year
    folder = Path(plan["folder"])
    manifest_path = folder / "manifest.json"
    fixed = {key: plan[key] for key in ("source", "roi", "native_grid", "grid", "nodata")}
    with exclusive_lock(folder):
        record = (
            read_json(manifest_path)
            if manifest_path.exists()
            else {
                "schema_version": 1,
                **fixed,
                "created_at": now(),
                "files": {},
            }
        )
        if any(record.get(key) != value for key, value in fixed.items()):
            raise ValueError("Manifesto de aquisição incompatível com o plano atual.")
        record.update(
            state="DOWNLOADING",
            requested_years=plan["years"],
            environment=environment(),
            updated_at=now(),
        )
        record.pop("error", None)
        write_json(manifest_path, record)
        try:
            for index, year in enumerate(plan["years"], 1):
                name = band_name(config, year)
                final = folder / f"{name}.tif"
                previous = record["files"].get(str(year))
                if previous and previous.get("state") == "COMPLETE":
                    validate_raster(final, plan["grid"], name)
                    if file_hash(final) != previous["sha256"]:
                        raise ValueError(f"Hash divergente no ano {year}; preserve para auditoria.")
                    logger.info(
                        "Ano %s/%s: %s íntegro, reutilizado", index, len(plan["years"]), year
                    )
                    continue
                if final.exists():
                    # Recupera interrupção entre publicar o TIFF e registrar a conclusão.
                    if not previous or previous.get("state") != "VALIDATED":
                        raise FileExistsError(f"Raster sem conclusão registrada: {final}")
                    validate_raster(final, plan["grid"], name, scan=True)
                    if file_hash(final) != previous["sha256"]:
                        raise ValueError(f"Hash divergente: {final}")
                else:
                    temporary = folder / f".{name}.partial.tif"
                    attempts = config["acquisition"]["attempts"]
                    for attempt in range(attempts):
                        temporary.unlink(missing_ok=True)
                        logger.info(
                            "Ano %s/%s: baixando %s, tentativa %s/%s",
                            index,
                            len(plan["years"]),
                            year,
                            attempt + 1,
                            attempts,
                        )
                        try:
                            fetch(config, plan, year, temporary)
                            validate_raster(temporary, plan["grid"], name, scan=True)
                            break
                        except Exception as error:
                            if attempt + 1 == attempts or not _transient(error):
                                raise
                            delay = config["acquisition"]["retry_delay_seconds"] * 2**attempt
                            logger.warning(
                                "Falha transitória no ano %s; nova tentativa em %ss", year, delay
                            )
                            sleep(delay)
                    previous = {
                        "path": str(final),
                        "sha256": file_hash(temporary),
                        "bytes": temporary.stat().st_size,
                        "state": "VALIDATED",
                    }
                    record["files"][str(year)] = previous
                    write_json(manifest_path, record)
                    temporary.replace(final)
                record["files"][str(year)] = {
                    **previous,
                    "state": "COMPLETE",
                    "completed_at": now(),
                }
                record["updated_at"] = now()
                write_json(manifest_path, record)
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
