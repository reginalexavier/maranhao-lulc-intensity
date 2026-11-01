"""GeoPackage como única definição do domínio estadual."""

import json
from pathlib import Path

from floresta_plantada.provenance import file_hash


def read_domain(path, layer):
    import geopandas as gpd
    import pyogrio

    path = Path(path).resolve()
    if path.suffix.lower() != ".gpkg" or not path.is_file():
        raise ValueError(f"Forneça o GeoPackage do limite estadual: {path}")
    if not layer or layer not in dict(pyogrio.list_layers(path)):
        raise ValueError(f"Camada ausente ou não especificada: {layer!r}")
    data = gpd.read_file(path, layer=layer)
    if data.empty or data.crs is None:
        raise ValueError("Limite estadual vazio ou sem CRS.")
    if data.geometry.isna().any() or data.geometry.is_empty.any():
        raise ValueError("Limite estadual contém geometrias ausentes ou vazias.")
    if not data.geom_type.isin(["Polygon", "MultiPolygon"]).all() or not data.is_valid.all():
        raise ValueError("Limite estadual deve conter polígonos válidos, sem reparo automático.")
    geometry = data.to_crs("EPSG:4326").geometry.union_all()
    if not geometry.is_valid or geometry.is_empty:
        raise ValueError("União do domínio inválida.")
    bounds = geometry.bounds
    if not (-180 <= bounds[0] < bounds[2] <= 180 and -90 <= bounds[1] < bounds[3] <= 90):
        raise ValueError("Domínio fora dos limites geográficos.")
    record = {
        "path": str(path),
        "layer": layer,
        "sha256": file_hash(path),
        "source_crs": str(data.crs),
        "crs": "EPSG:4326",
        "geometry": json.loads(json.dumps(geometry.__geo_interface__)),
        "all_touched": False,
    }
    return geometry, record


def domain_mask(geometry, shape, transform):
    from rasterio.features import geometry_mask

    return geometry_mask(
        [geometry.__geo_interface__],
        out_shape=shape,
        transform=transform,
        all_touched=False,
        invert=True,
    )
