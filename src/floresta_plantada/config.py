"""Configuração declarativa; nenhum I/O remoto."""

import math
import re
import tomllib
from copy import deepcopy
from pathlib import Path

DEFAULT_CONFIG = Path("config/estudo.toml")


def _integer(value, label, minimum=1):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} precisa ser inteiro >= {minimum}.")
    return value


def analysis_years(settings):
    """Inclua o extremo final, mesmo que forme um intervalo mais curto."""
    if "years" in settings:
        if any(key in settings for key in ("start", "end", "step")):
            raise ValueError("Use years OU start/end/step na análise.")
        years = settings["years"]
        if not isinstance(years, list):
            raise ValueError("analysis.years precisa ser uma lista.")
        for year in years:
            _integer(year, "ano")
        if len(years) < 2 or years != sorted(set(years)):
            raise ValueError("Informe ao menos duas datas distintas em ordem crescente.")
        return years.copy()
    start = _integer(settings["start"], "analysis.start")
    end = _integer(settings["end"], "analysis.end")
    step = _integer(settings.get("step", 5), "analysis.step")
    if end <= start:
        raise ValueError("analysis.end deve ser maior que start.")
    return sorted(set(range(start, end + 1, step)) | {end})


def validate_run_id(run_id):
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", run_id):
        raise ValueError("run-id: use até 100 letras, números, hífen ou sublinhado.")
    return run_id


def load_config(path=DEFAULT_CONFIG):
    path = Path(path).resolve()
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    return normalize_config(config, path)


def normalize_config(raw, path):
    config = deepcopy(raw)
    path = Path(path).resolve()
    for section in ("source", "roi", "earth_engine", "acquisition", "analysis", "paths"):
        if not isinstance(config.get(section), dict):
            raise ValueError(f"Seção obrigatória: [{section}].")
    for section, keys in {
        "source": ("collection", "version", "asset_id", "band_template"),
        "roi": ("path", "layer"),
        "analysis": ("crosswalk",),
        "paths": ("raw", "processed", "outputs", "logs"),
    }.items():
        for key in keys:
            if not isinstance(config[section].get(key), str) or not config[section][key].strip():
                raise ValueError(f"{section}.{key} deve ser texto não vazio.")
    acq = config["acquisition"]
    first = _integer(acq["start"], "acquisition.start")
    last = _integer(acq["end"], "acquisition.end")
    if last < first:
        raise ValueError("acquisition.end deve ser >= start.")
    years = analysis_years(config["analysis"])
    if not set(years) <= set(range(first, last + 1)):
        raise ValueError("Datas da análise fora do período de aquisição.")
    acq.setdefault("max_requests", 2)
    acq.setdefault("max_tile_size_mb", 4)
    acq.setdefault("attempts", 3)
    acq.setdefault("retry_delay_seconds", 5)
    _integer(acq["max_requests"], "max_requests")
    _integer(acq["attempts"], "attempts")
    for key in ("max_tile_size_mb", "retry_delay_seconds"):
        value = acq[key]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError(f"{key} deve ser numérico finito.")
        if value <= 0:
            raise ValueError(f"{key} deve ser positivo.")
    if acq["max_tile_size_mb"] >= 32:
        raise ValueError("max_tile_size_mb deve ser menor que 32 MB.")
    for section, key in [("roi", "path"), ("analysis", "crosswalk")]:
        config[section][key] = str((path.parent / config[section][key]).resolve())
    for key in ("raw", "processed", "outputs", "logs"):
        config["paths"][key] = str((path.parent / config["paths"][key]).resolve())
    roots = [Path(config["paths"][key]) for key in ("raw", "processed", "outputs")]
    if any(
        a == b or a in b.parents or b in a.parents
        for i, a in enumerate(roots)
        for b in roots[i + 1 :]
    ):
        raise ValueError("raw, processed e outputs devem ser diretórios separados, não aninhados.")
    config["analysis"].setdefault("category_n", "FP")
    config["analysis"].setdefault("category_m", "FF")
    config["analysis"]["selected_years"] = years
    template = config["source"]["band_template"]
    names = [template.format(year=year) for year in range(first, last + 1)]
    if len(set(names)) != len(names) or "{year}" not in template:
        raise ValueError("band_template deve identificar cada ano com {year}.")
    config["config_path"] = str(path)
    return config
