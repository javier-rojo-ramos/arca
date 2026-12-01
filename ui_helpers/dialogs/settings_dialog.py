"""Ventana de opciones: columna de secciones a la izquierda y opciones en el centro.

Estructura (pensada para crecer sin tocar la ventana):

    SettingsDialog
    ├── columna izquierda   QListWidget con una fila (icono + nombre) por sección
    ├── cuerpo central      QStackedWidget con una página por sección
    └── abajo               Aceptar / Cancelar

Cada sección es una clase que hereda de 'SettingsPage' ('settings_page.py'), en su
propio archivo de esta carpeta, y sabe:
    - 'load()': poner en sus controles lo que hay en settings.json.
    - 'save()': guardar en settings.json lo que el usuario cambió y devolver qué claves
      han cambiado (el controlador reacciona a eso: p. ej. lanzar la escritura de los
      datos del usuario si se acaba de activar).

Las secciones, en su orden ('PAGES'): General ('general_settings_page.py'), Catálogo
('catalog_settings_page.py'), Paneles ('section_layout_page.py'), Mapa
('map_settings_page.py'), Imagen - Metadatos ('metadata_settings_page.py'), Música
('music_settings_page.py') y Tracks ('tracks_settings_page.py').

Cómo añadir una sección:
    1. Crear 'xxx_settings_page.py' con una clase 'XxxPage(SettingsPage)' con 'title',
       'icon' y sus controles.
    2. Importarla aquí y añadirla a 'PAGES' (su sitio en la lista es su sitio en la
       columna; para cambiar el orden, basta moverla).
Cómo añadir algo a una sección existente (en su '__init__', donde se quiera que salga):
    - Un apartado: 'self.add_heading("Título")'.
    - Una opción de sí o no: 'self.add_checkbox(CLAVE, "Texto", "Ayuda…")'; se carga y
      se guarda sola.
    - Otra opción: su control, con 'self.make_help_label(...)' debajo, y leerla en
      'load()' y guardarla en 'save()' (llamando a los de la base).
    En todos los casos, la clave con su valor por defecto en 'ConfigManager.DEFAULTS'.
La base y las piezas, en 'settings_page.py'.

Los cambios se guardan solo al pulsar "Aceptar"; "Cancelar" no guarda nada.

2.2.3 En el 'context', también 'db', para el resumen de la página «Catálogo» (CAT 7.2b).
2.2.2 'PAGES', en otro orden: General, Catálogo, Paneles, Mapa, Imagen - Metadatos,
      Música y Tracks (el autor, 30/11/2026).
2.2.1 «Música», detrás de «Imagen - Metadatos» en 'PAGES' (el autor, 30/11/2026).
2.2.0 Se abre en la página que se veía la última vez que se cerró, solo durante la
      sesión ('_last_page'; pedido por el autor el 30/11/2026); 'start_page' sigue mandando.
2.1.1 La receta de arriba, con las piezas comunes de 'SettingsPage' 1.2.0 (GEN 23.3).
2.1.0 Se abre a 720 × 520 (antes, 460 de alto, en el que «Paneles» y «Mapa» no cabían y
      se apretaban): las páginas se desplazan si no caben ('SettingsPage' 1.1.0; el
      autor, 30/11/2026; docs/PENDIENTE.md, GEN 23.2).
2.0.0 Cada página, en su propio archivo (General, Catálogo, Metadatos y Mapa, tal cual;
      la base, 'SettingsPage', en 'settings_page.py'): aquí quedan la ventana y
      'PAGES' (30/11/2026; docs/PENDIENTE.md, GEN 23.1).
1.9.1 La versión y el nombre del programa, de 'config/app_version.py' (antes, de
      'config/app_paths.py'; 30/11/2026).
1.9.0 "Metadatos": opción «Preguntar antes de guardar metadatos modificados al salir
      del editor» (el aviso «Metadatos modificados»; SETTING_CONFIRM_UNAPPLIED_EDIT;
      GEN 22). Textos del autor.
1.8.0 Sección «Música», detrás de «Tracks» (la etiqueta preferida de los MP3; en su propio
      archivo: 'music_settings_page.py'; docs/MOD_MUSICA.md, MUS 6.1d).
1.7.2 La negrita de sus textos con HTML ('<b>'), en SemiBold (600) con
      'theme_fonts.rich_text': un '<b>' pide 700, que FreeType (Linux) engorda (GEN 21.2).
1.7.1 La cabecera de cada página, con el tamaño de 'theme_fonts' (16 px, en SemiBold),
      en lugar de 1,3 veces la fuente normal: con la fuente en px, 'pointSizeF()' es -1
      y perdía el aumento (GEN 21.1).
1.7.0 "General": opción «Usar aceleración por GPU en los mapas si está disponible»
      (SETTING_MAP_GPU_RENDERING; activada mientras no se elija; al volver a abrir la
      aplicación), debajo de la de la ventana. Textos del autor.
1.6.0 Sección «Tracks» (colores de los tracks en el mapa y la pendiente del perfil; en su
      propio archivo: 'tracks_settings_page.py').
1.5.0 Sección «Paneles» (las secciones de las barras de cada módulo; en su propio archivo:
      'section_layout_page.py').
1.4.1 La aceleración por GPU, sin elegir, según el sistema; «Aceptar» sin tocarla no la
      guarda ni avisa.
1.4.0 "General": opción «Usar aceleración por GPU si está disponible» (al volver a abrir
      la aplicación; SETTING_GPU_RENDERING).
1.3.0 Sección "Mapa": capas propias (añadir, cambiar, quitar) y caché de teselas (tamaño
      máximo, lo que ocupa y vaciarla). Docs/MOD_TRACKS.md, paso 2.4.
1.2.0 "Metadatos": opción «Preguntar antes de cambiar varios archivos con valores
      distintos» (el aviso «Edición múltiple»; SETTING_CONFIRM_MULTI_EDIT); la ayuda de
      «Escribir los cambios en los archivos» cita también las palabras clave y los
      metadatos editados.
1.1.1 Texto de ayuda con el nombre nuevo del archivo de carpeta ('.arca.json').
1.1.0 Sección "Catálogo": mostrar o no los elementos de las subcarpetas.
"""

