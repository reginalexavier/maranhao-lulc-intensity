import ee
import pandas as pd

# funções utilitárias para o Google Earth Engine


def vectorize_and_buffer(
    image, classe, geometry, scale=30, buffer_distance=5000, do_union=True
):
    """
    Vetoriza uma classe específica de uma imagem e gera um buffer ao redor dos polígonos.
    Pode realizar o merge (union) dos buffers, se desejado.

    Args:
        image (ee.Image): Imagem de entrada (com apenas a banda de interesse).
        classe (int): Valor da classe a ser vetorizada.
        geometry (ee.Geometry): Geometria de recorte.
        scale (int, optional): Resolução espacial. Padrão: 30.
        buffer_distance (int, optional): Distância do buffer em metros. Padrão: 5000.
        do_union (bool, optional): Se True, faz merge dos buffers. Padrão: True.

    Returns:
        ee.FeatureCollection: Polígonos vetorizados com buffer (e merge, se escolhido).
    """
    # Mascara apenas a classe desejada
    image_masked = image.updateMask(image.eq(classe))
    # Vetoriza
    vectors = image_masked.reduceToVectors(
        geometry=geometry,
        scale=scale,
        geometryType="polygon",
        eightConnected=False,
        maxPixels=1e13,
        bestEffort=True,
        labelProperty="class",
    ).map(lambda f: f.set("class", ee.Number(classe)))
    # Se buffer_distance for 0, retorna apenas os vetores unidos (union)
    if buffer_distance == 0:
        return vectors.union(maxError=1) if do_union else vectors
    # Buffer
    vectors_buffer = vectors.map(
        lambda f: f.buffer(buffer_distance).set("class", ee.Number(classe))
    )
    # Union opcional
    if do_union:
        return vectors_buffer.union(maxError=1)
    else:
        return vectors_buffer



def reclassify_image(image, from_list, to_list, default_value=0):
    """
    Reclassifica todas as bandas de uma imagem com base em listas de valores antigos e novos.

    Args:
        image (ee.Image): Imagem de entrada com múltiplas bandas.
        from_list (list): Lista de classes originais.
        to_list (list): Lista de classes reclassificadas correspondentes.
        default_value (int, optional): Valor padrão para pixels sem correspondência. Padrão é 0.

    Returns:
        ee.Image: Imagem com todas as bandas reclassificadas.
    """
    band_names = image.bandNames()

    def reclassify_band(band_name):
        band = image.select(band_name)
        return band.remap(from_list, to_list, default_value).rename(band_name)

    reclassified_bands = band_names.map(
        lambda band_name: reclassify_band(ee.String(band_name))
    )

    return ee.ImageCollection(reclassified_bands).toBands().rename(band_names)



def contingency_table(image, roi, crs="EPSG:4326"):
    """
    Calcula uma tabela de contingência para uma imagem com duas bandas, representando a transição entre duas classes.
    Args:
        image (ee.Image): Imagem com duas bandas representando classes antes e depois.
        roi (ee.Geometry): Região de interesse para o cálculo.
        crs_ (str, optional): Sistema de referência de coordenadas a ser usado. Padrão é "EPSG:4326".
    Returns:
        pd.DataFrame: DataFrame contendo a tabela de contingência com as colunas 'from', 'to', 'area_km2', 'Name', 'yearFrom', 'yearTo', 'interval'.
    """

    # Obtém os nomes das bandas
    band_names = image.bandNames().getInfo()
    y1 = int("".join(filter(str.isdigit, band_names[0])))
    y2 = int("".join(filter(str.isdigit, band_names[1])))
    interval = y2 - y1
    name = f"{y1}-to-{y2}"

    # Criar uma banda de transição combinando "antes" e "depois"
    before = image.select(0)  # Primeira banda (antes)
    after = image.select(1)  # Segunda banda (depois)
    transition = (
        before.multiply(1000).add(after).rename("transition")
    )  # Cria ID único para cada transição

    # Calcula a área por transição
    area_image = ee.Image.pixelArea().addBands(transition)
    cross_table = area_image.reduceRegion(
        reducer=ee.Reducer.sum().group(
            groupField=1,  # Agrupar com base na banda de transição
            groupName="Transition",
        ),
        geometry=roi,
        scale=30,
        crs=crs,
        maxPixels=1e15,
    ).get("groups")

    # Se não houver dados, retorna um DataFrame vazio
    if cross_table is None:
        return pd.DataFrame(
            columns=["from", "to", "area_km2", "Name", "yearFrom", "yearTo", "interval"]
        )

    contingency_list = cross_table.getInfo()

    # Criar DataFrame base
    records = []
    for entry in contingency_list:
        transition_code = entry["Transition"]
        area_km2 = round(entry["sum"] / 1e6, 3)  # Converter de m² para km²
        from_class = transition_code // 1000  # Extrai classe inicial
        to_class = transition_code % 1000  # Extrai classe final
        records.append({"from": from_class, "to": to_class, "area_km2": area_km2})

    df = pd.DataFrame(records)

    # Adicionar metadados
    df["yearFrom"] = y1
    df["yearTo"] = y2
    df["interval"] = interval

    return df


def calculate_area(image, roi, crs="EPSG:4326"):
    """Calcula a área de cada classe em uma imagem dentro de uma região de interesse (ROI).
    Args:
        image (ee.Image): Imagem com múltiplas bandas representando diferentes classes.
        roi (ee.Geometry): Região de interesse para o cálculo da área.
        crs (str, optional): Sistema de referência de coordenadas a ser usado. Padrão é "EPSG:4326".
    Returns:
        pd.DataFrame: DataFrame contendo as classes, áreas em km² e o nome da banda.
    """

    # Obtém o nome da banda
    band_name = image.bandNames().get(0).getInfo()

    # Calcula a área por classe
    area_image = ee.Image.pixelArea().addBands(image)
    class_areas = area_image.reduceRegion(
        reducer=ee.Reducer.sum().group(groupField=1, groupName="Class"),
        geometry=roi,
        scale=30,
        crs=crs,
        maxPixels=1e15,
    ).get("groups")

    # Se não houver dados, retorna um DataFrame vazio
    if class_areas is None:
        return pd.DataFrame(columns=["class", "area_km2", "band_name"])

    class_areas_list = class_areas.getInfo()

    # Criar DataFrame base
    records = []
    for entry in class_areas_list:
        class_id = entry["Class"]
        area_km2 = round(entry["sum"] / 1e6, 3)  # Converter para km²
        records.append(
            {"class": class_id, "area_km2": area_km2, "band_name": band_name}
        )

    df = pd.DataFrame(records)

    return df