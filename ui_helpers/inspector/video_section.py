"""Sección «Vídeo» del inspector: los datos técnicos de los vídeos y sus pistas.

Aparece cuando hay algo seleccionado y TODO es de la biblioteca Vídeos (en cualquier módulo:
en Vídeo y también en el Catálogo), detrás de las secciones comunes, como «Audio» en Música.
Es de solo lectura. La forma, la acordada con el autor el 09/12/2026 (docs/MOD_VIDEO.md,
VID 3.1): una fila por dato y, debajo de una raya, una por pista, todas a la vista:

    ▼ VÍDEO
       Contenedor     Matroska (MKV)
       Vídeo          HEVC (H.265) · 23,976 fps
       Resolución     1920 × 818                              [FHD]
       Color          10 bits · HDR10
       Tasa de bits   1.557 kbps · 2.007 kbps en total
       Duración       2:10:00
       ────────────────────────────────────────
       Audio 1        Español · AC-3 5.1 · 640 kbps · 48 kHz
       Subtítulos 1   Español · Forzados · SRT

Qué dice cada fila (lo común con varios vídeos, «Varios», «No disponible», «Ninguno»), en
'video_values.py'; aquí solo se escriben. Los vídeos de la biblioteca Imagen no la llevan:
su códec y sus fotogramas están en «Metadatos», vista «EXIF».

Los valores NO están en el resumen de la selección: la sección los pide con 'data_request'
('core/catalog/video_stats.fetch_video_stats', en segundo plano) y los escribe en
'show_data'. Mientras llegan, se ven los anteriores (sin parpadeo).

La insignia de «Resolución» (VID 3.6) es la clase de resolución de los vídeos (4K, FHD, HD
o SD), pegada al borde derecho de la fila, con el aspecto de la extensión de «Selección»
y, como ella, en una caja de la fila entera (no en la columna de los iconos, que
ensancharía); con varios vídeos, solo si todos son de la misma clase.

Las filas de arriba son siempre las mismas; las de las pistas, las que haya (las que
sobran de un vídeo anterior se ocultan y se reutilizan), en la misma rejilla, debajo de
la raya. Una línea que no cabe se recorta
por el final y su texto emergente la lleva entera, delante del suyo (p. ej. «Pista
predeterminada»).

1.1.1 Las pistas, en la misma rejilla que lo demás, detrás de la raya: debajo de ella, los
      mismos 6 px que en las demás secciones ('ROW_SPACING'); en otra rejilla quedaban solo
      los 2 de su margen inferior (visto por el autor el 09/12/2026).
1.1.0 La fila «Resolución», con la insignia de su clase (VID 3.6); el tamaño deja la fila
      «Vídeo».
1.0.0 Primera versión (09/12/2026; docs/MOD_VIDEO.md, paso VID 3.1a).

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.inspector.video_section
"""

__version__ = "1.1.1"
__all__ = ["VideoSection"]

# Librerías estándar
from collections.abc import Callable, Sequence
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

# Módulos del proyecto
from core.catalog.libraries import Library
from core.catalog.selection_summary import SelectionSummary
from core.catalog.video_stats import VideoStats, fetch_video_stats
from ui_helpers.inspector.base_section import (
    COLUMN_SPACING,
    EDITOR_TEXT_INSET,
    InfoGrid,
    InfoRow,
    InspectorSection,
    set_secondary_text,
)
from ui_helpers.inspector.video_values import (
    RowText,
    resolution_badge,
    technical_rows,
    track_rows,
)
from ui_helpers.widgets.elided_label import ElidedLabel

# Las filas de los datos del vídeo, en su orden: (clave de 'technical_rows', etiqueta)
_TECHNICAL_ROWS: tuple[tuple[str, str], ...] = (
    ("container", "Contenedor"),
    ("video", "Vídeo"),
    ("resolution", "Resolución"),
    ("color", "Color"),
    ("bitrate", "Tasa de bits"),
    ("duration", "Duración"),
)