__version__ = "2.2.3"
__all__ = ["PAGES", "SettingsDialog"]

# Librerías estándar
from typing import Any, ClassVar

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import QSize
from qtpy.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

# Módulos del proyecto
from config import app_version
from ui_helpers.dialogs.catalog_settings_page import CatalogPage
from ui_helpers.dialogs.general_settings_page import GeneralPage
from ui_helpers.dialogs.map_settings_page import MapSettingsPage
from ui_helpers.dialogs.metadata_settings_page import MetadataPage
from ui_helpers.dialogs.music_settings_page import MusicSettingsPage
from ui_helpers.dialogs.section_layout_page import SectionLayoutPage
from ui_helpers.dialogs.settings_page import SettingsPage
from ui_helpers.dialogs.tracks_settings_page import TracksSettingsPage
from ui_helpers.helpers.ui_icons import tinted_icon

# Secciones de la ventana, en el orden en que aparecen: para cambiar el orden, basta mover
# una línea. Para añadir una, crear su clase (heredando de SettingsPage, en su archivo),
# importarla arriba y añadirla aquí.
PAGES: tuple[type[SettingsPage], ...] = (
    GeneralPage,
    CatalogPage,
    SectionLayoutPage,
    MapSettingsPage,
    MetadataPage,
    MusicSettingsPage,
    TracksSettingsPage,
)


