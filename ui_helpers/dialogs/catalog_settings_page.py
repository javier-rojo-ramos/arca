"""Página «Catálogo» de la ventana de opciones: el catálogo abierto (dónde está, con
«Mostrar en el Explorador», lo que hay y lo que ocupa) y cómo se muestran las carpetas de
la barra lateral (con o sin los elementos de las subcarpetas).

El resumen (CAT 7.2; docs/MOD_CATALOGO.md, «Plan de CAT 7»; el aspecto, la variante C que
eligió el autor en capturas el 01/12/2026): «Creado» (la fecha de la primera ubicación) y
«Ubicaciones» (con las desconectadas); por biblioteca, los archivos y lo que ocupan sus
originales, con los tipos de archivo si hay más de uno y los ausentes, en gris; el total; y
lo que ocupa la carpeta del catálogo, con la base de datos y las miniaturas debajo. Como
las etiquetas del inspector, el nombre de cada fila en gris y las cifras en blanco; en
blanco también la cabecera de la tabla (Biblioteca, Archivos, Tamaño), «Total» y «Espacio
del catálogo» (sin negrita); la base de datos y las miniaturas, enteras en gris.

Los datos salen de 'core/catalog/catalog_summary.py': la consulta, por la cola de la base
de datos ('execute_async', con el gestor que pasa el controlador en el 'context', clave
'db'), y lo que ocupa la carpeta, en un hilo aparte ('run_in_background'). Se piden la
primera vez que se ve la página, no al abrir Opciones, con «Calculando…» mientras tanto; el
resumen se monta cuando han llegado las dos respuestas. Si Opciones se cierra antes, las
respuestas no hacen nada ('safe_callback').

Las bibliotecas, con los nombres de 'LIBRARY_NAMES' y en el orden de 'MODULES': las de los
módulos, siempre, aunque tengan 0; las demás (los libros, todavía sin módulo) y «Sin
clasificar», solo si tienen algo. Los ausentes cuentan en los totales (siguen en el
catálogo; decidido por el autor el 01/12/2026).

Sin catálogo abierto: «(ninguno)», sin botón ni resumen; solo la opción.

La crea 'SettingsDialog' ('settings_dialog.py', en 'PAGES'); hereda de 'SettingsPage'
('settings_page.py').

1.2.0 Los grises, elegidos por el autor en capturas: el nombre de cada fila en gris, como
      en el inspector; en blanco, la cabecera de la tabla, «Total» (ya sin SemiBold) y
      «Espacio del catálogo».
1.1.0 El catálogo abierto (antes, en «General»), con «Mostrar en el Explorador» y su
      resumen (CAT 7.2b). Con autoprueba.
1.0.1 La casilla, con 'add_checkbox' de la base, que la carga y la guarda (GEN 23.3).
1.0.0 Primera versión (30/11/2026; docs/PENDIENTE.md, GEN 23.1): sacada tal cual de
      'settings_dialog.py'; su historia anterior, en la de ese archivo (hasta la 1.9.1).

Prueba rápida (desde la raíz del proyecto; no abre ninguna ventana):
    python -m ui_helpers.dialogs.catalog_settings_page
"""

__version__ = "1.2.0"
__all__ = ["CatalogPage"]

# Librerías estándar
from functools import partial
from pathlib import Path
from typing import Any

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import Qt
from qtpy.QtGui import QShowEvent
from qtpy.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# Módulos del proyecto
from config.app_constants import SETTING_SHOW_SUBFOLDER_ITEMS, AppIcons
from config.app_modules import library_modules
from core.catalog.catalog_summary import (
    CatalogDiskUsage,
    CatalogSummary,
    LibraryTotals,
    catalog_disk_usage,
    fetch_catalog_summary,
)
from core.catalog.libraries import LIBRARY_NAMES
from core.catalog.media_types import MediaType
from ui_helpers.dialogs.settings_page import SettingsPage
from ui_helpers.helpers.theme_fonts import rich_text
from ui_helpers.helpers.ui_file_manager import FILE_MANAGER_NAME, reveal_in_file_manager
from ui_helpers.helpers.ui_message import MessageBoxHelper
from ui_helpers.inspector.base_section import set_secondary_text
from ui_helpers.inspector.formatting import format_count, format_media_types, format_size

