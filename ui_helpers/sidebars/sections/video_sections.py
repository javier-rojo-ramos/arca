"""Secciones propias de la barra de Vídeo: «Tipos» (VID 5.1a) y los textos de «Sin ficha».

    ▼ TIPOS
       Películas              10
       Series                  5
       Documentales            4
       Eventos deportivos      3

Acordadas con el autor el 10/12/2026 (docs/MOD_VIDEO.md, VID 5.1; las reglas y las cifras,
en 'core/catalog/video_browse.py'):
    - «Tipos»: los tipos de obra en el orden del menú «Tipo de vídeo», solo los que tienen
      algún vídeo, con su nombre en plural. Su número son TÍTULOS (las tarjetas de la vista
      «Títulos», la de partida); el texto emergente, los títulos y los archivos («10 títulos
      · 12 archivos»).
    - «Sin ficha» va en «Biblioteca», debajo de «Selección rápida» (una 'LibraryRow' que
      pone el módulo, 'controllers/app_modules/video_module.py'): sus textos y lo que lee,
      aquí. Cuenta archivos, como las demás filas de «Biblioteca»; su texto emergente dice
      también los títulos.
    - Sin iconos, como «Fechas» y las de Música: los nombres, en la columna de las flechas
      ('TEXT_NAME_INDENT'). Una lista sin niveles: no hay nada que desplegar ni que guardar.
    - En la barra, detrás de «Biblioteca» y «Carpetas» ('section_registry.py').

Uso (lo hace la barra, 'LibrarySidebar', con las secciones de más del módulo Vídeo):
    kinds = KindSection("video", parent)
    kinds.set_tree(fetch_kind_rows(conn, "video"))     # lo lee el módulo
    LibraryRow(NO_RECORD_TEXT, NO_RECORD_TOOLTIP, no_record_source("video"),
               fetch_no_record_row)                    # la fila «Sin ficha», en el módulo

1.0.0 Primera versión (10/12/2026; docs/MOD_VIDEO.md, paso VID 5.1a).

Prueba rápida (desde la raíz del proyecto; no abre ninguna ventana):
    python -m ui_helpers.sidebars.sections.video_sections
"""

__version__ = "1.0.0"
__all__ = [
    "NO_RECORD_TEXT",
    "NO_RECORD_TOOLTIP",
    "KindSection",
    "fetch_no_record_row",
    "title_count_text",
]

# Librerías estándar
from collections.abc import Sequence
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtGui import QStandardItem, QStandardItemModel
from qtpy.QtWidgets import QVBoxLayout, QWidget

# Módulos del proyecto
from core.catalog.grid_source import GridSource
from core.catalog.video_browse import (
    KindRow,
    TitleCount,
    fetch_no_record_count,
    is_kind_source,
    kind_source,
)
from core.video.kinds import kind_plural
from ui_helpers.helpers.signal_blocker import blocked_signals as _blocked
from ui_helpers.inspector.formatting import format_count
from ui_helpers.sidebars.sections.tree_section import TEXT_NAME_INDENT, TreeSection, make_item
from ui_helpers.widgets.sidebar_tree_view import ROLE_SOURCE, SidebarTreeView

# Textos de la interfaz
NO_RECORD_TEXT = "Sin ficha"
NO_RECORD_TOOLTIP = (
    "Sin ficha\n\nLos vídeos cuya película o serie no se ha identificado en internet\n"
    "ni se ha editado a mano (cambiar el tipo de vídeo no cuenta)."
)


def title_count_text(count: TitleCount) -> str:
    """Las dos cifras de una fila, para su texto emergente: «10 títulos · 12 archivos»,
    «1 título · 1 archivo», «1.204 títulos · …» (los miles, con punto)."""
    titles = "1 título" if count.titles == 1 else f"{format_count(count.titles)} títulos"
    files = "1 archivo" if count.files == 1 else f"{format_count(count.files)} archivos"
    return f"{titles} · {files}"


def fetch_no_record_row(conn: Any, library: str) -> tuple[int, str]:
    """Lo de la fila «Sin ficha» ('LibraryRow.fetch'; en el hilo de la base de datos): su
    número, los archivos, y su texto emergente, con los títulos y los archivos."""
    count = fetch_no_record_count(conn, library)
    return count.files, f"{NO_RECORD_TOOLTIP}\n\n{title_count_text(count)}"


