# Uso e operação

## Configuração e caminhos

O pacote é instalado pelo `uv sync --locked`. CLI e `python -m floresta_plantada`
oferecem a mesma interface. Opções globais (`--config`, `--log-level`) precedem
o comando; `--run-id`, `--json` e outras opções específicas vêm depois.

Os caminhos no TOML são relativos **ao arquivo TOML**, inclusive ao usar outra
configuração. Caminhos passados na CLI são relativos ao diretório de invocação.
Exemplo: `roi.path = "../data/inputs/maranhao.gpkg"` em `config/estudo.toml`.
Não há descoberta automática de camadas, reparo ou simplificação da geometria.

O [limite IBGE 2025](limite_estadual.md) foi preparado localmente a partir do
Shapefile estadual fornecido. O GeoPackage conserva EPSG:4674;
a leitura analítica transforma a geometria para a grade EPSG:4326 do produto,
sem alterar o arquivo original. Os arquivos de entrada não acompanham o Git.

Em `[analysis]`, use `start/end/step` ou `years = [1993, 2003, 2023]`, nunca
ambos. O ano final é sempre incluído: 1993–2025 com passo 5 termina em
2023→2025, com intervalo real 2. A aquisição é anual entre os extremos de
`[acquisition]`, independente das datas escolhidas para análise.

`audit` valida limite, configuração e crosswalk localmente. A lista de anos em
cache é informativa; hashes são verificados ao consumir insumos. `gee plan`
consulta metadados do asset, confere as bandas e preserva a grade EPSG:4326
north-up da fonte. Não cria tarefas, baixa pixels ou grava manifesto.

## Download e retomada

`gee download` usa o accessor `.gd` do Geedim 2 e grava uma banda por ano.
Os rasters originais abrangem o retângulo envolvente da ROI ajustado à grade
nativa; podem conter pixels de fora do estado. A máscara estadual é aplicada
localmente nos derivados. Classes originais ficam intactas; máscara da fonte
é representada por NoData 255.

O cache em `data/raw/<dataset-id>/` depende da fonte e do hash/camada do
GeoPackage; intervalo de análise e crosswalk não integram essa identificação.
Datas novas podem ser adquiridas no mesmo cache. Mudança nos bytes do
GeoPackage gera outra identidade, mesmo se a geometria parecer igual.

Por padrão, Geedim usa dois pedidos concorrentes e blocos de até 4 MB. A CLI
processa um ano por vez. Falhas transitórias têm até três tentativas, com
esperas de 5 e 10 segundos. Autenticação, permissões, banda ou grade inválidas
não são corrigidas por repetição automática. Não há fallback para Drive.

O TIFF temporário só é publicado depois de conferir grade, dimensão, banda,
tipo, leitura integral e hash. O manifesto registra cada ano concluído.
Interrupções preservam os anuais completos. Repetir o comando verifica seus
hashes e reinicia somente os anos incompletos. Corrupção de um anual completo
gera erro: preserve-o para investigação, sem sobrescrita automática.

Um `.lock` impede duas gravações simultâneas no mesmo destino. Se um processo
for encerrado abruptamente, confira se ele terminou antes de remover o lock.
Tabelas/rasters já publicados sem conclusão registrada exigem investigação;
o programa não presume que um arquivo existente está completo.

## Processamento e produtos

1. `reclassify --run-id ID` verifica insumos, produz os mapas selecionados,
   diagnósticos e `common_mask.tif` em `data/processed/ID/`.
2. `analyze --run-id ID` consome a preparação concluída e publica os CSVs em
   `outputs/ID/tables/`; o manifesto `COMPLETE` é gravado por último.
3. `results --run-id ID` consulta a conclusão. `--verify` confere os hashes
   das tabelas publicadas. Não autentica nem chama o GEE.

O identificador é obrigatório nas etapas locais. Mudanças de configuração,
insumos ou implementação exigem outro identificador; resultados concluídos
não são sobrescritos. Não reutilize uma execução preparada com código antigo
depois de alterar o pacote. Um estágio local interrompido antes da publicação
pode ser repetido com a mesma configuração/código; não há checkpoint por janela.