# Separación entre las columnas del resumen y entre sus filas, y hueco entre sus bloques
# (px; elegidos con capturas el 01/12/2026)
_COLUMN_SPACING = 24
_ROW_SPACING = 3
_BLOCK_GAP = 6
# Los números, a la derecha (alineados por las unidades)
_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
# El orden de los tipos de archivo en «10.352 fotos · 45 vídeos»
_TYPE_ORDER = [member.value for member in MediaType]


class CatalogPage(SettingsPage):
    """Sección "Catálogo": el catálogo abierto con su resumen, y cómo se muestran las
    carpetas de la barra lateral (ver el docstring del archivo)."""

    title = "Catálogo"
    icon = AppIcons.LIB_ALL

    def __init__(self, config: Any, context: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(config, context, parent)
        catalog_dir = context.get("catalog_dir")
        self._catalog_dir: Path | None = Path(catalog_dir) if catalog_dir else None
        # El gestor de la base de datos ('CatalogDatabaseManager'); sin él, no hay resumen
        self._db: Any = context.get("db")
        # El resumen se pide una sola vez, la primera vez que se ve la página
        self._requested = False
        self._summary: CatalogSummary | Exception | None = None
        self._usage: CatalogDiskUsage | Exception | None = None

        # --- El catálogo abierto: el título con el botón a la derecha, y la ruta ---
        head = QHBoxLayout()
        head.addWidget(QLabel(rich_text("<b>Catálogo abierto</b>")))
        head.addStretch(1)
        self.button_reveal: QPushButton | None = None
        if self._catalog_dir is not None:
            self.button_reveal = QPushButton(f"Mostrar en {FILE_MANAGER_NAME}")
            self.button_reveal.clicked.connect(self._reveal)
            head.addWidget(self.button_reveal)
        self.body.addLayout(head)
        path = QLabel(str(self._catalog_dir) if self._catalog_dir is not None else "(ninguno)")
        path.setTextFormat(Qt.TextFormat.PlainText)  # una ruta con '<' o '&', tal cual
        path.setWordWrap(True)
        # Se puede seleccionar y copiar la ruta
        path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.body.addWidget(path)

        # --- El resumen: «Calculando…» hasta que llegan los datos ---
        self._summary_area: QWidget | None = None
        if self._catalog_dir is not None and self._db is not None:
            self.body.addSpacing(_BLOCK_GAP)
            self._summary_area = QWidget()
            area_layout = QVBoxLayout(self._summary_area)
            area_layout.setContentsMargins(0, 0, 0, 0)
            area_layout.addWidget(_label("Calculando…", secondary=True))
            self.body.addWidget(self._summary_area)

        # --- Las carpetas de la barra lateral, debajo de una raya ---
        self.body.addSpacing(4)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        self.body.addWidget(line)
        self.body.addSpacing(2)
        # Se carga y se guarda sola (la base: 'add_checkbox')
        self.check_show_subfolders = self.add_checkbox(
            SETTING_SHOW_SUBFOLDER_ITEMS,
            "Mostrar los elementos de las subcarpetas",
            "Al elegir una carpeta en la sección <b>Carpetas</b>, la cuadrícula muestra "
            "también lo que hay en sus subcarpetas, y el número de cada carpeta las "
            "incluye (como <i>Mostrar fotos en subcarpetas</i> de Lightroom).<br>"
            "Si se desactiva, cada carpeta muestra y cuenta solo sus propios archivos.",
        )

    # -------------------------------------------------------------------------
    # El resumen
    # -------------------------------------------------------------------------

    def showEvent(self, event: QShowEvent) -> None:  # nombre de Qt
        """La primera vez que se ve la página, pide los datos del resumen."""
        super().showEvent(event)
        if self._summary_area is not None and not self._requested:
            self._requested = True
            # 'on_result' y 'on_error' nunca llegan los dos: la misma función, de un uso
            deliver = self.safe_callback(self._on_summary)
            self._db.execute_async(fetch_catalog_summary, on_result=deliver, on_error=deliver)
            self.run_in_background(partial(catalog_disk_usage, self._catalog_dir), self._on_usage)

    def _on_summary(self, result: object) -> None:
        """Ha llegado la consulta (o su error)."""
        if isinstance(result, Exception):
            logger.warning(f"No se pudo leer el resumen del catálogo: {result}")
        self._summary = result if isinstance(result, (CatalogSummary, Exception)) else None
        self._show_when_ready()

    def _on_usage(self, result: object) -> None:
        """Ha llegado lo que ocupa la carpeta (o su error)."""
        if isinstance(result, Exception):
            logger.warning(f"No se pudo medir la carpeta del catálogo: {result}")
        self._usage = result if isinstance(result, (CatalogDiskUsage, Exception)) else None
        self._show_when_ready()

    def _show_when_ready(self) -> None:
        """Con las dos respuestas, cambia «Calculando…» por el resumen."""
        if self._summary is None or self._usage is None or self._summary_area is None:
            return
        layout = self._summary_area.layout()
        while layout.count():
            widget = layout.takeAt(0).widget()
            if widget is not None:
                widget.deleteLater()
        if isinstance(self._summary, Exception):
            layout.addWidget(
                _label("No se ha podido leer el contenido del catálogo.", secondary=True)
            )
        grid = _SummaryGrid()
        if isinstance(self._summary, CatalogSummary):
            _fill_contents(grid, self._summary)
            grid.add_gap()
        _fill_disk_usage(grid, self._usage)
        layout.addLayout(grid)

    def _reveal(self) -> None:
        """«Mostrar en el Explorador»: la carpeta del catálogo, seleccionada."""
        if self._catalog_dir is not None and not reveal_in_file_manager(self._catalog_dir):
            MessageBoxHelper(self).warning(
                f"No se pudo abrir {FILE_MANAGER_NAME}:\n{self._catalog_dir}"
            )


class _SummaryGrid(QGridLayout):
    """La tabla del resumen: el nombre de cada fila, en gris (como las etiquetas del
    inspector); los archivos y el tamaño, a la derecha (alineados por las unidades); y el
    detalle, en gris. Las filas, en el orden en que se añaden."""

    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)
        self.setHorizontalSpacing(_COLUMN_SPACING)
        self.setVerticalSpacing(_ROW_SPACING)
        self.setColumnStretch(4, 1)  # lo que sobra, a la derecha
        self.row = 0

    def add_row(
        self,
        name: str,
        files: str = "",
        size: str = "",
        detail: str = "",
        *,
        name_secondary: bool = True,
        values_secondary: bool = False,
    ) -> None:
        """Una fila de la tabla (lo vacío no se pone): el nombre, en gris salvo que se diga
        otra cosa (la cabecera, los totales); las cifras, en blanco salvo que se diga (un
        desglose)."""
        if name:
            self.addWidget(_label(name, secondary=name_secondary), self.row, 0)
        for column, text in ((1, files), (2, size)):
            if text:
                label = _label(text, secondary=values_secondary)
                self.addWidget(label, self.row, column, _RIGHT)
        if detail:
            self.addWidget(_label(detail, secondary=True), self.row, 3)
        self.row += 1

    def add_value_row(self, name: str, value: str) -> None:
        """Una fila con un dato que no es de la tabla («Creado»), desde la columna de los
        archivos: el nombre en gris y el dato en blanco."""
        self.addWidget(_label(name, secondary=True), self.row, 0)
        self.addWidget(_label(value), self.row, 1, 1, 3)
        self.row += 1

    def add_gap(self) -> None:
        """Un hueco entre dos bloques."""
        self.setRowMinimumHeight(self.row, _BLOCK_GAP)
        self.row += 1


