"""
apps/ventas/apps.py
─────────────────────────────────────────────────────────────────
Configuración de la app ventas.

El método ready() se ejecuta UNA SOLA VEZ cuando Django termina
de iniciar. Lo usamos para cargar automáticamente todos los Excel
que estén en la carpeta data/ al levantar el servidor.
"""

from django.apps import AppConfig


class VentasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name  = 'apps.ventas'
    label = 'ventas'

    def ready(self):
        """
        Se ejecuta automáticamente al iniciar Django.
        Carga todos los archivos .xlsx que estén en data/ al datastore.
        """
        import os

        # Evitar que se ejecute dos veces en desarrollo (Django lo llama doble)
        if os.environ.get('RUN_MAIN') != 'true' and not self._es_comando_manage():
            return

        self._cargar_datos_iniciales()

    def _cargar_datos_iniciales(self):
        from pathlib import Path
        from django.conf import settings

        data_dir = settings.DATA_DIR

        if not data_dir.exists():
            print(f"⚠️  MonBot: carpeta data/ no encontrada en {data_dir}")
            return

        archivos = sorted(data_dir.glob("*.xlsx"))

        if not archivos:
            print(f"⚠️MonBot: no hay archivos .xlsx en {data_dir}")
            return

        # Importación acá adentro para evitar problemas de import circular
        from apps.ventas.datastore import cargar_excel

        print(f"\n🚀 MonBot: cargando {len(archivos)} archivo(s) de datos...")

        for archivo in archivos:
            try:
                resumen = cargar_excel(archivo)
                print(
                    f"✅ {archivo.name} → "
                    f"{resumen['filas_nuevas']:,} filas | "
                    f"op: {resumen['operacion']}"
                )
            except Exception as e:
                print(f"❌ Error cargando {archivo.name}: {e}")

        from apps.ventas.datastore import estado
        est = estado()
        print(
            f"\n📊 MonBot listo: "
            f"{est['total_filas']:,} filas | "
            f"{est['clientes_unicos']} clientes | "
            f"períodos: {est['periodos']}\n"
        )

    def _es_comando_manage(self):
        """
        Detecta si Django está corriendo un comando de manage.py
        que NO necesita cargar datos (migrate, makemigrations, shell, etc.)
        """
        import sys
        comandos_sin_datos = {
            'migrate', 'makemigrations', 'collectstatic',
            'createsuperuser', 'shell', 'dbshell', 'check',
            'showmigrations', 'sqlmigrate',
        }
        if len(sys.argv) > 1 and sys.argv[1] in comandos_sin_datos:
            return False
        return True
