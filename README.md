# Land-use and land-cover change and forest plantation expansion in Maranhão, Brazil (1993–2023)

This repository accompanies the land-use and land-cover (LULC) component of Santos et al. (2026). It provides the geospatial workflow used to acquire MapBiomas data, calculate land-cover areas and transition matrices, and perform intensity analysis and visualization with the R package [OpenLand](https://reginalexavier.github.io/OpenLand/).

**Associated publication**

Santos, T. C. dos, et al. (2026). Forest Plantation Expansion and Scenario-Based Estimates of Soil Organic Carbon Change in Maranhão, Brazil. *Earth*, 7(6), 210. [https://doi.org/10.3390/earth7060210](https://doi.org/10.3390/earth7060210).

The repository supports Sections 2.2, 2.3 and 3.1 of the article. The soil organic carbon sampling and modelling component is covered in the article.

## Study area and data

| Parameter | Published analysis |
| --- | --- |
| Spatial extent | Entire state of Maranhão, Brazil (IBGE 2025 boundary) |
| Land-cover source | MapBiomas Brazil, Collection 11 v3, 30 m |
| Acquisition period | Annual maps, 1993–2023 (31 years) |
| Analysis dates | 1993, 1998, 2003, 2008, 2013, 2018 and 2023 |
| Land-cover categories | Eight aggregated categories |
| Spatial support | Pixel centres within the state, valid classifications on all seven selected dates |
| Area | 329,648.47 km² of common valid support, calculated on the WGS84 ellipsoid |

The [methodology](docs/methodology.md) details the classification crosswalk, area calculations, transition matrices and interpretation of intensity analysis. The [study area guide](docs/study-area.md) records the boundary source and conversion.

## Results

The archived run [`ma-col11-5anos-v1`](outputs/ma-col11-5anos-v1/) contains the [five input tables](outputs/ma-col11-5anos-v1/tables/), [visualizations](outputs/ma-col11-5anos-v1/intensity/) and [provenance record](outputs/ma-col11-5anos-v1/provenance.json). The JSON record links the tables to the original raster-processing commit and records their SHA-256 checksums.

![Interval-level intensity analysis of mapped land-cover change in Maranhão, 1993–2023](outputs/ma-col11-5anos-v1/intensity/intervalplot.png)

*Interval-level intensity analysis corresponding to Figure 2 of the article.*

### Correspondence with the publication

The figure files below are the individual outputs used for the analyses represented in the article. The journal layout may combine or resize panels.

| Article | Repository output |
| --- | --- |
| Figure 2 – interval-level intensity | [Interval plot](outputs/ma-col11-5anos-v1/intensity/intervalplot.png) |
| Figure 3 – category-level intensity | [Gains](outputs/ma-col11-5anos-v1/intensity/category_gainplot.png), [losses](outputs/ma-col11-5anos-v1/intensity/category_lossplot.png) |
| Figure 4 – gross and net change | [Net and gross change plot](outputs/ma-col11-5anos-v1/intensity/netgrossplot.png) |
| Figure 5 – transition-level intensity | [FP gains](outputs/ma-col11-5anos-v1/intensity/transition_gainplot.png), [FF losses](outputs/ma-col11-5anos-v1/intensity/transition_lossplot.png) |
| Figure 6 – five-year mapped flows | [Multistep Sankey diagram](outputs/ma-col11-5anos-v1/intensity/sankey_multistep.png) |
| Tables S1–S6 – consecutive-date matrices | [Multistep contingency table](outputs/ma-col11-5anos-v1/tables/multistep_contingency_results.csv) |
| Table S7 – 1993–2023 matrix | [Onestep contingency table](outputs/ma-col11-5anos-v1/tables/oneStep_contingency_results.csv) |
| Table S8 – forest plantation gain summary | Derived from the two contingency tables, following the [methodology](docs/methodology.md#forest-plantation-gains) |

Additional outputs include the [interactive Sankey diagrams](docs/reproduction.md#r-and-openland), class-area series, coverage diagnostics, chord diagram and land-cover evolution plot. The published interval-level uniform annual change rate is 1.71%. Table S8 presents the direct 1993–2023 comparison and the sum of gross gains across the six five-year intervals, each with its own denominator.

## Reproducing the analysis

### Intensity analysis from the archived tables

The quickest route uses the included CSVs and R. The recorded analysis environment is R 4.6.1 with OpenLand 1.0.5. See [session information](outputs/ma-col11-5anos-v1/intensity/sessionInfo.txt).

Restore the R packages from the repository root.

```bash
Rscript --vanilla r/setup.R
```

Restart R at the repository root and open [`r/gee2OpenLand.r`](r/gee2OpenLand.r) in RStudio or VS Code. Run the sections in order with the default `run_id`. Before exporting, set `output_dir` to a new directory to preserve the archived figures. The script also includes a section to export the five intensity tables as CSV files. See the [R guide](docs/reproduction.md#r-and-openland) for details and browser requirements for Sankey screenshots.

### Complete geospatial workflow

**Requirements**

Python 3.11 or later, [uv](https://docs.astral.sh/uv/), a Google Earth Engine (GEE) account and project for data acquisition, and R for intensity analysis.

The workflow downloads annual GeoTIFFs from GEE using Geedim, reclassifies selected dates locally, calculates common valid support, areas and contingency tables, and passes the results to R/OpenLand.

```bash
uv sync --locked
uv run floresta --help
```

Prepare the [IBGE boundary GeoPackage](docs/study-area.md#reproducing-the-boundary-conversion), configure your GEE project and follow the [complete reproduction guide](docs/reproduction.md#complete-geospatial-workflow). Use a fresh run identifier for new analyses.

The [exploratory notebooks](notebooks/) provide domain checks and visualization. The transition notebook works directly with the archived tables.

## Repository structure

| Path | Contents |
| --- | --- |
| `src/floresta_plantada/` | Python library and CLI for acquisition, reclassification and transitions |
| `config/` | Study configuration, original MapBiomas legend and analytical crosswalk |
| `r/` | R environment setup and interactive OpenLand analysis |
| `notebooks/` | Domain verification and exploratory visualization |
| `outputs/ma-col11-5anos-v1/` | Archived statewide results and provenance |
| `docs/` | Methodology, study area and reproduction guides |
| `tests/` | Local validation and opt-in Earth Engine smoke test |
| `python/`, `data/output/` | Historical Collection 9 workflow and reference results |

Raw rasters, the local boundary GeoPackage, processed rasters and operational manifests are kept locally. See [reproduction](docs/reproduction.md) for their preparation and locations.

## Citation and license

Please cite the [associated article](https://doi.org/10.3390/earth7060210) when using this workflow or its results. Citation metadata is available in [CITATION.cff](CITATION.cff).

The repository code and documentation are distributed under the [MIT License](LICENSE). The underlying land-cover maps are provided by [MapBiomas Brazil](https://brasil.mapbiomas.org/) and the administrative boundary by [IBGE](https://www.ibge.gov.br/). Cite these original data providers and the [OpenLand package](https://reginalexavier.github.io/OpenLand/) when appropriate.
