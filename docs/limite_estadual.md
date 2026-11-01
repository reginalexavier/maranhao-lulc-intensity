# Limite estadual — IBGE 2025

Preparado em **01/11/2026**, a partir dos arquivos fornecidos em
`../temp/MA_UF_2025/`. Fonte: [Malha Municipal Digital do IBGE — edição 2025](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html);
[arquivo estadual MA_UF_2025.zip](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2025/UFs/MA/MA_UF_2025.zip).

## Entrada ativa

- GeoPackage local: `data/inputs/maranhao.gpkg`, camada **maranhao**.
- CRS conservado: **SIRGAS 2000, EPSG:4674**.
- Uma feição `MultiPolygon`, **61 partes**, sem vazios interiores;
  `CD_UF = 21`, `SIGLA_UF = MA`, `NM_UF = Maranhão`.
- Atributo `AREA_KM2` do IBGE: **329.651,463 km²**. Este é o valor da tabela
  de origem, não uma área rasterizada ou um suporte comum já calculado.
- SHA-256 do GeoPackage: `675f872403bca46b1a2e4f9daf08aa1fdfdf290b53fc51399c81018d51b7afc0`.

O arquivo é a malha de referência **2025**, usada como domínio fixo em todas
as datas da análise de 1993–2023. Não representa uma reconstrução dos limites
administrativos históricos de cada data nem uma delimitação do ecótono.

## Conversão e conferência

O Shapefile foi convertido para GeoPackage com GeoPandas/Pyogrio, sem seleção
parcial, reprojeção, reparo, dissolução ou simplificação. A comparação após
reabrir o GeoPackage confirmou igualdade exata das coordenadas/geometria
(`equals_exact`, tolerância zero), mesmo CRS e mesmos atributos.

Os componentes extraídos foram comparados aos bytes do ZIP recebido e
coincidem. O Maranhão também foi comparado à feição `SIGLA_UF = MA` em
`../temp/BR_UF_2025/BR_UF_2025.shp`: há igualdade topológica. A malha nacional
não é necessária para executar o projeto.

As fontes estaduais, inclusive o ZIP, foram copiadas e conferidas por hash em
`data/raw/boundaries/ibge_2025/MA_UF_2025/`. Os arquivos em `../temp` ficaram
intactos. Os dados e `data/inputs/maranhao.source.json` permanecem locais e
ignorados pelo Git; esse manifesto registra a procedência e os hashes completos.

| Componente estadual preservado | SHA-256                                                            |
| ------------------------------ | ------------------------------------------------------------------ |
| `LEIA-ME.txt`                  | `5ae61d51a30abca9648c6c251899e41c5109abb02e44f90187bb8eb3954dbd5c` |
| `MA_UF_2025.cpg`               | `3ad3031f5503a4404af825262ee8232cc04d4ea6683d42c5dd0a2f2a27ac9824` |
| `MA_UF_2025.dbf`               | `85d792b51e528f92dbb15b2bd918178be066a082f663bffa2e1176da6fb210e8` |
| `MA_UF_2025.prj`               | `b7fe68a2eb827ea974a1a995a73676e095a366b383a10a66c7498300d1c58153` |
| `MA_UF_2025.qmd`               | `dc7b9de14612dc80f61b05b2216bb2698f7b318905f55e066f295ca6eac53dee` |
| `MA_UF_2025.shp`               | `d63de38d19276eb37cab032b3182faa173089de01e9c3eb9424481e4e3e7a362` |
| `MA_UF_2025.shx`               | `76a399a1b15d58f0c8fd8b9d304696e68401a0f30720f2d080fe3c77898adab6` |
| `MA_UF_2025.zip`               | `3be58ef36ae981c23657082f5a8ce12bff755a735a7765899d51a63e7cdd6dd9` |

A validação local `floresta audit` aceitou o limite e a configuração das sete
datas quinquenais e 31 mapas anuais. Nenhum acesso GEE, download MapBiomas,
cálculo de áreas por classe ou contingência estadual foi executado nesta etapa.

## Reproduzir a conversão em outro clone

Obtenha o ZIP estadual acima, extraia todos os componentes para o diretório
original abaixo e execute na raiz, depois de `uv sync --locked`:

```python
from pathlib import Path
import geopandas as gpd

source = Path("../temp/MA_UF_2025/MA_UF_2025.shp")
output = Path("data/inputs/maranhao.gpkg")
if output.exists():
    raise FileExistsError(output)
data = gpd.read_file(source)
assert len(data) == 1 and data.iloc[0]["SIGLA_UF"] == "MA"
assert data.crs.to_epsg() == 4674 and data.is_valid.all()
output.parent.mkdir(parents=True, exist_ok=True)
data.to_file(output, layer="maranhao", driver="GPKG", index=False)
restored = gpd.read_file(output, layer="maranhao")
assert data.geometry.iloc[0].equals_exact(restored.geometry.iloc[0], tolerance=0)
```

Os bytes/hash de um GeoPackage regenerado podem variar com metadados de criação
ou versões de GDAL. Não altere hashes para aparentar a mesma execução: o cache
identifica o arquivo efetivamente usado. A geometria e os atributos são a
referência para conferir a fidelidade da conversão.
