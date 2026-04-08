"""
ventas/etl.py
─────────────────────────────────────────────────────────────────
Responsabilidad ÚNICA: leer un archivo Excel de Quilmes y
devolver un DataFrame limpio y normalizado.

No sabe nada de la base de datos ni del bot.
Si el formato del Excel cambia, solo se toca este archivo.
"""

import pandas as pd
from pathlib import Path


# ── Columnas que nos interesan, mapeadas por NOMBRE (no por posición)
# Si se agrega columnas extras, se ignoran automáticamente.
COLUMNAS_REQUERIDAS = {
    "Año/Mes":                    "anio_mes",
    "Código Cliente":             "cliente_cod",
    "Sector de Venta":            "cliente_nom",
    "Unidad de Negocio":          "unidad_negocio",
    "División":                   "division",
    "Calibre":                    "calibre",
    "Marca":                      "marca",
    "Cantidad Total en Bultos":   "bultos",
    "Cantidad Total en HL":       "hectolitros",
}

# Columna especial: nombre del cliente.
# Si la llamada es de forma distinta, probamos variantes.
VARIANTES_NOMBRE_CLIENTE = [
    "Nombre Cliente",
    "Razón Social",
    "Cliente",
    "Descripción Cliente",
]


def leer_excel(path: str | Path) -> pd.DataFrame:
    """
    Lee un Excel y devuelve un DataFrame limpio.

    Parámetros
    ----------
    path : str o Path
        Ruta al archivo .xlsx

    Retorna
    -------
    pd.DataFrame con columnas normalizadas y tipos correctos.

    Lanza
    -----
    FileNotFoundError  : si el archivo no existe.
    ValueError         : si faltan columnas requeridas.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {path}")

    # ── 1. Leer el Excel completo (todas las columnas, sin tocar nada)
    df_raw = pd.read_excel(
        path,
        dtype=str,
        header=1,         # todo como texto primero, evita que pandas
    )                       # "adivine" tipos y rompa códigos como "03"

    # ── 2. Verificar que las columnas requeridas estén presentes
    columnas_faltantes = [
        col for col in COLUMNAS_REQUERIDAS
        if col not in df_raw.columns
    ]
    if columnas_faltantes:
        raise ValueError(
            f"El Excel no tiene las columnas esperadas: {columnas_faltantes}\n"
            f"Columnas encontradas: {list(df_raw.columns)}"
        )

    # ── 3. Seleccionar solo las columnas que necesitamos
    df = df_raw[list(COLUMNAS_REQUERIDAS.keys())].copy()

    # ── 4. Detectar columna de nombre del cliente (es opcional pero útil)
    # nombre_col = _detectar_columna_nombre(df_raw)
    # if nombre_col:
    #     df["cliente_nom"] = df_raw[nombre_col].str.strip().str.upper()
    # else:
    #     # Si no existe, dejamos un placeholder para no romper las queries
    #     df["cliente_nom"] = "SIN NOMBRE"

    # ── 5. Renombrar columnas al nombre interno del proyecto
    df = df.rename(columns=COLUMNAS_REQUERIDAS)

    # ── 6. Limpiar y normalizar cada campo
    df = _normalizar(df)

    # ── 7. Eliminar filas completamente vacías
    df = df.dropna(subset=["cliente_cod", "anio_mes", "marca"])

    # ── 8. Agregar columna con el origen del archivo (útil para debug)
    df["archivo_origen"] = path.name

    return df


# ─────────────────────────────────────────────
# Funciones privadas
# ─────────────────────────────────────────────

def _detectar_columna_nombre(df_raw: pd.DataFrame) -> str | None:
    """Busca la columna de nombre de cliente probando variantes conocidas."""
    for variante in VARIANTES_NOMBRE_CLIENTE:
        if variante in df_raw.columns:
            return variante
    return None


def _normalizar(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia y tipifica todas las columnas."""

    # Texto: strip + uppercase
    cols_texto = ["anio_mes", "cliente_cod", "cliente_nom",
                  "unidad_negocio", "division", "calibre", "marca"]
    for col in cols_texto:
        df[col] = df[col].str.strip().str.upper()

    # Numéricos: convertir a float, los errores se vuelven 0
    df["bultos"]      = pd.to_numeric(df["bultos"],      errors="coerce").fillna(0.0)
    df["hectolitros"] = pd.to_numeric(df["hectolitros"], errors="coerce").fillna(0.0)

    # cliente_cod: aseguramos que sea string limpio (ej: "3", "18", "3D")
    df["cliente_cod"] = df["cliente_cod"].str.strip()

    return df


# ─────────────────────────────────────────────
# Ejecución directa para testear
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Uso: python etl.py ruta/al/archivo.xlsx")
        sys.exit(1)

    archivo = sys.argv[1]
    print(f"\n📂 Leyendo: {archivo}")

    df = leer_excel(archivo)

    print(f"✅ Filas cargadas  : {len(df):,}")
    print(f"📅 Períodos        : {sorted(df['anio_mes'].unique())}")
    print(f"👥 Clientes únicos : {df['cliente_cod'].nunique():,}")
    print(f"🍺 Marcas únicas   : {sorted(df['marca'].unique())}")
    print(f"\n── Primeras filas ──")
    print(df.head(5).to_string(index=False))
