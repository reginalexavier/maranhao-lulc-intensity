# Métodos e escolhas do novo fluxo

## Fonte e domínio

Fonte padrão: [MapBiomas Coleção 11 v3, cobertura 30 m](https://brasil.mapbiomas.org/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/),
bandas anuais `classification_YYYY`. O limite estadual vem exclusivamente da
camada declarada no GeoPackage. União preserva vazios e ilhas. O domínio não
depende das plantações observadas no ano final e não delimita, por si só, o
ecótono Amazônia–Cerrado.

O recorte analítico inclui o pixel quando seu centro pertence ao domínio,
usando `all_touched=False`. Células que cruzam a borda recebem a área inteira
se incluídas; a área rasterizada não precisa coincidir com a área vetorial
oficial do estado. Essa regra difere de integrações fracionárias de borda.

## Classes e ausências

`config/legend_col11.csv` é cópia da [legenda oficial](https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/legend_code_mapbiomas_brazil_collection_11.csv),
com URL, data de consulta e hash em `config/legend_col11.source.json`.
O crosswalk foi conferido para suas 33 classes. Códigos 0 e 27 são tratamentos
explícitos de ausência/compatibilidade, não entradas dessa legenda oficial.
Não transportar automaticamente códigos hierárquicos de outra coleção.

| Grupo | Sigla | Códigos originais incluídos |
| --- | --- | --- |
| 1 | FF | 3, 4, 5, 6, 7, 49 |
| 2 | HSV | 11, 12, 29, 32, 50, 77, 84 |
| 3 | PA | 15 |
| 4 | AG | 20, 35, 39, 40, 41, 46, 47, 48, 62 |
| 5 | FP | 9 |
| 6 | Mosaic | 21 |
| 7 | NVA | 23, 24, 25, 30, 75, 91 |
| 8 | Water | 31, 33 |

O agrupamento mantém o sentido da referência anterior e incorpora as classes
novas correspondentes. FF inclui formações savânicas, mangue, floresta alagável
e restinga arbórea; não significa apenas floresta ombrófila. Afloramento rochoso
permanece em HSV e aquicultura em Water para preservar o agrupamento adotado.
Isso não estabelece equivalência ecológica nem correspondência aos estratos
de amostragem de carbono.

NoData 255 representa máscara da fonte/externa. 0 e 27 são excluídos sem
imputação e aparecem nos diagnósticos. Valores válidos sem regra provocam erro
antes da publicação. A máscara analítica é a interseção da ROI rasterizada com
observações válidas em todas as **datas selecionadas**. A aquisição de um ano
intermediário ausente não altera uma análise que não seleciona esse ano.

Alterar as datas pode alterar a máscara comum; compare também os diagnósticos
de suporte ao avaliar cenários temporais diferentes. A máscara comum evita
domínio variável entre períodos de uma execução, mas não garante ausência de
viés de seleção por disponibilidade de observações.

## Áreas e contingências

Áreas são calculadas no elipsoide WGS84 pelos quatro cantos das células
nativas; cada linha compartilha o mesmo peso longitudinal. Os pesos são
convertidos de m² para km², sem reprojetar ou assumir 900 m² fixos. Contagens
inteiras e áreas ponderadas são produtos distintos. Não há arredondamento
intermediário.

Para cada par, cada pixel válido contribui exatamente a uma célula da matriz
origem→destino. Incluem-se persistências na diagonal e combinações de área
zero. Multistep compara pares consecutivos das datas escolhidas; onestep é
calculado diretamente dos extremos e não pela soma das matrizes intermediárias.
Os balanços exigem igualdade exata das contagens e `atol=1e-6 km²`, `rtol=1e-10`
para áreas. Suporte, marginais e áreas por data são conferidos antes de publicar.

Mapas de cinco em cinco anos mostram extremos observados, não todos os usos
intermediários nem conversão direta comprovada. A série anual adquirida permite
uma análise posterior de trajetórias/persistência; suas regras científicas
não foram implementadas por inferência desta reestruturação.

OpenLand usa FP como categoria de interesse de ganhos e FF como categoria de
interesse de perdas por padrão. Categorias n/m não precisam liderar os ganhos
ou perdas absolutos. Os referenciais uniformes são descritivos, sem teste de
significância, demonstração causal ou validação independente implícita.

## Referência anterior

Os produtos existentes de `data/output/` referem-se ao fluxo da Coleção 9,
extremos decenais e domínio condicionado a plantações de 2023 com buffer.
Mantêm-se preservados, sem atribuir a eles os parâmetros do fluxo novo.
Diferenças futuras podem refletir simultaneamente coleção, domínio, datas,
tratamento de ausências, grade e convenção de área. A implementação e seus
testes sintéticos não demonstram estabilidade científica entre esses desenhos.
