configfile := "config/estudo.toml"

# Instalar ambiente Python reprodutível.
sync:
    uv sync --locked

# Conferir entrada estadual e crosswalk sem GEE.
audit config=configfile:
    uv run floresta --config "{{config}}" audit

# Consultar bandas e grade nativa, sem baixar pixels.
gee-plan config=configfile:
    uv run floresta --config "{{config}}" gee plan

# Baixar anuais diretamente para a máquina, com retomada por ano.
download config=configfile:
    uv run floresta --config "{{config}}" gee download

# Preparar mapas selecionados e máscara comum.
reclassify run_id config=configfile:
    uv run floresta --config "{{config}}" reclassify --run-id "{{run_id}}"

# Calcular áreas e contingências localmente.
analyze run_id config=configfile:
    uv run floresta --config "{{config}}" analyze --run-id "{{run_id}}"

# Consultar tabelas e verificar sua integridade.
results run_id config=configfile:
    uv run floresta --config "{{config}}" results --run-id "{{run_id}}" --verify

# Executar o OpenLand sobre uma análise concluída.
intensity run_id config=configfile:
    uv run floresta --config "{{config}}" intensity --run-id "{{run_id}}"

# Restaurar ambiente R explicitamente.
r-setup:
    Rscript r/setup.R

# Abrir notebooks de conferência e exploração.
lab:
    uv run --group exploration jupyter lab notebooks/

# Validar estilo e testes sintéticos; não executa smoke remoto.
check:
    uv run ruff check .
    uv run ruff format --check .
    uv run pytest
