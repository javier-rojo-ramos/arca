"""Sección «Carátula» del inspector: la carátula de las canciones seleccionadas.

Aparece cuando hay algo seleccionado y TODO es de la biblioteca Música (en cualquier
módulo: en Audio y también en el Catálogo), como «Audio», y de partida detrás de ella. La
forma, la acordada con el autor el 25/11/2026 tras ver una muestra y el 26/11/2026
(docs/MOD_MUSICA.md §6):

    ▼ CARÁTULA                                   +   <- añadir, extraer, copiar...
       ┌──────────────────────────────┐
       │                              │
       │  la imagen, a todo el ancho  │
       │                              │
       └──────────────────────────────┘
       Tipo                Portada
       Imagen              JPEG · 600 × 600 · 117 KB

La imagen ('ui_helpers/widgets/cover_image.py': un cuadrado, con las pequeñas ampliadas
y una raya fina alrededor) sale de la caché de miniaturas, NUNCA del archivo: la de 1200
px, con un 'FullImageLoader' propio y la caché que da el panel ('bind_thumbnails'). Si
se regenera ('thumbnails_changed'), se vuelve a leer. Mientras llega, se ve la anterior
(sin parpadeo); si la canción aún no tiene miniatura, el marcador, y la carátula llega
sola al generarse.

Con VARIAS canciones, cada fila con su regla (las de «Audio»; 'core/catalog/cover_stats'):
«Tipo», el común o «Varios»; «Imagen», la de todas si es la misma (un álbum) o «Varios»,
con «2 carátulas distintas» al pasar el ratón. La imagen, solo si es la misma en todas;
si no, el marcador. Si ninguna tiene carátula, el marcador y «Sin carátula» en gris. Si
un archivo trae más de una imagen, «Tipo» lo dice al pasar el ratón: se enseña la que
hace de carátula.

CAMBIARLA (MUS 9.3b; acordado con el autor el 29/11/2026, docs/MOD_MUSICA.md §6): un «+»
en la cabecera (como el de otras secciones) con su menú, y el mismo menú con el botón
derecho sobre la carátula (como Mp3tag): «Añadir carátula…» (una imagen, con la ventana de
elegir archivo), «Pegar carátula» (la del portapapeles: una imagen o un archivo de imagen
copiado; en gris si no hay ninguna) y, aparte, «Borrar carátula» (en gris si ninguna la
tiene). Soltar una imagen sobre la carátula (un archivo de imagen, o una imagen de un
navegador) es como «Añadir». Todo, en gris si alguna de las canciones no se puede escribir
(el porqué, al pasar el ratón: 'CoverStats.problem'). La sección no cambia nada: pide el
cambio con 'cover_requested' (un 'CoverRequest', para las canciones que enseña), que
atiende 'controllers/cover_actions.py' (los avisos y el trabajo «Cambiando la carátula»).
La imagen va sin preparar (su archivo o sus bytes: 'image_sources'); la prepara el trabajo.
El tipo será un desplegable cuando se pueda cambiar.

COPIARLA Y EXTRAERLA (MUS 9.4): en el mismo menú, «Extraer carátula…» (a un archivo; se
propone la carpeta de la canción y «folder.jpg») y «Copiar carátula» (al portapapeles). Las
dos, solo si se ve una carátula (la de una canción, o la misma en todas); si no, en gris,
con el porqué. La sección tampoco lo hace: lo pide con 'cover_export_requested' (un
'CoverExport', de la canción que enseña), que atiende también 'cover_actions.py' (lee la
carátula del archivo, tal cual). El menú, en el orden de Mp3tag: Añadir carátula… ·
Extraer carátula… │ Copiar carátula · Pegar carátula │ Borrar carátula.

Los valores NO están en el resumen de la selección: la sección los pide con
'data_request' ('fetch_cover_stats', en segundo plano) y los escribe en 'show_data'.

1.2.1 «1 canción» / «3 canciones», con 'formatting.format_songs' (la misma de los avisos
      de las carátulas). Nada cambia (AUD 6.3).
1.2.0 Copiarla y extraerla (MUS 9.4): «Extraer carátula…» y «Copiar carátula» en el
      menú; 'cover_export_requested'.
1.1.0 Cambiarla (MUS 9.3b): el «+» de la cabecera y el mismo menú con el botón
      derecho («Añadir», «Pegar», «Borrar»), soltar una imagen; 'cover_requested'.
1.0.0 Primera versión (26/11/2026; docs/MOD_MUSICA.md, paso MUS 9.1).

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.inspector.cover_section
"""

