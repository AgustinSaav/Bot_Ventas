"""
ventas/datastore.py
─────────────────────────────────────────────────────────────────
Motor central de datos en memoria RAM.

Responsabilidades:
  - Mantener UN DataFrame global con TODO el histórico acumulado
  - Cargar y agregar nuevos archivos Excel sin perder los anteriores
  - Deduplicar para evitar contar el mismo mes dos veces
  - Proveer acceso thread-safe al DataFrame para el bot

El bot y las queries SOLO interactúan con este módulo.
Nunca leen archivos directamente.
"""

import threading
import pandas as pd
from pathlib import Path
from apps.ventas.etl import leer_excel


# ── Estado interno del módulo ──────────────────────────────────
_df: pd.DataFrame = pd.DataFrame()         # DataFrame global acumulado
_lock = threading.Lock()                   # Seguridad para múltiples usuarios
_archivos_cargados: list[str] = []         # Registro de archivos ya procesados


# ─────────────────────────────────────────────
# API pública
# ─────────────────────────────────────────────

def cargar_excel(path: str | Path) -> dict:
    """
    Carga un Excel nuevo y lo ACUMULA al histórico existente.

    Si el archivo ya fue cargado antes (mismo nombre), lo reemplaza
    para evitar duplicados al recargar el mismo mes.

    Retorna un dict con el resumen de la operación.
    """
    global _df, _archivos_cargados

    path = Path(path)
    df_nuevo = leer_excel(path)           # ETL: limpia y normaliza

    with _lock:
        nombre = path.name

        if not _df.empty and nombre in _archivos_cargados:
            # Reemplazar: sacar las filas del archivo anterior y poner las nuevas
            _df = _df[_df["archivo_origen"] != nombre]
            _archivos_cargados.remove(nombre)
            operacion = "reemplazado"
        else:
            operacion = "agregado"

        # Concatenar el nuevo DataFrame al histórico
        _df = pd.concat([_df, df_nuevo], ignore_index=True)
        _archivos_cargados.append(nombre)

        # Deduplicar por clave de negocio (por si el mismo Excel se cargó dos veces)
        clave_unica = ["anio_mes", "cliente_cod", "marca", "calibre", "division"]
        filas_antes = len(_df)
        _df = _df.drop_duplicates(subset=clave_unica, keep="last")
        duplicados_eliminados = filas_antes - len(_df)

    resumen = {
        "archivo": nombre,
        "operacion": operacion,
        "filas_nuevas": len(df_nuevo),
        "total_historico": len(_df),
        "duplicados_eliminados": duplicados_eliminados,
        "periodos": sorted(_df["anio_mes"].unique().tolist()),
        "clientes_unicos": _df["cliente_cod"].nunique(),
    }

    print(
        f"✅ [{nombre}] {operacion} | "
        f"Filas nuevas: {len(df_nuevo):,} | "
        f"Total histórico: {len(_df):,} filas | "
        f"Períodos: {resumen['periodos']}"
    )

    return resumen


def cargar_directorio(directorio: str | Path) -> list[dict]:
    """
    Carga TODOS los Excel de un directorio de una sola vez.
    Útil para la carga inicial o para migrar histórico.

    Retorna lista de resúmenes por archivo.
    """
    directorio = Path(directorio)
    archivos = sorted(directorio.glob("*.xlsx"))

    if not archivos:
        print(f"⚠️  No se encontraron archivos .xlsx en: {directorio}")
        return []

    resultados = []
    for archivo in archivos:
        try:
            resumen = cargar_excel(archivo)
            resultados.append(resumen)
        except Exception as e:
            print(f"❌ Error al cargar {archivo.name}: {e}")
            resultados.append({"archivo": archivo.name, "error": str(e)})

    return resultados


def get_df() -> pd.DataFrame:
    """
    Retorna el DataFrame completo (solo lectura).
    Todas las queries deben usar esta función.
    """
    with _lock:
        return _df.copy()   # .copy() protege el original de modificaciones accidentales


def estado() -> dict:
    """
    Resumen del estado actual del datastore.
    Útil para el comando /estado del bot.
    """
    with _lock:
        if _df.empty:
            return {"cargado": False, "mensaje": "Sin datos cargados"}

        return {
            "cargado": True,
            "total_filas": len(_df),
            "clientes_unicos": _df["cliente_cod"].nunique(),
            "marcas_unicas": _df["marca"].nunique(),
            "periodos": sorted(_df["anio_mes"].unique().tolist()),
            "archivos_cargados": _archivos_cargados.copy(),
        }


def limpiar() -> None:
    """Resetea el datastore. Útil para tests."""
    global _df, _archivos_cargados
    with _lock:
        _df = pd.DataFrame()
        _archivos_cargados = []


# ─────────────────────────────────────────────
# Ejecución directa para testear
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) < 2:
        print("Uso: python datastore.py archivo1.xlsx [archivo2.xlsx ...]")
        sys.exit(1)

    for archivo in sys.argv[1:]:
        resumen = cargar_excel(archivo)
        print(json.dumps(resumen, indent=2, ensure_ascii=False))

    print("\n── Estado final del datastore ──")
    print(json.dumps(estado(), indent=2, ensure_ascii=False))