class VideoSection(InspectorSection):
    """Sección «Vídeo» (ver el docstring del módulo)."""

    title = "Vídeo"
    key = "video"
    libraries = (Library.VIDEO.value,)  # solo si todo lo seleccionado es de Vídeos

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._grid = InfoGrid(self)
        layout.addWidget(self._grid)
        # La insignia de la clase de resolución: oculta hasta que haya una clase que enseñar
        self._badge = QLabel(self._grid)
        self._badge.setObjectName("lbl_inspector_resolution")
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._badge.hide()
        self._rows: dict[str, InfoRow] = {
            key: self._add_badge_row(label) if key == "resolution" else self._grid.add_row(label)
            for key, label in _TECHNICAL_ROWS
        }
        for row in self._rows.values():
            row.value.set_full_text_first()  # recortada, la línea entera en el emergente
        self._grid.add_separator()

        # Las pistas, en la misma rejilla, detrás de la raya (así la separan de ella los
        # mismos 6 px que en las demás secciones; en otra rejilla solo quedaban los 2 de su
        # margen inferior): sus filas se crean cuando hacen falta, al final, y se reutilizan
        # (las que sobran, ocultas: la rejilla no les deja sitio)
        self._track_rows: list[InfoRow] = []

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
        """Los datos técnicos, juntos, de los vídeos seleccionados."""
        if not ids:
            return None
        return fetch_video_stats, (list(ids),)

    def show_data(self, result: Any) -> None:
        """Escribe las filas con los datos que llegan (un 'VideoStats')."""
        stats = result if isinstance(result, VideoStats) else VideoStats()
        for key, text in technical_rows(stats).items():
            self._show(self._rows[key], text)
        badge = resolution_badge(stats)
        self._badge.setText(badge.text if badge is not None else "")
        self._badge.setToolTip(badge.tooltip if badge is not None else "")
        self._badge.setVisible(badge is not None)

        tracks = track_rows(stats)
        while len(self._track_rows) < len(tracks):
            row = self._grid.add_row("")
            row.value.set_full_text_first()
            self._track_rows.append(row)
        for index, row in enumerate(self._track_rows):
            if index < len(tracks):
                label, text = tracks[index]
                row.key.setText(label)
                self._show(row, text)
                row.set_visible(True)
            else:
                row.set_visible(False)

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _add_badge_row(self, label: str) -> InfoRow:
        """La fila «Resolución»: el valor y, pegada al borde derecho, la insignia.

        Van juntos en una caja que llega al borde derecho, como la extensión en la cabecera
        de «Selección»: en la columna de los iconos, la insignia (más ancha que un icono) la
        ensancharía y recortaría antes las demás filas de la rejilla («Tasa de bits»). El
        texto empieza donde el de las demás filas ('EDITOR_TEXT_INSET').
        """
        box = QWidget()
        box_layout = QHBoxLayout(box)
        box_layout.setContentsMargins(EDITOR_TEXT_INSET, 0, 0, 0)
        box_layout.setSpacing(COLUMN_SPACING)
        value = ElidedLabel(box)
        box_layout.addWidget(value, 1)
        box_layout.addWidget(self._badge, 0, Qt.AlignmentFlag.AlignVCenter)
        key = self._grid.add_editor_row(label, box)  # la caja pasa a ser hija de la rejilla
        return InfoRow(key, value, self._badge)

    @staticmethod
    def _show(row: InfoRow, text: RowText) -> None:
        """Escribe una fila: su texto, su emergente y, si toca, en gris."""
        row.value.set_full_text(text.text, text.tooltip)
        set_secondary_text(row.value, text.secondary)


