"""
apps/clientes/models.py
─────────────────────────────────────────────────────────────────
Modelos para control de acceso al bot.
"""
 
from django.db import models
 
 
class Vendedor(models.Model):
    """
    Persona autorizada a consultar el bot.
 
    Tiene DOS identificadores distintos:
      - codigo_vendedor : el código interno del distribuidor (ej: "48")
                          viene en el Excel de Quilmes
                          sirve para filtrar consultas solo de sus clientes
      - telegram_id     : número único asignado por Telegram a cada cuenta
                          sirve para que el bot sepa quién está escribiendo
    """
 
    # ── Datos del distribuidor ─────────────────────────────────
    codigo_vendedor = models.CharField( max_length=20, unique=True, verbose_name='Código vendedor')
    nombre = models.CharField(max_length=100)

    # ── Datos de Telegram ──────────────────────────────────────
    telegram_id = models.BigIntegerField(unique=True,verbose_name='Telegram ID',
        help_text='ID numérico de Telegram. Obtenerlo con @userinfobot')
 
    # ── Control de acceso ──────────────────────────────────────
    activo   = models.BooleanField(default=True)
    es_admin = models.BooleanField(default=False, help_text='Los admins pueden usar /reload y ver todos los clientes')
 
    fecha_alta = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        verbose_name = 'Vendedor'
        verbose_name_plural = 'Vendedores'
        ordering = ['nombre']
 
    def __str__(self):
        estado = '✅' if self.activo else '❌'
        admin  = ' 👑' if self.es_admin else ''
        return f"{estado} [{self.codigo_vendedor}] {self.nombre}{admin}"
 
 
class LogConsulta(models.Model):
    """
    Registro automático de cada consulta hecha al bot.
    """
 
    OPCIONES = [
        ('ventas_mes', '📦 Cuánto compró en el mes'),
        ('marcas_compradas', '🍺 Qué marcas compró'),
        ('marcas_faltantes', '❌ Qué marcas le faltan'),
        ('resumen', '📊 Resumen histórico'),
        ('convivencia', '🔄 Convivencia 1.5L y 2L'),
        ('busqueda', '🔍 Búsqueda de cliente'),
        ('otro','Otro'),
    ]
 
    vendedor = models.ForeignKey(Vendedor, on_delete=models.CASCADE, related_name='consultas')
    tipo_consulta = models.CharField(max_length=30, choices=OPCIONES)
    cliente_cod = models.CharField(max_length=20, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        verbose_name = 'Log de consulta'
        verbose_name_plural = 'Logs de consultas'
        ordering = ['-fecha']
 
    def __str__(self):
        return (
            f"{self.vendedor.nombre} → "
            f"{self.tipo_consulta} | "
            f"cliente: {self.cliente_cod} | "
            f"{self.fecha.strftime('%d/%m/%Y %H:%M')}"
        )