def _fill_contents(grid: _SummaryGrid, summary: CatalogSummary) -> None:
    """Lo que hay en el catálogo: la fecha, las ubicaciones y la tabla de las bibliotecas."""
    created = summary.created_at.astimezone().strftime("%d/%m/%Y") if summary.created_at else "—"
    grid.add_value_row("Creado", created)
    grid.add_value_row("Ubicaciones", _locations_text(summary))
    grid.add_gap()
    grid.add_row("Biblioteca", "Archivos", "Tamaño", name_secondary=False)  # en blanco
    for name, totals in _library_rows(summary):
        grid.add_row(name, format_count(totals.files), format_size(totals.size), _details(totals))
    total = summary.total
    grid.add_row(
        "Total",
        format_count(total.files),
        format_size(total.size),
        _missing_text(total.missing),
        name_secondary=False,  # en blanco (el autor, 01/12/2026)
    )


def _fill_disk_usage(grid: _SummaryGrid, usage: CatalogDiskUsage | Exception | None) -> None:
    """Lo que ocupa la carpeta del catálogo y, debajo, la base de datos y las miniaturas."""
    # «Espacio del catálogo», en blanco, como «Total» (el autor, 01/12/2026)
    if not isinstance(usage, CatalogDiskUsage):
        grid.add_row(
            "Espacio del catálogo", detail="no se ha podido calcular", name_secondary=False
        )
        return
    unread = "sin contar lo que no se pudo leer" if usage.unreadable else ""
    grid.add_row(
        "Espacio del catálogo",
        size=format_size(usage.total),
        detail=unread,
        name_secondary=False,
    )
    # El desglose, entero en gris
    grid.add_row("Base de datos", size=format_size(usage.database), values_secondary=True)
    grid.add_row("Miniaturas", size=format_size(usage.thumbnails_total), values_secondary=True)


