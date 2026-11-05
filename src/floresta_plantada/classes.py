"""Crosswalk explícito; classes desconhecidas nunca recebem regra implícita."""

import csv
import re
from pathlib import Path

import numpy as np


def load_crosswalk(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {
            "original_class",
            "original_name",
            "target_class",
            "target_name",
            "target_long_name",
            "color",
            "treatment",
        }
        if not required <= set(reader.fieldnames or []):
            raise ValueError(f"Crosswalk exige colunas {sorted(required)}.")
        rows = list(reader)
    if not rows:
        raise ValueError("Crosswalk vazio.")
    seen, legend = set(), {}
    lookup = np.full(256, 255, dtype="uint8")
    known = np.zeros(256, dtype=bool)
    excluded = set()
    for row in rows:
        original, target = int(row["original_class"]), int(row["target_class"])
        treatment = row["treatment"]
        if not 0 <= original < 255 or original in seen:
            raise ValueError(f"Código original inválido ou duplicado: {original}")
        if treatment not in ("include", "exclude"):
            raise ValueError("treatment deve ser include ou exclude.")
        if any(
            not row[key].strip() for key in ("original_name", "target_name", "target_long_name")
        ):
            raise ValueError("Crosswalk exige nomes não vazios.")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", row["color"]):
            raise ValueError("Cor inválida no crosswalk.")
        seen.add(original)
        known[original] = True
        if treatment == "exclude":
            if target != 9:
                raise ValueError("Ausências excluídas devem ser documentadas no grupo 9 (NOb).")
            excluded.add(original)
            continue
        if original in (0, 27) or not 1 <= target <= 8:
            raise ValueError("0 e 27 são excluídos; grupos analíticos permitidos: 1–8.")
        entry = {
            "categoryValue": target,
            "categoryName": row["target_name"],
            "longName": row["target_long_name"],
            "color": row["color"],
        }
        if target in legend and legend[target] != entry:
            raise ValueError(f"Grupo {target} com nomes ou cores conflitantes.")
        legend[target] = entry
        lookup[original] = target
    if not {0, 27} <= excluded:
        raise ValueError("Declare explicitamente 0 e 27 como exclude.")
    if not legend:
        raise ValueError("Nenhuma categoria analítica no crosswalk.")
    return {
        "lookup": lookup,
        "known": known,
        "excluded": excluded,
        "legend": [legend[key] for key in sorted(legend)],
        "rows": rows,
    }


def reclassify_values(values, valid, inside, mapping):
    relevant = valid & inside
    unknown = np.unique(values[relevant & ~mapping["known"][values]])
    if unknown.size:
        raise ValueError(f"Códigos sem regra explícita no crosswalk: {unknown.tolist()}")
    output = np.full(values.shape, 255, dtype="uint8")
    output[relevant] = mapping["lookup"][values[relevant]]
    return output
