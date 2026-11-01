# Floresta plantada no Maranhão

Fluxo reproduzível de uso e cobertura da terra para **todo o Maranhão**:
GeoPackage estadual → mapas anuais MapBiomas → processamento local → CSVs → R/OpenLand.

O padrão é a **Coleção 11 v3, 30 m, 1993–2023**, com aquisição dos 31 anos e
análise em 1993, 1998, 2003, 2008, 2013, 2018 e 2023. As datas e o intervalo
são configuráveis. Buffers pertencem à referência histórica e saíram do fluxo ativo.

## Começar

Requisitos: Python ≥3.11, [uv](https://docs.astral.sh/uv/), conta/projeto GEE para
aquisição e R com OpenLand para análise de intensidade.

```bash
uv sync --locked
uv run floresta --help
```

O limite [IBGE 2025 já foi preparado localmente](docs/limite_estadual.md) em
`data/inputs/maranhao.gpkg`, camada `maranhao`, conforme
[`config/estudo.toml`](config/estudo.toml). Os dados permanecem fora do Git:
em outro clone, forneça esse GeoPackage ou converta novamente o Shapefile.
Confira também seu projeto GEE antes da aquisição.

```bash
# Verificações locais; não consulta o GEE.
uv run floresta --config config/estudo.toml audit

# Autenticação explícita, inspeção da grade e download direto na máquina.
uv run floresta --config config/estudo.toml gee auth
uv run floresta --config config/estudo.toml gee plan
uv run floresta --config config/estudo.toml gee download

# Cálculos locais, sem autenticação nem acesso ao GEE.
uv run floresta --config config/estudo.toml reclassify --run-id ma-col11-5anos-v1
uv run floresta --config config/estudo.toml analyze --run-id ma-col11-5anos-v1
uv run floresta --config config/estudo.toml results --run-id ma-col11-5anos-v1 --verify
```

O download usa Geedim em blocos, diretamente para um GeoTIFF por ano, sem Drive.
O processo permanece ativo na máquina. Ao repetir o comando, anos concluídos e
íntegros são reutilizados; um ano interrompido é baixado novamente.

Os cálculos leem janelas de 512 × 512 pixels. Áreas e contingências usam a
mesma máscara de observações válidas em **todas as datas selecionadas**, e não
em todos os 31 anos adquiridos. Código 0, não observado e máscaras não viram
mudanças reais de cobertura.

## Produtos e exploração

Cada execução publica em `outputs/<run-id>/tables/`:

- `multiStep_df_area.csv`: áreas por classe/data e contagens reais de pixels.
- `multistep_contingency_results.csv`: pares consecutivos das datas selecionadas.
- `oneStep_contingency_results.csv`: primeira → última data, calculada diretamente.
- `tb_legend.csv`: categorias, siglas e cores do agrupamento.
- `coverage_diagnostics.csv`: suporte estadual, exclusões e suporte comum.

Os manifestos identificam fonte, grade, limite, legenda, código e integridade.
Áreas estão em **km² elipsoidais WGS84**, sem arredondamento analítico.

```bash
# Preparação explícita do ambiente R.
Rscript r/setup.R

# Notebooks para conferência, EDA e visualizações.
uv sync --locked --group exploration
uv run jupyter lab notebooks/
```

Para a análise de intensidade, abra `r/gee2OpenLand.r` no RStudio ou VS Code,
ajuste `run_id` e execute as seções em ordem, com a raiz do projeto como
diretório de trabalho. Os objetos ficam disponíveis na sessão R; cada gráfico
pode ser ajustado separadamente. A última seção exporta os PNGs escolhidos e
registra `sessionInfo()`. Veja o [guia de uso](docs/uso.md#r-e-openland).

## Documentação

- [Uso, caminhos, retomada, produtos e desenvolvimento](docs/uso.md).
- [Métodos, classes, ausências e limites de interpretação](docs/metodologia.md).

Os notebooks em `python/notebook/`, `python/gee_utils.py`, as saídas em
`data/output/` e os registros históricos foram preservados. A implementação
nova não constitui uma reanálise estadual concluída nem validação independente
das transições.