def _library_rows(summary: CatalogSummary) -> list[tuple[str, LibraryTotals]]:
    """Las filas de las bibliotecas, en su orden y con su nombre (ver el docstring del
    archivo)."""
    rows = [
        (LIBRARY_NAMES[spec.library], summary.libraries.get(spec.library, LibraryTotals()))
        for spec in library_modules()
        if spec.library is not None
    ]
    with_module = {spec.library for spec in library_modules()}
    rows += [
        (LIBRARY_NAMES.get(library, library), totals)
        for library, totals in summary.libraries.items()
        if library is not None and library not in with_module and totals.files
    ]
    unclassified = summary.libraries.get(None)
    if unclassified is not None and unclassified.files:
        rows.append(("Sin clasificar", unclassified))
    return rows


def _details(totals: LibraryTotals) -> str:
    """Lo de la derecha de una biblioteca, en gris: los tipos de archivo, si hay más de uno
    («10.352 fotos · 45 vídeos»), y los ausentes."""
    parts = []
    if len(totals.media_types) > 1:
        # Un tipo que no fuera de 'MediaType', al final
        rank = {media_type: index for index, media_type in enumerate(_TYPE_ORDER)}
        kinds = sorted(totals.media_types.items(), key=lambda item: rank.get(item[0], len(rank)))
        parts.append(format_media_types(kinds))
    if totals.missing:
        parts.append(_missing_text(totals.missing))
    return " · ".join(parts)


def _missing_text(count: int) -> str:
    """«1 ausente», «2 ausentes»; sin ninguno, vacío (no se dice nada)."""
    if not count:
        return ""
    return f"{format_count(count)} ausente{'' if count == 1 else 's'}"


def _locations_text(summary: CatalogSummary) -> str:
    """«8 (todas conectadas)», «8 (1 desconectada)», «1 (conectada)», «Ninguna»."""
    total, offline = summary.locations, summary.offline_locations
    if total == 0:
        return "Ninguna"
    if total == 1:
        return "1 (desconectada)" if offline else "1 (conectada)"
    if offline == 0:
        return f"{format_count(total)} (todas conectadas)"
    plural = "" if offline == 1 else "s"
    return f"{format_count(total)} ({format_count(offline)} desconectada{plural})"


def _label(text: str, *, secondary: bool = False) -> QLabel:
    """Una etiqueta del resumen (texto tal cual), en gris si se pide."""
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if secondary:
        set_secondary_text(label)
    return label


