"""
apps/clientes/admin.py
─────────────────────────────────────────────────────────────────
Registro en el admin de Django.

Desde acá vas a agregar, activar y desactivar vendedores
sin tocar código ni base de datos directamente.
"""

from django.contrib import admin
from .models import Vendedor, LogConsulta


@admin.register(Vendedor)
class VendedorAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'telegram_id', 'activo', 'es_admin', 'fecha_alta']
    list_filter = ['activo', 'es_admin']
    search_fields = ['nombre', 'telegram_id']
    list_editable = ['activo', 'es_admin']   # Activar/desactivar directo desde la lista


@admin.register(LogConsulta)
class LogConsultaAdmin(admin.ModelAdmin):
    list_display = ['vendedor', 'tipo_consulta', 'cliente_cod', 'fecha']
    list_filter = ['tipo_consulta', 'vendedor']
    readonly_fields = ['vendedor', 'tipo_consulta', 'cliente_cod', 'fecha']
