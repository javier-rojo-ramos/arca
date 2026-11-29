"""El botón «+» de la cabecera de una sección: su aspecto, el mismo en todas.

Lo usan la barra del Catálogo («Carpetas» y «Colecciones») y el inspector («Carátula», MUS
9.3b). El aspecto: el icono SVG de 'AppIcons.ADD' teñido, que toma el color de acento al
pasar el ratón; sin el SVG, el signo «+» en grande (el QSS de 'ui_theme.py', por el
'objectName' de cada botón, que también le quita la flechita de su menú).

    button = QToolButton()
    button.setObjectName("btn_inspector_cover_add")   # su regla en ui_theme.py
    style_add_button(button)

1.0.0 Primera versión (29/11/2026; MUS 9.3b): sacado de 'catalog_sidebar._style_add_button',
      sin cambiar lo que hace, para usarlo también en el inspector.

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.helpers.header_buttons
"""

__version__ = "1.0.0"
__all__ = ["ADD_ICON_SIZE", "style_add_button"]

# Librerías de terceros (Qt)
from qtpy.QtCore import QFile, QSize, Qt
from qtpy.QtWidgets import QToolButton

# Módulos del proyecto
from config.app_constants import AppIcons
from ui_helpers.helpers.ui_icons import tinted_icon
from ui_helpers.helpers.ui_theme import ACCENT_COLOR

# Tamaño del icono del «+» (px)
ADD_ICON_SIZE = 18


def style_add_button(button: QToolButton) -> None:
    """Aspecto del «+» de una cabecera: el icono SVG (acento al pasar el ratón) o el signo."""
    path = getattr(AppIcons, "ADD", "")
    if path and QFile.exists(path):
        button.setIcon(tinted_icon(path, hover_color=ACCENT_COLOR))
        button.setIconSize(QSize(ADD_ICON_SIZE, ADD_ICON_SIZE))
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
    else:
        button.setText("+")  # sin el SVG: el signo, en grande (ver ui_theme.py)
    button.setAutoRaise(True)


if __name__ == "__main__":
    # Autoprueba sin ventana. Desde la raíz del proyecto:
    #     python -m ui_helpers.helpers.header_buttons
    import os
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtWidgets import QApplication

    import resources.recursos_rc  # noqa: F401 - el icono ':/img/...'

    app = QApplication.instance() or QApplication(sys.argv)
    button = QToolButton()
    style_add_button(button)
    assert button.autoRaise()
    assert not button.icon().isNull() or button.text() == "+"  # el icono o, sin él, el signo
    if not button.icon().isNull():
        assert button.iconSize() == QSize(ADD_ICON_SIZE, ADD_ICON_SIZE)
    button.deleteLater()
    print("Autoprueba finalizada correctamente.")
