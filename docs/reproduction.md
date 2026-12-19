# Reproducing the analyses

The archived results for [Santos et al. (2026)](https://doi.org/10.3390/earth7060210) are available in `outputs/ma-col11-5anos-v1/`. Researchers can start the intensity analysis from the included tables or reproduce the complete workflow from the spatial data.

## R and OpenLand

### Reproduce intensity analysis from the archived tables

The four archived CSV inputs read by [`r/gee2OpenLand.r`](../r/gee2OpenLand.r) are `multiStep_df_area.csv`, `multistep_contingency_results.csv`, `oneStep_contingency_results.csv` and `tb_legend.csv`. The fifth table, `coverage_diagnostics.csv`, describes the common valid support. This route requires R and the included CSVs, with no MapBiomas download or GEE authentication.

The recorded environment uses R 4.6.1 and OpenLand 1.0.5. Restore the packages from `renv.lock` by running the following command at the repository root.

```bash
Rscript --vanilla r/setup.R
```

The bootstrap uses a project-local library and cache. Package installation may require system compilers, including Fortran for igraph. Restart R at the repository root after restoration. Open `r/gee2OpenLand.r` in RStudio or VS Code and run its sections in sequence.

1. Set the run identifier, input directory, output directory and categories. The default run is `ma-col11-5anos-v1`, with FP as category `n` (gains) and FF as category `m` (losses).
2. Load the area and contingency tables and category legend.
3. Construct the OpenLand dataset, retaining the actual `QtPixel` counts.
4. Run `intensityAnalysis()`.
5. Generate interval, category and transition-level plots.
6. Generate evolution, net/gross change, chord and one-step/multistep Sankey diagrams.
7. Export the intensity data and session information.

The script saves PNGs throughout the plotting sections. To preserve the archived figures when using the default run identifier, execute Section 1 and then set a separate output directory before the plotting and export sections.

```r
output_dir <- file.path("outputs", "ma-col11-r-reproduction", "intensity")
```

The objects `areas`, `lulc_dataset`, `intensity`, `sankey_onestep` and `sankey_multistep` are available in the R session after the relevant sections. The [recorded session information](../outputs/ma-col11-5anos-v1/intensity/sessionInfo.txt) documents the archived environment.

### Visualizations and intensity CSVs

The script generates `intervalplot.png`, `category_gainplot.png`, `category_lossplot.png`, `transition_gainplot.png`, `transition_lossplot.png`, `evolution.png`, `netgrossplot.png`, `chordDiagram.png` and the two Sankey diagrams. The archived run contains these figures and the [one-step](../outputs/ma-col11-5anos-v1/intensity/sankey_onestep.html) and [multistep](../outputs/ma-col11-5anos-v1/intensity/sankey_multistep.html) interactive HTML files. Download or clone the files with their corresponding `_files` directories to open the HTML locally.

The `webshot2` package captures Sankey PNGs using an installed Chromium/Chrome browser. On Windows, the script also looks for Edge if Chrome is unavailable. To specify a browser explicitly, set `CHROMOTE_CHROME` in R before the capture. For example, the command below selects a browser on Windows.

```r
Sys.setenv(CHROMOTE_CHROME = "C:/path/to/browser.exe")
```

The commented `options(browser = "xdg-open")` example is for Linux sessions without an integrated Viewer. Screenshot settings `vwidth` and `vheight` control the layout and `zoom` controls the resolution.

The final section, **Export intensity data to CSV**, writes the five additional tables listed below.

| File | Contents |
| --- | --- |
| `intensity_interval.csv` | Interval-level data |
| `intensity_category_gain.csv` | Category-level gains |
| `intensity_category_loss.csv` | Category-level losses |
| `intensity_transition_gain.csv` | Transition gains into FP |
| `intensity_transition_loss.csv` | Transition losses from FF |

These CSVs are generated on demand. To export only the intensity data, run Sections 1–4, set the separate `output_dir` as above, run `dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)`, and execute the five `write.csv()` calls at the end of the script. Then execute the final `sessionInfo()` export. This procedure also works without a browser. Each export can be repeated to adjust the desired files in the selected output directory.

The R workflow follows the [OpenLand vignette](https://reginalexavier.github.io/OpenLand/articles/openland_vignette.html). It is a separate interactive step after Python. The command `source("r/gee2OpenLand.r")` executes the entire script, including exports to the default directory. Use the sections above to control where outputs are written.

## Complete geospatial workflow

### Python environment, boundary and configuration

Install [uv](https://docs.astral.sh/uv/) and Python 3.11 or later. Run the following commands from the repository root.

```bash
uv sync --locked
uv run floresta --help
```

Prepare the [IBGE 2025 boundary](study-area.md#reproducing-the-boundary-conversion) at `data/inputs/maranhao.gpkg`, layer `maranhao`. The boundary retains its SIRGAS 2000 CRS (EPSG:4674). Analytical reads transform the geometry to the product's native EPSG:4326 grid.

For GEE acquisition, configure a Google Cloud project with Earth Engine access. Create a local copy of the study configuration once.

```bash
cp -n config/estudo.toml config/estudo.local.toml
```

Edit `[earth_engine].project` in `config/estudo.local.toml` to contain your project ID. The local file is excluded from Git. If you use the optional `justfile` recipes, pass `config/estudo.local.toml` as the configuration argument (for example, `just gee-plan config/estudo.local.toml`).

The CLI and `python -m floresta_plantada` expose the same interface. Global options (`--config`, `--log-level`) precede the command. Command-specific options such as `--run-id` and `--json` follow it. TOML paths are relative to the TOML file, and explicit CLI paths are relative to the invocation directory. The declared GeoPackage layer is used directly.

In `[analysis]`, specify either `start/end/step` or an explicit `years = [1993, 2003, 2023]` list. The final year is always included (for example, a 1993–2025 series with a five-year step ends in 2023–2025). Acquisition downloads annual maps across the inclusive range in `[acquisition]`, independently of the selected analysis dates.

### Acquire and process the maps

Run the local audit first. Authentication, remote metadata inspection and acquisition use explicit commands.

```bash
uv run floresta --config config/estudo.local.toml audit
uv run floresta --config config/estudo.local.toml gee auth
uv run floresta --config config/estudo.local.toml gee plan
uv run floresta --config config/estudo.local.toml gee download
```

The audit checks the boundary, configuration and crosswalk locally. Cached-year listings are informational. The relevant file hashes are verified when inputs are consumed. The plan inspects asset metadata and checks band availability and the native north-up EPSG:4326 grid. The download command acquires the 31 annual maps in the study configuration.

Use a new run identifier, for example `ma-col11-reproduction-v1`, for the local processing steps below.

```bash
uv run floresta --config config/estudo.local.toml reclassify --run-id ma-col11-reproduction-v1
uv run floresta --config config/estudo.local.toml analyze --run-id ma-col11-reproduction-v1
uv run floresta --config config/estudo.local.toml results --run-id ma-col11-reproduction-v1 --verify
```

These commands run locally. The first stage produces reclassified maps, diagnostics and `common_mask.tif` in `data/processed/<run-id>/`. The second consumes this completed preparation and writes tables in `outputs/<run-id>/tables/`, recording `COMPLETE` in the operational manifest after successful checks. The third reads the completed manifest and verifies table checksums.

Afterwards, follow the [R workflow](#r-and-openland) with the new `run_id`. The CLI requires a new identifier when configuration, inputs or Python implementation change. Once completed, the output tables are protected against overwrite. An interrupted local stage can resume before publication with the same inputs and implementation. Local window-level processing does not maintain checkpoints.

### Acquisition and recovery details

The acquisition uses Geedim 2's `.gd` accessor to write each native-grid annual band directly to a GeoTIFF. Raw files cover the state bounding rectangle aligned to the source grid. The state mask is applied locally to the derived products. Original classes are retained, with source masks represented as NoData 255.

The raw cache in `data/raw/<dataset-id>/` is identified by the source and the GeoPackage checksum and layer. Additional years may use the same cache. A changed boundary file checksum creates a new cache identity. The cache is independent of the analysis interval and crosswalk.

The study configuration uses eight concurrent requests and blocks of up to 8 MB (library configuration defaults are two requests and 4 MB). The CLI downloads one year at a time. Transient failures receive up to three attempts, with delays of 5 and 10 seconds. Authentication, permission, band or grid errors require correction. Downloads are written directly to disk through Geedim.

Temporary TIFFs are promoted after grid, dimensions, band, type, full readability and hash checks. The manifest records each completed year. Repeating acquisition verifies completed year hashes and restarts incomplete years. In case of corruption of a completed annual file, investigate the original before proceeding.

A `.lock` prevents concurrent writes to the same destination. If a process terminates abruptly, confirm that it has exited before removing the lock. Files already published without a completed manifest require investigation.

## Tables, metadata and verification

Each successful Python run writes the following CSVs in `outputs/<run-id>/tables/`.

| File | Columns |
| --- | --- |
| `multiStep_df_area.csv` | `class,area_km2,band_name,QtPixel` |
| `multistep_contingency_results.csv` | `from,to,area_km2,yearFrom,yearTo,interval,QtPixel` |
| `oneStep_contingency_results.csv` | Same schema as multistep |
| `tb_legend.csv` | `categoryValue,categoryName,longName,color` (new runs) |
| `coverage_diagnostics.csv` | `year,reason,QtPixel,area_km2` |

The archived legend includes `categoryValue,categoryName,color`. For such tables, the R script supplies the long names from the current crosswalk, verifying the analytical category abbreviations. New runs export `longName` directly.

The CSVs use UTF-8 encoding, comma delimiters and decimal points. `QtPixel` is the actual integer pixel count. Area values retain floating-point precision. For the seven selected dates and eight categories, there are 56 area rows, 384 multistep rows and 64 onestep rows, including persistence and zero-area combinations.

Coverage diagnostics contain `state` (rasterized area), `source_mask`, `zero`, `unobserved`, `other_excluded`, `valid`, `common_valid`, `excluded_union` and `valid_excluded_by_other_years`. The initial exclusion causes are disjoint for each date. The `excluded_union` is the joint exclusion across the selected dates. Yearly exclusions can overlap. Several rows represent intersecting or derived masks.

### Archived results

The [portable provenance record](../outputs/ma-col11-5anos-v1/provenance.json) records the original raster-processing environment, source, grid, boundary, crosswalk and SHA-256 checksums of the archived tables. Paths in its inventory are relative to the run directory. The manifest is an archival description of the tables extracted from the original completed run, and operational manifests remain local.

From the repository root, verify the archived CSVs in a Python session using the installed library.

```python
from pathlib import Path
from floresta_plantada.provenance import read_json, verify_inventory

run = Path("outputs/ma-col11-5anos-v1")
record = read_json(run / "provenance.json")
verify_inventory({str(run / name): item for name, item in record["inventory"].items()})
```

The command `floresta results --verify` is used for newly computed local runs with an operational manifest. The archive can be inspected independently using the provenance record and included CSVs. The complete spatial reproduction requires the boundary and raster inputs.

Historical Collection 9 tables under `data/output/tables/` belong to the earlier buffered study design. Use the Collection 11 archive for the article's analyses.

## Notebooks and logs

Install exploration dependencies and open JupyterLab with the following commands.

```bash
uv sync --locked --group exploration
uv run jupyter lab notebooks/
```

- `02_eda_transicoes.ipynb` verifies and explores the archived tables in a fresh clone by default. It can also use a completed local run with an operational manifest when `RUN_ID` is changed.
- `01_conferencia_dominio.ipynb` checks the domain and common mask of a complete local raster run. Set `RUN_ID` to that completed run and provide the boundary and processed raster files.

The notebooks read prepared inputs and tables, and display raster previews or plots. The long processing operations use the CLI.

Each command creates a unique log in `logs/`, except help and version requests. Logs, Geedim progress and errors are sent to stderr, and results to stdout. `--json` preserves numerical values. Exit codes are 0 (success), 2 (invalid input), 1 (operational failure) and 130 (interruption).

## Local validation

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
Rscript --vanilla -e 'invisible(parse(file="r/gee2OpenLand.r")); invisible(parse(file="r/setup.R"))'
```

The standard test suite uses local/synthetic inputs. Optional historical checks require locally available legacy materials (`FLORESTA_CHECK_LOCAL_HISTORY=1 uv run pytest -m local -q`).

The GEE smoke test is opt-in and requires configured credentials. To explicitly test two annual maps over approximately 1 km², run the command below.

```bash
FLORESTA_REMOTE_CONFIG=config/estudo.local.toml FLORESTA_RUN_REMOTE=1 uv run pytest -m remote -q
```

This test uses a temporary directory and the small area specified in the test.
