"""
apps/bot/keyboards.py
─────────────────────────────────────────────────────────────────
Todos los menús de botones del bot.

Centralizar acá los teclados permite modificar el menú
sin tocar la lógica de handlers.py
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def menu_consultas() -> InlineKeyboardMarkup:
    """
    Menú principal de consultas sobre un cliente.
    Aparece después de confirmar el cliente seleccionado.
    """
    botones = [
        [InlineKeyboardButton("📦 Cuánto compró en el mes",  callback_data="ventas_mes")],
        [InlineKeyboardButton("🍺 Qué marcas compró",        callback_data="marcas_compradas")],
        [InlineKeyboardButton("❌ Qué marcas le faltan",     callback_data="marcas_faltantes")],
        [InlineKeyboardButton("📊 Resumen histórico",        callback_data="resumen")],
        [InlineKeyboardButton("🔍 Buscar otro cliente",      callback_data="nuevo_cliente")],
    ]
    return InlineKeyboardMarkup(botones)


def menu_confirmacion_cliente(cliente_cod: str, cliente_nom: str) -> InlineKeyboardMarkup:
    """
    Confirmar si el cliente encontrado es el correcto.
    """
    botones = [
        [InlineKeyboardButton(f"✅ Sí, es {cliente_nom}", callback_data=f"confirmar_{cliente_cod}")],
        [InlineKeyboardButton("❌ No, buscar otro",        callback_data="nuevo_cliente")],
    ]
    return InlineKeyboardMarkup(botones)


def menu_volver() -> InlineKeyboardMarkup:
    """
    Botón para volver al menú principal después de ver un resultado.
    """
    botones = [
        [InlineKeyboardButton("🔙 Volver al menú",       callback_data="volver_menu")],
        [InlineKeyboardButton("🔍 Buscar otro cliente",  callback_data="nuevo_cliente")],
    ]
    return InlineKeyboardMarkup(botones)
