# Methodology

The workflow supports the land-use and land-cover (LULC) and intensity analyses reported in Sections 2.2, 2.3 and 3.1 of [Santos et al. (2026)](https://doi.org/10.3390/earth7060210). The archived statewide analysis uses seven observations from 1993 to 2023. The [provenance record](../outputs/ma-col11-5anos-v1/provenance.json) identifies the completed run.

## Data source and spatial extent

The source is [MapBiomas Brazil Collection 11 v3, 30 m land cover](https://brasil.mapbiomas.org/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/), with annual bands named `classification_YYYY`. The study covers the entire state of Maranhão, defined by the declared layer of the [IBGE 2025 boundary GeoPackage](study-area.md). The geometry union preserves holes and islands. This fixed administrative extent covers parts of the Amazon and Cerrado biomes.

The analytical mask includes pixels whose centres fall within the state (`all_touched=False`). Included boundary-crossing pixels contribute their full cell area. Rasterized state area may consequently differ from the official vector area.

The acquisition covers 31 annual maps (1993–2023). The published analysis selects 1993, 1998, 2003, 2008, 2013, 2018 and 2023, forming six consecutive five-year comparisons and one direct endpoint comparison.

## Categories and missing observations

The repository includes the [official MapBiomas legend](../config/legend_col11.csv), with its [source URL, retrieval date and checksum](../config/legend_col11.source.json). The [crosswalk](../config/crosswalk_col11.csv) covers all 33 official classes, plus explicit rules for missing or legacy codes 0 and 27. Original MapBiomas names are retained in Portuguese.

| Analytical code | Abbreviation | Category | Original MapBiomas codes |
| --- | --- | --- | --- |
| 1 | FF | Forest | 3, 4, 5, 6, 7, 49 |
| 2 | HSV | Herbaceous and shrubby vegetation | 11, 12, 29, 32, 50, 77, 84 |
| 3 | PA | Pasture | 15 |
| 4 | AG | Agriculture | 20, 35, 39, 40, 41, 46, 47, 48, 62 |
| 5 | FP | Forest plantation | 9 |
| 6 | Mosaic | Mosaic of uses | 21 |
| 7 | NVA | Non-vegetated area | 23, 24, 25, 30, 75, 91 |
| 8 | Water | Water | 31, 33 |

FF includes savanna formations, mangroves, flooded forests and wooded sandbank vegetation, in addition to forest formations. Rocky outcrops remain in HSV, and aquaculture is grouped with Water, following the study's categorization. This analytical grouping has its own classification scheme, independent of the carbon sampling strata.

NoData 255 represents the source mask or the area outside the state. Codes 0 and 27 are excluded without imputation and recorded in coverage diagnostics. Valid values without a crosswalk rule raise an error before results are written.

Each comparison uses the intersection of the rasterized state extent with valid observations on all seven selected dates. Missing observations in unselected annual maps have no effect on that common mask. Changes to the selected dates can change the analytical support, so compare the coverage diagnostics when evaluating alternative time series. A fixed common mask controls variation in spatial support across intervals. Selection bias due to observation availability remains possible.

The published support comprises 370,357,125 valid pixels, corresponding to 329,648.47418969247 km².

## Areas and transition matrices

Areas are calculated on the WGS84 ellipsoid from the four corners of native raster cells, using a common area weight for each raster row. Weights are converted from m² to km², retaining the native geographic grid and full floating-point precision. Integer pixel counts and weighted areas are recorded independently.

Each valid pixel contributes exactly once to a from–to matrix for each pair of dates. The matrices include persistence on the diagonal and zero-area combinations. Multistep matrices compare consecutive selected dates. The onestep matrix compares the first and last maps directly. The checks require exact agreement of pixel counts and area tolerances of `atol=1e-6 km²` and `rtol=1e-10`. The workflow verifies spatial support, marginal totals and per-date areas before writing results.

Five-year comparisons identify mapped endpoint transitions. Intermediate land uses and direct on-the-ground conversion pathways remain unknown. Annual trajectories or persistence studies would require additional analytical rules.

## Intensity analysis

The R script uses OpenLand's `intensityAnalysis()` and the contingency tables generated in Python. The three hierarchical levels compare observed change with hypothetical uniform rates.

- **Interval** measures the intensity of overall landscape change over each interval.
- **Category** assesses gains and losses of each category within each interval.
- **Transition** assesses gains into forest plantation (FP, category `n`) and losses from forest (FF, category `m`) within each interval.

The uniform references are descriptive. Interpretations of intensity should distinguish relative rates from absolute areas, and treat statistical significance, causality and independent classification accuracy assessment as separate research questions.

### Forest plantation gains

Table S8 of the article summarizes gross mapped gains into FP. For each comparison, sum the transition areas whose destination is FP (analytical code 5) and whose origin is any other category. Divide the contribution of a given origin by that gross gain to obtain its percentage.

The direct 1993–2023 matrix yields 1,691.03 km² in gross mapped FP gains, of which 1,273.73 km² (75.32%) were classified as FF in 1993. Summing the six consecutive five-year comparisons yields 1,850.79 km², of which 1,139.90 km² (61.59%) originated in FF at the start of the respective intervals. A location can contribute to more than one five-year comparison.

The [multistep](../outputs/ma-col11-5anos-v1/tables/multistep_contingency_results.csv) and [onestep](../outputs/ma-col11-5anos-v1/tables/oneStep_contingency_results.csv) tables provide the inputs to these calculations.

## Historical reference

The notebooks in `python/notebook/`, helper `python/gee_utils.py` and reference products in `data/output/` belong to the earlier Collection 9 analysis, with decadal endpoints and a domain conditioned on 2023 plantations and buffers. They retain their original conventions. Differences between the historical and statewide designs can reflect the collection, spatial domain, selected dates, treatment of missing observations, grid and area convention. Synthetic tests verify implementation rules. Scientific comparisons between designs would require a dedicated analysis.
