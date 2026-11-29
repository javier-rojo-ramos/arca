"""Caja editable con una lista: flecha, desplegable y sugerencias al escribir (MUS 7.4b).

    Género   Rock clásico               ▾     <- la flecha abre la lista entera
             ┌──────────────────────────┐
             │ Electronic               │     <- primero, los valores en uso
             │ Rock                     │
             │ ──────────────────────── │     <- una raya
             │ A capela                 │     <- después, los demás
             │ …                        │

'ChoiceValue' es un 'EditableValue' de una línea ('editable_row.py': Intro, Esc, salir de
la caja, «Varios» y los avisos, igual) con una lista de valores, que le da quien la usa
('set_choices'), como el texto:

    - LA FLECHA, la de Fusion (la de los desplegables), dentro de la caja, a la derecha y
      siempre a la vista: en el gris de las etiquetas en reposo y en el color del texto con
      el ratón encima o con la caja en uso (la variante elegida por el autor con capturas
      el 29/11/2026). Un clic en ella, ↓, Alt+↓ o F4 abren LA LISTA ENTERA: los valores en
      uso, una raya y los demás, con el actual elegido. Elegir uno sustituye el valor
      entero y lo aplica, como en un desplegable.
    - SUGERENCIAS AL ESCRIBIR: los valores que contienen lo escrito, sin distinguir
      mayúsculas ni acentos, primero los que empiezan por ello ('matching_choices'). Con
      varios valores en la caja («Rock; Pop»: 'separator'), las del que se está
      escribiendo, que es lo que se sustituye. Intro o un clic eligen y aplican; Tab elige
      y deja seguir escribiendo; Esc cierra la lista. Si lo único que se ofrecería es lo ya
      escrito, la lista no se abre.

Las dos son la lista emergente de un 'QCompleter' (la misma de las sugerencias de
«Palabras clave»), a la que se le dan los valores ya filtrados (modo 'Unfiltered': el
filtro de Qt no ignora los acentos). Lo que hace la caja con sus teclas mientras está
abierta, en 'editable_row._LineEditor'.

1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 7.4b): la caja «Género»
      de la sección «Audio».

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.inspector.choice_value
"""

__version__ = "1.0.0"
__all__ = ["ARROW_WIDTH", "SEPARATOR_GAP", "ChoiceValue", "matching_choices"]

# Librerías estándar
import time
from collections.abc import Iterable, Sequence

# Librerías de terceros (Qt)
from qtpy.QtCore import (
    QEvent,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    QPoint,
    QSize,
    QStringListModel,
    Qt,
    QTimer,
    Signal,
)
from qtpy.QtGui import QColor, QHideEvent, QMouseEvent, QPainter, QPaintEvent, QPalette
from qtpy.QtWidgets import (
    QAbstractItemView,
    QCompleter,
    QListView,
    QStyle,
    QStyledItemDelegate,
    QStyleOption,
    QStyleOptionViewItem,
    QWidget,
)

# Módulos del proyecto
from core.catalog.catalog_schema import fold_text
from ui_helpers.helpers.ui_theme import COLORS
from ui_helpers.inspector.editable_row import EditableValue

# Ancho de la zona de la flecha, dentro de la caja, a la derecha (px)
ARROW_WIDTH = 16
# Alto del hueco de la raya entre los valores en uso y los demás (px; la raya, en medio)
SEPARATOR_GAP = 9
# Margen de la raya a cada lado (px)
_SEPARATOR_INSET = 4
# Filas a la vista en la lista
_VISIBLE_ROWS = 12
# Un clic en la flecha que llega justo después de cerrarse la lista (la cierra ese mismo
# clic, fuera de ella) no la vuelve a abrir: la flecha abre y cierra, como un desplegable
_REOPEN_GUARD_S = 0.25

# Qué enseña la lista: la entera (la flecha) o las sugerencias de lo escrito
_LIST = "list"
_SUGGESTIONS = "suggestions"


def _fold(text: str) -> str:
    """Un texto para compararlo: sin mayúsculas, sin acentos y sin espacios a los lados."""
    return fold_text(text.strip()) or ""