__version__ = "1.2.1"
__all__ = ["NO_COVER_TEXT", "CoverExport", "CoverRequest", "CoverSection"]

# Librerías estándar
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtCore import QEvent, QObject, QPoint, Qt, Signal
from qtpy.QtGui import QDragEnterEvent, QDropEvent, QImage
from qtpy.QtWidgets import QMenu, QToolButton, QVBoxLayout, QWidget

# Módulos del proyecto
from core.audio.picture_types import picture_type_label
from core.catalog.cover_stats import CoverStats, fetch_cover_stats
from core.catalog.libraries import Library
from core.catalog.media_types import MediaType
from core.catalog.selection_metadata import EMPTY, MIXED, VALUE
from core.catalog.selection_summary import SelectionSummary
from core.thumbnails.sizes import ThumbnailSize
from ui_helpers.helpers.header_buttons import style_add_button
from ui_helpers.helpers.image_sources import (
    IMAGE_FILE_FILTER,
    clipboard_image,
    image_from_mime,
)
from ui_helpers.helpers.ui_file_dialogs import select_file
from ui_helpers.inspector.base_section import (
    InfoGrid,
    InspectorSection,
    ThumbnailCacheProvider,
    set_secondary_text,
)
from ui_helpers.inspector.formatting import format_count, format_cover_image, format_songs
from ui_helpers.inspector.metadata_fields import MIXED_TEXT
from ui_helpers.models.full_image_loader import FullImageLoader
from ui_helpers.widgets.cover_image import CoverImage

# La fila «Imagen» cuando ninguna canción tiene carátula
NO_COVER_TEXT = "Sin carátula"

# El menú (los nombres, los de Mp3tag; MUS 9.3b y 9.4)
_ADD_TEXT = "Añadir carátula…"
_EXTRACT_TEXT = "Extraer carátula…"
_COPY_TEXT = "Copiar carátula"
_PASTE_TEXT = "Pegar carátula"
_REMOVE_TEXT = "Borrar carátula"
_BUTTON_TIP = "Añadir, extraer, copiar, pegar o borrar la carátula"
_NO_CLIPBOARD_TIP = "El portapapeles no tiene una imagen"
_NO_COVER_TIP = "No tiene carátula"
_NOT_SAME_TIP = "Las canciones no tienen la misma carátula"

# El tamaño de la caché que se lee: la de 1200 px, nítida con el panel a su ancho de siempre
# también con la pantalla escalada (la de 480 se quedaría corta a partir del 150 %)
_WANTED = ThumbnailSize.PREVIEW
_AUDIO = MediaType.AUDIO.value


@dataclass(frozen=True, slots=True)
class CoverRequest:
    """Lo que pide la sección: cambiar o borrar la carátula de las canciones que enseña.

    Attributes:
        media_ids: Las canciones.
        image: La imagen nueva, sin preparar (su archivo o sus bytes); None para borrarla.
        with_cover: Cuántas tienen carátula (para el aviso).
        title: El título de la canción, si es una sola (para el aviso).
    """

    media_ids: tuple[int, ...]
    image: Path | bytes | None
    with_cover: int
    title: str


@dataclass(frozen=True, slots=True)
class CoverExport:
    """Lo que pide la sección: copiar o extraer la carátula que enseña.

    Attributes:
        media_id: La canción de la que se lee (la que se enseña).
        to_file: True para extraerla a un archivo; False para copiarla.
    """

    media_id: int
    to_file: bool


