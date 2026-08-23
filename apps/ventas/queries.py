"""
Todas las consultas analíticas sobre el DataFrame en memoria.
Reglas de este módulo:
  - Cada función recibe parámetros simples (strings, ints)
  - Cada función retorna un dict o list serializable
  - Nunca levanta excepciones al usuario: devuelve {"error": "..."}
  - No sabe nada del bot ni de Telegram
  - Agregar una consulta nueva = agregar una función acá
"""

import pandas as pd
from apps.ventas.datastore import get_df
import sys
import json
from apps.ventas.datastore import cargar_excel

# 1. ¿Qué marcas compró el cliente X en el mes Y?
def marcas_compradas_mes(cliente_cod: str, anio_mes: str) -> dict:

    #Lista de marcas que compró un cliente en un período, con detalle.
    df = get_df()
    cod = cliente_cod.strip().upper()
    periodo = anio_mes.strip().upper()
 
    filtro = df[
        (df["cliente_cod"] == cod) &
        (df["anio_mes"] == periodo)
    ]
 
    if filtro.empty:
        return {"error": f"No hay datos para el cliente {cod} en {periodo}."}
 
    # Agrupar por unidad de negocio → marcas con bultos
    por_unidad = {}
    for unidad, grupo in filtro.groupby("unidad_negocio"):
        marcas = (
            grupo.groupby("marca")["bultos"]
            .sum()
            .round(2)
            .sort_values(ascending=False)
            .to_dict()
        )
        por_unidad[unidad] = marcas
 
    return {
        "cliente_cod": cod,
        "cliente_nom": filtro["cliente_nom"].iloc[0],
        "periodo": periodo,
        "cantidad_marcas": filtro["marca"].nunique(),
        "por_unidad": por_unidad,
    }

# 2. ¿Qué marcas le faltan comprar al cliente X?
def marcas_faltantes(cliente_cod: str, ultimos_meses: int = 3) -> dict:
    """
    Marcas del catálogo total que el cliente NO compró
    en los últimos N meses disponibles en el histórico.

    Útil para que el vendedor detecte oportunidades de venta.
    """
    df = get_df()
    cod = cliente_cod.strip().upper()

    # Tomar los últimos N períodos disponibles en el dataset
    periodos_disponibles = sorted(df["anio_mes"].unique())
    periodos_a_analizar  = periodos_disponibles[-ultimos_meses:]

    # Todas las marcas que existen en el sistema
    todas_las_marcas = set(df["marca"].unique())

    # Marcas que compró este cliente en ese rango
    compras_cliente = df[
        (df["cliente_cod"] == cod) &
        (df["anio_mes"].isin(periodos_a_analizar))
    ]

    # Verificar si el cliente existe en algún período
    if compras_cliente.empty:
        existe = df[df["cliente_cod"] == cod]
        if existe.empty:
            return {"error": f"Cliente {cod} no encontrado en el histórico."}
        return {"error": f"Cliente {cod} sin compras en {periodos_a_analizar}."}

    # Todas las marcas por unidad de negocio en el sistema
    todas_por_unidad = (
        df.groupby("unidad_negocio")["marca"]
        .apply(lambda x: set(x.unique()))
        .to_dict()
    )

    # Marcas que compró este cliente por unidad de negocio
    compradas_por_unidad = (
        compras_cliente.groupby("unidad_negocio")["marca"]
        .apply(lambda x: set(x.unique()))
        .to_dict()
    )
        
    # Calcular faltantes por unidad de negocio
    faltantes_por_unidad = {}
    for unidad, todas in todas_por_unidad.items():
        compradas = compradas_por_unidad.get(unidad, set())
        faltantes = sorted(todas - compradas)
        if faltantes:
            faltantes_por_unidad[unidad] = faltantes
 
    total_faltantes = sum(len(v) for v in faltantes_por_unidad.values())


    return {
        "cliente_cod": cod,
        "cliente_nom": compras_cliente["cliente_nom"].iloc[0],
        "periodos_analizados": periodos_a_analizar,
        "faltantes_por_unidad": faltantes_por_unidad,
        "total_faltantes": total_faltantes,
    }

# 3. Resumen histórico completo del cliente
def resumen_historico_cliente(cliente_cod: str) -> dict:
    """
    Vista completa del cliente: todo su histórico disponible.
    """
    df = get_df()
    cod = cliente_cod.strip().upper()

    filtro = df[df["cliente_cod"] == cod]

    if filtro.empty:
        return {"error": f"Cliente {cod} no encontrado en el histórico."}

    # Total por unidad de negocio
    total_por_unidad = (
        filtro.groupby("unidad_negocio")["bultos"]
        .sum()
        .round(2)
        .sort_values(ascending=False)
        .to_dict()
    )

    # Top 4 marcas + producto (division) por unidad de negocio en el último mes
    ultimo_mes = sorted(filtro["anio_mes"].unique())[-1]
    filtro_mes = filtro[filtro["anio_mes"] == ultimo_mes]

    top_por_unidad = {}
    for unidad, grupo in filtro_mes.groupby("unidad_negocio"):
        top = (
            grupo.groupby(["marca", "division"])
            .agg(bultos=("bultos", "sum"))
            .round(2)
            .reset_index()
            .sort_values("bultos", ascending=False)
            .head(4)
            .to_dict(orient="records")
        )
        top_por_unidad[unidad] = top

    return {
        "cliente_cod": cod,
        "cliente_nom": filtro["cliente_nom"].iloc[0],
        "total_bultos": float(round(filtro["bultos"].sum(), 2)),
        "total_hl": float(round(filtro["hectolitros"].sum(), 2)),
        "total_por_unidad": total_por_unidad,
        "ultimo_mes": ultimo_mes,
        "top_por_unidad": top_por_unidad,
    }

