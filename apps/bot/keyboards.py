"""
Todos los menús de botones del bot.

"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def menu_consultas() -> InlineKeyboardMarkup:

    botones = [
        [InlineKeyboardButton("🍺 Qué marcas compró", callback_data="marcas_compradas")],
        [InlineKeyboardButton("❌ Qué marcas le faltan", callback_data="marcas_faltantes")],
        [InlineKeyboardButton("🥤 Convivencia 1.5 y 2L", callback_data="convivencia")],
        [InlineKeyboardButton("📊 Resumen histórico", callback_data="resumen")],
        [InlineKeyboardButton("🔍 Buscar otro cliente", callback_data="nuevo_cliente")],
    ]
    return InlineKeyboardMarkup(botones)


def menu_confirmacion_cliente(cliente_cod: str, cliente_nom: str) -> InlineKeyboardMarkup:
    """
    Confirma si el cliente encontrado es el correcto.
    """
    botones = [
        [InlineKeyboardButton(f"✅ Sí, es {cliente_nom}", callback_data=f"confirmar_{cliente_cod}")],
        [InlineKeyboardButton("❌ No, buscar otro", callback_data="nuevo_cliente")],
    ]
    return InlineKeyboardMarkup(botones)


def menu_volver() -> InlineKeyboardMarkup:

    botones = [
        [InlineKeyboardButton("🔙 Volver al menú", callback_data="volver_menu")],
        [InlineKeyboardButton("🔍 Buscar otro cliente", callback_data="nuevo_cliente")],
    ]
    return InlineKeyboardMarkup(botones)