class CoverSection(InspectorSection):
    """Sección «Carátula» (ver el docstring del módulo).

    Signals:
        cover_requested(object): cambiar o borrar la carátula (un 'CoverRequest').
        cover_export_requested(object): copiarla o extraerla (un 'CoverExport').
    """

    title = "Carátula"
    key = "cover"
    libraries = (Library.AUDIO.value,)  # solo si todo lo seleccionado es de Música

    cover_requested = Signal(object)
    cover_export_requested = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._grid = InfoGrid(self)
        layout.addWidget(self._grid)

        # La imagen, a todo el ancho de las filas (con su mismo margen a los dos lados)
        self._cover = CoverImage(self._grid, media_type=_AUDIO)
        self._grid.add_widget_row(self._cover)
        self._type = self._grid.add_row("Tipo")
        self._image = self._grid.add_row("Imagen")

        self._loader: FullImageLoader | None = None  # hasta 'bind_thumbnails'
        self._shown_id: int | None = None  # la canción cuya carátula se quiere ver

        # Cambiarla (MUS 9.3b): las canciones que se enseñan y lo que se sabe de ellas
        self._ids: tuple[int, ...] = ()
        self._pending_ids: tuple[int, ...] = ()  # los de la última petición de datos
        self._stats = CoverStats()
        self._drop_image: Path | bytes | None = None  # lo que se está arrastrando encima
        # El menú: el del «+» y el del botón derecho sobre la carátula
        self._menu = QMenu(self)
        self._menu.setToolTipsVisible(True)  # el porqué de lo que sale en gris
        self._add_action = self._menu.addAction(_ADD_TEXT, self._choose_image)
        self._extract_action = self._menu.addAction(_EXTRACT_TEXT, self._extract_cover)
        self._menu.addSeparator()
        self._copy_action = self._menu.addAction(_COPY_TEXT, self._copy_cover)
        self._paste_action = self._menu.addAction(_PASTE_TEXT, self._paste_image)
        self._menu.addSeparator()
        self._remove_action = self._menu.addAction(_REMOVE_TEXT, self._remove_cover)
        self._menu.aboutToShow.connect(self._update_actions)
        self._add_button = QToolButton(self)  # va a la cabecera ('header_widget')
        self._add_button.setObjectName("btn_inspector_cover_add")  # aspecto: ui_theme.py
        style_add_button(self._add_button)
        self._add_button.setToolTip(_BUTTON_TIP)
        self._add_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._add_button.setMenu(self._menu)
        self._cover.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._cover.customContextMenuRequested.connect(self._show_menu)
        # Soltar una imagen sobre la carátula
        self._cover.setAcceptDrops(True)
        self._cover.installEventFilter(self)

    # -------------------------------------------------------------------------
    # InspectorSection
    # -------------------------------------------------------------------------

    def applies_to(self, summary: SelectionSummary) -> bool:
        """Solo con selección (que todo sea de Música lo comprueba 'fits')."""
        return summary.scope == "selection" and not summary.is_empty

    def show_summary(self, summary: SelectionSummary) -> None:
        """Nada que hacer con el resumen: los valores llegan con 'show_data'."""

    def data_request(
        self, summary: SelectionSummary, ids: Sequence[int]
    ) -> tuple[Callable[..., Any], tuple[Any, ...]] | None:
        """La carátula, junta, de las canciones seleccionadas."""
        if not ids:
            return None
        self._pending_ids = tuple(ids)
        return fetch_cover_stats, (list(ids),)

    def show_data(self, result: Any) -> None:
        """Escribe las filas y pide la imagen (un 'CoverStats')."""
        stats = result if isinstance(result, CoverStats) else CoverStats()
        self._ids = self._pending_ids
        self._stats = stats
        self._show_type(stats)
        self._show_image_row(stats)
        self._shown_id = stats.shown_id
        self._show_cover()

    def header_widget(self) -> QWidget | None:
        """El «+» de la cabecera, con el menú de cambiar la carátula."""
        return self._add_button

    def bind_thumbnails(self, provider: ThumbnailCacheProvider) -> None:
        """La caché del catálogo abierto: de ella se lee la imagen."""
        if self._loader is not None:
            self._loader.shutdown()
            self._loader.deleteLater()
        self._loader = FullImageLoader(provider, self, wanted=_WANTED)
        self._loader.loaded.connect(self._on_loaded)

    def thumbnails_changed(self, media_ids: Sequence[int] | None) -> None:
        """Se han regenerado esas miniaturas (None: se vuelven a buscar las que faltaban)."""
        if self._loader is None:
            return
        if media_ids is None:
            self._loader.forget_missing()
            if not self._cover.has_image():
                self._show_cover()  # quizá ya se ha generado
        else:
            self._loader.forget(media_ids)
            if self._shown_id is not None and self._shown_id in media_ids:
                self._show_cover()

    def shutdown(self) -> None:
        """Para la lectura de la imagen (al cerrar la aplicación)."""
        if self._loader is not None:
            self._loader.shutdown()

    # -------------------------------------------------------------------------
    # Qt
    # -------------------------------------------------------------------------

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Soltar una imagen sobre la carátula: como «Añadir carátula…»."""
        if watched is self._cover:
            kind = event.type()
            if kind == QEvent.Type.DragEnter and isinstance(event, QDragEnterEvent):
                # Lo que se arrastra se mira una vez, al entrar (abrir un archivo cuesta)
                self._drop_image = image_from_mime(event.mimeData()) if self._can_change() else None
                if self._drop_image is not None:
                    event.acceptProposedAction()
                    return True
            elif kind == QEvent.Type.DragMove and self._drop_image is not None:
                event.acceptProposedAction()
                return True
            elif kind == QEvent.Type.DragLeave:
                self._drop_image = None
            elif kind == QEvent.Type.Drop and isinstance(event, QDropEvent):
                image, self._drop_image = self._drop_image, None
                if image is not None:
                    event.acceptProposedAction()
                    self._request(image)
                    return True
        return super().eventFilter(watched, event)

    # -------------------------------------------------------------------------
    # Cambiarla
    # -------------------------------------------------------------------------

    def _can_change(self) -> bool:
        """True si se puede cambiar la carátula de lo que se enseña."""
        return bool(self._ids) and self._stats.problem is None

    def _update_actions(self) -> None:
        """Qué se puede del menú, justo antes de abrirlo (el portapapeles cambia)."""
        can_change = self._can_change()
        blocked = "" if can_change else f"No se puede cambiar: {self._stats.problem or ''}"
        has_clipboard = can_change and clipboard_image() is not None
        has_cover = can_change and self._stats.with_cover > 0
        self._add_action.setEnabled(can_change)
        self._add_action.setToolTip(blocked)
        self._paste_action.setEnabled(has_clipboard)
        self._paste_action.setToolTip(blocked or ("" if has_clipboard else _NO_CLIPBOARD_TIP))
        self._remove_action.setEnabled(has_cover)
        self._remove_action.setToolTip(blocked or ("" if has_cover else _NO_COVER_TIP))
        # Copiar y extraer solo leen: no dependen de poder escribir, sino de que se vea una
        # carátula (la de una canción, o la misma en todas)
        shown = self._stats.shown_id is not None
        export_tip = ""
        if not shown:
            export_tip = _NO_COVER_TIP if self._stats.with_cover == 0 else _NOT_SAME_TIP
        for action in (self._extract_action, self._copy_action):
            action.setEnabled(shown)
            action.setToolTip(export_tip)

    def _show_menu(self, position: QPoint) -> None:
        """El menú con el botón derecho sobre la carátula."""
        if self._ids:
            self._menu.popup(self._cover.mapToGlobal(position))

    def _choose_image(self) -> None:
        """«Añadir carátula…»: la imagen, con la ventana de elegir archivo."""
        path = select_file(self, _ADD_TEXT.rstrip("…"), IMAGE_FILE_FILTER, force_dialog=True)
        if path:
            self._request(Path(path))

    def _paste_image(self) -> None:
        """«Pegar carátula»: la del portapapeles."""
        image = clipboard_image()
        if image is not None:
            self._request(image)

    def _remove_cover(self) -> None:
        """«Borrar carátula»."""
        self._request(None)

    def _extract_cover(self) -> None:
        """«Extraer carátula…»: a un archivo."""
        self._export(to_file=True)

    def _copy_cover(self) -> None:
        """«Copiar carátula»: al portapapeles."""
        self._export(to_file=False)

    def _export(self, *, to_file: bool) -> None:
        """Pide copiar o extraer la carátula que se enseña (ver el docstring del módulo)."""
        if self._stats.shown_id is not None:
            self.cover_export_requested.emit(CoverExport(self._stats.shown_id, to_file))

    def _request(self, image: Path | bytes | None) -> None:
        """Pide el cambio para las canciones que se enseñan (ver el docstring del módulo)."""
        if not self._can_change():
            return
        stats = self._stats
        self.cover_requested.emit(CoverRequest(self._ids, image, stats.with_cover, stats.title))

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _show_type(self, stats: CoverStats) -> None:
        """«Tipo»: el común o «Varios»; si un archivo trae varias imágenes, se avisa."""
        value = stats.cover_type
        mixed = value.state == MIXED
        text = ""
        if mixed:
            text = MIXED_TEXT
        elif value.state == VALUE and value.value:
            text = picture_type_label(str(value.value[0]))
        tooltip = ""
        if stats.most_pictures > 1:
            if stats.count == 1:
                tooltip = (
                    f"El archivo trae {stats.most_pictures} imágenes: esta es la que hace de "
                    "carátula"
                )
            else:
                tooltip = (
                    "Alguna canción trae varias imágenes: de cada una, la que hace de carátula"
                )
        self._type.value.set_full_text(text, tooltip)
        set_secondary_text(self._type.value, mixed)

    def _show_image_row(self, stats: CoverStats) -> None:
        """«Imagen»: formato, tamaño y peso de la común; «Varios» (con el porqué al pasar
        el ratón) o «Sin carátula»."""
        value = stats.image
        tooltip = ""
        secondary = True
        if value.state == VALUE and value.value:
            text = format_cover_image(*value.value)
            secondary = False
        elif value.state == MIXED:
            text = MIXED_TEXT
            reasons = []
            if stats.covers > 1:
                reasons.append(f"{format_count(stats.covers)} carátulas distintas")
            missing = stats.count - stats.with_cover
            if missing:
                reasons.append(f"{format_songs(missing)} sin carátula")
            tooltip = " y ".join(reasons)  # «2 carátulas distintas y 1 canción sin carátula»
        elif value.state == EMPTY and stats.count:
            text = NO_COVER_TEXT
        else:
            text = ""
        self._image.value.set_full_text(text, tooltip)
        set_secondary_text(self._image.value, secondary)

    def _show_cover(self) -> None:
        """La imagen de la canción que toca (o el marcador). Si hay que leerla, llega por
        'loaded' y, mientras, se queda la anterior."""
        if self._shown_id is None or self._loader is None:
            self._cover.set_image(None)
            return
        image = self._loader.image(_AUDIO, self._shown_id)
        if image is not None:
            self._cover.set_image(image)  # una nula (sin miniatura todavía): el marcador

    def _on_loaded(self, media_id: int, image: QImage) -> None:
        """Ha llegado una imagen de la caché: se pone si es la que se quiere ver."""
        if media_id == self._shown_id:
            self._cover.set_image(image)


if __name__ == "__main__":
    # Autoprueba sin ventana (plataforma 'offscreen' de Qt; su portapapeles es propio, no el
    # del sistema). Ejecutar desde la raíz del proyecto:
    #     python -m ui_helpers.inspector.cover_section
    import os
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import QMimeData, QPointF
    from qtpy.QtGui import QColor, QGuiApplication
    from qtpy.QtWidgets import QApplication

    from core.catalog.selection_metadata import FieldValue

    app = QApplication.instance() or QApplication(sys.argv)
    section = CoverSection()
    requests: list[CoverRequest] = []
    section.cover_requested.connect(requests.append)
    exports: list[CoverExport] = []
    section.cover_export_requested.connect(exports.append)
    picture = QImage(20, 20, QImage.Format.Format_RGB32)
    picture.fill(QColor(10, 120, 200))
    clipboard = QGuiApplication.clipboard()

    # 1. El «+» de la cabecera, con su menú (el mismo del botón derecho)
    button = section.header_widget()
    assert isinstance(button, QToolButton) and button.menu() is section._menu
    texts = [action.text() for action in section._menu.actions() if not action.isSeparator()]
    assert texts == [_ADD_TEXT, _EXTRACT_TEXT, _COPY_TEXT, _PASTE_TEXT, _REMOVE_TEXT], texts

    # 2. Una canción con carátula: todo se puede (pegar, solo con una imagen copiada)
    section.data_request(None, [5])  # type: ignore[arg-type]  # el resumen no se usa
    section.show_data(CoverStats(count=1, with_cover=1, title="Vino Tinto"))
    clipboard.clear()
    section._update_actions()
    assert section._add_action.isEnabled() and section._remove_action.isEnabled()
    assert not section._paste_action.isEnabled()
    assert section._paste_action.toolTip() == _NO_CLIPBOARD_TIP
    clipboard.setImage(picture)
    section._update_actions()
    assert section._paste_action.isEnabled()
    section._paste_image()
    pasted = requests[-1]
    assert (pasted.media_ids, pasted.with_cover, pasted.title) == ((5,), 1, "Vino Tinto")
    assert isinstance(pasted.image, bytes) and pasted.image.startswith(b"\x89PNG")
    section._remove_cover()
    assert requests[-1].image is None
    print("1-2. El «+», el menú y las peticiones de pegar y borrar")

    # 3. Sin carátula: «Borrar», en gris; con una que no se puede escribir, todo en gris
    section.data_request(None, [5, 6])  # type: ignore[arg-type]
    section.show_data(CoverStats(count=2, with_cover=0))
    section._update_actions()
    assert not section._remove_action.isEnabled() and section._add_action.isEnabled()
    assert section._remove_action.toolTip() == _NO_COVER_TIP
    section.data_request(None, [7])  # type: ignore[arg-type]
    section.show_data(CoverStats(count=1, problem="no se escribe la carátula de los WAV"))
    section._update_actions()
    assert not any(a.isEnabled() for a in (section._add_action, section._paste_action,
                                            section._remove_action))  # fmt: skip
    assert section._add_action.toolTip() == (
        "No se puede cambiar: no se escribe la carátula de los WAV"
    )
    count = len(requests)
    section._remove_cover()
    assert len(requests) == count  # no se pide nada
    print("3. En gris: sin carátula o sin poder escribirla, con el porqué")

    # 4. Soltar una imagen sobre la carátula: como «Añadir»; lo que no es una imagen, no
    section.data_request(None, [8])  # type: ignore[arg-type]
    section.show_data(CoverStats(count=1, with_cover=1, title="Otra"))
    mime = QMimeData()
    mime.setImageData(picture)
    point = QPointF(5, 5)
    enter = QDragEnterEvent(point.toPoint(), Qt.DropAction.CopyAction, mime,
                            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)  # fmt: skip
    assert section.eventFilter(section._cover, enter) and enter.isAccepted()
    drop = QDropEvent(point, Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton,
                      Qt.KeyboardModifier.NoModifier)  # fmt: skip
    assert section.eventFilter(section._cover, drop)
    assert requests[-1].media_ids == (8,) and isinstance(requests[-1].image, bytes)
    text = QMimeData()
    text.setText("hola")
    count = len(requests)
    enter = QDragEnterEvent(point.toPoint(), Qt.DropAction.CopyAction, text,
                            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)  # fmt: skip
    assert not section.eventFilter(section._cover, enter)
    drop = QDropEvent(point, Qt.DropAction.CopyAction, text, Qt.MouseButton.LeftButton,
                      Qt.KeyboardModifier.NoModifier)  # fmt: skip
    section.eventFilter(section._cover, drop)
    assert len(requests) == count
    print("4. Soltar una imagen: como «Añadir»; un texto, nada")

    # 5. Copiar y extraer: con una carátula a la vista (aunque no se pueda escribir), de la
    #    canción que se enseña; sin ella, en gris y con el porqué
    shown = FieldValue(VALUE, ("JPEG", 600, 600, 1000))
    section.data_request(None, [9, 10])  # type: ignore[arg-type]
    section.show_data(CoverStats(count=2, with_cover=2, covers=1, shown_id=10, image=shown,
                                 problem="no se escribe la carátula de los WAV"))  # fmt: skip
    section._update_actions()
    assert section._copy_action.isEnabled() and section._extract_action.isEnabled()
    assert not section._add_action.isEnabled()
    section._extract_cover()
    section._copy_cover()
    assert exports == [CoverExport(10, True), CoverExport(10, False)], exports
    section.data_request(None, [9, 11])  # type: ignore[arg-type]
    section.show_data(CoverStats(count=2, with_cover=2, covers=2, image=FieldValue(MIXED)))
    section._update_actions()
    assert not section._copy_action.isEnabled()
    assert section._extract_action.toolTip() == _NOT_SAME_TIP
    section.show_data(CoverStats(count=1, with_cover=0))
    section._update_actions()
    assert not section._extract_action.isEnabled()
    assert section._copy_action.toolTip() == _NO_COVER_TIP
    section._copy_cover()
    assert len(exports) == 2  # no se pide nada
    print("5. Copiar y extraer: de la que se enseña; sin carátula a la vista, en gris")

    clipboard.clear()
    section.deleteLater()
    app.processEvents()
    print("Autoprueba finalizada correctamente.")
