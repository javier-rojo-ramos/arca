"""La base de las páginas de la ventana de opciones ('SettingsPage') y lo que comparten.

Cada página es una sección de la columna izquierda de 'SettingsDialog'
('settings_dialog.py'), en su propio archivo ('xxx_settings_page.py'), y hereda de
'SettingsPage', que pone la cabecera (el título y una raya) y deja 'self.body' para sus
controles. Cada página sabe:
    - 'load()': poner en sus controles lo que hay en settings.json.
    - 'save()': guardar en settings.json lo que el usuario cambió y devolver qué claves
      han cambiado (el controlador reacciona a eso).

Uso:
    class XxxPage(SettingsPage):
        title = "Xxx"
        icon = AppIcons.XXX

        def __init__(self, config, context, parent=None):
            super().__init__(config, context, parent)
            self.body.addWidget(...)

    escape_text(ruta)       # un texto para una etiqueta con formato ('<', '&'...)

Estaban en 'settings_dialog.py' hasta su 1.9.1. Se separaron para que cada página tenga
su archivo y ninguna importe de la ventana (antes, las que tenían archivo propio importaban
'SettingsPage' de 'settings_dialog.py', que a su vez las importaba al final).

1.0.0 Primera versión (30/11/2026; docs/PENDIENTE.md, GEN 23.1): 'SettingsPage' y
      'escape_text' (antes '_escape'), tal cual, de 'settings_dialog.py'.
"""

__version__ = "1.0.0"
__all__ = ["SettingsPage", "escape_text"]

# Librerías estándar
from typing import Any, ClassVar

# Librerías de terceros (Qt)
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QCheckBox, QFrame, QLabel, QVBoxLayout, QWidget

# Módulos del proyecto
from config.app_constants import AppIcons
from ui_helpers.helpers.theme_fonts import FONT_SIZES, rich_text, ui_font


class SettingsPage(QWidget):
    """Una sección de la ventana de opciones (clase base).

    Attributes:
        title: Nombre de la sección (columna izquierda y cabecera de la página).
        icon: Ruta del icono SVG (una constante de 'AppIcons').
    """

    title: ClassVar[str] = ""
    icon: ClassVar[str] = AppIcons.SETTINGS

    def __init__(self, config: Any, context: dict[str, Any], parent: QWidget | None = None) -> None:
        """Crea la página con su cabecera; las subclases añaden sus controles a 'self.body'.

        Args:
            config: Gestor de settings.json ('ConfigManager').
            context: Datos de la aplicación que la página puede mostrar (p. ej. la
                carpeta del catálogo abierto).
            parent: Widget padre.
        """
        super().__init__(parent)
        self.config = config
        self.context = context

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        header = QLabel(self.title)
        header.setFont(ui_font(FONT_SIZES.settings_header, semibold=True))
        layout.addWidget(header)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)

        # Las subclases añaden aquí sus controles
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        layout.addLayout(self.body)
        layout.addStretch(1)

    def load(self) -> None:
        """Pone en los controles los valores de settings.json (por defecto, nada)."""

    def save(self) -> set[str]:
        """Guarda en settings.json lo que cambió. Devuelve las claves cambiadas."""
        return set()

    @staticmethod
    def make_help_label(text: str) -> QLabel:
        """Texto explicativo de una opción: más pequeño, atenuado y con saltos de línea."""
        label = QLabel(rich_text(text))
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setContentsMargins(22, 0, 0, 4)  # alineado con el texto del QCheckBox
        label.setEnabled(False)  # gris de la paleta: se lee como ayuda, no como opción
        return label

    def _load_bool(self, key: str, checkbox: QCheckBox, default: bool) -> None:
        """Pone en un QCheckBox el valor de settings.json (el de por defecto si no es bool)."""
        value = self.config.get(key, default)
        checkbox.setChecked(value if isinstance(value, bool) else default)

    def _save_bool(self, key: str, checkbox: QCheckBox) -> set[str]:
        """Guarda un QCheckBox en settings.json si cambió. Devuelve {key} o vacío."""
        value = checkbox.isChecked()
        if self.config.get(key) == value:
            return set()
        self.config.set(key, value)
        return {key}


def escape_text(text: str) -> str:
    """Escapa un texto para mostrarlo en una etiqueta con formato (rutas con '<', '&'...)."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