class KindSection(TreeSection):
    """«Tipos»: un tipo de obra por fila (ver el docstring del módulo). Espera
    'video_browse.fetch_kind_rows'."""

    def __init__(self, library: str, parent: QWidget | None = None) -> None:
        """Crea la sección vacía.

        Args:
            library: Biblioteca del módulo ('video').
            parent: Widget padre.
        """
        super().__init__(parent)
        self._library = library
        self._rows: tuple[KindRow, ...] = ()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._model = QStandardItemModel(self)
        self._view = SidebarTreeView(self, name_indent=TEXT_NAME_INDENT)
        self._view.setModel(self._model)
        layout.addWidget(self._view)

    # --- 'TreeSection' -------------------------------------------------------

    def set_tree(self, data: Sequence[Any] | None) -> None:
        """Pone los tipos que ha leído el módulo; no hace nada si no han cambiado."""
        rows = tuple(row for row in (data or ()) if isinstance(row, KindRow))
        if rows == self._rows and self._model.rowCount() > 0:
            return
        self._rows = rows
        self._rebuild()

    def views(self) -> tuple[SidebarTreeView, ...]:
        return (self._view,)

    def find_item(self, source: GridSource) -> QStandardItem | None:
        """La fila de un tipo, si es de la sección y ahora tiene vídeos."""
        if not self.owns(source):
            return None
        for row in range(self._model.rowCount()):
            item = self._model.item(row)
            if item.data(ROLE_SOURCE) == source:
                return item
        return None

    def owns(self, source: GridSource) -> bool:
        return is_kind_source(source, self._library)

    def reset(self) -> None:
        self._rows = ()
        self._rebuild()

    # --- Lista ---------------------------------------------------------------

    def _rebuild(self) -> None:
        """Rehace la lista; después, 'rebuilt' (la barra vuelve a marcar la fila elegida).
        Como en «Fechas», no se bloquean las señales del MODELO (ver TRAMPAS.md): solo las de
        la vista y su selección."""
        view, model = self._view, self._model
        with _blocked(view.selectionModel(), view):
            model.clear()
            for row in self._rows:
                item = make_item(
                    kind_plural(row.kind), kind_source(self._library, row.kind), row.count.titles
                )
                item.setToolTip(title_count_text(row.count))
                model.appendRow(item)
        view.updateGeometry()
        self.rebuilt.emit()


if __name__ == "__main__":
    # Autoprueba (sin ventana). Ejecutar desde la raíz:
    #   python -m ui_helpers.sidebars.sections.video_sections
    import sqlite3
    import sys

    from qtpy.QtWidgets import QApplication

    from core.catalog.catalog_schema import apply_migrations, configure_connection
    from core.catalog.grid_source import library_source
    from core.video.kinds import DOCUMENTARY, MOVIE, SERIES, SPORTS
    from ui_helpers.widgets.sidebar_tree_view import ROLE_COUNT

    app = QApplication.instance() or QApplication(sys.argv)

    # 1. Las cifras del texto emergente: singular, plural y los miles con punto
    assert title_count_text(TitleCount(files=12, titles=10)) == "10 títulos · 12 archivos"
    assert title_count_text(TitleCount(files=1, titles=1)) == "1 título · 1 archivo"
    assert title_count_text(TitleCount(files=1204, titles=0)) == "0 títulos · 1.204 archivos"

    # 2. «Tipos»: en el orden recibido, con su nombre en plural, los títulos como número y
    #    las dos cifras en el texto emergente; sus orígenes
    rows = (
        KindRow(MOVIE, TitleCount(12, 10)),
        KindRow(SERIES, TitleCount(53, 5)),
        KindRow(SPORTS, TitleCount(3, 3)),
    )
    section = KindSection("video")
    rebuilt: list[bool] = []
    section.rebuilt.connect(lambda: rebuilt.append(True))
    section.set_tree(rows)
    model = section._model
    assert [model.item(r).text() for r in range(3)] == ["Películas", "Series", "Eventos deportivos"]
    assert [model.item(r).data(ROLE_COUNT) for r in range(3)] == [10, 5, 3]
    assert model.item(1).toolTip() == "5 títulos · 53 archivos"
    series = kind_source("video", SERIES)
    assert section.find_item(series) is model.item(1) and section.owns(series)
    # Un tipo sin vídeos ahora: es de la sección (lo guardado), pero no tiene fila
    documentaries = kind_source("video", DOCUMENTARY)
    assert section.owns(documentaries) and section.find_item(documentaries) is None
    assert not section.owns(kind_source("image", MOVIE))  # de otra biblioteca
    assert section.find_item(library_source("video")) is None
    assert rebuilt == [True]
    section.set_tree(list(rows))  # lo mismo: no se rehace
    assert rebuilt == [True]
    assert section.save_state() == {}  # nada que guardar
    section.reset()
    assert model.rowCount() == 0 and rebuilt == [True, True]

    # 3. Lo que lee la fila «Sin ficha»: los archivos como número; los títulos, en el texto
    #    emergente
    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', '/tmp/v')")
    work_id = db.execute("INSERT INTO video_works(kind, title) VALUES ('series', 'Lucky')").lastrowid
    for episode in (1, 2):
        media_id = db.execute(
            "INSERT INTO media_items(storage_location_id, relative_path, file_name, title, "
            "file_extension, media_type, mime_type, file_size, file_mtime_ns, library) "
            "VALUES (1, ?, ?, 'x', 'mkv', 'video', 'video/x-matroska', 1, 1, 'video')",
            (f"lucky{episode}.mkv", f"lucky{episode}.mkv"),
        ).lastrowid
        db.execute("INSERT INTO video_details(media_id, work_id) VALUES (?, ?)", (media_id, work_id))
    count, tooltip = fetch_no_record_row(db, "video")
    assert count == 2 and tooltip == f"{NO_RECORD_TOOLTIP}\n\n1 título · 2 archivos", tooltip
    db.close()
    print("Autoprueba finalizada correctamente.")
