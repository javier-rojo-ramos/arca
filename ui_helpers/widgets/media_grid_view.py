"""Cuadrícula de tarjetas con una imagen de arrastre pequeña y semitransparente.

'QListView', en modo iconos, arrastra una imagen con TODAS las tarjetas seleccionadas a
tamaño real y con el cursor donde se pulsó: al llevarlas a la barra lateral tapan la
colección de destino y cuesta acertar. Esta vista solo cambia esa imagen (como Lightroom):

    ┌──┐
    │  │┐   <- miniatura de la tarjeta pulsada (~72 px), algo transparente, con borde
    └──┘┘   <- si hay varias, "pila" de tarjetas detrás y un contador en color de acento
       (12)

La imagen va ABAJO A LA DERECHA del cursor, separada unos píxeles, para que la punta del
cursor (lo que decide dónde se suelta) quede siempre a la vista.

Además, los clics en las zonas activas de una tarjeta (estrellas, marca, círculo de la
selección rápida) se atienden AQUÍ, antes de que Qt toque la selección, y se envían al
delegado ('ThumbnailsDelegate.handle_click'). Sin esto, al pulsar una estrella de una
tarjeta que forma parte de una selección múltiple, Qt dejaba seleccionada solo esa al
soltar el botón (así funciona la selección extendida de 'QListView' para poder arrastrar
varias). Ahora la selección se conserva y el valor se aplica a todas.

Los botones laterales del ratón («atrás» y «adelante») no seleccionan ni arrastran: se
ignoran y suben a quien contiene la vista, donde el 'CenterViewController' cambia de vista
con ellos (también en la tira del mapa, que es una 'MediaGridView').

Lo que se arrastra (los 'id' de las tarjetas) no cambia: lo sigue preparando el modelo
('MediaGridModel.mimeData'). Se promociona en el .ui: 'list_view_grid' es un
'MediaGridView' (cabecera 'ui_helpers/widgets/media_grid_view.h').

Cuadrícula vacía: «No hay archivos» en el centro, en gris (el mismo texto que la vista
individual). Solo cuando el modelo ha terminado de cargar sin nada ('rows_loaded(0)') o
se han quitado todas las tarjetas: no mientras carga ni sin catálogo (al vaciarse la lista
con 'modelReset' se esconde hasta que el modelo diga cuántas hay).

Sin «búsqueda al teclear» ('keyboardSearch'), como las barras ('SidebarTreeView'): las
letras son atajos o no hacen nada; no eligen otra tarjeta.

1.6.0 Sin «búsqueda al teclear»: una letra sin atajo elegía la siguiente tarjeta cuyo
      nombre empieza por ella y la cuadrícula se desplazaba hasta ella (lo vio el autor el
      10/12/2026: «G» en la cuadrícula, con «Google.psd» en la carpeta). Las flechas,
      Inicio, Fin y las páginas siguen funcionando.
1.5.1 El número de la insignia al arrastrar, con el tamaño de 'theme_fonts' (10 px, en
      SemiBold), en lugar del 85 % de la fuente normal: con la fuente en px,
      'pointSizeF()' es -1 (GEN 21.1).
1.5.0 Los botones laterales del ratón no seleccionan: se ignoran para que suban a quien
      contiene la vista (el controlador de las vistas los usa para cambiar de vista).
1.4.0 'set_drag_image(False)': arrastrar sin imagen (solo el cursor). La usa la tira de
      fotos del mapa: sobre el mapa, solo el círculo de dónde caen (el autor, 13/11/2026).
1.3.0 «No hay archivos» en la cuadrícula vacía (p. ej. al elegir una palabra clave sin
      fotos; lo pidió el autor el 12/11/2026).
1.2.0 Colores del tema: el borde de la imagen arrastrada ('CARD_COLORS.drag_border') y el
      número de la insignia, oscuro sobre el acento ('text_on_accent'; antes blanco, que
      sobre el ámbar no se leía).
"""

__version__ = "1.6.0"
__all__ = ["MediaGridView"]

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import QAbstractItemModel, QEvent, QPoint, QRectF, Qt
from qtpy.QtGui import (
    QColor,
    QDrag,
    QIcon,
    QImage,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
)
from qtpy.QtWidgets import QListView, QWidget

