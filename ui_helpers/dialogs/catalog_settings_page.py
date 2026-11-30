"""Página «Catálogo» de la ventana de opciones: cómo se muestran las carpetas de la barra
lateral (con o sin los elementos de las subcarpetas).

La crea 'SettingsDialog' ('settings_dialog.py', en 'PAGES'); hereda de 'SettingsPage'
('settings_page.py').

1.0.1 La casilla, con 'add_checkbox' de la base, que la carga y la guarda (GEN 23.3).
1.0.0 Primera versión (30/11/2026; docs/PENDIENTE.md, GEN 23.1): sacada tal cual de
      'settings_dialog.py'; su historia anterior, en la de ese archivo (hasta la 1.9.1).
"""

__version__ = "1.0.1"
__all__ = ["CatalogPage"]

# Librerías estándar
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtWidgets import QWidget

# Módulos del proyecto
from config.app_constants import SETTING_SHOW_SUBFOLDER_ITEMS, AppIcons
from ui_helpers.dialogs.settings_page import SettingsPage


class CatalogPage(SettingsPage):
    """Sección "Catálogo": cómo se muestran las carpetas de la barra lateral."""

    title = "Catálogo"
    icon = AppIcons.LIB_ALL

    def __init__(self, config: Any, context: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(config, context, parent)

        # Se carga y se guarda sola (la base: 'add_checkbox')
        self.check_show_subfolders = self.add_checkbox(
            SETTING_SHOW_SUBFOLDER_ITEMS,
            "Mostrar los elementos de las subcarpetas",
            "Al elegir una carpeta en la sección <b>Carpetas</b>, la cuadrícula muestra "
            "también lo que hay en sus subcarpetas, y el número de cada carpeta las "
            "incluye (como <i>Mostrar fotos en subcarpetas</i> de Lightroom).<br>"
            "Si se desactiva, cada carpeta muestra y cuenta solo sus propios archivos.",
        )