def matching_choices(choices: Iterable[str], typed: str) -> list[str]:
    """Los valores que contienen 'typed', sin distinguir mayúsculas ni acentos: primero los
    que empiezan por él y después los demás, cada grupo en el orden de 'choices' y sin
    repetidos (solo los iguales: «Opera» y «Ópera» salen los dos). Sin texto, ninguno."""
    wanted = _fold(typed)
    if not wanted:
        return []
    starting: list[str] = []
    containing: list[str] = []
    seen: set[str] = set()
    for choice in choices:
        folded = _fold(choice)
        if not folded or choice in seen:
            continue
        seen.add(choice)
        if folded.startswith(wanted):
            starting.append(choice)
        elif wanted in folded:
            containing.append(choice)
    return starting + containing


def _closest_row(names: Sequence[str], text: str) -> int | None:
    """La fila del valor 'text' en la lista: la que es igual o, si no hay ninguna, la
    primera que solo cambia en mayúsculas o acentos; None si no está."""
    wanted = text.strip()
    if not wanted:
        return None
    if wanted in names:
        return list(names).index(wanted)
    folded = _fold(wanted)
    return next((row for row, name in enumerate(names) if _fold(name) == folded), None)


def _value_bounds(text: str, position: int, separator: str | None) -> tuple[int, int]:
    """Dónde empieza y dónde acaba (sin los espacios de los lados) el valor en el que está
    el cursor; sin separador, el texto entero es un solo valor."""
    start, end = 0, len(text)
    if separator:
        before = text.rfind(separator, 0, position)
        start = 0 if before < 0 else before + len(separator)
        after = text.find(separator, position)
        end = len(text) if after < 0 else after
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


