# Análise de Floresta Plantada no Maranhão (1993-2023)

Este projeto realiza uma análise temporal das mudanças no uso e cobertura do solo no estado do Maranhão, com foco especial nas florestas plantadas, utilizando dados do MapBiomas Collection 9.

## 📋 Descrição

Este projeto realiza uma análise de mudanças de uso e cobertura da terra (LULC) no estado do Maranhão, com foco principal na classe de **silvicultura (floresta plantada)**. A análise temporal abrange o período de 1993 a 2023, com intervalos decenais (1993, 2003, 2013, 2023), utilizando dados do MapBiomas Collection 9.

Devido ao grande volume de dados do MapBiomas, o processamento é dividido em etapas utilizando a computação em nuvem do Google Earth Engine (GEE), seguido de análises estatísticas e visualizações em R com o pacote OpenLand.

### Objetivos Principais

- **Mapear e quantificar** as áreas de floresta plantada (silvicultura) no Maranhão
- **Analisar mudanças temporais** no uso do solo entre 1993-2023
- **Gerar buffer de 1km** ao redor das áreas de silvicultura para análise localizada
- **Calcular tabelas de contingência** (one-step e multi-step) para transições de uso do solo
- **Produzir visualizações** de mudanças (diagramas de Sankey, chord diagrams, barplots)
- **Executar análise de intensidade** utilizando o pacote [OpenLand](https://reginalexavier.github.io/OpenLand/) no R


## 🛠️ Tecnologias Utilizadas

### Python
- **Google Earth Engine (GEE)**: Processamento de dados geoespaciais do MapBiomas  em nuvem
- **GeePandas**: Manipulação de dados geoespaciais
- **Geemap**: Interface interativa para visualização de mapas do GEE
- **Pandas**: Manipulação e análise de dados tabulares
- **Jupyter Lab**: Ambiente de desenvolvimento para notebooks

### R
- **OpenLand**: Análise de intensidade e visualização de mudanças de uso do solo
- **Tidyverse**: Conjunto de pacotes para manipulação de dados

## 🗂️ Estrutura do Projeto

```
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

1. **Conta no Google Earth Engine**: Registre-se em [earthengine.google.com](https://earthengine.google.com/)
2. **UV**: Gerenciador de pacotes Python - [Instale o uv](https://docs.astral.sh/uv/getting-started/installation/)
3. **R 4.0+**: Para análises com [OpenLand](https://reginalexavier.github.io/OpenLand/)

### Instalação

1. Clone o repositório:
```bash
git clone https://github.com/reginalexavier/floresta_plantada_maranhao.git
cd floresta_plantada_maranhao
```

2. Sincronize as dependências com uv:
```bash
uv sync
```

3. Configure o Google Earth Engine:
```python
import ee
ee.Authenticate()  # Apenas na primeira vez
ee.Initialize(project='seu-projeto-gee')  # Substitua pelo seu projeto
```

## 📊 Classes de Uso do Solo

O projeto reclassifica os dados do MapBiomas em 9 categorias principais:

| Código | Classe | Cor | Descrição |
|--------|--------|-----|-----------|
| 1 | Floresta (FF) | 🟢 | Formações florestais naturais |
| 2 | Vegetação Herbácea e Arbustiva (HSV) | 🟫 | Campos e cerrado |
| 3 | Pastagem (PA) | 🟡 | Áreas de pastagem |
| 4 | Agricultura (AG) | 🟣 | Cultivos agrícolas |
| 5 | **Floresta Plantada (FP)** | 🟤 | **Silvicultura e reflorestamento** |
| 6 | Mosaico de Usos | 🟨 | Uso misto agropecuário |
| 7 | Área Não Vegetada (NVA) | 🔴 | Solo exposto, urbano |
| 8 | Corpo d'Água | 🔵 | Rios, lagos, reservatórios |
| 9 | Não Observado (NOb) | ⚪ | Nuvens, sem dados |

## 🔧 Como Usar

O projeto segue um fluxo de trabalho dividido em **3 etapas principais**, aproveitando a computação em nuvem do Google Earth Engine para processar grandes volumes de dados do MapBiomas.

### Etapa 1: Criação do Buffer (Python/GEE)

Execute o notebook para criar o buffer ao redor das áreas de silvicultura:

```bash
jupyter lab python/notebook/floresta_plantada_maranhao_buffer_23.ipynb
```

**Principais operações:**
- Seleciona dados MapBiomas 2023 para o Maranhão
- Identifica pixels de silvicultura (classe 9 original)
- Vetoriza e cria buffer de 1km ao redor dessas áreas
- Exporta o buffer como asset no Google Earth Engine
- **Tempo estimado**: ~15-20 minutos

### Etapa 2: Análise Principal (Python/GEE)

Execute o notebook principal que usa o buffer criado na Etapa 1:

```bash
jupyter lab python/notebook/floresta_plantada_maranhao_93_23.ipynb
```

**Principais operações:**
- Carrega o buffer calculado na Etapa 1
- Seleciona anos de análise (1993, 2003, 2013, 2023)
- Reclassifica dados MapBiomas (69 → 9 classes)
- Calcula áreas por classe para cada ano
- Gera tabelas de contingência (one-step e multi-step)
- Exporta dados como CSV para `data/output/tables/`
- **Tempo estimado**: ~1 hora (múltiplas iterações + processamento GEE)

### Etapa 3: Visualizações e Análise de Intensidade (R/OpenLand)

Execute o script R de forma **interativa** no RStudio ou VS Code para análises estatísticas e visualizações:

```r
# Abra o arquivo no RStudio ou VS Code e execute de forma interativa
# Permite ajustar parâmetros de visualização conforme necessário
source("r/gee2OpenLand.r")  # Ou execute seções interativamente
```

**Recomendação**: Execute o código **seção por seção** para:
- Ajustar parâmetros de visualização (cores, tamanhos, labels)
- Personalizar gráficos conforme necessidades específicas
- Explorar resultados da análise de intensidade interativamente
- Modificar configurações de exportação (resolução, formato)

**Produtos gerados:**
- **Análise de intensidade** (interval, category, transition levels)
- **Chord Diagram**: fluxos de mudança one-step (1993-2023)
- **Sankey Diagrams**: transições one-step e multi-step
- **Bar Plot**: evolução temporal das classes
- **Net/Gross Plot**: ganhos e perdas líquidas e brutas
- **Exportação**: gráficos salvos em PNG de alta resolução

## 📈 Principais Produtos

### Dados de Saída (CSV)

- `multiStep_df_area.csv`: Áreas por classe para todos os anos analisados
- `multistep_contingency_results.csv`: Tabelas de contingência da série temporal (transições entre anos consecutivos)
- `oneStep_contingency_results.csv`: Tabela de contingência one-step (1993→2023)

### Visualizações e Análises

- **Mapas interativos**: Classificações de uso do solo (GeoPy/Geemap)
- **Análise de intensidade**: Interval, category e transition levels (OpenLand)
- **Chord Diagram**: Fluxos de mudanças de uso do solo one-step
- **Sankey Diagrams**: Transições multi-step e one-step
- **Evolution Bar Plot**: Evolução temporal das classes de uso do solo
- **Net/Gross Changes Plot**: Análise de ganhos e perdas por categoria

## 🎯 Metodologia

### Fluxo de Trabalho

1. **Preparação do Buffer (GEE)**:
   - Utiliza dados MapBiomas 2023 para identificar áreas de silvicultura
   - Cria buffer de 1km ao redor dessas áreas para análise localizada
   - Exporta como asset GEE para reutilização

2. **Processamento dos Dados (GEE)**:
   - Seleciona anos de interesse: 1993, 2003, 2013, 2023
   - Reclassifica 69 classes originais → 9 classes macro
   - Recorta dados pelo buffer da silvicultura
   - Calcula áreas e tabelas de contingência

3. **Análise e Visualização (R/OpenLand)**:
   - Importa dados CSV processados no GEE
   - Executa análise de intensidade de mudanças
   - Gera visualizações estáticas e interativas

### Especificações Técnicas

- **Dados de Entrada**: MapBiomas Collection 9 (1985-2023)
- **Período de Análise**: 1993, 2003, 2013, 2023 (intervalos decenais)
- **Área de Estudo**: Maranhão + buffer de 1km ao redor da silvicultura
- **Resolução Espacial**: 30 metros (dados Landsat)
- **Sistema de Coordenadas**: EPSG:4674 (SIRGAS 2000)
- **Processamento**: Google Earth Engine (computação em nuvem)
- **Análise Estatística**: R + OpenLand package

## 📝 Referências

- **MapBiomas**: [brasil.mapbiomas.org](https://brasil.mapbiomas.org/)
- **Google Earth Engine**: [earthengine.google.com](https://earthengine.google.com/)
- **OpenLand Package**: [CRAN OpenLand](https://cran.r-project.org/web/packages/OpenLand/)
- **MapBiomas Toolkit**: [GitHub](https://github.com/mapbiomas-brazil/user-toolkit)


## Notas Importantes

### Requisitos GEE
- **Conta Google Earth Engine**: Obrigatória e verificada
- **Projeto GEE Pessoal**: Atualize o ID nos notebooks (`ee-redgi03` → `seu-projeto`)
- **Cota de Processamento**: Operações podem consumir recursos significativos

### Tempo de Processamento
- **Etapa 1 (Buffer)**: ~15-20 minutos (criação + exportação do asset)
- **Etapa 2 (Análise)**: ~1 hora (processamento completo das séries temporais)
- **Etapa 3 (Visualizações)**: Interativo (ajustes conforme necessário)

### Limitações Técnicas
- **Timeouts GEE**: Em caso de timeout, reexecute a célula (processamento continua)
- **Assets GEE**: Dependem de conta pessoal ativa no Google Earth Engine

### Reprodutibilidade
- Dados fixos: MapBiomas Collection 9
- Parâmetros documentados no código
- Ambiente controlado via `uv.lock`
