# Study area – IBGE 2025 boundary

The study uses the 2025 state boundary for Maranhão, Brazil, prepared on 1 November 2026 from the official [IBGE Digital Municipal Mesh, 2025 edition](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html). The original state archive is [MA_UF_2025.zip](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2025/UFs/MA/MA_UF_2025.zip).

## Boundary input

- Local GeoPackage at `data/inputs/maranhao.gpkg`, layer `maranhao`.
- Original CRS is **SIRGAS 2000 (EPSG:4674)**.
- One MultiPolygon feature with 61 parts and no interior holes. Attributes include `CD_UF = 21`, `SIGLA_UF = MA`, `NM_UF = Maranhão`.
- IBGE attribute `AREA_KM2` of 329,651.463 km² (official vector area).
- SHA-256 of the GeoPackage used for the published run is `675f872403bca46b1a2e4f9daf08aa1fdfdf290b53fc51399c81018d51b7afc0`.

The 2025 administrative boundary defines a fixed spatial extent across the 1993–2023 analysis, including all selected dates. The rasterized area and common valid support follow the conventions described in [methodology](methodology.md).

## Conversion and verification

The state Shapefile was converted using GeoPandas/Pyogrio without partial selection, reprojection, geometry repair, dissolution or simplification. After reopening the GeoPackage, the verification confirmed exact coordinate equality (`equals_exact`, zero tolerance), identical CRS and matching attributes.

Extracted components matched the bytes in the original ZIP. The Maranhão feature was also topologically equal to the feature with `SIGLA_UF = MA` in the national 2025 boundary mesh. The state ZIP alone suffices for reproduction.

The original archive and its components were preserved locally under `data/raw/boundaries/ibge_2025/MA_UF_2025/`. The boundary files and `data/inputs/maranhao.source.json` are local inputs excluded from version control. The following checksums record the files used for the original preparation.

| Archived state boundary component | SHA-256                                                            |
| ------------------------------ | ------------------------------------------------------------------ |
| `LEIA-ME.txt`                  | `5ae61d51a30abca9648c6c251899e41c5109abb02e44f90187bb8eb3954dbd5c` |
| `MA_UF_2025.cpg`               | `3ad3031f5503a4404af825262ee8232cc04d4ea6683d42c5dd0a2f2a27ac9824` |
| `MA_UF_2025.dbf`               | `85d792b51e528f92dbb15b2bd918178be066a082f663bffa2e1176da6fb210e8` |
| `MA_UF_2025.prj`               | `b7fe68a2eb827ea974a1a995a73676e095a366b383a10a66c7498300d1c58153` |
| `MA_UF_2025.qmd`               | `dc7b9de14612dc80f61b05b2216bb2698f7b318905f55e066f295ca6eac53dee` |
| `MA_UF_2025.shp`               | `d63de38d19276eb37cab032b3182faa173089de01e9c3eb9424481e4e3e7a362` |
| `MA_UF_2025.shx`               | `76a399a1b15d58f0c8fd8b9d304696e68401a0f30720f2d080fe3c77898adab6` |
| `MA_UF_2025.zip`               | `3be58ef36ae981c23657082f5a8ce12bff755a735a7765899d51a63e7cdd6dd9` |

## Reproducing the boundary conversion

Download the state ZIP linked above and extract all components under `data/inputs/MA_UF_2025/`. From the repository root, after `uv sync --locked`, run the following in a Python session (`uv run python`).

```python
from pathlib import Path
import geopandas as gpd

source = Path("data/inputs/MA_UF_2025/MA_UF_2025.shp")
output = Path("data/inputs/maranhao.gpkg")
if output.exists():
    raise FileExistsError(output)
data = gpd.read_file(source)
assert len(data) == 1 and data.iloc[0]["SIGLA_UF"] == "MA"
assert data.crs.to_epsg() == 4674 and data.is_valid.all()
output.parent.mkdir(parents=True, exist_ok=True)
data.to_file(output, layer="maranhao", driver="GPKG", index=False)
restored = gpd.read_file(output, layer="maranhao")
assert data.geometry.iloc[0].equals_exact(restored.geometry.iloc[0], tolerance=0)
```

A regenerated GeoPackage may have different bytes and a different checksum due to creation metadata or GDAL versions. Verify geometry and attributes against the source. The workflow identifies the actual GeoPackage bytes used for each run and records their checksum.

Use the local `floresta audit` command described in the [reproduction guide](reproduction.md) to check the prepared boundary and configuration before acquiring raster data.
