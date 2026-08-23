"""
Convierte los dicts que devuelven las queries en mensajes
formateados para Telegram usando Markdown.

Separar el formato de la lógica permite cambiar cómo se ve
sin tocar las queries ni los handlers.
"""

def formato_marcas_compradas(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"

    secciones = []
    for unidad, marcas in data["por_unidad"].items():
        lineas = "\n".join(
            f"   • {marca}: {bultos} bultos"
            for marca, bultos in marcas.items()
        )
        secciones.append(f"*{unidad}*\n{lineas}")
 
    detalle = "\n\n".join(secciones)

    return (
        f"🍺 *Marcas compradas*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Cliente:* {data['cliente_cod']}\n"
        f"📅 *Período:* {data['periodo']}\n\n"
        f"📦 *{data['cantidad_marcas']} marca(s) comprada(s)*\n\n"
        f"{detalle}"
    )


def formato_marcas_faltantes(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"
 
    periodos = ", ".join(data["periodos_analizados"])
 
    if data["total_faltantes"] == 0:
        detalle = "✅ ¡Compra todas las marcas disponibles!"
    else:
        secciones = []
        for unidad, marcas in data["faltantes_por_unidad"].items():
            lineas = "\n".join(f"   • {m}" for m in marcas)
            secciones.append(f"*{unidad}*\n{lineas}")
        detalle = "\n\n".join(secciones)
 
    return (
        f"❌ *Marcas faltantes*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Cod {data['cliente_cod']} — {data['cliente_nom']}\n"
        f"📆 *Períodos analizados:* {periodos}\n\n"
        f"❌ *Le faltan {data['total_faltantes']} marca(s):*\n\n"
        f"{detalle}"
    )


def formato_resumen(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"
 
    # Total por unidad de negocio
    total_unidad = "\n".join(
        f"   • {un}: {bultos} bultos"
        for un, bultos in data["total_por_unidad"].items()
    )
 
    # Top 4 marcas por unidad en el último mes
    secciones_top = []
    for unidad, items in data["top_por_unidad"].items():
        lineas = "\n".join(
            f"   {i+1}. {r['marca']} ({r['division']}): {r['bultos']} bultos"
            for i, r in enumerate(items)
        )
        secciones_top.append(f"*{unidad}*\n{lineas}")
 
    top_txt = "\n\n".join(secciones_top)
 
    return (
        f"📊 *Resumen histórico*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Cod {data['cliente_cod']} — {data['cliente_nom']}\n\n"
        f"📦 *Total histórico por unidad de negocio:*\n{total_unidad}\n"
        f"*Total:* {data['total_bultos']} bultos / {data['total_hl']} HL\n\n"
        f"🏆 *Top 4 marcas — {data['ultimo_mes']}:*\n\n"
        f"{top_txt}"
    )

def formato_convivencia(data: dict) -> str:
    if "error" in data:
        return f"⚠️ {data['error']}"
 
    lineas = []
    for marca, estado in data["estado_marcas"].items():
        if estado["convivencia_ok"]:
            lineas.append(f"✅ *{marca}*: tiene 1.5L y 2L")
        else:
            faltantes = " y ".join(
                c.replace("1500 CC PET", "1.5L").replace("2000 CC PET", "2L")
                for c in estado["faltantes"]
            )
            tiene = []
            if estado["tiene_1500"]:
                tiene.append("1.5L ✅")
            if estado["tiene_2000"]:
                tiene.append("2L ✅")
 
            tiene_txt = f" (tiene: {', '.join(tiene)})" if tiene else ""
            lineas.append(f"❌ *{marca}*: le falta {faltantes}{tiene_txt}")
 
    detalle = "\n".join(lineas)
 
    if data["convivencia_efectiva"]:
        estado_global = "✅ *Convivencia EFECTIVA*"
        conclusion = "El cliente ya tiene al menos una marca con ambas presentaciones."
    else:
        estado_global = "❌ *Convivencia NO efectiva*"
        conclusion = "Ninguna marca tiene ambas presentaciones. Oportunidad de venta."
 
    return (
        f"🔄 *Convivencia 1.5L y 2L*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Cod {data['cliente_cod']} — {data['cliente_nom']}\n"
        f"📅 *Período:* {data['periodo']}\n\n"
        f"{detalle}\n\n"
        f"{estado_global}\n"
        f"_{conclusion}_"
    )