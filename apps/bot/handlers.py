"""
apps/bot/handlers.py
─────────────────────────────────────────────────────────────────
Lógica completa del bot de Telegram.

Flujo de la conversación:
  /start
    → pide código o nombre del cliente   (estado: ESPERANDO_CLIENTE)
    → muestra menú de opciones           (estado: ESPERANDO_OPCION)
    → ejecuta la consulta y muestra resultado
    → ofrece volver al menú o buscar otro cliente

Seguridad:
  - Cada mensaje verifica que el telegram_id esté en la whitelist
  - Si no está registrado, responde con acceso denegado + su ID
"""

import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)
from django.conf import settings
from asgiref.sync import sync_to_async

from apps.ventas.queries import (
    buscar_cliente,
    ventas_cliente_mes,
    marcas_compradas_mes,
    marcas_faltantes,
    resumen_historico_cliente,
    ultimo_periodo,
)
from apps.bot.keyboards import menu_consultas, menu_confirmacion_cliente, menu_volver
from apps.bot.formatters import (
    formato_ventas_mes,
    formato_marcas_compradas,
    formato_marcas_faltantes,
    formato_resumen,
)

logger = logging.getLogger(__name__)

# ── Estados de la conversación ─────────────────────────────────
ESPERANDO_CLIENTE = 1
ESPERANDO_OPCION  = 2


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

# ✅ Como debe quedar
@sync_to_async
def _verificar_acceso(telegram_id: int):
    from apps.clientes.models import Vendedor
    try:
        vendedor = Vendedor.objects.get(telegram_id=telegram_id, activo=True)
        return True, vendedor
    except Vendedor.DoesNotExist:
        return False, None


@sync_to_async
def _guardar_log(vendedor, tipo: str, cliente_cod: str = ""):
    try:
        from apps.clientes.models import LogConsulta
        LogConsulta.objects.create(
            vendedor=vendedor,
            tipo_consulta=tipo,
            cliente_cod=cliente_cod,
        )
    except Exception as e:
        logger.error(f"Error guardando log: {e}")


# ─────────────────────────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Comando /start — verifica acceso y pide el cliente."""
    telegram_id = update.effective_user.id
    tiene_acceso, vendedor = await _verificar_acceso(telegram_id)

    if not tiene_acceso:
        await update.message.reply_text(
            f"🚫 *No tenés acceso a MonBot.*\n\n"
            f"Tu Telegram ID es: `{telegram_id}`\n"
            f"Enviáselo al administrador para que te registre.",
            parse_mode="Markdown"
        )
        return ConversationHandler.END

    # Guardar vendedor en el contexto para usarlo durante la conversación
    context.user_data["vendedor"] = vendedor

    periodo = ultimo_periodo()
    periodo_txt = f"Período disponible: *{periodo}*" if periodo else "⚠️ Sin datos cargados aún"

    await update.message.reply_text(
        f"👋 Hola *{vendedor.nombre}*\\! Bienvenido a MonBot\\.\n\n"
        f"📊 {periodo_txt}\n\n"
        f"Ingresá el *código* o *nombre* del cliente\\:",
        parse_mode="MarkdownV2"
    )
    return ESPERANDO_CLIENTE