class _Arrow(QWidget):
    """La flecha de la caja (ver el docstring del módulo). Un clic avisa ('clicked')."""

    clicked = Signal()

    def __init__(self, box: QWidget) -> None:
        super().__init__(box)
        self._box = box
        self.setCursor(Qt.CursorShape.ArrowCursor)  # no el de escribir: es un botón

    def color(self) -> str:
        """El del texto con la caja en uso o el ratón encima; si no, el de las etiquetas."""
        active = self._box.hasFocus() or self._box.underMouse()
        return COLORS.text if active else COLORS.text_dim

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            event.accept()
            self.clicked.emit()
            return
        super().mousePressEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        # La flecha de los desplegables, la que dibuja el estilo (Fusion), con su color
        option = QStyleOption()
        option.initFrom(self)
        palette = QPalette(option.palette)
        color = QColor(self.color())
        for role in (QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
            palette.setColor(role, color)
        option.palette = palette
        painter = QPainter(self)
        arrow = QStyle.PrimitiveElement.PE_IndicatorArrowDown
        self.style().drawPrimitive(arrow, option, painter, self)
        painter.end()


class _SeparatorDelegate(QStyledItemDelegate):
    """Las filas de la lista; la de 'separator_row' lleva encima un hueco con una raya
    (entre los valores en uso y los demás). Con -1, ninguna."""

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self.separator_row = -1

    def sizeHint(
        self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
    ) -> QSize:
        size = super().sizeHint(option, index)
        if index.row() == self.separator_row:
            size.setHeight(size.height() + SEPARATOR_GAP)
        return size

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        if index.row() != self.separator_row:
            super().paint(painter, option, index)
            return
        # La fila, debajo del hueco (también lo que la resalta, si es la elegida)
        item = QStyleOptionViewItem(option)
        item.rect = option.rect.adjusted(0, SEPARATOR_GAP, 0, 0)
        super().paint(painter, item, index)
        # La raya, en medio del hueco: el gris de las del inspector
        painter.save()
        painter.setPen(QColor(COLORS.line))
        y = option.rect.top() + SEPARATOR_GAP // 2
        painter.drawLine(
            option.rect.left() + _SEPARATOR_INSET, y, option.rect.right() - _SEPARATOR_INSET, y
        )
        painter.restore()


class ChoiceValue(EditableValue):
    """Caja editable de una línea con una lista de valores (ver el docstring del módulo).

    Args:
        parent: Widget padre.
        separator: El que separa varios valores en el texto («;»), para que las
            sugerencias sean del que se está escribiendo; None si la caja tiene uno solo.
    """

    def __init__(self, parent: QWidget | None = None, *, separator: str | None = None) -> None:
        super().__init__(parent)
        self._separator = separator
        self._used: tuple[str, ...] = ()  # los valores en uso (arriba)
        self._others: tuple[str, ...] = ()  # los demás (tras la raya)
        self._mode = _SUGGESTIONS
        self._closed_at = 0.0  # cuándo se cerró la lista ('time.monotonic')
        editor = self._editor

        # La flecha, dentro de la caja, a la derecha; el texto se detiene antes
        self._arrow = _Arrow(editor)
        self._arrow.clicked.connect(self._on_arrow_clicked)
        editor.setTextMargins(0, 0, ARROW_WIDTH - 2, 0)

        # La lista: la emergente de un QCompleter, a la que se le dan los valores ya
        # filtrados. Del ancho de la caja, debajo de ella
        self._model = QStringListModel(self)
        self._completer = QCompleter(self._model, self)
        self._completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self._completer.setMaxVisibleItems(_VISIBLE_ROWS)
        self._completer.setWidget(editor)
        self._completer.activated.connect(self._on_activated)
        popup = self._popup()
        if isinstance(popup, QListView):
            popup.setUniformItemSizes(False)  # la fila de la raya es más alta
        self._delegate = _SeparatorDelegate(popup)
        popup.setItemDelegate(self._delegate)
        popup.installEventFilter(self)  # para saber cuándo se cierra

        editor.popup = popup
        editor.list_requested.connect(self.open_list)
        editor.textEdited.connect(self._on_text_edited)
        editor.installEventFilter(self)  # el ratón, el foco y el tamaño: la flecha
        self._place_arrow()

    # -------------------------------------------------------------------------
    # API
    # -------------------------------------------------------------------------

    def set_choices(self, used: Sequence[str], others: Sequence[str] = ()) -> None:
        """Los valores de la lista: los en uso (arriba) y los demás (tras la raya)."""
        self._used = tuple(used)
        self._others = tuple(others)

    def set_value(self, text: str | None, *, mixed: bool = False) -> None:
        """Como 'EditableValue.set_value'; si la lista estaba abierta, se cierra."""
        self._hide_popup()
        super().set_value(text, mixed=mixed)

    def open_list(self) -> None:
        """La lista entera (la flecha, ↓, Alt+↓ o F4), con el valor actual elegido."""
        names = [*self._used, *self._others]
        if not names:
            return
        if not self._editor.hasFocus():
            self._editor.setFocus(Qt.FocusReason.MouseFocusReason)
        self._mode = _LIST
        self._delegate.separator_row = len(self._used) if self._used and self._others else -1
        self._show_popup(names)
        popup = self._popup()
        row = self._current_row(names)
        if row is None:
            popup.setCurrentIndex(QModelIndex())
            popup.scrollToTop()
        else:
            index = popup.model().index(row, 0)
            popup.setCurrentIndex(index)
            popup.scrollTo(index, QAbstractItemView.ScrollHint.PositionAtCenter)

    # -------------------------------------------------------------------------
    # Qt
    # -------------------------------------------------------------------------

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched is self._editor:
            if kind == QEvent.Type.Resize:
                self._place_arrow()
            elif kind in (
                QEvent.Type.Enter,
                QEvent.Type.Leave,
                QEvent.Type.FocusIn,
                QEvent.Type.FocusOut,
            ):
                self._arrow.update()  # su color
        elif watched is self._popup() and kind == QEvent.Type.Hide:
            self._closed_at = time.monotonic()
        return super().eventFilter(watched, event)

    def hideEvent(self, event: QHideEvent) -> None:
        # Si la caja deja de verse (otra selección, la sección plegada...), la lista no se
        # queda abierta
        super().hideEvent(event)
        self._hide_popup()

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _popup(self) -> QAbstractItemView:
        """La lista emergente del QCompleter."""
        return self._completer.popup()

    def _place_arrow(self) -> None:
        """La flecha, a la derecha de la caja, dentro de su borde."""
        editor = self._editor
        self._arrow.setGeometry(
            editor.width() - ARROW_WIDTH - 1, 1, ARROW_WIDTH, max(0, editor.height() - 2)
        )

    def _show_popup(self, names: Sequence[str]) -> None:
        """Abre (o rehace) la lista con esos valores, debajo de la caja y de su ancho."""
        self._editor.chose_with_tab = False
        self._model.setStringList(list(names))
        self._completer.setCompletionPrefix("")
        self._completer.complete(self._editor.rect())
        if self._delegate.separator_row < 0:
            return
        # QCompleter mide todas las filas como la primera: el hueco de la raya, aparte
        # (si la lista se abrió encima de la caja, crece hacia arriba)
        popup = self._popup()
        geometry = popup.geometry()
        above = geometry.top() < self._editor.mapToGlobal(QPoint(0, 0)).y()
        geometry.setHeight(geometry.height() + SEPARATOR_GAP)
        if above:
            geometry.translate(0, -SEPARATOR_GAP)
        popup.setGeometry(geometry)

    def _hide_popup(self) -> None:
        """Cierra la lista, si está abierta."""
        if self._popup().isVisible():
            self._popup().hide()

    def _current_row(self, names: Sequence[str]) -> int | None:
        """La fila del valor de la caja (el primero, si tiene varios); None si no está en la
        lista o la caja enseña «Varios»."""
        text = self.text()
        if self._mixed and text == self._shown:
            return None
        if self._separator:
            text = text.split(self._separator, 1)[0]
        return _closest_row(names, text)

    def _on_arrow_clicked(self) -> None:
        """Abre la lista; si la acaba de cerrar este mismo clic, la deja cerrada."""
        if time.monotonic() - self._closed_at < _REOPEN_GUARD_S:
            return
        self.open_list()

    def _on_text_edited(self, text: str) -> None:
        """Mientras se escribe: las sugerencias del valor que se está escribiendo."""
        position = self._editor.cursorPosition()
        start, _end = _value_bounds(text, position, self._separator)
        typed = text[start : max(start, position)]
        matches = matching_choices([*self._used, *self._others], typed)
        if not matches or matches == [typed.strip()]:
            self._hide_popup()  # nada que ofrecer, o solo lo ya escrito
            return
        self._mode = _SUGGESTIONS
        self._delegate.separator_row = -1
        self._show_popup(matches)
        # Intro elige la primera; o, si lo escrito es tal cual una de ellas, esa (si no,
        # «Ópera» escrito con su tilde se cambiaría por «Opera», la primera)
        popup = self._popup()
        row = matches.index(typed.strip()) if typed.strip() in matches else 0
        popup.setCurrentIndex(popup.model().index(row, 0))

    def _on_activated(self, choice: str) -> None:
        """Se ha elegido un valor de la lista (Intro, un clic o Tab)."""
        editor = self._editor
        if self._mode == _LIST:
            editor.setText(choice)  # sustituye el valor entero, como un desplegable
        else:
            text = editor.text()
            start, end = _value_bounds(text, editor.cursorPosition(), self._separator)
            editor.setText(text[:start] + choice + text[end:])
            editor.setCursorPosition(start + len(choice))
            if editor.chose_with_tab:
                return  # se sigue escribiendo
        # Se aplica después de que la lista termine de atender la tecla o el clic (aplicar
        # puede abrir un aviso)
        QTimer.singleShot(0, self._on_enter_pressed)


if __name__ == "__main__":
    # Autoprueba sin ventana: la plataforma 'offscreen' de Qt (las cajas y la lista se
    # «muestran», pero no aparece nada en pantalla).
    # Ejecutar desde la raíz del proyecto:  python -m ui_helpers.inspector.choice_value
    import os
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from qtpy.QtTest import QTest
    from qtpy.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)

    # 1. Las sugerencias: contienen lo escrito, sin mayúsculas ni acentos; primero las que
    #    empiezan por ello; sin repetidos
    assert matching_choices(["Rock", "Hard Rock", "Rock clásico", "Pop"], "rock") == [
        "Rock", "Rock clásico", "Hard Rock",
    ]  # fmt: skip
    assert matching_choices(["Ópera", "Opera Pop", "Pop"], "OPERA") == ["Ópera", "Opera Pop"]
    assert matching_choices(["Electrónica"], "electronica") == ["Electrónica"]
    assert matching_choices(["Pop", "pop", "Pop"], "p") == ["Pop", "pop"]  # solo los iguales
    assert matching_choices(["Pop"], "  ") == [] and matching_choices([], "x") == []
    # La fila del valor en la lista: la igual o, si no, la que solo cambia en eso
    assert _closest_row(["Opera", "Ópera"], "Ópera") == 1
    assert _closest_row(["Opera"], "ópera") == 0
    assert _closest_row(["Rock"], "Pop") is None and _closest_row(["Rock"], " ") is None
    # El valor en el que está el cursor
    assert _value_bounds("Rock; Po", 8, ";") == (6, 8)
    assert _value_bounds("Rock; Po; Jazz", 7, ";") == (6, 8)
    assert _value_bounds("Rock;Po", 7, ";") == (5, 7)
    assert _value_bounds("Rock clásico ", 4, None) == (0, 12)
    print("1. Las sugerencias y el valor que se está escribiendo")

    # La caja, con sus valores
    committed: list[object] = []
    box = ChoiceValue(separator=";")
    box.committed.connect(committed.append)
    box.set_choices(("Electronic", "Rock"), ("A capela", "Electrónica", "Rock clásico"))
    box.set_value("Pop")
    box.resize(240, 22)
    box.show()
    app.processEvents()
    editor = box.editor()
    popup = box._popup()

    # 2. La flecha: dentro de la caja, a la derecha; el texto se detiene antes
    arrow = box._arrow
    assert arrow.geometry().right() == editor.width() - 2 and arrow.width() == ARROW_WIDTH
    assert editor.textMargins().right() == ARROW_WIDTH - 2
    # En reposo, el gris de las etiquetas; con la caja en uso, el color del texto (sin
    # ventana, el ratón está «encima» de la caja: se le quita para comprobarlo)
    editor.clearFocus()
    editor.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, False)
    app.processEvents()
    assert editor.hasFocus() or arrow.color() == COLORS.text_dim
    editor.setFocus()
    app.processEvents()
    assert not editor.hasFocus() or arrow.color() == COLORS.text
    print("2. La flecha, dentro de la caja, con su color")

    # 3. Al escribir, las sugerencias; Intro elige y aplica
    editor.clear()
    QTest.keyClicks(editor, "elec")
    assert popup.isVisible() and box._model.stringList() == ["Electronic", "Electrónica"]
    assert popup.currentIndex().row() == 0
    QTest.keyClick(popup, Qt.Key.Key_Down)
    QTest.keyClick(popup, Qt.Key.Key_Return)
    app.processEvents()
    assert not popup.isVisible() and editor.text() == "Electrónica"
    assert committed == ["Electrónica"], committed
    box.mark_applied()
    print("3. Al escribir: sugerencias; Intro elige y aplica")

    # 4. Con varios valores, las del que se escribe; Tab elige y no aplica; Esc cierra la
    #    lista sin deshacer
    committed.clear()
    box.set_value("Rock")
    editor.setText("Rock; ")
    editor.setCursorPosition(6)
    QTest.keyClicks(editor, "cl")
    assert popup.isVisible() and box._model.stringList() == ["Rock clásico"]
    QTest.keyClick(popup, Qt.Key.Key_Tab)
    app.processEvents()
    assert editor.text() == "Rock; Rock clásico" and committed == [] and not popup.isVisible()
    QTest.keyClicks(editor, "x")
    assert not popup.isVisible()  # «Rock clásicox»: nada que ofrecer
    editor.setText("Rock; ")
    editor.setCursorPosition(6)
    QTest.keyClicks(editor, "r")
    assert popup.isVisible()
    QTest.keyClick(popup, Qt.Key.Key_Escape)
    assert not popup.isVisible() and editor.text() == "Rock; r" and committed == []
    # Lo único que se ofrecería es lo ya escrito: no se abre (sin 'QTest.keyClicks': con
    # una «á», el proceso se cierra sin aviso en Windows)
    editor.setText("Rock clásico")
    editor.textEdited.emit(editor.text())
    assert not popup.isVisible()
    print("4. Varios valores, Tab, Esc y lo ya escrito")

    # 4b. Lo escrito tal cual es una de las sugerencias: Intro elige esa, no la primera
    #     («Ópera», con su tilde, aunque en el catálogo esté «Opera»)
    committed.clear()
    accents = ChoiceValue()
    accents.committed.connect(committed.append)
    accents.set_choices(("Opera", "Opera Pop"), ("Ópera",))
    accents.set_value("Pop")
    accents.resize(240, 22)
    accents.show()
    accents.editor().setText("Ópera")
    accents.editor().textEdited.emit("Ópera")
    accents_popup = accents._popup()
    assert accents._model.stringList() == ["Opera", "Opera Pop", "Ópera"]
    assert accents_popup.isVisible() and accents_popup.currentIndex().row() == 2
    QTest.keyClick(accents_popup, Qt.Key.Key_Return)
    app.processEvents()
    assert committed == ["Ópera"], committed
    print("4b. Lo escrito tal cual: Intro lo respeta")

    # 5. La lista entera (la flecha): los en uso, la raya y los demás, con el actual
    #    elegido; elegir uno sustituye el valor entero y lo aplica
    committed.clear()
    box.set_value("Rock; Pop")
    box._closed_at = 0.0  # la prueba va tan deprisa que la lista se acaba de cerrar
    QTest.mouseClick(arrow, Qt.MouseButton.LeftButton)
    assert popup.isVisible() and box._mode == _LIST
    assert box._model.stringList() == [
        "Electronic", "Rock", "A capela", "Electrónica", "Rock clásico",
    ]  # fmt: skip
    assert box._delegate.separator_row == 2 and popup.currentIndex().row() == 1
    assert popup.sizeHintForRow(2) == popup.sizeHintForRow(0) + SEPARATOR_GAP
    rect = popup.visualRect(popup.model().index(3, 0))
    QTest.mouseClick(popup.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
    app.processEvents()
    assert not popup.isVisible() and editor.text() == "Electrónica", editor.text()
    assert committed == ["Electrónica"], committed
    box.mark_applied()
    print("5. La lista entera: la raya, el actual y elegir sustituye y aplica")

    # 6. F4 la abre; Esc la cierra; un clic en la flecha justo al cerrarse no la reabre;
    #    con «Varios», ninguno elegido; una caja sin valores no abre nada
    box.set_value("", mixed=True)
    QTest.keyClick(editor, Qt.Key.Key_F4)
    assert popup.isVisible() and not popup.currentIndex().isValid()
    QTest.keyClick(popup, Qt.Key.Key_Escape)
    assert not popup.isVisible() and box.mixed
    QTest.mouseClick(arrow, Qt.MouseButton.LeftButton)
    assert not popup.isVisible()  # el mismo clic que la cerró
    box._closed_at = 0.0
    QTest.mouseClick(arrow, Qt.MouseButton.LeftButton)
    assert popup.isVisible()
    box.set_value("Jazz")  # otra selección: se cierra
    assert not popup.isVisible()
    empty = ChoiceValue()
    empty.open_list()
    assert not empty._popup().isVisible()
    print("6. F4, Esc, la flecha que cierra, «Varios» y sin valores")

    for widget in (box, empty, accents):
        widget.deleteLater()
    app.processEvents()
    print("Autoprueba finalizada correctamente.")