if __name__ == "__main__":
    # Autoprueba SIN ventana (plataforma 'offscreen'): un catálogo de prueba en una carpeta
    # temporal y un gestor de la base de datos de prueba con la firma de 'execute_async'.
    # Ejecutar desde la raíz:  python -m ui_helpers.dialogs.catalog_settings_page
    import os
    import sqlite3
    import sys
    import tempfile
    import time
    from collections.abc import Callable
    from datetime import UTC, datetime

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import QEvent
    from qtpy.QtWidgets import QApplication

    from core.catalog.catalog_builder import CatalogBuilder

    logger.remove()  # solo el resultado de la prueba
    app = QApplication.instance() or QApplication(sys.argv)

    class _Config:
        """Sustituto de ConfigManager (la misma firma de 'get' y 'set'), en memoria."""

        def __init__(self) -> None:
            self.data: dict[str, Any] = {}

        def get(self, key: str, default: Any = None) -> Any:
            return self.data.get(key, default)

        def set(self, key: str, value: Any) -> None:
            self.data[key] = value

    class _Db:
        """Sustituto de 'CatalogDatabaseManager.execute_async' (su misma firma): apunta lo
        pedido y lo responde cuando la prueba quiere ('answer'), como haría la cola."""

        def __init__(self, conn: sqlite3.Connection) -> None:
            self.conn = conn
            self.calls: list[tuple[Any, ...]] = []

        def execute_async(
            self,
            db_func: Callable[..., Any],
            *args: Any,
            on_result: Callable[[Any], None] | None = None,
            on_error: Callable[[Exception], None] | None = None,
            on_finished: Callable[[], None] | None = None,
            **kwargs: Any,
        ) -> None:
            self.calls.append((db_func, args, kwargs, on_result, on_error, on_finished))

        def answer(self, failure: Exception | None = None) -> None:
            db_func, args, kwargs, on_result, on_error, on_finished = self.calls[-1]
            try:
                if failure is not None:
                    raise failure
                result = db_func(self.conn, *args, **kwargs)
            except Exception as error:  # noqa: BLE001 - como la cola: el error, a 'on_error'
                if on_error is not None:
                    on_error(error)
            else:
                if on_result is not None:
                    on_result(result)
            if on_finished is not None:
                on_finished()

    def wait_for(condition: Callable[[], bool], seconds: float = 3.0) -> bool:
        """Atiende los eventos hasta que se cumpla 'condition' (como mucho, 'seconds')."""
        deadline = time.monotonic() + seconds
        while not condition() and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.005)
        return condition()

    def texts(page: QWidget) -> list[str]:
        """Los textos de las etiquetas de la página que siguen vivas."""
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        return [label.text() for label in page.findChildren(QLabel)]

    # 1. Los textos sueltos
    assert _missing_text(0) == "" and _missing_text(1) == "1 ausente"
    assert _missing_text(1200) == "1.200 ausentes"

    def locations(total: int, offline: int) -> str:
        return _locations_text(CatalogSummary(locations=total, offline_locations=offline))

    assert locations(0, 0) == "Ninguna"
    assert (locations(1, 0), locations(1, 1)) == ("1 (conectada)", "1 (desconectada)")
    assert locations(8, 0) == "8 (todas conectadas)"
    assert (locations(8, 1), locations(8, 3)) == ("8 (1 desconectada)", "8 (3 desconectadas)")
    image = LibraryTotals(3, 1, 2, {"video": 1, "photo": 2})
    assert _details(image) == "2 fotos · 1 vídeo · 2 ausentes", _details(image)
    assert _details(LibraryTotals(4, 1, 0, {"audio": 4})) == ""

    # 2. Las filas de las bibliotecas: las de los módulos siempre; los libros y «Sin
    #    clasificar», solo con algo
    rows = _library_rows(CatalogSummary())
    assert [name for name, _totals in rows] == ["Imágenes", "Vídeos", "Música", "Tracks GPS"]
    rows = _library_rows(
        CatalogSummary(libraries={"ebook": LibraryTotals(2), None: LibraryTotals(1)})
    )
    assert [name for name, _totals in rows][-2:] == ["Libros", "Sin clasificar"], rows

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        catalog_dir = Path(tmp) / "Catalogo"
        db_path = CatalogBuilder(catalog_dir).build()
        conn = sqlite3.connect(db_path)
        conn.execute(
            """INSERT INTO storage_locations(name, absolute_path, is_online, created_at)
               VALUES ('Fotos', '/fotos', 1, '2026-11-18 10:00:00'),
                      ('Externo', '/externo', 0, '2026-11-20 10:00:00')"""
        )  # fmt: skip
        for name, media_type, library, size, missing in (
            ("a.jpg", "photo", "image", 2_000, 1),
            ("b.jpg", "photo", "image", 3_000, 0),
            ("c.mov", "video", "image", 5_000, 0),
            ("d.mp3", "audio", "audio", 4_000, 0),
            ("e.mp4", "video", None, 7_000, 0),
        ):
            conn.execute(
                """INSERT INTO media_items(storage_location_id, relative_path, file_name,
                       media_type, mime_type, file_size, file_mtime_ns, title, library,
                       is_missing)
                   VALUES (1, ?, ?, ?, 'x', ?, 0, 't', ?, ?)""",
                (name, name, media_type, size, library, missing),
            )  # fmt: skip
        conn.commit()
        thumbnail = catalog_dir / "cache" / "photo" / "160" / "0" / "1.jpg"
        thumbnail.parent.mkdir(parents=True)
        thumbnail.write_bytes(b"x" * 2048)

        # 3. Sin catálogo: «(ninguno)», sin botón ni resumen, y no se pide nada
        page = CatalogPage(_Config(), {})
        page.show()
        assert "(ninguno)" in texts(page) and page.button_reveal is None
        assert "Calculando…" not in texts(page)
        page.deleteLater()

        # 4. Con catálogo: nada hasta que se ve la página; al verla, «Calculando…» y una
        #    sola consulta; el resumen, cuando llegan las dos respuestas
        db = _Db(conn)
        page = CatalogPage(_Config(), {"catalog_dir": catalog_dir, "db": db})
        page.load()
        assert db.calls == [] and str(catalog_dir) in texts(page)
        page.show()
        assert len(db.calls) == 1 and db.calls[0][0] is fetch_catalog_summary
        assert "Calculando…" in texts(page)
        assert wait_for(lambda: page._usage is not None)  # la carpeta, ya medida
        assert "Calculando…" in texts(page)  # falta la consulta
        db.answer()
        assert wait_for(lambda: "Calculando…" not in texts(page))
        shown = texts(page)
        created = datetime(2026, 11, 18, 10, tzinfo=UTC).astimezone().strftime("%d/%m/%Y")
        for expected in (
            created, "2 (1 desconectada)", "Biblioteca", "Imágenes", "3",
            "2 fotos · 1 vídeo · 1 ausente", "Vídeos", "Música", "Tracks GPS",
            "Sin clasificar", "Total", "5", "1 ausente", "Espacio del catálogo",
            "Base de datos", "Miniaturas", "2,0 KB",
        ):  # fmt: skip
            assert expected in shown, (expected, shown)
        assert "Libros" not in shown

        # 4b. Los grises (elegidos por el autor): los nombres de las filas, en gris; la
        #     cabecera, «Total», «Espacio del catálogo» y las cifras, en blanco y sin
        #     negrita; el desglose, en gris
        from qtpy.QtGui import QPalette

        def label_of(text: str) -> QLabel:
            return next(label for label in page.findChildren(QLabel) if label.text() == text)

        def is_gray(text: str) -> bool:
            color = label_of(text).palette().color(QPalette.ColorRole.WindowText).rgba()
            gray = page.palette().color(QPalette.ColorRole.PlaceholderText).rgba()
            normal = page.palette().color(QPalette.ColorRole.WindowText).rgba()
            assert gray != normal
            return color == gray

        for text in ("Creado", "Ubicaciones", "Imágenes", "Sin clasificar", "Base de datos",
                     "Miniaturas", "2,0 KB", "1 ausente"):  # fmt: skip
            assert is_gray(text), text
        for text in (created, "Biblioteca", "Archivos", "Tamaño", "3", "Total", "5",
                     "Espacio del catálogo"):  # fmt: skip
            assert not is_gray(text), text
        assert label_of("Total").font().weight() == label_of("Imágenes").font().weight()
        page.hide()
        page.show()
        assert len(db.calls) == 1  # una sola vez

        # 5. «Mostrar en el Explorador», con un sustituto de la misma firma
        revealed: list[str | Path] = []

        def fake_reveal(path: str | Path) -> bool:
            revealed.append(path)
            return True

        globals()["reveal_in_file_manager"] = fake_reveal
        page.button_reveal.click()
        assert revealed == [catalog_dir]
        page.deleteLater()

        # 6. La consulta falla: el aviso, y lo que ocupa la carpeta, igualmente
        db = _Db(conn)
        page = CatalogPage(_Config(), {"catalog_dir": catalog_dir, "db": db})
        page.show()
        db.answer(sqlite3.OperationalError("database is locked"))
        assert wait_for(lambda: "Espacio del catálogo" in texts(page))
        shown = texts(page)
        assert "No se ha podido leer el contenido del catálogo." in shown
        assert "Imágenes" not in shown and "Miniaturas" in shown
        page.deleteLater()

        # 7. Opciones se cierra antes de que lleguen los datos: nada, sin errores
        errors: list[str] = []
        sys.excepthook = lambda kind, value, tb: errors.append(f"{kind.__name__}: {value}")
        db = _Db(conn)
        page = CatalogPage(_Config(), {"catalog_dir": catalog_dir, "db": db})
        page.show()
        page.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        db.answer()
        time.sleep(0.2)  # lo que ocupa la carpeta llega (y se descarta)
        app.processEvents()
        assert errors == [], errors
        conn.close()

    print("Autoprueba finalizada correctamente.")