# Módulos del proyecto
from ui_helpers.helpers.theme_fonts import FONT_SIZES, ui_font
from ui_helpers.helpers.ui_theme import ACCENT_COLOR, CARD_COLORS, COLORS, GRID_BG
from ui_helpers.widgets.single_media_view import EMPTY_TEXT

# Lado máximo de la miniatura arrastrada (píxeles lógicos)
DRAG_THUMB_SIDE = 72
# Separación entre la punta del cursor y la imagen (abajo a la derecha)
DRAG_CURSOR_GAP = 14
# Opacidad de la imagen (1 = opaca): deja intuir lo que hay debajo
DRAG_OPACITY = 0.8
# Desplazamiento de cada tarjeta de la "pila" (cuando se arrastran varias)
DRAG_STACK_STEP = 4
# Tarjetas de la pila que se dibujan detrás como mucho
DRAG_STACK_MAX = 2
# Botones laterales del ratón («atrás» y «adelante»): la vista no los usa. Sin esto, Qt
# seleccionaría con ellos la tarjeta de debajo; ignorados, suben a quien contiene la vista
# (el controlador de las vistas cambia de vista con ellos: 'CenterViewController')
_SIDE_BUTTONS = (Qt.MouseButton.BackButton, Qt.MouseButton.ForwardButton)
_SIDE_BUTTONS_MASK = Qt.MouseButton.BackButton | Qt.MouseButton.ForwardButton


