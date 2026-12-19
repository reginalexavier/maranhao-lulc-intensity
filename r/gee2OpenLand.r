# Interactive analysis: run sections in order from the repository root.
# Reference: https://reginalexavier.github.io/OpenLand/articles/openland_vignette.html
# The input CSVs have been checked by the Python workflow.

# 1. Configuration ----
library(OpenLand)
library(dplyr)

run_id <- "ma-col11-5anos-v1"  # Set the run to be analysed.
input_dir <- file.path("outputs", run_id, "tables")
output_dir <- file.path("outputs", run_id, "intensity")
category_n <- "FP"  # Category of interest for gains.
category_m <- "FF"  # Category of interest for losses.

# 2. Load CSVs and the legend ----
areas <- read.csv(file.path(input_dir, "multiStep_df_area.csv"))
multistep <- read.csv(file.path(input_dir, "multistep_contingency_results.csv"))
onestep <- read.csv(file.path(input_dir, "oneStep_contingency_results.csv"))
tb_legend <- read.csv(file.path(input_dir, "tb_legend.csv"))
tb_legend$categoryName <- factor(tb_legend$categoryName, levels = tb_legend$categoryName)

# Supply long category names for archived legends in memory.
if (!"longName" %in% names(tb_legend)) {
  crosswalk <- read.csv("config/crosswalk_col11.csv")
  legend_names <- unique(crosswalk[crosswalk$treatment == "include",
                                 c("target_class", "target_name", "target_long_name")])
  if (anyDuplicated(legend_names$target_class)) {
    stop("Crosswalk com nomes conflitantes para o mesmo grupo.")
  }
  legend_index <- match(tb_legend$categoryValue, legend_names$target_class)
  if (anyNA(legend_index) ||
      any(as.character(tb_legend$categoryName) != legend_names$target_name[legend_index])) {
    stop("A legenda da execução não corresponde aos grupos do crosswalk atual.")
  }
  tb_legend$longName <- legend_names$target_long_name[legend_index]
}

# 3. Build the OpenLand dataset ----
# QtPixel retains the actual counts from the CSVs.
lulc_Multistep <- multistep |>
  mutate(Period = paste(yearFrom, yearTo, sep = "-")) |>
  select(Period, From = from, To = to, km2 = area_km2,
         QtPixel, Interval = interval, yearFrom, yearTo)

# Check whether area and pixel counts sum to the period totals.
# 329648.5 km2
lulc_Multistep |>
  group_by(Period) |>
  summarise(km2 = sum(km2), QtPixel = sum(QtPixel), .groups = "drop")

lulc_Onestep <- onestep |>
  mutate(Period = paste(yearFrom, yearTo, sep = "-")) |>
  select(Period, From = from, To = to, km2 = area_km2,
         QtPixel, Interval = interval, yearFrom, yearTo)

# Check whether area and pixel counts sum to the period totals.
# 329648.5 km2
lulc_Onestep |>
  group_by(Period) |>
  summarise(km2 = sum(km2), QtPixel = sum(QtPixel), .groups = "drop")

years <- sort(unique(c(lulc_Multistep$yearFrom, lulc_Multistep$yearTo)))
totalArea <- areas |>
  filter(band_name == paste0("classification_", min(years))) |>
  summarise(area_km2 = sum(area_km2), QtPixel = sum(QtPixel))
totalInterval <- max(years) - min(years)

lulc_dataset <- list(
  lulc_Multistep = lulc_Multistep,
  lulc_Onestep = lulc_Onestep,
  tb_legend = tb_legend,
  totalArea = totalArea,
  totalInterval = totalInterval
)

# 4. Intensity analysis ----
intensity <- intensityAnalysis(
  dataset = lulc_dataset, category_n = category_n, category_m = category_m,
  area_km2 = TRUE
)
names(intensity)

# 5. Intensity analysis plots ----
# Adjust and rerun individual plot calls as needed.
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

# Interval level -----
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "intervalplot.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

plot(intensity$interval_lvl,
     labels = c(leftlabel = "Interval Change Area (%)",
                rightlabel = "Annual Change Area (%)"),
     marginplot = c(-8, 0), labs = c("Changes", "Uniform Rate"),
     leg_curv = c(x = 0.5/10, y = 2/10))

dev.off()

# Category level: gains -----
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "category_gainplot.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

plot(intensity$category_lvlGain,
     labels = c(leftlabel = bquote("Gain Area (" ~ km^2 ~ ")"),
                rightlabel = "Intensity Gain (%)"),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 10/10, y = 5/10))

dev.off()

# Category level: losses -----
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "category_lossplot.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

plot(intensity$category_lvlLoss,
     labels = c(leftlabel = bquote("Loss Area (" ~ km^2 ~ ")"),
                rightlabel = "Loss Intensity (%)"),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 5/10, y = 5/10))

dev.off()

# Transition level: gains of category n -------
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "transition_gainplot.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

plot(intensity$transition_lvlGain_n,
     labels = c(leftlabel = bquote("Gain of" ~ .(category_n) ~ "(" ~ km^2 ~ ")"),
                rightlabel = paste("Intensity Gain of", category_n, "(%)")),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 1/10, y = 3/10))

