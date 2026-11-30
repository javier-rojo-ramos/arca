"""Página «General» de la ventana de opciones: dónde guarda las cosas la aplicación (el
catálogo abierto y el archivo de opciones), la versión y la aceleración por GPU (la de la
ventana y la de los mapas).

La crea 'SettingsDialog' ('settings_dialog.py', en 'PAGES'); hereda de 'SettingsPage'
('settings_page.py').

1.0.0 Primera versión (30/11/2026; docs/PENDIENTE.md, GEN 23.1): sacada tal cual de
      'settings_dialog.py'; su historia anterior, en la de ese archivo (hasta la 1.9.1).
"""

__version__ = "1.0.0"
__all__ = ["GeneralPage"]

# Librerías estándar
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QCheckBox, QLabel, QWidget

# Módulos del proyecto
from config import app_paths, app_version
from config.app_constants import SETTING_GPU_RENDERING, SETTING_MAP_GPU_RENDERING, AppIcons
from ui_helpers.dialogs.settings_page import SettingsPage, escape_text
from ui_helpers.helpers.gpu_composition import default_gpu_setting, map_gpu_allowed
from ui_helpers.helpers.theme_fonts import rich_text


class GeneralPage(SettingsPage):
    """Sección "General": dónde guarda las cosas la aplicación y la aceleración por GPU (la
    de la ventana y la de los mapas)."""

    title = "General"
    icon = AppIcons.SETTINGS_APP

    def __init__(self, config: Any, context: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(config, context, parent)

        catalog_dir = context.get("catalog_dir")
        rows = (
            ("Catálogo abierto", str(catalog_dir) if catalog_dir else "(ninguno)"),
            ("Archivo de opciones", str(app_paths.CONFIG_FILE)),
            ("Versión", app_version.APP_VERSION),
        )
        for caption, value in rows:
            label = QLabel(rich_text(f"<b>{caption}</b><br>{escape_text(value)}"))
            label.setWordWrap(True)
            # Se puede seleccionar y copiar la ruta
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.body.addWidget(label)

        # Texto de la opción, del autor (13/11/2026)
        self.body.addSpacing(6)
        self.check_gpu = QCheckBox("Usar aceleración por GPU si está disponible")
        self.body.addWidget(self.check_gpu)
        self.body.addWidget(
            self.make_help_label(
                "La ventana se dibuja con la tarjeta gráfica: las fotos se mueven con suavidad "
                "(también a 1:1 en la vista individual) y la ventana no parpadea al abrir el "
                "mapa. Desactívala si la ventana se ve mal (puede pasar en máquinas virtuales "
                "o con escritorio remoto). Viene activada en Windows y macOS, y desactivada en "
                "Linux (aún sin probar allí).<br>"
                "Se aplica al volver a abrir la aplicación. Si con ella la ventana no llega a "
                "verse, se puede abrir sin ella añadiendo <i>--sin-gpu</i> al arrancar."
            )
        )

        # La GPU en los mapas (el motor web), aparte: textos del autor (18/11/2026)
        self.body.addSpacing(6)
        self.check_map_gpu = QCheckBox("Usar aceleración por GPU en los mapas si está disponible")
        self.body.addWidget(self.check_map_gpu)
        self.body.addWidget(
            self.make_help_label(
                "Más fluido al desplazar y hacer zoom. En algunos equipos se muestran cuadros "
                "negros o el mapa en negro; si pasa, se recomienda desactivar la opción (los "
                "mapas se dibujan con el procesador, algo menos fluido). Se aplica al volver "
                "a abrir la aplicación."
            )
        )

    def _gpu_setting(self) -> bool:
        """La opción tal como se aplica: la elegida o, si no, la del sistema."""
        value = self.config.get(SETTING_GPU_RENDERING)
        return value if isinstance(value, bool) else default_gpu_setting()

    def _map_gpu_setting(self) -> bool:
        """La de los mapas tal como se aplica: la elegida o, si no, activada."""
        return map_gpu_allowed(self.config.get(SETTING_MAP_GPU_RENDERING), arguments=[])

    def load(self) -> None:
        self.check_gpu.setChecked(self._gpu_setting())
        self.check_map_gpu.setChecked(self._map_gpu_setting())

    def save(self) -> set[str]:
        # Solo si cambia lo que se aplica: «Aceptar» sin tocarlas no las guarda (siguen
        # sin elegir) ni avisa de volver a abrir la aplicación
        changed: set[str] = set()
        value = self.check_gpu.isChecked()
        if value != self._gpu_setting():
            self.config.set(SETTING_GPU_RENDERING, value)
            changed.add(SETTING_GPU_RENDERING)
        map_value = self.check_map_gpu.isChecked()
        if map_value != self._map_gpu_setting():
            self.config.set(SETTING_MAP_GPU_RENDERING, map_value)
            changed.add(SETTING_MAP_GPU_RENDERING)
        return changed
