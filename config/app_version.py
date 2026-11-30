"""El nombre y la versión del programa, en un solo sitio.

>>> AQUÍ SE SUBE LA VERSIÓN DEL PROGRAMA ('APP_VERSION'). <<<

Estaban en 'config/app_paths.py'. Se separaron el 30/11/2026 para no mezclar qué programa
es (cómo se llama y qué versión es) con dónde guarda sus archivos, y para que lo puedan
leer sin nada más la interfaz, el registro y, cuando exista, el empaquetado
(docs/PENDIENTE.md, GEN 5). No importa nada.

Quién lo usa:
    - 'APP_NAME': las carpetas de configuración y de logs ('config/app_paths.py',
      'config/app_logging_manager.py') y el identificador de la aplicación en Windows
      ('main.py').
    - 'APP_NAME_COMERCIAL': el nombre de la aplicación en Qt ('main.py') y el título de la
      ventana principal, de Opciones y de los avisos ('ui_message.py').
    - 'APP_VERSION': Opciones > General («Versión») y el «User-Agent» con el que se piden
      las teselas del mapa y se buscan lugares ('core/maps/tile_layers.user_agent').
    - 'ORG_NAME': el nombre de la organización en Qt ('main.py').

Uso:
    from config.app_version import APP_NAME_COMERCIAL, APP_VERSION

1.0.0 Primera versión (30/11/2026): las constantes, sacadas de 'config/app_paths.py'.
"""

__version__ = "1.0.0"
__all__ = ["APP_NAME", "APP_NAME_COMERCIAL", "APP_VERSION", "ORG_NAME"]

# 'APP_NAME' da nombre a las carpetas de configuración y de logs: cambiarlo deja atrás
# el 'settings.json' y los logs anteriores (se cambió de "emc-manager" a "arca" el
# 05/11/2026, antes de usarse en producción, sin migrar nada)
APP_NAME = "arca"
APP_NAME_COMERCIAL = "Arca Media"
APP_VERSION = "26.11.001"
ORG_NAME = "RT"