| Arquivo CSV                         | Colunas                                             |
| ----------------------------------- | --------------------------------------------------- |
| `multiStep_df_area.csv`             | `class,area_km2,band_name,QtPixel`                  |
| `multistep_contingency_results.csv` | `from,to,area_km2,yearFrom,yearTo,interval,QtPixel` |
| `oneStep_contingency_results.csv`   | Mesmo esquema das contingências                     |
| `tb_legend.csv`                     | `categoryValue,categoryName,longName,color`         |
| `coverage_diagnostics.csv`          | `year,reason,QtPixel,area_km2`                      |

Os nomes longos vêm de `target_long_name` no crosswalk; `categoryName`
preserva as siglas. Os códigos agregados são próprios do estudo, distintos dos
códigos originais MapBiomas. FF/Forest inclui as formações savânicas.
Execuções novas exportam `longName`; para CSVs antigos, o roteiro R busca os
nomes no crosswalk por código e confere as siglas, sem alterar os arquivos.

CSVs usam UTF-8, vírgula delimitadora e ponto decimal. `QtPixel` é a contagem
inteira real; áreas mantêm precisão de ponto flutuante. Matrizes incluem todas
as combinações das oito classes, persistências e zeros. As datas padrão
produzem 56 linhas de áreas, 384 multistep e 64 onestep.

Diagnósticos por ano: `state` (ROI rasterizada), `source_mask`, `zero`,
`unobserved`, `other_excluded`, `valid`, `common_valid`, `excluded_union` e
`valid_excluded_by_other_years`. As primeiras causas de exclusão são disjuntas;
`excluded_union` é a exclusão conjunta das datas, não a soma das exclusões
anuais. Não some todas as linhas de diagnóstico como se fossem classes.

## R e OpenLand

Execute `Rscript --vanilla r/setup.R` na raiz para restaurar o ambiente descrito em
`renv.lock`. A instalação é explícita, usa biblioteca/cache do projeto e pode
exigir compiladores de sistema para dependências R (inclusive Fortran para
igraph). Não modifica o ambiente Python. O script de bootstrap é idempotente.

Abra `r/gee2OpenLand.r` no RStudio ou VS Code e execute suas seções em ordem.
Use a raiz do projeto como diretório de trabalho. Ajuste `run_id` na primeira
seção para apontar uma execução concluída; `category_n` e `category_m` no
próprio script controlam as categorias de interesse desta análise.

### Reproduzir a etapa R após clonar

Os insumos tabulares da execução `ma-col11-5anos-v1` estão incluídos em
`outputs/ma-col11-5anos-v1/tables/`: `multiStep_df_area.csv`,
`multistep_contingency_results.csv`, `oneStep_contingency_results.csv` e
`tb_legend.csv` são lidos pelo roteiro. `coverage_diagnostics.csv` acompanha
os insumos para consulta do suporte comum, mas não é lido pelo R.

Para essa etapa, não é necessário baixar mapas, autenticar no GEE, instalar
o pacote Python ou executar a CLI. É necessário ter R, restaurar os pacotes
com `Rscript --vanilla r/setup.R`, reiniciar a sessão R na raiz do clone e
executar as seções de `r/gee2OpenLand.r`, mantendo o `run_id` padrão.
Chromium/Chrome é necessário para a captura PNG dos Sankeys. A opção
`options(browser = "xdg-open")` no roteiro é específica de Linux; em outros
sistemas, remova essa linha para usar o navegador padrão da sessão R.

As tabelas históricas de `data/output/tables/` pertencem à execução antiga
e não substituem esses insumos. Rasters, cache, manifesto operacional e
figuras geradas continuam ignorados. O conjunto tabular permite reproduzir
a etapa R; a verificação completa da cadeia de mapas pela CLI requer os
demais produtos locais da execução.