class SettingsDialog(QDialog):
    """Ventana de opciones de la aplicación.

    Attributes:
        changed_keys: Claves de settings.json que cambiaron al pulsar "Aceptar" (vacío si
            se canceló o no cambió nada).
    """

    # La página que se veía al cerrar la ventana, por su título: la siguiente vez se abre
    # en ella. Solo durante la sesión: no se guarda en settings.json (el autor, 30/11/2026)
    _last_page: ClassVar[str | None] = None

    def __init__(
        self,
        config: Any,
        *,
        context: dict[str, Any] | None = None,
        start_page: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Crea la ventana.

        Args:
            config: Gestor de settings.json ('ConfigManager').
            context: Datos para las páginas: 'catalog_dir' (Path) y 'db' (el gestor de la
                base de datos) para la página «Catálogo»; 'section_layout' y 'active_mode'
                para la página «Paneles».
            start_page: Título de la sección que se muestra al abrir (por defecto, la que
                se veía la última vez que se cerró en esta sesión; si no, la primera).
            parent: Ventana padre.
        """
        super().__init__(parent)
        self.setWindowTitle(f"Opciones - {app_version.APP_NAME_COMERCIAL}")
        self.setModal(True)
        # Con este alto caben todas las páginas sin desplazarse (la más alta, «Paneles»,
        # necesita 485 px; medido el 30/11/2026). Más baja, cada página se desplaza
        self.resize(720, 520)
        self.changed_keys: set[str] = set()

        # --- Columna de secciones ---
        self.list_sections = QListWidget()
        self.list_sections.setObjectName("list_settings_sections")  # para el tema (QSS)
        self.list_sections.setFixedWidth(180)
        self.list_sections.setIconSize(QSize(20, 20))
        self.list_sections.setFrameShape(QFrame.Shape.NoFrame)

        # --- Cuerpo central ---
        self.stack_pages = QStackedWidget()
        self._pages: list[SettingsPage] = []
        for page_class in PAGES:
            page = page_class(config, context or {}, self)
            page.load()
            self._pages.append(page)
            self.stack_pages.addWidget(page)
            item = QListWidgetItem(tinted_icon(page.icon), page.title)
            item.setSizeHint(QSize(0, 34))
            self.list_sections.addItem(item)
        self.list_sections.currentRowChanged.connect(self.stack_pages.setCurrentIndex)

        # Separador vertical entre la columna y el cuerpo
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)

        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)
        content.addWidget(self.list_sections)
        content.addWidget(separator)
        content.addWidget(self.stack_pages, 1)

        # --- Botones ---
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Aceptar")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.addLayout(content, 1)
        buttons_row = QHBoxLayout()
        buttons_row.setContentsMargins(10, 0, 10, 0)
        buttons_row.addWidget(self.buttons)
        layout.addLayout(buttons_row)

        # Sección inicial: la pedida; si no, la de la última vez (en esta sesión)
        titles = [page.title for page in self._pages]
        start = start_page if start_page in titles else SettingsDialog._last_page
        self.list_sections.setCurrentRow(titles.index(start) if start in titles else 0)

    def done(self, result: int) -> None:  # nombre de Qt
        """Al cerrarse, con «Aceptar», «Cancelar», Esc o la X, apunta la página que se veía."""
        row = self.list_sections.currentRow()
        if 0 <= row < len(self._pages):
            SettingsDialog._last_page = self._pages[row].title
        super().done(result)

    def accept(self) -> None:
        """Guarda las opciones de todas las páginas y cierra."""
        changed: set[str] = set()
        for page in self._pages:
            try:
                changed |= page.save()
            except Exception:  # noqa: BLE001 - una página no debe impedir guardar las demás
                logger.exception(f"No se pudieron guardar las opciones de '{page.title}'")
        self.changed_keys = changed
        if changed:
            logger.info(f"Opciones cambiadas: {sorted(changed)}")
        super().accept()


if __name__ == "__main__":
    # Prueba visual (abre la ventana sin el resto de la aplicación). No toca settings.json:
    # usa un gestor de opciones en memoria.
    # Ejecutar desde la raíz del proyecto:  python -m ui_helpers.dialogs.settings_dialog
    import sys
    from pathlib import Path

    from qtpy.QtWidgets import QApplication

    import resources.recursos_rc  # noqa: F401 - iconos ':/img/...'
    from config.app_constants import (
        SETTING_CONFIRM_MULTI_EDIT,
        SETTING_GPU_RENDERING,
        SETTING_MAP_CACHE_MB,
        SETTING_MAP_GPU_RENDERING,
        SETTING_MAP_USER_LAYERS,
        SETTING_SHOW_SUBFOLDER_ITEMS,
        SETTING_WRITE_USER_DATA_TO_FILES,
    )
    from ui_helpers.helpers.ui_theme import apply_theme

    class _MemoryConfig:
        """Sustituto de ConfigManager que guarda en un diccionario."""

        def __init__(self) -> None:
            self.data: dict[str, Any] = {
                SETTING_WRITE_USER_DATA_TO_FILES: True,
                SETTING_SHOW_SUBFOLDER_ITEMS: True,
                SETTING_CONFIRM_MULTI_EDIT: False,  # como tras «No volver a mostrar»
                SETTING_MAP_CACHE_MB: 2048,
                SETTING_MAP_USER_LAYERS: [],
                SETTING_GPU_RENDERING: None,  # sin elegir: según el sistema
                SETTING_MAP_GPU_RENDERING: None,  # sin elegir: activada
            }

        def get(self, key: str, default: Any = None) -> Any:
            return self.data.get(key, default)

        def set(self, key: str, value: Any) -> None:
            self.data[key] = value

    app = QApplication(sys.argv)
    apply_theme()
    memory = _MemoryConfig()
    dialog = SettingsDialog(memory, context={"catalog_dir": Path.home() / "Catálogo"})
    result = dialog.exec()
    print("Aceptado" if result else "Cancelado", "| cambios:", dialog.changed_keys, memory.data)