if __name__ == "__main__":
    # Autoprueba sin ventana. Ejecutar desde la raíz del proyecto:
    #   python -m ui_helpers.inspector.video_section
    import os
    import sqlite3
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtWidgets import QApplication

    from core.catalog.catalog_schema import apply_migrations, configure_connection

    app = QApplication.instance() or QApplication(sys.argv)

    # Un catálogo en memoria con dos películas de la muestra del autor
    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', '/v')")
    for media_id, (width, height, duration, bits, tracks) in {
        1: (1916, 800, 8589.957, 10, [("audio", 1, "es", "ac3", 6, 640000, 0, 1),
                                      ("subtitle", 1, "es", "subrip", None, None, 1, 1),
                                      ("subtitle", 2, "es", "subrip", None, None, 0, 0)]),
        2: (1920, 818, 7800.472, 8, [("audio", 1, "es", "ac3", 6, 448000, 0, 1)]),
    }.items():  # fmt: skip
        db.execute(
            """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                   title, file_extension, media_type, mime_type, file_size, file_mtime_ns,
                   width, height, duration)
               VALUES (?, 1, ?, ?, ?, 'mkv', 'video', 'video/x-matroska', 1, 1, ?, ?, ?)""",
            (media_id, f"v{media_id}", f"v{media_id}.mkv", f"v{media_id}", width, height, duration),
        )
        db.execute(
            """INSERT INTO video_details(media_id, container, video_codec, frame_rate, bit_depth)
               VALUES (?, 'matroska', 'hevc', 23.976, ?)""",
            (media_id, bits),
        )
        for kind, position, language, codec, channels, bitrate, forced, default in tracks:
            db.execute(
                """INSERT INTO video_tracks(media_id, kind, position, language, codec,
                       channels, bitrate, is_forced, is_default)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (media_id, kind, position, language, codec, channels, bitrate, forced, default),
            )

    section = VideoSection()

    def shown(ids: list[int]) -> dict[str, str]:
        """Pide y escribe los datos, como el controlador; devuelve las filas a la vista."""
        function, arguments = section.data_request(None, ids)  # type: ignore[arg-type]
        section.show_data(function(db, *arguments))
        rows = {label: section._rows[key].value._full_text for key, label in _TECHNICAL_ROWS}
        # La insignia, con su emergente (sin ella, nada); 'isHidden': sin mostrar la sección
        badge = section._badge
        rows["insignia"] = "" if badge.isHidden() else f"{badge.text()} ({badge.toolTip()})"
        for row in section._track_rows:
            if not row.key.isHidden():
                rows[row.key.text()] = row.value._full_text
        return rows

    # --- Una película: sus datos y sus tres pistas
    one = shown([1])
    assert one["Contenedor"] == "Matroska (MKV)" and one["Color"] == "10 bits · SDR"
    assert one["Vídeo"] == "HEVC (H.265) · 23,976 fps" and one["Resolución"] == "1916 × 800"
    assert one["insignia"] == "FHD (Full HD (1080p))", one["insignia"]
    assert one["Audio 1"] == "Español · AC-3 5.1 · 640 kbps" and one["Subtítulos 1"] == "Español · Forzados · SRT"
    assert one["Subtítulos 2"] == "Español · SRT" and len(section._track_rows) == 3

    # --- Las dos: lo común (los bits difieren; las dos son SDR); la segunda pista de
    # subtítulos, «Varios»; la duración, sumada
    both = shown([1, 2])
    assert both["Color"] == "SDR" and both["Duración"] == "4:33:10"
    # Tamaños distintos de la misma clase: «Varios» y la insignia
    assert both["Resolución"] == "Varios"
    assert both["insignia"] == "FHD (Los 2 vídeos son Full HD (1080p))", both["insignia"]
    assert both["Audio 1"] == "Español · AC-3 5.1" and both["Subtítulos 2"] == "Varios"

    # --- La otra sola: sobra una fila de pista (se oculta, no se borra)
    other = shown([2])
    assert other["Subtítulos"] == "Ninguno" and "Subtítulos 2" not in other
    assert len(section._track_rows) == 3 and section._track_rows[2].key.isHidden()

    # --- Sin datos (un 'id' que no es un vídeo): todo en blanco, sin pistas
    nothing = shown([999])
    assert nothing["Contenedor"] == "" and nothing["insignia"] == ""
    assert len(nothing) == len(_TECHNICAL_ROWS) + 1

    # --- Una línea que no cabe: el emergente la lleva entera, delante del suyo. Sin mostrar
    # la sección no llega el aviso de cambio de tamaño: se vuelve a escribir tras cambiarlo
    label = section._track_rows[0].value
    label.resize(60, label.height())
    shown([1])
    tooltip = label.toolTip()
    assert tooltip == "Español · AC-3 5.1 · 640 kbps\nPista predeterminada", tooltip
    label.resize(2000, label.height())
    shown([1])
    assert label.toolTip() == "Pista predeterminada"  # cabe: solo el suyo

    # Las etiquetas posibles, para el ancho de la columna
    assert "Tasa de bits" in section.possible_key_labels()
    section.deleteLater()
    db.close()
    print("Autoprueba finalizada correctamente.")