O roteiro é linear, seguindo os passos da vignette do OpenLand:

1. Definir diretórios e categorias de interesse.
2. Carregar áreas, contingências e legenda dos CSVs exportados.
3. Adaptar as tabelas para o dataset do OpenLand, mantendo `QtPixel` real.
4. Executar `intensityAnalysis()`.
5. Examinar os gráficos de intervalo, categoria e transição individualmente.
6. Explorar evolução, ganhos/perdas, chord e Sankeys one/multistep.
7. Exportar as figuras escolhidas em PNG e gravar `sessionInfo.txt`.

Os objetos `areas`, `lulc_dataset`, `intensity`, `p_evolution`, `p_netgross` e
os dois Sankeys ficam disponíveis na sessão. Os Sankeys podem ser exibidos
no Viewer e são exportados na seção final para HTML e PNG com `webshot2`.

A seção final salva `evolution.png`, `netgrossplot.png`, `chordDiagram.png`,
`sankey_onestep.html/.png`, `sankey_multistep.html/.png` e `sessionInfo.txt`
em `outputs/ID/intensity/`. Os HTMLs usam pastas auxiliares `_files`, que
devem acompanhá-los para abrir os gráficos interativos em outro local.
Para as capturas, é necessário um navegador Chromium/Chrome instalado; no
Windows, o roteiro também procura o Microsoft Edge quando não encontra Chrome.
Para indicar outro executável, execute no R, antes das capturas:
`Sys.setenv(CHROMOTE_CHROME = "C:/caminho/para/navegador.exe")`.
Uma configuração explícita dessa variável tem prioridade sobre a busca automática.
O pacote `webshot2` faz parte do ambiente restaurado por `Rscript r/setup.R`.
Nos Sankeys, `vwidth`/`vheight` controlam o layout e `zoom` a resolução da captura.
É possível editar dimensões,
resolução, nomes ou acrescentar exportações para os gráficos de intensidade.
Reexecutar essa seção substitui as figuras de mesmo nome, sem recalcular os
rasters ou alterar os CSVs. O script não cria RDS ou manifestos próprios.

Marginais, suporte e contagens já são conferidos no processamento Python;
o roteiro R se concentra na adaptação, análise e visualização. Não há comando
`floresta intensity` nem argumentos de terminal para essa etapa interativa.
`source("r/gee2OpenLand.r")` executa o roteiro inteiro, inclusive a exportação;
para trabalhar por passos, execute as seções pelo editor.

## Logs, notebooks e verificações

Cada comando cria um log exclusivo em `logs/`; `--help` e `--version` não
criam arquivos. Console: nível configurável, progresso por ano e cerca de
20 mensagens por varredura. Arquivo: registros operacionais e detalhes de erro.
Resultados vão a stdout; logs, progresso Geedim e erros vão a stderr.
`--json` preserva os números. Códigos: 0 sucesso, 2 entrada inválida,
1 falha operacional, 130 interrupção.

Instale `uv sync --locked --group exploration` para os notebooks. Eles leem
manifestos/tabelas já produzidos e usam janelas ou prévias para visualizar
rasters. Não contêm downloads ou execução implícita do pipeline.

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
Rscript -e 'parse(file="r/gee2OpenLand.r"); parse(file="r/setup.R")'
```

A auditoria dos materiais históricos ignorados fica desativada na suíte padrão,
para que os testes funcionem em um clone sem esses arquivos. Para executá-la
onde os materiais locais estão disponíveis:
`FLORESTA_CHECK_LOCAL_HISTORY=1 uv run pytest -m local -q`.

O teste `remote` fica desativado por padrão. Para executar explicitamente um
smoke de dois anos em aproximadamente 1 km² no Maranhão, com credenciais já
configuradas: `FLORESTA_RUN_REMOTE=1 uv run pytest -m remote -q`.
Ele usa diretório temporário e não baixa o estado. `FLORESTA_REMOTE_CONFIG`
pode apontar outro TOML para escolher o projeto/asset.
