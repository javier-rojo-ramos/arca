"""Secciones propias de la barra de Vídeo: «Tipos» (VID 5.1a), «Años» (VID 5.1b) y los
textos de «Sin ficha».

    ▼ TIPOS                               ▼ AÑOS
       Películas              10           ▾ 2020 – 2029          3
       Series                  5               2026               1
       Documentales            4               2025               1
       Eventos deportivos      3               2020               1
                                             Sin año             19

Acordadas con el autor el 10/12/2026 (docs/MOD_VIDEO.md, VID 5.1; las reglas y las cifras,
en 'core/catalog/video_browse.py'):
    - «Tipos»: los tipos de obra en el orden del menú «Tipo de vídeo», solo los que tienen
      algún vídeo, con su nombre en plural. Su número son TÍTULOS (las tarjetas de la vista
      «Títulos», la de partida); el texto emergente, los títulos y los archivos («10 títulos
      · 12 archivos»).
    - «Años»: el año de la obra, por décadas («2020 – 2029») ▸ años, del más reciente al más
      antiguo, con «Sin año» al final; como «Tipos», cuenta títulos y su texto emergente
      lleva las dos cifras. Lo desplegado se guarda por catálogo ('expanded_decades'); la
      primera vez, todo plegado (y la sección, plegada: 'section_registry.py').
    - «Sin ficha» va en «Biblioteca», debajo de «Selección rápida» (una 'LibraryRow' que
      pone el módulo, 'controllers/app_modules/video_module.py'): sus textos y lo que lee,
      aquí. Cuenta archivos, como las demás filas de «Biblioteca»; su texto emergente dice
      también los títulos.
    - Sin iconos, como «Fechas» y las de Música: los nombres, en la columna de las flechas
      ('TEXT_NAME_INDENT'). «Tipos», una lista sin niveles: no hay nada que desplegar ni
      que guardar.
    - En la barra, detrás de «Biblioteca» y «Carpetas» ('section_registry.py'): «Tipos» y,
      al final, «Años». Vídeo no tiene «Fechas» (la del archivo es la de la copia).

Uso (lo hace la barra, 'LibrarySidebar', con las secciones de más del módulo Vídeo):
    kinds = KindSection("video", parent)
    kinds.set_tree(fetch_kind_rows(conn, "video"))     # lo lee el módulo
    years = VideoYearSection("video", parent)
    years.set_tree(fetch_year_tree(conn, "video"))
    LibraryRow(NO_RECORD_TEXT, NO_RECORD_TOOLTIP, no_record_source("video"),
               fetch_no_record_row)                    # la fila «Sin ficha», en el módulo

1.1.0 La sección «Años» ('VideoYearSection'; VID 5.1b).
1.0.0 Primera versión (10/12/2026; docs/MOD_VIDEO.md, paso VID 5.1a).

Prueba rápida (desde la raíz del proyecto; no abre ninguna ventana):
    python -m ui_helpers.sidebars.sections.video_sections
"""

__version__ = "1.1.0"
__all__ = [
    "NO_RECORD_TEXT",
    "NO_RECORD_TOOLTIP",
    "NO_YEAR_TEXT",
    "NO_YEAR_TOOLTIP",
    "KindSection",
    "VideoYearSection",
    "decade_label",
    "fetch_no_record_row",
    "title_count_text",
]

# Librerías estándar
from collections.abc import Sequence
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtCore import QModelIndex, Qt
from qtpy.QtGui import QStandardItem, QStandardItemModel
from qtpy.QtWidgets import QVBoxLayout, QWidget

