# Activate project packages when starting R in this directory.
Sys.setenv(RENV_PATHS_ROOT = file.path(getwd(), "renv", "cache"))

if (file.exists("renv/activate.R")) {
  source("renv/activate.R")
} else {
  message(
    "Ambiente renv ainda não preparado. Na raiz do projeto, execute: ",
    "Rscript --vanilla r/setup.R; depois reinicie o R."
  )
}
