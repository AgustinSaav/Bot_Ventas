"""
apps/bot/formatters.py
─────────────────────────────────────────────────────────────────
Convierte los dicts que devuelven las queries en mensajes
formateados para Telegram usando Markdown.

Separar el formato de la lógica permite cambiar cómo se ve
sin tocar las queries ni los handlers.
"""


def formato_ventas_mes(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"

    marcas = "\n".join(
        f"   • {marca}: {bultos} bultos"
        for marca, bultos in data["por_marca"].items()
    )

    return (
        f"📦 *Compras del mes*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Cliente:* {data['cliente_nom']}\n"
        f"📅 *Período:* {data['periodo']}\n\n"
        f"*Total:* {data['total_bultos']} bultos / {data['total_hl']} HL\n\n"
        f"*Detalle por marca:*\n{marcas}"
    )


def formato_marcas_compradas(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"

    detalle = "\n".join(
        f"   • {r['marca']} ({r['division']}): {r['bultos']} bultos"
        for r in data["detalle"]
    )

    return (
        f"🍺 *Marcas compradas*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Cliente:* {data['cliente_nom']}\n"
        f"📅 *Período:* {data['periodo']}\n\n"
        f"*{data['cantidad_marcas']} marca(s) comprada(s):*\n{detalle}"
    )


def formato_marcas_faltantes(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"

    periodos = ", ".join(data["periodos_analizados"])

    if data["cantidad_faltantes"] == 0:
        faltantes_txt = "✅ ¡Compra todas las marcas disponibles!"
    else:
        faltantes_txt = "\n".join(
            f"   • {marca}" for marca in data["marcas_faltantes"]
        )

    compradas_txt = ", ".join(data["marcas_que_compra"])

    return (
        f"❌ *Marcas faltantes*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Cliente:* {data['cliente_nom']}\n"
        f"📆 *Períodos analizados:* {periodos}\n\n"
        f"✅ *Compra:* {compradas_txt}\n\n"
        f"❌ *Le faltan {data['cantidad_faltantes']} marca(s):*\n{faltantes_txt}"
    )


def formato_resumen(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"

    meses = ", ".join(data["meses_activo"])
    marcas = ", ".join(data["marcas_historicas"])

    evolucion = "\n".join(
        f"   • {mes}: {bultos} bultos"
        for mes, bultos in data["evolucion_mensual"].items()
    )

    unidades = "\n".join(
        f"   • {un}: {bultos} bultos"
        for un, bultos in data["por_unidad_negocio"].items()
    )

    return (
        f"📊 *Resumen histórico*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Cliente:* {data['cliente_nom']}\n\n"
        f"📦 *Total histórico:* {data['total_bultos']} bultos / {data['total_hl']} HL\n"
        f"📅 *Meses activo:* {meses}\n"
        f"🏆 *Mejor mes:* {data['mejor_mes']} ({data['mejor_mes_bultos']} bultos)\n\n"
        f"*Evolución mensual:*\n{evolucion}\n\n"
        f"*Por unidad de negocio:*\n{unidades}\n\n"
        f"🍺 *Marcas históricas:* {marcas}"
    )
