# Instalação explícita, local ao projeto; nunca executada ao importar Python.
root <- normalizePath(".", mustWork = TRUE)
if (!file.exists(file.path(root, "pyproject.toml"))) stop("Execute na raiz do repositório")
local_library <- file.path(root, "renv", "bootstrap-library")
dir.create(local_library, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(local_library, .libPaths()))
if (!requireNamespace("renv", quietly = TRUE)) {
  install.packages("renv", repos = "https://cloud.r-project.org", lib = local_library)
}
Sys.setenv(RENV_PATHS_ROOT = file.path(root, "renv", "cache"))
if (file.exists("renv.lock")) {
  # --vanilla não ativa o projeto: o destino precisa ser explícito para não
  # conferir/restaurar a biblioteca de bootstrap e os pacotes pessoais.
  project_library <- renv::paths$library(project = root)
  renv::restore(project = root, library = project_library, prompt = FALSE)
  renv::activate(project = root)
} else {
  renv::init(project = root, bare = TRUE, restart = FALSE)
  renv::install("OpenLand@1.0.5")
  renv::install("webshot2")
  renv::snapshot(project = root, packages = c("renv", "OpenLand", "webshot2"), prompt = FALSE)
}
