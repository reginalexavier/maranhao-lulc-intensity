"""Grade nativa e operações raster com memória limitada."""

import math

import numpy as np
from affine import Affine
from rasterio.crs import CRS
from rasterio.windows import Window


def validate_grid(crs, transform):
    transform = Affine(*list(transform)[:6])
    if CRS.from_user_input(crs) != CRS.from_epsg(4326):
        raise ValueError("Esta versão exige a grade nativa EPSG:4326.")
    if not all(math.isfinite(x) for x in transform[:6]):
        raise ValueError("Transformação não finita.")
    if transform.b != 0 or transform.d != 0 or transform.a <= 0 or transform.e >= 0:
        raise ValueError("Grade deve ser north-up, sem rotação.")
    return transform


def aligned_grid(crs, native_transform, bounds):
    transform = validate_grid(crs, native_transform)
    left, bottom, right, top = bounds
    # Arredonde para fora em coordenadas de pixels, preservando a origem nativa.
    col0 = math.floor((left - transform.c) / transform.a)
    col1 = math.ceil((right - transform.c) / transform.a)
    row0 = math.floor((top - transform.f) / transform.e)
    row1 = math.ceil((bottom - transform.f) / transform.e)
    shifted = transform @ Affine.translation(col0, row0)
    return {
        "crs": "EPSG:4326",
        "transform": list(shifted)[:6],
        "width": col1 - col0,
        "height": row1 - row0,
    }


def windows(width, height, size=512):
    for row in range(0, height, size):
        for col in range(0, width, size):
            yield Window(col, row, min(size, width - col), min(size, height - row))


def dataset_grid(source):
    validate_grid(source.crs, source.transform)
    return {
        "crs": "EPSG:4326",
        "transform": list(source.transform)[:6],
        "width": source.width,
        "height": source.height,
    }


def validate_raster(path, grid, band_name=None, scan=False):
    import rasterio

    with rasterio.open(path) as source:
        actual = dataset_grid(source)
        if actual != grid:
            raise ValueError(f"Raster desalinhado: {path}")
        if source.count != 1 or source.dtypes != ("uint8",) or source.nodata != 255:
            raise ValueError(f"Raster deve ter uma banda uint8 e NoData 255: {path}")
        if band_name and source.descriptions != (band_name,):
            raise ValueError(f"Banda divergente: {path}")
        if scan:
            for window in windows(source.width, source.height):
                source.read(1, window=window, masked=True)
    return actual


def profile(grid):
    return {
        "driver": "GTiff",
        "width": grid["width"],
        "height": grid["height"],
        "count": 1,
        "crs": grid["crs"],
        "transform": Affine(*grid["transform"]),
        "dtype": "uint8",
        "nodata": 255,
        "compress": "deflate",
        "tiled": True,
        "blockxsize": 512,
        "blockysize": 512,
        "BIGTIFF": "IF_SAFER",
    }


def read_valid(source, window):
    values = source.read(1, window=window)
    # Máscara interna GDAL pode ter precedência sobre nodata; respeite ambas.
    valid = (source.read_masks(1, window=window) != 0) & (values != 255)
    return values, valid


def row_areas_km2(transform, height):
    """Área WGS84 dos quatro cantos de uma célula em cada linha."""
    from pyproj import Geod

    transform = validate_grid("EPSG:4326", transform)
    edges = transform.f + np.arange(height + 1) * transform.e
    if height < 1 or np.any(np.abs(edges) > 90):
        raise ValueError("Linhas fora dos limites de latitude.")
    west, east = transform.c, transform.c + transform.a
    geod = Geod(ellps="WGS84")
    areas = np.array(
        [
            abs(
                geod.polygon_area_perimeter([west, east, east, west], [north, north, south, south])[
                    0
                ]
            )
            / 1e6
            for north, south in zip(edges[:-1], edges[1:], strict=True)
        ]
    )
    if not np.all(np.isfinite(areas) & (areas > 0)):
        raise ValueError("Áreas de células inválidas.")
    return areas
