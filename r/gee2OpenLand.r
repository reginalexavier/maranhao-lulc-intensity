# https://reginalexavier.github.io/OpenLand/articles/openland_vignette.html
library(tidyverse)
library(OpenLand)

readr::read_csv("data/output/tables/final_df_area_all.csv") %>%
split(.$band_name)

# transformando os dados do gee para o formato OpenLand

lulc_Multistep  <- readr::read_csv("data/output/tables/contingency_results.csv") |>
  mutate(Period = paste(yearFrom, yearTo, sep = "-"),
  QtPixel = NA_integer_) |>
  select(Period, From = from, To = to,
        km2 = area_km2, QtPixel, Interval = interval,
        yearFrom, yearTo)

lulc_Onestep  <- readr::read_csv("data/output/tables/one_step_ct.csv") |>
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
MA_1993_2023 <- list(lulc_Multistep = lulc_Multistep,
                         lulc_Onestep = lulc_Onestep,
                         tb_legend = tb_legend[, 1:3], # deixando de fora a coluna longNames
                         totalArea = totalArea[1,c(2,3)],
                         totalInterval = totalInterval
                         )

# my_test <- OpenLand::intensityAnalysis(dataset = MA_1993_2023,
#                             category_n = "YY",
#                             category_m = "XX")
# referencia: https://reginalexavier.github.io/OpenLand/articles/openland_vignette.html

# Chord Diagram (OneStep)
chordDiagramLand(dataset = MA_1993_2023$lulc_Onestep,
                 legendtable = MA_1993_2023$tb_legend)

# Sankey One Step
sankeyLand(dataset = MA_1993_2023$lulc_Onestep,
           legendtable = MA_1993_2023$tb_legend)

# Sankey Multi Step
sankeyLand(dataset = MA_1993_2023$lulc_Multistep,
           legendtable = MA_1993_2023$tb_legend)


# save plots as pdfs
pdf(here("data", "output", "plot", "chordDiagram_transicao.pdf"),
    width = 20, height = 10, pointsize = 20)
par(mar = c(0, 0, 0, 0))

chordDiagramLand(dataset = MA_1993_2023$lulc_Onestep,
                 legendtable = MA_1993_2023$tb_legend,
                 legposition = c(x = 1, y = 1))

dev.off()


pdf(here("data", "output", "plot", "sankey_onestep.pdf"),
    width = 20, height = 10, pointsize = 20)
par(mar = c(0, 0, 0, 0))

sankeyLand(dataset = MA_1993_2023$lulc_Onestep,
           legendtable = MA_1993_2023$tb_legend)

dev.off()