dev.off()

# Transition level: losses of category m ------
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "transition_lossplot.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

plot(intensity$transition_lvlLoss_m,
     labels = c(leftlabel = bquote("Loss of" ~ .(category_m) ~ "(" ~ km^2 ~ ")"),
                rightlabel = paste("Intensity Loss of", category_m, "(%)")),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 25/10, y = 20/10))

dev.off()

# 6. Additional visualizations ----
# evolution plot ----
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "evolution.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

barplotLand(
  dataset = lulc_Multistep, legendtable = tb_legend,
  xlab = "Year", ylab = bquote("Area (" ~ km^2 ~ ")"), area_km2 = TRUE
) +
  ggplot2::scale_y_continuous(
    labels = scales::label_number(scale = 1e-3, accuracy = 1)
  ) +
  ggplot2::labs(y = expression(Area~(10^3~km^2)))

dev.off()


# netgrossplot ---
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "netgrossplot.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 25,
    res = 400)
par(mar = c(0, 0, 0, 0))

netgrossplot(
  # OpenLand 1.0.5 selects columns by position; longName would shift To.
  dataset = lulc_Multistep,
  legendtable = select(tb_legend, categoryValue, categoryName, color),
  xlab = "LUC Category", ylab = bquote("Area (" ~ km^2 ~ ")"),
  changesLabel = c(GC = "Gross changes", NG = "Net Gain", NL = "Net Loss"),
  color = c(GC = "gray70", NG = "#006400", NL = "#EE2C2C")
) +
  ggplot2::scale_y_continuous(
    labels = scales::label_number(scale = 1e-3, accuracy = 1)
  ) +
  ggplot2::labs(y = expression(Area~(10^3~km^2)))

dev.off()

# chordDiagramLand -----------------
ratio <- 1.5 # adjust plot size
png(file.path(output_dir, "chordDiagram.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 12,
    res = 400)
par(mar = c(0, 0, 0, 0))

chordDiagramLand(dataset = lulc_Onestep, legendtable = tb_legend)

dev.off()

# Display these objects in the RStudio/VS Code Viewer.
# In an R terminal without a Viewer, if getOption("browser") returns "", run:
# options(browser = "xdg-open")  # Linux: open in the default system browser.

sankey_onestep <- sankeyLand(dataset = lulc_Onestep, legendtable = tb_legend)
sankey_onestep
sankey_multistep <- sankeyLand(dataset = lulc_Multistep, legendtable = tb_legend)
sankey_multistep

# Sankey diagrams: retain interactive HTML and capture PNGs using Chromium/Chrome.
# vwidth/vheight control layout; zoom controls screenshot resolution.
# On Windows, use the installed Edge browser if Chrome is unavailable.
# An explicit CHROMOTE_CHROME setting takes priority.
if (.Platform$OS.type == "windows" &&
    !nzchar(Sys.getenv("CHROMOTE_CHROME")) &&
    is.null(suppressWarnings(chromote::find_chrome()))) {
  edge_paths <- file.path(
    Sys.getenv(c("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")),
    "Microsoft", "Edge", "Application", "msedge.exe"
  )
  edge_paths <- edge_paths[file.exists(edge_paths)]
  if (length(edge_paths) > 0L) {
    Sys.setenv(CHROMOTE_CHROME = edge_paths[[1L]])
  } else {
    stop("Navegador não encontrado. Defina CHROMOTE_CHROME com o caminho de Chrome/Chromium/Edge.")
  }
}
html_onestep <- file.path(output_dir, "sankey_onestep.html")
htmlwidgets::saveWidget(sankey_onestep, file = html_onestep, selfcontained = FALSE)
webshot2::webshot(
  url = normalizePath(html_onestep),
  file = file.path(output_dir, "sankey_onestep.png"),
  vwidth = 1600, vheight = 900, zoom = 2, delay = 1
)

html_multistep <- file.path(output_dir, "sankey_multistep.html")
htmlwidgets::saveWidget(sankey_multistep, file = html_multistep, selfcontained = FALSE)
webshot2::webshot(
  url = normalizePath(html_multistep),
  file = file.path(output_dir, "sankey_multistep.png"),
  vwidth = 1600, vheight = 900, zoom = 2, delay = 1
)

# Export intensity data to CSV ----
write.csv(intensity$interval_lvl@intervalData, file.path(output_dir, "intensity_interval.csv"), row.names = FALSE)
write.csv(intensity$category_lvlGain@categoryData, file.path(output_dir, "intensity_category_gain.csv"), row.names = FALSE)
write.csv(intensity$category_lvlLoss@categoryData, file.path(output_dir, "intensity_category_loss.csv"), row.names = FALSE)
write.csv(intensity$transition_lvlGain_n@transitionData, file.path(output_dir, "intensity_transition_gain.csv"), row.names = FALSE)
write.csv(intensity$transition_lvlLoss_m@transitionData, file.path(output_dir, "intensity_transition_loss.csv"), row.names = FALSE)

# Save session information for reproducibility
writeLines(capture.output(sessionInfo()), file.path(output_dir, "sessionInfo.txt"))
