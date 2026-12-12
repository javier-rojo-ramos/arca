"""Sección «Ficha» del inspector: la obra de los vídeos (película, serie...) y lo suyo en ella.

Aparece cuando hay algo seleccionado y TODO es de la biblioteca Vídeos (en cualquier módulo:
en Vídeo y también en el Catálogo), detrás de las secciones comunes y delante de «Vídeo».
Es de solo lectura (con VID 6, se edita). La forma, la acordada con el autor el 09/12/2026
(docs/MOD_VIDEO.md, VID 3.1, V30): lo de la obra y, debajo de una raya, lo del archivo en
ella; las filas, siempre las mismas, aunque estén vacías (no cambia de alto al pasar de una
película a un episodio):

    ▼ FICHA
       Título         Breaking Bad
       Tipo           Serie
       Año            2008
       ────────────────────────────────────────
       Episodio       S01E01 · Pilot
       Parte
       Versión

El título es el de la obra, no el del archivo (V15; el del archivo, con VID 6.2). El
episodio, en una sola fila («S01E01 · Pilot»): una fila «Título del episodio» sería la
etiqueta más larga del inspector y ensancharía la columna de todas las secciones. Qué dice
cada fila (su etiqueta, en 'video_values.WORK_LABELS', y su texto, el valor común con
varios vídeos o «Varios», en 'video_values.work_rows'); aquí solo se escriben.

Los valores NO están en el resumen de la selección: la sección los pide con 'data_request'
('core/catalog/video_stats.fetch_work_stats', en segundo plano) y los escribe en
'show_data'. Mientras llegan, se ven los anteriores (sin parpadeo). Al cambiar el tipo con
el menú de la cuadrícula, el inspector se vuelve a pedir ('VideoWorkActions', 'on_changed').

1.0.1 Las etiquetas de las filas, de 'video_values.WORK_LABELS' (VID 8.1a1, para que la
      ficha diga lo mismo); nada cambia.
1.0.0 Primera versión (09/12/2026; docs/MOD_VIDEO.md, paso VID 3.1b).

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.inspector.work_section
"""

__version__ = "1.0.1"
__all__ = ["WorkSection"]

# Librerías estándar
from collections.abc import Callable, Sequence
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtWidgets import QVBoxLayout, QWidget

# Módulos del proyecto
from core.catalog.libraries import Library
from core.catalog.selection_summary import SelectionSummary
from core.catalog.video_stats import WorkStats, fetch_work_stats
from ui_helpers.inspector.base_section import (
    InfoGrid,
    InfoRow,
    InspectorSection,
    set_secondary_text,
)
from ui_helpers.inspector.video_values import WORK_LABELS, work_rows

# Las filas, en su orden, por la clave de 'work_rows' (su etiqueta, en 'WORK_LABELS'): lo de
# la obra, una raya ('None') y lo del archivo en ella
_ROWS: tuple[str | None, ...] = ("title", "kind", "year", None, "episode", "part", "edition")


class WorkSection(InspectorSection):
    """Sección «Ficha» (ver el docstring del módulo)."""

    title = "Ficha"
    key = "work"
    libraries = (Library.VIDEO.value,)  # solo si todo lo seleccionado es de Vídeos

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._grid = InfoGrid(self)
        layout.addWidget(self._grid)
        self._rows: dict[str, InfoRow] = {}
        for key in _ROWS:
            if key is None:
                self._grid.add_separator()
            else:
                self._rows[key] = self._grid.add_row(WORK_LABELS[key])

    # -------------------------------------------------------------------------
    # InspectorSection
    # -------------------------------------------------------------------------

    def applies_to(self, summary: SelectionSummary) -> bool:
        """Solo con selección (que todo sea de Vídeos lo comprueba 'fits')."""
        return summary.scope == "selection" and not summary.is_empty

    def show_summary(self, summary: SelectionSummary) -> None:
        """Nada que hacer con el resumen: los valores llegan con 'show_data'."""

    def data_request(
        self, summary: SelectionSummary, ids: Sequence[int]
    ) -> tuple[Callable[..., Any], tuple[Any, ...]] | None:
        """La ficha, junta, de los vídeos seleccionados."""
        if not ids:
            return None
        return fetch_work_stats, (list(ids),)

    def show_data(self, result: Any) -> None:
        """Escribe las filas con los datos que llegan (un 'WorkStats')."""
        stats = result if isinstance(result, WorkStats) else WorkStats()
        for key, text in work_rows(stats).items():
            row = self._rows[key]
            row.value.set_full_text(text.text, text.tooltip)
            set_secondary_text(row.value, text.secondary)


