"""
apps/bot/management/commands/run_bot.py
─────────────────────────────────────────────────────────────────
Comando Django para iniciar el bot de Telegram.

Uso:
    python manage.py run_bot

Esto permite que el bot corra dentro del contexto de Django,
con acceso a todos los modelos y settings.
"""

import logging
from django.core.management.base import BaseCommand
from apps.bot.handlers import crear_app

logging.basicConfig(
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    level=logging.INFO
)


class Command(BaseCommand):
    help = "Inicia el bot de Telegram MonBot"

    def handle(self, *args, **options):
        self.stdout.write("🤖 Iniciando MonBot...")
        app = crear_app()
        self.stdout.write("✅ Bot corriendo. Presioná Ctrl+C para detener.")
        app.run_polling(drop_pending_updates=True)