# Módulos del proyecto
from core.catalog.grid_source import GridSource
from core.catalog.video_browse import (
    DecadeRow,
    KindRow,
    TitleCount,
    decade_source,
    fetch_no_record_count,
    is_kind_source,
    is_year_source,
    kind_source,
    no_year_source,
    year_source,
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
NO_YEAR_TEXT = "Sin año"
NO_YEAR_TOOLTIP = "Los vídeos cuya película o serie no tiene año"

# Rol propio: la clave de una década, para recordar si está desplegada
_ROLE_KEY = Qt.ItemDataRole.UserRole + 47


def title_count_text(count: TitleCount) -> str:
    """Las dos cifras de una fila, para su texto emergente: «10 títulos · 12 archivos»,
    «1 título · 1 archivo», «1.204 títulos · …» (los miles, con punto)."""
    titles = "1 título" if count.titles == 1 else f"{format_count(count.titles)} títulos"
    files = "1 archivo" if count.files == 1 else f"{format_count(count.files)} archivos"
    return f"{titles} · {files}"


def decade_label(decade: int) -> str:
    """El texto de una década: «2020 – 2029» (como los años de un álbum de Música)."""
    return f"{decade} – {decade + 9}"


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


class VideoYearSection(TreeSection):
    """«Años»: décadas ▸ años, con «Sin año» al final (ver el docstring del módulo). Espera
    'video_browse.fetch_year_tree'."""

    _state_key = "expanded_decades"

    def __init__(self, library: str, parent: QWidget | None = None) -> None:
        """Crea la sección vacía.

        Args:
            library: Biblioteca del módulo ('video').
            parent: Widget padre.
        """
        super().__init__(parent)
        self._library = library
        self._tree: tuple[DecadeRow, ...] = ()
        self._expanded: set[str] = set()  # claves de las décadas desplegadas ('2020')

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._model = QStandardItemModel(self)
        self._view = SidebarTreeView(self, name_indent=TEXT_NAME_INDENT)
        self._view.setModel(self._model)
        self._view.expanded.connect(lambda index: self._on_expanded(index, True))
        self._view.collapsed.connect(lambda index: self._on_expanded(index, False))
        layout.addWidget(self._view)

    # --- 'TreeSection' -------------------------------------------------------

    def set_tree(self, data: Sequence[Any] | None) -> None:
        """Pone las décadas que ha leído el módulo; no hace nada si no han cambiado."""
        tree = tuple(row for row in (data or ()) if isinstance(row, DecadeRow))
        if tree == self._tree and self._model.rowCount() > 0:
            return
        self._tree = tree
        self._rebuild()

    def views(self) -> tuple[SidebarTreeView, ...]:
        return (self._view,)

    def find_item(self, source: GridSource) -> QStandardItem | None:
        """La fila de un origen de la sección (una década, un año o «Sin año»)."""
        if not self.owns(source):
            return None
        root = self._model.invisibleRootItem()
        for row in range(root.rowCount()):
            parent = root.child(row)
            if parent.data(ROLE_SOURCE) == source:
                return parent
            for child_row in range(parent.rowCount()):
                child = parent.child(child_row)
                if child.data(ROLE_SOURCE) == source:
                    return child
        return None

    def owns(self, source: GridSource) -> bool:
        return is_year_source(source, self._library)

    def save_state(self) -> dict:
        return {self._state_key: sorted(self._expanded)}

    def restore_state(self, state: dict) -> None:
        expanded = state.get(self._state_key)
        if isinstance(expanded, list):
            self._expanded = {value for value in expanded if isinstance(value, str)}
            self._apply_expanded()

    def reset(self) -> None:
        self._tree = ()
        self._expanded.clear()
        self._rebuild()

    # --- Árbol ---------------------------------------------------------------

    def _rebuild(self) -> None:
        """Rehace el árbol conservando lo desplegado; después, 'rebuilt' (la barra vuelve a
        marcar la fila elegida). Como en «Fechas», no se bloquean las señales del MODELO
        (ver TRAMPAS.md): solo las de la vista y su selección."""
        view, model = self._view, self._model
        with _blocked(view.selectionModel(), view):
            model.clear()
            for decade in self._tree:
                model.appendRow(self._decade_item(decade))
            self._apply_expanded()
        view.updateGeometry()
        self.rebuilt.emit()

    def _decade_item(self, decade: DecadeRow) -> QStandardItem:
        """La fila de una década, con sus años, o la de «Sin año»."""
        counts = title_count_text(decade.count)
        if decade.decade is None:
            item = make_item(NO_YEAR_TEXT, no_year_source(self._library), decade.count.titles)
            item.setToolTip(f"{NO_YEAR_TOOLTIP}\n\n{counts}")
            return item
        item = make_item(
            decade_label(decade.decade),
            decade_source(self._library, decade.decade),
            decade.count.titles,
        )
        item.setToolTip(counts)
        item.setData(str(decade.decade), _ROLE_KEY)
        for year in decade.years:
            child = make_item(
                str(year.year), year_source(self._library, year.year), year.count.titles
            )
            child.setToolTip(title_count_text(year.count))
            item.appendRow(child)
        return item

    def _apply_expanded(self) -> None:
        """Despliega las décadas de '_expanded' y pliega las demás."""
        root = self._model.invisibleRootItem()
        with _blocked(self._view):
            for row in range(root.rowCount()):
                item = root.child(row)
                if item.hasChildren():
                    self._view.setExpanded(item.index(), item.data(_ROLE_KEY) in self._expanded)
        self._view.updateGeometry()

    def _on_expanded(self, index: QModelIndex, expanded: bool) -> None:
        """Recuerda lo que despliega o pliega el usuario."""
        key = index.data(_ROLE_KEY)
        if isinstance(key, str):
            (self._expanded.add if expanded else self._expanded.discard)(key)


if __name__ == "__main__":
    # Autoprueba (sin ventana). Ejecutar desde la raíz:
    #   python -m ui_helpers.sidebars.sections.video_sections
    import sqlite3
    import sys

    from qtpy.QtWidgets import QApplication

    from core.catalog.catalog_schema import apply_migrations, configure_connection
    from core.catalog.grid_source import library_source
    from core.catalog.video_browse import YearRow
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

    # 4. «Años»: décadas con sus años y «Sin año» al final; títulos como número, las dos
    #    cifras en el texto emergente; todo plegado la primera vez
    assert decade_label(2020) == "2020 – 2029"
    decades = (
        DecadeRow(2020, TitleCount(5, 2), (
            YearRow(2026, TitleCount(1, 1)), YearRow(2025, TitleCount(4, 1)),
        )),
        DecadeRow(1970, TitleCount(2, 1), (YearRow(1972, TitleCount(2, 1)),)),
        DecadeRow(None, TitleCount(73, 19)),
    )  # fmt: skip
    years = VideoYearSection("video")
    years_rebuilt: list[bool] = []
    years.rebuilt.connect(lambda: years_rebuilt.append(True))
    years.set_tree(decades)
    model = years._model
    texts = [model.item(r).text() for r in range(model.rowCount())]
    assert texts == ["2020 – 2029", "1970 – 1979", "Sin año"], texts
    assert [model.item(r).data(ROLE_COUNT) for r in range(3)] == [2, 1, 19]
    twenties = model.item(0)
    assert [twenties.child(r).text() for r in range(twenties.rowCount())] == ["2026", "2025"]
    assert twenties.child(1).data(ROLE_COUNT) == 1
    assert twenties.child(1).toolTip() == "1 título · 4 archivos"
    assert twenties.toolTip() == "2 títulos · 5 archivos"
    assert model.item(2).toolTip() == f"{NO_YEAR_TOOLTIP}\n\n19 títulos · 73 archivos"
    assert not model.item(2).hasChildren()
    assert not any(years._view.isExpanded(model.item(r).index()) for r in range(3))
    # Sus orígenes: una década, un año y «Sin año»
    assert years.find_item(decade_source("video", 2020)) is twenties
    assert years.find_item(year_source("video", 2025)) is twenties.child(1)
    assert years.find_item(no_year_source("video")) is model.item(2)
    assert years.owns(year_source("video", 1999)) and years.find_item(year_source("video", 1999)) is None
    assert not years.owns(kind_source("video", MOVIE)) and not section.owns(no_year_source("video"))
    assert not years.owns(year_source("image", 2025))
    # Lo desplegado: se recuerda, se guarda y se recupera, también al rehacer el árbol
    years._view.setExpanded(twenties.index(), True)
    assert years.save_state() == {"expanded_decades": ["2020"]}
    years.set_tree(decades[1:])  # otro árbol: se rehace
    assert len(years_rebuilt) == 2 and model.item(0).text() == "1970 – 1979"
    years.set_tree(decades)
    assert years._view.isExpanded(model.item(0).index())  # la de 2020, aún desplegada
    other = VideoYearSection("video")
    other.set_tree(decades)
    other.restore_state({"expanded_decades": ["1970", 5]})
    assert other._view.isExpanded(other._model.item(1).index())
    assert not other._view.isExpanded(other._model.item(0).index())
    years.reset()
    assert model.rowCount() == 0 and years.save_state() == {"expanded_decades": []}
    print("Autoprueba finalizada correctamente.")