if __name__ == "__main__":
    # Autoprueba sin ventana. Ejecutar desde la raíz del proyecto:
    #   python -m ui_helpers.inspector.work_section
    import os
    import sqlite3
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtGui import QPalette
    from qtpy.QtWidgets import QApplication

    from core.catalog.catalog_schema import apply_migrations, configure_connection

    app = QApplication.instance() or QApplication(sys.argv)

    # Un catálogo en memoria: una película con versión y dos episodios (uno doble)
    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', '/v')")
    db.execute("INSERT INTO video_works(id, kind, title, year) VALUES (1, 'movie', 'Skyfall', 2012)")
    db.execute(
        "INSERT INTO video_works(id, kind, title, year) VALUES (2, 'series', 'Breaking Bad', 2008)"
    )
    for media_id, work_id, season, episode, end, episode_title, edition in (
        (1, 1, None, None, None, None, "4K HDR"),
        (2, 2, 1, 1, None, "Pilot", None),
        (3, 2, 1, 2, 3, None, None),
    ):
        db.execute(
            """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                   title, file_extension, media_type, mime_type, file_size, file_mtime_ns)
               VALUES (?, 1, ?, ?, ?, 'mkv', 'video', 'video/x-matroska', 1, 1)""",
            (media_id, f"v{media_id}", f"v{media_id}.mkv", f"v{media_id}"),
        )
        db.execute(
            """INSERT INTO video_details(media_id, work_id, season_number, episode_number,
                   episode_end, episode_title, edition)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (media_id, work_id, season, episode, end, episode_title, edition),
        )

    section = WorkSection()
    labels = [WORK_LABELS[key] for key in _ROWS if key is not None]

    def shown(ids: list[int]) -> dict[str, str]:
        """Pide y escribe los datos, como el controlador; devuelve las filas (con un "*"
        delante si van en gris)."""
        function, arguments = section.data_request(None, ids)  # type: ignore[arg-type]
        section.show_data(function(db, *arguments))
        rows: dict[str, str] = {}
        for key in _ROWS:
            if key is not None:
                value = section._rows[key].value
                # En gris: el color de los textos de ayuda ('set_secondary_text')
                placeholder = value.parentWidget().palette().color(QPalette.ColorRole.PlaceholderText)
                gray = value.palette().color(QPalette.ColorRole.WindowText) == placeholder
                rows[WORK_LABELS[key]] = ("*" if gray else "") + value._full_text
        return rows

    # --- La película: las seis filas, las del episodio y la parte, en blanco
    movie = shown([1])
    assert movie == {
        "Título": "Skyfall", "Tipo": "Película", "Año": "2012", "Episodio": "", "Parte": "",
        "Versión": "4K HDR",
    }, movie  # fmt: skip
    # --- Un episodio; el doble, sin título
    assert shown([2])["Episodio"] == "S01E01 · Pilot" and shown([2])["Tipo"] == "Serie"
    assert shown([3])["Episodio"] == "S01E02-E03"
    # --- Los dos episodios: la serie, común; el episodio, «Varios»
    episodes = shown([2, 3])
    assert episodes["Título"] == "Breaking Bad" and episodes["Año"] == "2008", episodes
    assert episodes["Episodio"] == "*Varios", episodes
    # --- La película y un episodio: todo «Varios», salvo la parte (ninguno la tiene)
    mixed = shown([1, 2])
    assert all(mixed[label] == "*Varios" for label in labels if label != "Parte"), mixed
    # --- De vuelta a uno solo: el gris se va
    assert shown([1])["Título"] == "Skyfall"
    # --- Sin datos (un 'id' que no es un vídeo): todo en blanco
    assert set(shown([999]).values()) == {""}
    # --- Las filas no cambian: siempre las seis, a la vista
    assert all(not row.key.isHidden() for row in section._rows.values())
    assert section.possible_key_labels() == labels, section.possible_key_labels()
    section.deleteLater()
    db.close()
    print("Autoprueba finalizada correctamente.")