# 4. Buscar cliente por código o nombre parcial
#    (fallback sin ChromaDB, para búsqueda exacta)
def buscar_cliente(texto: str) -> list[dict]:
    """
    Busca clientes cuyo código o nombre contenga el texto dado.
    Devuelve hasta 5 coincidencias.

    Nota: para búsqueda semántica avanzada se usa vectorstore/search.py
    """
    df = get_df()
    texto = texto.strip().upper()

    por_codigo = df[df["cliente_cod"] == texto]
    por_nombre = df[df["cliente_nom"].str.contains(texto, na=False)]

    coincidencias = pd.concat([por_codigo, por_nombre]).drop_duplicates("cliente_cod")

    if coincidencias.empty:
        return []

    return (
        coincidencias[["cliente_cod", "cliente_nom"]]
        .drop_duplicates()
        .head(5)
        .to_dict(orient="records")
    )

# 6. Último período disponible en el dataset
#    (útil para que el bot sugiera el mes por defecto)
def ultimo_periodo() -> str | None:
    """Retorna el período más reciente cargado, ej: '2026/03'"""
    df = get_df()
    if df.empty:
        return None
    return sorted(df["anio_mes"].unique())[-1]


def periodos_disponibles() -> list[str]:
    """Lista todos los períodos cargados, ordenados."""
    df = get_df()
    if df.empty:
        return []
    return sorted(df["anio_mes"].unique().tolist())

def convivencia_1500_2000(cliente_cod: str) -> dict:
    """
    Analiza la convivencia 1.5L y 2L para PEPSI, 7UP y PASO DE LOS TOROS.
 
    Convivencia efectiva = el cliente compró 1500CC PET Y 2000CC PET
    de al menos UNA de las tres marcas en el mes actual.
 
    """
    df = get_df()
    cod = cliente_cod.strip().upper()
 
    # Período actual
    periodo = sorted(df["anio_mes"].unique())[-1]
 
    MARCAS_OBJETIVO  = ["PEPSI", "7 UP", "PASO DE LOS TOROS"]
    CALIBRES_OBJETIVO = ["1500 CC PET", "2000 CC PET"]
 
    filtro = df[
        (df["cliente_cod"] == cod) &
        (df["anio_mes"] == periodo) &
        (df["marca"].isin(MARCAS_OBJETIVO)) &
        (df["calibre"].isin(CALIBRES_OBJETIVO))
    ]
 
    if filtro.empty:
        existe = df[df["cliente_cod"] == cod]
        if existe.empty:
            return {"error": f"Cliente {cod} no encontrado."}
        cliente_nom = existe["cliente_nom"].iloc[0]
    else:
        cliente_nom = filtro["cliente_nom"].iloc[0]
 
    # Analizar cada marca
    estado_marcas = {}
    for marca in MARCAS_OBJETIVO:
        calibres_comprados = set(
            filtro[filtro["marca"] == marca]["calibre"].unique()
        )
        tiene_1500 = "1500 CC PET" in calibres_comprados
        tiene_2000 = "2000 CC PET" in calibres_comprados
        convivencia_ok = tiene_1500 and tiene_2000
 
        faltantes = []
        if not tiene_1500:
            faltantes.append("1500 CC PET")
        if not tiene_2000:
            faltantes.append("2000 CC PET")
 
        estado_marcas[marca] = {
            "tiene_1500": tiene_1500,
            "tiene_2000": tiene_2000,
            "convivencia_ok": convivencia_ok,
            "faltantes": faltantes,
        }
 
    # Convivencia global efectiva = al menos una marca con ambos calibres
    convivencia_efectiva = any(
        v["convivencia_ok"] for v in estado_marcas.values()
    )
 
    return {
        "cliente_cod": cod,
        "cliente_nom": cliente_nom,
        "periodo": periodo,
        "estado_marcas": estado_marcas,
        "convivencia_efectiva": convivencia_efectiva,
    }

# Ejecución directa para testear sin bot ni Django
if __name__ == "__main__":

    if len(sys.argv) < 3:
        print("Uso: python queries.py archivo.xlsx codigo_cliente")
        print("Ejemplo: python queries.py ventas_2026_03.xlsx 3")
        sys.exit(1)

    cargar_excel(sys.argv[1])
    cod = sys.argv[2]
    periodo = ultimo_periodo()

    print(f"\n── Período más reciente: {periodo} ──\n")

    print("1. Ventas del mes:")
    print(json.dumps(ventas_cliente_mes(cod, periodo), indent=2, ensure_ascii=False))

    print("\n2. Marcas compradas:")
    print(json.dumps(marcas_compradas_mes(cod, periodo), indent=2, ensure_ascii=False))

    print("\n3. Marcas faltantes:")
    print(json.dumps(marcas_faltantes(cod), indent=2, ensure_ascii=False))

    print("\n4. Resumen histórico:")
    print(json.dumps(resumen_historico_cliente(cod), indent=2, ensure_ascii=False))

