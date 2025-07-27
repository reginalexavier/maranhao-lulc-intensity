# Análise de Floresta Plantada no Maranhão (1993–2023)

Este projeto realiza uma análise temporal das mudanças no uso e cobertura da terra (Land Use and Land Cover – LULC) no estado do Maranhão, com ênfase na classe de **silvicultura (floresta plantada)**, utilizando dados do MapBiomas Collection 9.

![Print do mapa com recorte da área de estudo](ps_map.png)

## 📋 Descrição

A análise abrange o período de 1993 a 2023, com intervalos decenais (1993, 2003, 2013, 2023), e emprega técnicas de processamento em nuvem via Google Earth Engine (GEE) para lidar com o grande volume de dados. As etapas subsequentes de análise estatística e visualização são realizadas em R, utilizando o pacote OpenLand.

### Objetivos Principais

- **Mapear e quantificar** as áreas de floresta plantada (silvicultura) no Maranhão.
- **Analisar as dinâmicas temporais** do uso e cobertura da terra entre 1993 e 2023.
- **Gerar buffer de 1 km** ao redor das áreas de silvicultura para análise espacial detalhada.
- **Calcular tabelas de contingência** (one-step e multi-step) para transições de classes de uso e cobertura.
- **Produzir visualizações** das mudanças (diagramas de Sankey, chord diagrams, barplots).
- **Executar análise de intensidade** das transições de classes utilizando o pacote [OpenLand](https://reginalexavier.github.io/OpenLand/) no R.

## 🛠️ Tecnologias Utilizadas

### Python

- **Google Earth Engine (GEE)**: Processamento de dados geoespaciais do MapBiomas em nuvem.
- **Geemap**: Visualização interativa de mapas do GEE.
- **GeePandas**: Manipulação de dados geoespaciais.
- **Pandas**: Manipulação e análise de dados tabulares.
- **JupyterLab**: Ambiente de desenvolvimento para notebooks.

### R

- **OpenLand**: Análise de intensidade e visualização de mudanças de uso e cobertura da terra.
- **Tidyverse**: Conjunto de pacotes para manipulação e análise de dados.

## 🗂️ Estrutura do Projeto

```text
📦 floresta_plantada_maranhao/
├── 📁 data/                    # Dados de entrada e saída
│   └── 📁 output/
│       ├── 📁 tables/          # Tabelas CSV exportadas do GEE
│       └── 📁 plot/            # Gráficos e visualizações geradas no R/OpenLand
├── 📁 python/                  # Scripts e notebooks Python
│   ├── notebook/               # Notebooks organizados
│   │   ├── 📄 floresta_plantada_maranhao_buffer_23.ipynb  # Criação do buffer (Etapa 1)
│   │   └── 📄 floresta_plantada_maranhao_93_23.ipynb      # Análise principal (Etapa 2)
│   └── 📄 gee_utils.py         # Funções utilitárias para GEE
├── 📁 r/                       # Scripts R
│   └── 📄 gee2OpenLand.r       # Análise OpenLand e visualizações (Etapa 3)
├── 📄 pyproject.toml           # Configuração do projeto Python
├── 📄 uv.lock                  # Lock file das dependências
├── 📄 LICENSE                  # Licença MIT
└── 📄 README.md                # Este arquivo
```

## 🚀 Instalação e Configuração

### Pré-requisitos

- **Conta no Google Earth Engine**: Registre-se em [earthengine.google.com](https://earthengine.google.com/)
- **UV**: Gerenciador de pacotes Python – [Instale o uv](https://docs.astral.sh/uv/getting-started/installation/)
- **R 4.0+**: Para análises com [OpenLand](https://reginalexavier.github.io/OpenLand/)

### Instalação

1. Clone o repositório:

   ```bash
   git clone https://github.com/reginalexavier/floresta_plantada_maranhao.git
   cd floresta_plantada_maranhao
   ```

2. Sincronize as dependências com UV:

   ```bash
   uv sync
   ```

3. Configure o Google Earth Engine:

   ```python
   import ee
   ee.Authenticate()  # Apenas na primeira vez
   ee.Initialize(project='seu-projeto-gee')  # Substitua pelo seu projeto
   ```

## 📊 Classes de Uso e Cobertura da Terra

O projeto reclassifica os dados do MapBiomas em 9 categorias principais:

| Código | Classe | Cor | Descrição |
|--------|--------|-----|-----------|
| 1 | Floresta (FF) | 🟢 | Formações florestais naturais |
| 2 | Vegetação Herbácea e Arbustiva (HSV) | 🟫 | Campos e cerrado |
| 3 | Pastagem (PA) | 🟡 | Áreas de pastagem |
| 4 | Agricultura (AG) | 🟣 | Cultivos agrícolas |
| 5 | **Floresta Plantada (FP)** | 🟤 | **Silvicultura e reflorestamento** |
| 6 | Mosaico de Usos | 🟨 | Uso misto agropecuário |
| 7 | Área Não Vegetada (NVA) | 🔴 | Solo exposto, áreas urbanas |
| 8 | Corpo d'Água | 🔵 | Rios, lagos, reservatórios |
| 9 | Não Observado (NOb) | ⚪ | Nuvens, sem dados |

## 🔧 Fluxo de Trabalho

O projeto é dividido em três etapas principais, aproveitando a computação em nuvem do Google Earth Engine para processar grandes volumes de dados do MapBiomas.

### Etapa 1: Criação do Buffer (Python/GEE)

Execute o notebook para criar o buffer ao redor das áreas de silvicultura:

```bash
jupyter lab python/notebook/floresta_plantada_maranhao_buffer_23.ipynb
```
> [**Versão google-colab**](https://colab.research.google.com/drive/1LKYjY_PHHk7hoU4UMJwgX93-0qHIW9Tn?usp=sharing)

**Principais operações:**

- Seleção dos dados MapBiomas 2023 para o Maranhão.
- Identificação dos pixels de silvicultura (classe 9 original).
- Vetorização e criação do buffer de 1 km ao redor dessas áreas.
- Exportação do buffer como asset no Google Earth Engine.
- **Tempo estimado:** ~15–20 minutos.

### Etapa 2: Análise Principal (Python/GEE)

Execute o notebook principal que utiliza o buffer criado na Etapa 1:

```bash
jupyter lab python/notebook/floresta_plantada_maranhao_93_23.ipynb
```
> [**Versão google-colab**](https://colab.research.google.com/drive/1JYm6jPNLgoaCjCofVPyTQrCZUaSKyavc?usp=sharing)

**Principais operações:**

- Carregamento do buffer calculado na Etapa 1.
- Seleção dos anos de análise (1993, 2003, 2013, 2023).
- Reclassificação dos dados MapBiomas (69 → 9 classes).
- Cálculo das áreas por classe para cada ano.
- Geração das tabelas de contingência (one-step e multi-step).
- Exportação dos dados como CSV para `data/output/tables/`.
- **Tempo estimado:** ~1 hora (múltiplas iterações + processamento GEE).

### Etapa 3: Visualizações e Análise de Intensidade (R/OpenLand)

Execute o script R de forma **interativa** no RStudio ou VS Code para análises estatísticas e visualizações:

```r
# Abra o arquivo no RStudio ou VS Code e execute de forma interativa
# Permite ajustar parâmetros de visualização conforme necessário
source("r/gee2OpenLand.r")  # Ou execute seções interativamente
```

**Recomendação:** Execute o código **seção por seção** para:

- Ajustar parâmetros de visualização (cores, tamanhos, labels).
- Personalizar gráficos conforme necessidades específicas.
- Explorar resultados da análise de intensidade interativamente.
- Modificar configurações de exportação (resolução, formato).

**Produtos gerados:**

- **Análise de intensidade** (interval, category, transition levels).
- **Chord Diagram:** Fluxos de mudança one-step (1993–2023).
- **Sankey Diagrams:** Transições one-step e multi-step.
- **Bar Plot:** Evolução temporal das classes.
- **Net/Gross Plot:** Ganhos e perdas líquidas e brutas.
- **Exportação:** Gráficos salvos em PNG de alta resolução.

## 📈 Principais Produtos

### Dados de Saída (CSV)

- `multiStep_df_area.csv`: Áreas por classe para todos os anos analisados.
- `multistep_contingency_results.csv`: Tabelas de contingência da série temporal (transições entre anos consecutivos).
- `oneStep_contingency_results.csv`: Tabela de contingência one-step (1993→2023).

### Visualizações e Análises

- **Mapas interativos:** Classificações de uso e cobertura da terra (GeoPy/Geemap).
- **Análise de intensidade:** Interval, category e transition levels (OpenLand).
- **Chord Diagram:** Fluxos de mudanças de uso do solo one-step.
- **Sankey Diagrams:** Transições multi-step e one-step.
- **Evolution Bar Plot:** Evolução temporal das classes de uso e cobertura da terra.
- **Net/Gross Changes Plot:** Análise de ganhos e perdas por categoria.

## 🎯 Metodologia

### Fluxo de Trabalho

1. **Preparação do Buffer (GEE):**
   - Utilização dos dados MapBiomas 2023 para identificar áreas de silvicultura.
   - Criação do buffer de 1 km ao redor dessas áreas para análise espacial detalhada.
   - Exportação como asset GEE para reutilização.

2. **Processamento dos Dados (GEE):**
   - Seleção dos anos de interesse: 1993, 2003, 2013, 2023.
   - Reclassificação das 69 classes originais para 9 classes macro.
   - Recorte dos dados pelo buffer da silvicultura.
   - Cálculo das áreas e tabelas de contingência.

3. **Análise e Visualização (R/OpenLand):**
   - Importação dos dados CSV processados no GEE.
   - Execução da análise de intensidade de mudanças.
   - Geração de visualizações estáticas e interativas.

### Especificações Técnicas

- **Dados de entrada:** MapBiomas Collection 9 (1985–2023).
- **Período de análise:** 1993, 2003, 2013, 2023 (intervalos decenais).
- **Área de estudo:** Maranhão + buffer de 1 km ao redor da silvicultura.
- **Resolução espacial:** 30 metros (dados Landsat).
- **Sistema de coordenadas:** EPSG:4674 (SIRGAS 2000).
- **Processamento:** Google Earth Engine (computação em nuvem).
- **Análise estatística:** R + pacote OpenLand.

## 📝 Referências

- **MapBiomas:** [brasil.mapbiomas.org](https://brasil.mapbiomas.org/)
- **Google Earth Engine:** [earthengine.google.com](https://earthengine.google.com/)
- **OpenLand Package:** [CRAN OpenLand](https://cran.r-project.org/web/packages/OpenLand/)
- **MapBiomas Toolkit:** [GitHub](https://github.com/mapbiomas-brazil/user-toolkit)

## Notas Importantes

### Requisitos GEE

- **Conta Google Earth Engine:** Obrigatória e verificada.
- **Projeto GEE pessoal:** Atualize o ID nos notebooks (`ee-redgi03` → `seu-projeto`).
- **Cota de processamento:** Operações podem consumir recursos significativos.

### Tempo de Processamento

- **Etapa 1 (Buffer):** ~15–20 minutos (criação + exportação do asset).
- **Etapa 2 (Análise):** ~1 hora (processamento completo das séries temporais).
- **Etapa 3 (Visualizações):** Interativo (ajustes conforme necessário).

### Limitações Técnicas

- **Timeouts GEE:** Em caso de timeout, reexecute a célula (processamento continua).
- **Assets GEE:** Dependem de conta pessoal ativa no Google Earth Engine.

### Reprodutibilidade

- Dados fixos: MapBiomas Collection 9.
- Parâmetros documentados no código.
- Ambiente controlado via `uv.lock`.