async def recibir_cliente(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Recibe el texto del cliente y busca coincidencias."""
    texto = update.message.text.strip()
    vendedor = context.user_data.get("vendedor")

    if not vendedor:
        await update.message.reply_text("⚠️ Sesión expirada. Escribí /start para comenzar.")
        return ConversationHandler.END

    # Buscar el cliente
    resultados = buscar_cliente(texto)

    if not resultados:
        await update.message.reply_text(
            f"🔍 No encontré ningún cliente con *{texto}*\\.\n\n"
            f"Intentá con el código numérico o parte del nombre\\:",
            parse_mode="MarkdownV2"
        )
        return ESPERANDO_CLIENTE

    if len(resultados) == 1:
        # Un solo resultado — confirmar directamente
        cliente = resultados[0]
        context.user_data["cliente_cod"] = cliente["cliente_cod"]
        context.user_data["cliente_nom"] = cliente["cliente_nom"]

        await update.message.reply_text(
            f"✅ Cliente encontrado:\n\n"
            f"👤 *{cliente['cliente_nom']}* (cod: {cliente['cliente_cod']})\n\n"
            f"¿Qué querés consultar?",
            parse_mode="Markdown",
            reply_markup=menu_consultas()
        )
        return ESPERANDO_OPCION

    else:
        # Múltiples resultados — mostrar el primero y confirmar
        cliente = resultados[0]
        context.user_data["cliente_cod"] = cliente["cliente_cod"]
        context.user_data["cliente_nom"] = cliente["cliente_nom"]

        otros = len(resultados) - 1
        await update.message.reply_text(
            f"🔍 Encontré {len(resultados)} clientes\\. ¿Es este?\n\n"
            f"👤 *{cliente['cliente_nom']}* \\(cod: {cliente['cliente_cod']}\\)",
            parse_mode="MarkdownV2",
            reply_markup=menu_confirmacion_cliente(
                cliente["cliente_cod"], cliente["cliente_nom"]
            )
        )
        return ESPERANDO_OPCION


async def manejar_boton(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Maneja todos los botones del menú inline."""
    query = update.callback_query
    await query.answer()

    data = query.data
    vendedor = context.user_data.get("vendedor")
    cliente_cod = context.user_data.get("cliente_cod")
    cliente_nom = context.user_data.get("cliente_nom", "")
    periodo = ultimo_periodo()

    # ── Confirmar cliente ──────────────────────────────────────
    if data.startswith("confirmar_"):
        cod = data.replace("confirmar_", "")
        context.user_data["cliente_cod"] = cod
        await query.edit_message_text(
            f"✅ *{cliente_nom}* seleccionado\\.\n\n¿Qué querés consultar?",
            parse_mode="MarkdownV2",
            reply_markup=menu_consultas()
        )
        return ESPERANDO_OPCION

    # ── Buscar nuevo cliente ───────────────────────────────────
    if data == "nuevo_cliente":
        await query.edit_message_text(
            "🔍 Ingresá el código o nombre del nuevo cliente:",
        )
        return ESPERANDO_CLIENTE

    # ── Volver al menú ─────────────────────────────────────────
    if data == "volver_menu":
        await query.edit_message_text(
            f"👤 *{cliente_nom}* \\(cod: {cliente_cod}\\)\n\n¿Qué querés consultar?",
            parse_mode="MarkdownV2",
            reply_markup=menu_consultas()
        )
        return ESPERANDO_OPCION

    # ── Consultas ──────────────────────────────────────────────
    if not cliente_cod:
        await query.edit_message_text("⚠️ No hay cliente seleccionado. Escribí /start.")
        return ConversationHandler.END

    if data == "ventas_mes":
        resultado = ventas_cliente_mes(cliente_cod, periodo)
        texto = formato_ventas_mes(resultado)
        await _guardar_log(vendedor, "ventas_mes", cliente_cod)

    elif data == "marcas_compradas":
        resultado = marcas_compradas_mes(cliente_cod, periodo)
        texto = formato_marcas_compradas(resultado)
        await _guardar_log(vendedor, "marcas_compradas", cliente_cod)

    elif data == "marcas_faltantes":
        resultado = marcas_faltantes(cliente_cod)
        texto = formato_marcas_faltantes(resultado)
        await _guardar_log(vendedor, "marcas_faltantes", cliente_cod)

    elif data == "resumen":
        resultado = resumen_historico_cliente(cliente_cod)
        texto = formato_resumen(resultado)
        await _guardar_log(vendedor, "resumen", cliente_cod)

    else:
        texto = "⚠️ Opción no reconocida."

    await query.edit_message_text(
        texto,
        parse_mode="Markdown",
        reply_markup=menu_volver()
    )
    return ESPERANDO_OPCION


async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Comando /cancelar — termina la conversación."""
    await update.message.reply_text(
        "👋 Sesión cerrada. Escribí /start para comenzar de nuevo."
    )
    context.user_data.clear()
    return ConversationHandler.END


async def reload_datos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Comando /reload — solo para admins.
    Recarga todos los Excel de la carpeta data/ sin reiniciar el servidor.
    """
    telegram_id = update.effective_user.id
    tiene_acceso, vendedor = _verificar_acceso(telegram_id)

    if not tiene_acceso or not vendedor.es_admin:
        await update.message.reply_text("🚫 Solo los administradores pueden usar este comando.")
        return

    await update.message.reply_text("⏳ Recargando datos...")

    try:
        from apps.ventas.datastore import cargar_directorio, limpiar, estado
        from django.conf import settings

        limpiar()
        resultados = cargar_directorio(settings.DATA_DIR)
        est = estado()

        resumen = "\n".join(
            f"✅ {r['archivo']}: {r.get('filas_nuevas', 0):,} filas"
            if 'error' not in r
            else f"❌ {r['archivo']}: {r['error']}"
            for r in resultados
        )

        await update.message.reply_text(
            f"✅ *Datos recargados*\n\n"
            f"{resumen}\n\n"
            f"📊 Total: {est['total_filas']:,} filas | "
            f"{est['clientes_unicos']} clientes | "
            f"Períodos: {', '.join(est['periodos'])}",
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Error al recargar: {e}")


# ─────────────────────────────────────────────────────────────
# Construcción de la aplicación
# ─────────────────────────────────────────────────────────────

def crear_app() -> Application:
    """
    Crea y configura la aplicación del bot.
    Se llama desde el comando de management run_bot.py
    """
    token = settings.TELEGRAM_TOKEN

    app = Application.builder().token(token).build()

    # Conversación principal
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ESPERANDO_CLIENTE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_cliente),
                CallbackQueryHandler(manejar_boton),
            ],
            ESPERANDO_OPCION: [
                CallbackQueryHandler(manejar_boton),
            ],
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("reload", reload_datos))

    logger.info("✅ MonBot configurado y listo.")
    return app
