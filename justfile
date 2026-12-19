configfile := "config/estudo.toml"

# List available recipes and their descriptions.
default:
    @just --list

# Install the locked Python environment.
sync:
    uv sync --locked

# Authenticate with Google Earth Engine.
auth config=configfile:
    uv run floresta --config "{{config}}" gee auth

# Audit the state boundary and crosswalk locally.
audit config=configfile:
    uv run floresta --config "{{config}}" audit

# Inspect bands and the native grid before downloading pixels.
gee-plan config=configfile:
    uv run floresta --config "{{config}}" gee plan

# Download annual maps to local storage, with per-year recovery.
download config=configfile:
    uv run floresta --config "{{config}}" gee download

# Prepare selected maps and the common mask.
reclassify run_id config=configfile:
    uv run floresta --config "{{config}}" reclassify --run-id "{{run_id}}"

# Calculate areas and contingency tables locally.
analyze run_id config=configfile:
    uv run floresta --config "{{config}}" analyze --run-id "{{run_id}}"

# Inspect tables and verify their integrity.
results run_id config=configfile:
    uv run floresta --config "{{config}}" results --run-id "{{run_id}}" --verify

# Restore the R environment.
r-setup:
    Rscript r/setup.R

# Open the verification and exploration notebooks.
lab:
    uv run --group exploration jupyter lab notebooks/

# Run style checks and the local test suite.
check:
    uv run ruff check .
    uv run ruff format --check .
    uv run pytest
