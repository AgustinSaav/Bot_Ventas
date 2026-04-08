"""
ventas/queries.py
─────────────────────────────────────────────────────────────────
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


# ─────────────────────────────────────────────────────────────
# 1. ¿Cuánto compró el cliente X en el mes Y?
# ─────────────────────────────────────────────────────────────

def ventas_cliente_mes(cliente_cod: str, anio_mes: str) -> dict:
    """
    Resumen de compras de un cliente en un período específico.

    Ejemplo de uso:
        ventas_cliente_mes("3", "2026/03")
    """
    df = get_df()
    cod = cliente_cod.strip().upper()
    periodo = anio_mes.strip().upper()

    filtro = df[
        (df["cliente_cod"] == cod) &
        (df["anio_mes"] == periodo)
    ]

    if filtro.empty:
        return {
            "error": f"No hay datos para el cliente {cod} en el período {periodo}."
        }

    return {
        "cliente_cod": cod,
        "cliente_nom": filtro["cliente_nom"].iloc[0],
        "periodo": periodo,
        "total_bultos": float(round(filtro["bultos"].sum(), 2)),
        "total_hl": float(round(filtro["hectolitros"].sum(), 2)),
        "por_marca": (
            filtro.groupby("marca")["bultos"]
            .sum()
            .round(2)
            .sort_values(ascending=False)
            .to_dict()
        ),
    }


# ─────────────────────────────────────────────────────────────
# 2. ¿Qué marcas compró el cliente X en el mes Y?
# ─────────────────────────────────────────────────────────────

def marcas_compradas_mes(cliente_cod: str, anio_mes: str) -> dict:
    """
    Lista de marcas que compró un cliente en un período, con detalle.
    """
    df = get_df()
    cod = cliente_cod.strip().upper()
    periodo = anio_mes.strip().upper()

    filtro = df[
        (df["cliente_cod"] == cod) &
        (df["anio_mes"] == periodo)
    ]

    if filtro.empty:
        return {
            "error": f"No hay datos para el cliente {cod} en {periodo}."
        }

    detalle = (
        filtro.groupby(["marca", "division"])
        .agg(bultos=("bultos", "sum"), hl=("hectolitros", "sum"))
        .round(2)
        .reset_index()
        .sort_values("bultos", ascending=False)
        .to_dict(orient="records")
    )

    return {
        "cliente_cod": cod,
        "cliente_nom": filtro["cliente_nom"].iloc[0],
        "periodo":     periodo,
        "cantidad_marcas": filtro["marca"].nunique(),
        "detalle":     detalle,
    }


# ─────────────────────────────────────────────────────────────
# 3. ¿Qué marcas le faltan comprar al cliente X?
# ─────────────────────────────────────────────────────────────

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

    if compras_cliente.empty:
        # Verificar si el cliente existe en algún período
        existe = df[df["cliente_cod"] == cod]
        if existe.empty:
            return {"error": f"Cliente {cod} no encontrado en el histórico."}
        return {
            "error": f"Cliente {cod} no tuvo compras en los períodos {periodos_a_analizar}."
        }

    marcas_compradas = set(compras_cliente["marca"].unique())
    marcas_sin_compra = sorted(todas_las_marcas - marcas_compradas)

    return {
        "cliente_cod": cod,
        "cliente_nom": compras_cliente["cliente_nom"].iloc[0],
        "periodos_analizados": periodos_a_analizar,
        "marcas_que_compra": sorted(marcas_compradas),
        "marcas_faltantes": marcas_sin_compra,
        "cantidad_faltantes": len(marcas_sin_compra),
    }


# ─────────────────────────────────────────────────────────────
# 4. Resumen histórico completo del cliente
# ─────────────────────────────────────────────────────────────

def resumen_historico_cliente(cliente_cod: str) -> dict:
    """
    Vista completa del cliente: todo su histórico disponible.
    """
    df = get_df()
    cod = cliente_cod.strip().upper()

    filtro = df[df["cliente_cod"] == cod]

    if filtro.empty:
        return {"error": f"Cliente {cod} no encontrado en el histórico."}

    # Evolución mensual de bultos
    evolucion = (
        filtro.groupby("anio_mes")["bultos"]
        .sum()
        .round(2)
        .sort_index()
        .to_dict()
    )

    # Mejor mes
    mejor_mes = max(evolucion, key=evolucion.get)

    return {
        "cliente_cod": cod,
        "cliente_nom": filtro["cliente_nom"].iloc[0],
        "total_bultos": float(round(filtro["bultos"].sum(), 2)),
        "total_hl": float(round(filtro["hectolitros"].sum(), 2)),
        "meses_activo": sorted(filtro["anio_mes"].unique().tolist()),
        "mejor_mes": mejor_mes,
        "mejor_mes_bultos": evolucion[mejor_mes],
        "marcas_historicas": sorted(filtro["marca"].unique().tolist()),
        "evolucion_mensual": evolucion,
        "por_unidad_negocio": (
            filtro.groupby("unidad_negocio")["bultos"]
            .sum()
            .round(2)
            .sort_values(ascending=False)
            .to_dict()
        ),
    }


# ─────────────────────────────────────────────────────────────
# 5. Buscar cliente por código o nombre parcial
#    (fallback sin ChromaDB, para búsqueda exacta)
# ─────────────────────────────────────────────────────────────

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


# ─────────────────────────────────────────────────────────────
# 6. Último período disponible en el dataset
#    (útil para que el bot sugiera el mes por defecto)
# ─────────────────────────────────────────────────────────────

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


# ─────────────────────────────────────────────────────────────
# Ejecución directa para testear sin bot ni Django
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    import json
    from apps.ventas.datastore import cargar_excel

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
