# https://reginalexavier.github.io/OpenLand/articles/openland_vignette.html
library(tidyverse)
library(OpenLand)
library(here)

readr::read_csv("data/output/tables/multiStep_df_area.csv") %>%
split(.$band_name)

# transformando os dados do gee para o formato OpenLand
lulc_Multistep  <- readr::read_csv("data/output/tables/multistep_contingency_results.csv") |>
  mutate(Period = paste(yearFrom, yearTo, sep = "-"),
  QtPixel = NA_integer_) |>
  select(Period, From = from, To = to,
        km2 = area_km2, QtPixel, Interval = interval,
        yearFrom, yearTo)

lulc_Onestep  <- readr::read_csv("data/output/tables/oneStep_contingency_results.csv") |>
  mutate(Period = paste(yearFrom, yearTo, sep = "-"),
  QtPixel = NA_integer_) |>
  select(Period, From = from, To = to,
        km2 = area_km2, QtPixel, Interval = interval,
        yearFrom, yearTo)



totalArea <- lulc_Multistep %>% group_by(Period) %>%
  summarise(area_km2 = sum(km2),
            QtPixel = sum(QtPixel))

totalInterval <- last(lulc_Multistep$yearTo) - first(lulc_Multistep$yearFrom)


tb_legend <- tibble(categoryValue = c(1, 2, 3,
                                      4, 5, 6,
                                      7, 8, 9),
                    categoryName = factor(c("FF", "HSV",
                                            "PA", "AG", "FP", "Mosaic",
                                            "NVA", "Water", "NOb"),
                                     levels = c("FF", "HSV",
                                            "PA", "AG", "FP", "Mosaic",
                                            "NVA", "Water", "NOb")),
                    color = c("#1f8d49", "#d6bc74", "#edde8e",
                    "#E974ED", "#7a5900", "#ffefc3", "#d4271e", "#2532e4", "#ffffff"),
                    longNames = c("Forest", "Herbaceous and Shrubby Vegetation",
                    "Pasture", "Agriculture", "Forest Plantation", "Mosaic of Uses",
                    "Non vegetated area", "Water", "Not Observed")
)


tb_legend |> select(1,2,4)



# Criando a saida parecida com o OpenLand, que é uma lista de objetos
# o resultado é equivalente a OpenLand::contingencyTable(), só que feito no gee e formatado aqui
# Aqui segue o fluxo do vingnete do OpenLand
# https://reginalexavier.github.io/OpenLand/articles/openland_vignette.html
# e o exemplo do OpenLand::intensityAnalysis()
MA_1993_2023 <- list(lulc_Multistep = lulc_Multistep,
                         lulc_Onestep = lulc_Onestep,
                         tb_legend = tb_legend[, 1:3], # deixando de fora a coluna longNames
                         totalArea = totalArea[1,c(2,3)],
                         totalInterval = totalInterval
                         )

# como escolher as classes n e m?
# Geralmente, n é uma categoria de destino que experimentou ganhos relevantes
# e m uma categoria com perdas importantes
# aqui o foco é analisar a Floresta Plantada (FP) e Floresta (FF)
intensityAnalysisMA <- OpenLand::intensityAnalysis(dataset = MA_1993_2023,
                            category_n = "FP", # Floresta Plantada
                            category_m = "FF") # Floresta Nativa

# objetos criados
names(intensityAnalysisMA)


# Interval Level

plot(intensityAnalysisMA$interval_lvl,
     labels = c(leftlabel = "Interval Change Area (%)",
                rightlabel = "Annual Change Area (%)"),
     marginplot = c(-8, 0), labs = c("Changes", "Uniform Rate"),
     leg_curv = c(x = 2/10, y = 3/10))


# Category Level
## Gain Area
plot(intensityAnalysisMA$category_lvlGain,
     labels = c(leftlabel = bquote("Gain Area (" ~ km^2 ~ ")"),
                rightlabel = "Intensity Gain (%)"),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 5/10, y = 5/10))


## Loss Area
plot(intensityAnalysisMA$category_lvlLoss,
     labels = c(leftlabel = bquote("Loss Area (" ~ km^2 ~ ")"),
                rightlabel = "Loss Intensity (%)"),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 5/10, y = 5/10))