class MediaGridView(QListView):
    """'QListView' de la cuadrícula, con una imagen de arrastre propia."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # True desde que se pulsa en una zona activa hasta que se suelta el botón: los
        # eventos de ese clic (mover, soltar) no llegan a Qt (no seleccionan ni arrastran)
        self._swallowing_click = False
        # True si la lista cargada está vacía de verdad («No hay archivos»; ver el docstring)
        self._empty = False
        # Si al arrastrar se ve la imagen pequeña de las tarjetas (ver 'set_drag_image')
        self._drag_image = True

    def set_drag_image(self, enabled: bool) -> None:
        """Con False, se arrastra sin imagen (solo el cursor): la tira de fotos del mapa, para
        que nada tape el círculo que dice dónde caen las fotos."""
        self._drag_image = enabled

    # -------------------------------------------------------------------------
    # Cuadrícula vacía
    # -------------------------------------------------------------------------

    def setModel(self, model: QAbstractItemModel | None) -> None:  # nombre de Qt
        """Asigna el modelo y vigila cuándo queda vacío (para «No hay archivos»)."""
        super().setModel(model)
        self._empty = False
        if model is None:
            return
        model.modelReset.connect(self._on_model_reset)
        model.rowsRemoved.connect(self._on_rows_removed)
        rows_loaded = getattr(model, "rows_loaded", None)
        if rows_loaded is not None:
            rows_loaded.connect(self._on_rows_loaded)

    def _set_empty(self, empty: bool) -> None:
        if empty != self._empty:
            self._empty = empty
            self.viewport().update()

    def _on_model_reset(self) -> None:
        self._set_empty(False)  # cargando o sin catálogo: hasta que diga cuántas hay

    def _on_rows_loaded(self, count: int) -> None:
        self._set_empty(count == 0)

    def _on_rows_removed(self, *_args: object) -> None:
        model = self.model()
        self._set_empty(model is not None and model.rowCount() == 0)

    def paintEvent(self, event: QPaintEvent) -> None:  # nombre de Qt
        super().paintEvent(event)
        model = self.model()
        if self._empty and model is not None and model.rowCount() == 0:
            painter = QPainter(self.viewport())
            painter.setPen(QColor(COLORS.text_dim))
            painter.drawText(self.viewport().rect(), Qt.AlignmentFlag.AlignCenter, EMPTY_TEXT)
            painter.end()

    # -------------------------------------------------------------------------
    # Clics en las zonas activas de la tarjeta (estrellas, marca, círculo)
    # -------------------------------------------------------------------------

    def _active_zone_click(self, event: QMouseEvent) -> bool:
        """Envía al delegado un clic izquierdo en una zona activa de una tarjeta.

        Con Ctrl, Alt o Meta el clic se deja a Qt (Ctrl + clic = añadir o quitar de la
        selección). Mayús sí pasa: el delegado la usa en la marca (rechazar).

        Returns:
            True si era una zona activa (el clic ya está atendido).
        """
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        if event.modifiers() & (
            Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
        ):
            return False
        pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
        index = self.indexAt(pos)
        if not index.isValid():
            return False
        delegate = self.itemDelegateForIndex(index) if hasattr(self, "itemDelegateForIndex") else self.itemDelegate()
        if not hasattr(delegate, "handle_click"):
            return False
        rect = self.visualRect(index)
        if event.type() == QEvent.Type.MouseButtonDblClick:
            # Doble clic en una zona activa: el primer clic ya la cambió; no se repite
            # (ni se abre nada)
            return delegate.is_active_zone(rect, index, pos)
        return delegate.handle_click(pos, event.modifiers(), self.model(), rect, index, self)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # nombre de Qt
        if event.button() in _SIDE_BUTTONS:
            event.ignore()  # sube a quien contiene la vista (ver '_SIDE_BUTTONS')
            return
        if self._active_zone_click(event):
            self._swallowing_click = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # nombre de Qt
        if event.button() in _SIDE_BUTTONS:
            event.ignore()
            return
        if self._active_zone_click(event):
            self._swallowing_click = True
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # nombre de Qt
        buttons = event.buttons()
        if buttons != Qt.MouseButton.NoButton and not buttons & ~_SIDE_BUTTONS_MASK:
            # Solo con un botón lateral pulsado: Qt movería la selección como si se
            # arrastrara con el izquierdo
            event.ignore()
            return
        if self._swallowing_click and buttons != Qt.MouseButton.NoButton:
            event.accept()  # arrastrar desde una estrella no selecciona ni arrastra tarjetas
            return
        self._swallowing_click = False
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # nombre de Qt
        if event.button() in _SIDE_BUTTONS:
            event.ignore()
            return
        if self._swallowing_click:
            self._swallowing_click = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    # -------------------------------------------------------------------------
    # Teclado
    # -------------------------------------------------------------------------

    def keyboardSearch(self, search: str) -> None:  # nombre de Qt
        """Sin «búsqueda al teclear»: en Qt, una letra con el foco en la cuadrícula elige la
        siguiente tarjeta cuyo nombre empieza por ella. Aquí las letras sin atajo (la «G» ya
        en la cuadrícula, p. ej.) llegan a la vista y no deben mover la selección."""

    # -------------------------------------------------------------------------
    # Arrastre
    # -------------------------------------------------------------------------

    def startDrag(self, supported_actions: Qt.DropAction) -> None:  # nombre de Qt
        """Empieza a arrastrar las tarjetas seleccionadas, con una imagen pequeña.

        Hace lo mismo que 'QAbstractItemView.startDrag' (datos del modelo, solo copiar),
        salvo la imagen: en lugar de todas las tarjetas a tamaño real, una miniatura.
        """
        indexes = [
            index
            for index in self.selectedIndexes()
            if index.isValid() and (self.model().flags(index) & Qt.ItemFlag.ItemIsDragEnabled)
        ]
        if not indexes:
            return
        logger.debug(f"Arrastre de {len(indexes)} tarjeta(s) con imagen reducida.")
        mime = self.model().mimeData(indexes)
        if mime is None:
            return

        # La tarjeta "principal" es la que se pulsó (la actual), si forma parte de lo arrastrado
        current = self.currentIndex()
        main = current if current in indexes else indexes[0]

        drag = QDrag(self)
        drag.setMimeData(mime)
        if not self._drag_image:
            drag.exec(Qt.DropAction.CopyAction, Qt.DropAction.CopyAction)  # solo el cursor
            return
        pixmap = self._drag_pixmap(main.data(Qt.ItemDataRole.DecorationRole), len(indexes))
        drag.setPixmap(pixmap)
        # Punto de agarre en la esquina superior izquierda: la imagen (que empieza tras el
        # margen transparente) queda abajo a la derecha de la punta del cursor
        drag.setHotSpot(QPoint(0, 0))
        drag.exec(Qt.DropAction.CopyAction, Qt.DropAction.CopyAction)

    def _drag_pixmap(self, decoration: object, count: int) -> QPixmap:
        """Dibuja la imagen de arrastre.

        Args:
            decoration: Lo que da el modelo como imagen de la tarjeta (QPixmap, QImage,
                QIcon o None si aún no hay miniatura).
            count: Número de tarjetas arrastradas.

        Returns:
            Imagen con un margen transparente arriba a la izquierda (DRAG_CURSOR_GAP).
        """
        ratio = self.devicePixelRatioF()
        thumb = self._thumbnail_image(decoration, ratio)

        # Tamaño de la miniatura en píxeles lógicos (proporción del original, lado ≤ 72)
        if thumb is not None and not thumb.isNull():
            logical_w = thumb.width() / ratio
            logical_h = thumb.height() / ratio
            scale = min(DRAG_THUMB_SIDE / max(logical_w, 1), DRAG_THUMB_SIDE / max(logical_h, 1), 1.0)
            thumb_w, thumb_h = max(1.0, logical_w * scale), max(1.0, logical_h * scale)
        else:
            thumb_w = thumb_h = DRAG_THUMB_SIDE * 0.75  # cuadro gris si aún no hay miniatura

        stack = min(count - 1, DRAG_STACK_MAX)
        stack_offset = stack * DRAG_STACK_STEP
        badge_text = str(count) if count > 1 else ""
        badge_font = ui_font(FONT_SIZES.drag_badge, semibold=True)
        badge_h = 18 if badge_text else 0
        badge_w = max(badge_h, 10 + len(badge_text) * 8) if badge_text else 0

        # Lienzo: margen del cursor + miniatura + pila + mitad del contador que sobresale
        width = DRAG_CURSOR_GAP + thumb_w + stack_offset + badge_w / 2 + 2
        height = DRAG_CURSOR_GAP + thumb_h + stack_offset + badge_h / 2 + 2
        canvas = QPixmap(round(width * ratio), round(height * ratio))
        canvas.setDevicePixelRatio(ratio)  # se dibuja en píxeles lógicos, nítido en HiDPI
        canvas.fill(Qt.GlobalColor.transparent)

        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setOpacity(DRAG_OPACITY)
        border = QPen(QColor(CARD_COLORS.drag_border), 1)

        # Pila: tarjetas grises detrás (de la más lejana a la más cercana)
        for step in range(stack, 0, -1):
            offset = step * DRAG_STACK_STEP
            rect = QRectF(DRAG_CURSOR_GAP + offset, DRAG_CURSOR_GAP + offset, thumb_w, thumb_h)
            painter.setPen(border)
            painter.setBrush(QColor(GRID_BG).lighter(140))
            painter.drawRect(rect)

        # Miniatura principal (delante)
        main_rect = QRectF(DRAG_CURSOR_GAP, DRAG_CURSOR_GAP, thumb_w, thumb_h)
        if thumb is not None and not thumb.isNull():
            painter.drawImage(main_rect, thumb)
        else:
            painter.fillRect(main_rect, QColor(GRID_BG).lighter(170))
        painter.setPen(border)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(main_rect.adjusted(0.5, 0.5, -0.5, -0.5))

        # Contador (opaco, para que se lea bien) en la esquina inferior derecha
        if badge_text:
            painter.setOpacity(1.0)
            badge = QRectF(
                main_rect.right() + stack_offset - badge_w / 2,
                main_rect.bottom() + stack_offset - badge_h / 2,
                badge_w,
                badge_h,
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(ACCENT_COLOR))
            painter.drawRoundedRect(badge, badge_h / 2, badge_h / 2)
            painter.setPen(QColor(COLORS.text_on_accent))  # oscuro: el blanco no se lee
            painter.setFont(badge_font)
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, badge_text)

        painter.end()
        return canvas

    @staticmethod
    def _thumbnail_image(decoration: object, ratio: float) -> QImage | None:
        """Convierte la imagen de la tarjeta (QPixmap, QImage o QIcon) en un QImage."""
        if isinstance(decoration, QPixmap):
            return decoration.toImage()
        if isinstance(decoration, QImage):
            return decoration
        if isinstance(decoration, QIcon) and not decoration.isNull():
            side = round(DRAG_THUMB_SIDE * ratio)
            return decoration.pixmap(side, side).toImage()
        return None