# Transition Level
## Gain of the n category

plot(intensityAnalysisMA$transition_lvlGain_n,
     labels = c(leftlabel = bquote("Gain of PF (" ~ km^2 ~ ")"),
                rightlabel = "Intensity Gain of PF (%)"),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 1/10, y = 1/10))

## Loss of the m category
plot(intensityAnalysisMA$transition_lvlLoss_m,
     labels = c(leftlabel = bquote("Loss of FF (" ~ km^2 ~ ")"),
                rightlabel = "Intensity Loss of FF (%)"),
     marginplot = c(.3, .3), labs = c("Categories", "Uniform Rate"),
     leg_curv = c(x = 1/10, y = 5/10))



# Miscellaneous visualization tools
## Net and Gross gain and loss


netgrossplot(dataset = MA_1993_2023$lulc_Multistep,
             legendtable = MA_1993_2023$tb_legend,
             xlab = "LUC Category",
             ylab = bquote("Area (" ~ km^2 ~ ")"),
             changesLabel = c(GC = "Gross changes", NG = "Net Gain", NL = "Net Loss"),
             color = c(GC = "gray70", NG = "#006400", NL = "#EE2C2C")
             )



# Chord Diagram OneStep (1993-2023)
chordDiagramLand(dataset = MA_1993_2023$lulc_Onestep,
                 legendtable = MA_1993_2023$tb_legend)

# Sankey One Step (1993-2023)
sankeyLand(dataset = MA_1993_2023$lulc_Onestep,
           legendtable = MA_1993_2023$tb_legend)

# Sankey Multi Step
sankeyLand(dataset = MA_1993_2023$lulc_Multistep,
           legendtable = MA_1993_2023$tb_legend)

# Evolution bar plot
barplotLand(dataset = MA_1993_2023$lulc_Multistep,
          legendtable = MA_1993_2023$tb_legend,
          xlab = "Year",
          ylab = bquote("Area (" ~ km^2~ ")"),
          area_km2 = TRUE)

# Como exportar os plots
# segue abaixo o exemplo do barplot
# exemplos com evolution barplot, netgrossplot
# é possível fazer o mesmo com os outros plots, como interval_lvl, category_lvlLoss,
# transition_lvlGain_n, transition_lvlLoss_m, etc.
# Os Sankey, por serem interativos, não são exportáveis como imagens porém
# podem ser ampliadas e clipadas pela tela do navegador

# --- evolution barplot
ratio <- 2 # ajustando o tamanho do gráfico
png(here("data", "output", "plot", "evolution.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 12,
    res = 400)
par(mar = c(0, 0, 0, 0))

barplotLand(dataset = MA_1993_2023$lulc_Multistep,
          legendtable = MA_1993_2023$tb_legend,
          xlab = "Year",
          ylab = bquote("Area (" ~ km^2~ ")"),
          area_km2 = TRUE)

dev.off()

# --- netgrossplot
ratio <- 1.5
png(here("data", "output", "plot", "netgrossplot.png"),
    width = (1600 * ratio), height = (2000 * ratio), units = "px", pointsize = 12,
    res = 400)
par(mar = c(0, 0, 0, 0))

netgrossplot(dataset = MA_1993_2023$lulc_Multistep,
             legendtable = MA_1993_2023$tb_legend,
             xlab = "LUC Category",
             ylab = bquote("Area (" ~ km^2 ~ ")"),
             changesLabel = c(GC = "Gross changes", NG = "Net Gain", NL = "Net Loss"),
             color = c(GC = "gray70", NG = "#006400", NL = "#EE2C2C")
             )

dev.off()



# --- chordDiagram
ratio <- 2
png(here("data", "output", "plot", "chordDiagram.png"),
    width = (2000 * ratio), height = (1600 * ratio), units = "px", pointsize = 12,
    res = 400)
par(mar = c(0, 0, 0, 0))

chordDiagramLand(dataset = MA_1993_2023$lulc_Onestep,
                 legendtable = MA_1993_2023$tb_legend)

dev.off()
