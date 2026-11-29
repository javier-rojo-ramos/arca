"""Valor editable de una fila del inspector: título, pie, creador... (paso C.5).

    Título    Atardecer en León               <- parece texto; recuadro con el ratón
    Pie       Primera línea                      o al entrar en él
              Segunda línea                   <- varias líneas: alto fijo (3), con barra
                                                 si hay más

'EditableValue' es la caja (una línea, 'QLineEdit', o varias, 'QPlainTextEdit') con lo
común a todas:
    - 'set_value(texto, mixed=...)': lo que hay en el catálogo. Con valores distintos en
      la selección ('mixed'), el texto de la caja es «Varios», en gris (como Lightroom): al
      entrar se selecciona entero y lo que se escribe lo sustituye.
    - Intro o salir de la caja: si el texto ha cambiado, señal 'committed(valor)' (None =
      vacío). Al salir, según a dónde ('unapplied_edit.leave_action', GEN 22): con Tab
      o a otra caja del inspector, se aplica; fuera del inspector, antes se pregunta
      («Metadatos modificados»: 'confirm_unapplied'; con «Cancelar», la caja vuelve);
      a otro programa, otra ventana o un menú, nada (al volver se sigue escribiendo). Un «Varios» sin tocar no cambia nada; borrado, sí (vaciar en todos). Quien
      la usa decide y responde con 'mark_applied()' (se aplica), 'revert()' (no) o
      'reject(aviso)' (no vale: vuelve y muestra el aviso debajo de la caja, unos
      segundos; es propio, '_Notice', no un texto emergente de Qt). Con
      Intro, además, la caja suelta el foco y vuelve a verse como texto (si siguiera con
      el borde de acento, parecería que no se ha aplicado; pedido por el autor).
    - Esc: vuelve al valor que se mostró. Tab: a la caja siguiente. En la de varias
      líneas, Mayús+Intro hace un salto de línea; Ctrl+Intro también (la de Mp3tag).
    - 'is_editing()': el usuario está escribiendo (tiene el foco y ha cambiado algo); quien
      refresca la caja no debe pisarle el texto.

La caja no sabe de qué campo es ni toca la base de datos: lo hace la sección
('metadata_section.py'). Su aspecto, en el QSS de 'ui_theme.py' (objectName
'edit_inspector_value', propiedad 'mixed').

Como en la caja de palabras clave ('keyword_editor_section.py'), las teclas se atienden
en subclases ('keyPressEvent') y salir de la caja para abrir su menú contextual
('PopupFocusReason') no cuenta como salir.

La caja de una línea puede tener una LISTA de sugerencias (la de 'choice_value.py', MUS
7.4b: su 'popup'). Mientras está abierta, Intro, Tab y Esc son para ella (las atiende
'QCompleter'; la caja no aplica ni deshace), y salir de la caja no aplica; ↓, Alt+↓ y F4
piden abrirla ('list_requested').

1.7.0 Salir de la caja con un cambio sin aplicar, según a dónde ('unapplied_edit',
      GEN 22): a otra caja del inspector o con Tab, se aplica; fuera del inspector, se
      pregunta («Metadatos modificados»; con «Cancelar», vuelve); a otro programa,
      otra ventana o un menú, nada (antes se aplicaba).
1.6.0 La caja de una línea, preparada para una lista de sugerencias ('popup',
      'list_requested', 'chose_with_tab'; MUS 7.4b): las cajas sin lista, igual.
1.5.0 Ctrl+Intro, también salto de línea en la caja de varias líneas, como Mayús+Intro (la
      de Mp3tag; pedido por el autor el 28/11/2026).
1.4.0 El aviso de 'reject', propio ('_Notice', con la paleta y el marco de los textos
      emergentes): el de Qt ('QToolTip') se ocultaba en cuanto cambiaba el foco, y
      aplicar lo escrito siempre lo cambia (Intro suelta el foco; Tab y un clic fuera,
      también), así que no llegaba a verse (visto por el autor el 28/11/2026 en el año
      de «Audio»; pasaba también en el GPS de «Metadatos»). Se va solo a los
      'REJECT_NOTICE_MS', al volver a la caja o al dejar de verse la caja.
1.3.0 'reject(aviso)': lo escrito no vale (una ubicación imposible): la caja vuelve a su
      valor y muestra el aviso junto a ella, unos segundos (decidido por el autor).
1.2.0 El texto de la caja de varias líneas, a la misma distancia del borde que en la de
      una línea ('base_section.EDITOR_TEXT_INSET'; margen del documento de 2 px): la
      rejilla adelanta las cajas esa distancia y su texto queda alineado con el de las
      demás filas (pedido por el autor). La autoprueba lo mide con el tema.
1.1.0 Tras verlo el autor: con Intro la caja suelta el foco (vuelve a verse como texto);
      sin la ayuda al pasar el ratón (molestaba).
1.0.0 Primera versión: una línea y varias líneas; «Varios» como en Lightroom.

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.inspector.editable_row
"""

__version__ = "1.7.0"
__all__ = ["MULTI_LINE_ROWS", "REJECT_NOTICE_MS", "EditableValue"]

# Librerías estándar
from collections.abc import Callable

# Librerías de terceros (Qt)
from qtpy.QtCore import QEvent, QPoint, Qt, QTimer, Signal
from qtpy.QtGui import QFocusEvent, QHideEvent, QKeyEvent, QPaintEvent, QPalette, QShowEvent
from qtpy.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QStyle,
    QStyleOptionFrame,
    QStylePainter,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

# Módulos del proyecto
from ui_helpers.inspector.metadata_fields import MIXED_TEXT
from ui_helpers.inspector.unapplied_edit import ASK, STAY, confirm_unapplied, leave_action

# Líneas a la vista de una caja de varias líneas (decidido por el autor: 3 fijas, así la
# sección no cambia de alto)
MULTI_LINE_ROWS = 3

_ENTER_KEYS = (Qt.Key.Key_Return, Qt.Key.Key_Enter)
# Con Intro, hacen un salto de línea en la caja de varias líneas (sin ellas, Intro aplica)
_NEW_LINE_MODIFIERS = Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier
# Con la lista de sugerencias abierta, son para ella (las atiende 'QCompleter')
_POPUP_KEYS = (*_ENTER_KEYS, Qt.Key.Key_Tab, Qt.Key.Key_Backtab, Qt.Key.Key_Escape)

# Cuánto tiempo se ve el aviso de un valor no válido (milisegundos)
REJECT_NOTICE_MS = 6000


class _LineEditor(QLineEdit):
    """Caja de una línea: Intro aplica, Esc deshace, salir aplica. Con una lista de
    sugerencias abierta ('popup'), sus teclas son para ella (ver el docstring del módulo)."""

    enter_pressed = Signal()
    commit_requested = Signal()  # al salir de la caja
    revert_requested = Signal()
    focused = Signal()
    list_requested = Signal()  # ↓, Alt+↓ o F4, en una caja con lista

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.popup: QWidget | None = None  # la lista de sugerencias, si la caja tiene una
        self.chose_with_tab = False  # la última tecla que atendió la lista fue Tab
        self.leaving_outside = False  # el 'commit_requested' en curso es al salir fuera

    def popup_visible(self) -> bool:
        """True si la caja tiene una lista de sugerencias y está abierta."""
        try:
            return self.popup is not None and self.popup.isVisible()
        except RuntimeError:
            return False  # la lista ya no existe (al cerrar, puede destruirse antes)

    def event(self, event: QEvent) -> bool:
        # 'QCompleter' reenvía aquí cada tecla ANTES de atenderla y solo la atiende si la
        # caja no la acepta: con la lista abierta, Intro, Tab y Esc se ignoran (Intro no
        # aplica: la lista elige; Esc no deshace: la cierra). Va aquí y no en
        # 'keyPressEvent' porque Tab cambia de caja antes de llegar allí
        if (
            event.type() == QEvent.Type.KeyPress
            and self.popup_visible()
            and isinstance(event, QKeyEvent)
            and event.key() in _POPUP_KEYS
        ):
            self.chose_with_tab = event.key() == Qt.Key.Key_Tab
            event.ignore()
            return False
        return super().event(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self.popup is not None and _asks_for_list(event):
            event.accept()
            self.list_requested.emit()
            return
        if event.key() in _ENTER_KEYS:
            event.accept()
            self.enter_pressed.emit()
            return
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            self.revert_requested.emit()
            return
        super().keyPressEvent(event)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self.focused.emit()

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        if self.popup_visible():
            return  # abrir su lista no es salir de la caja
        _request_commit(self, event)


def _request_commit(editor: "_LineEditor | _TextEditor", event: QFocusEvent) -> None:
    """Al salir de la caja: pide aplicar, salvo que no sea dejarla (otro programa, otra
    ventana, un menú: 'STAY'); 'leaving_outside' dice si se va fuera del inspector ('ASK').
    Qt ya ha puesto como 'focusWidget' a dónde va el foco."""
    action = leave_action(editor, event.reason(), QApplication.focusWidget())
    if action == STAY:
        return
    editor.leaving_outside = action == ASK
    try:
        editor.commit_requested.emit()
    finally:
        editor.leaving_outside = False


def _asks_for_list(event: QKeyEvent) -> bool:
    """↓ (sin modificadores o con Alt) o F4: las teclas que abren un desplegable."""
    modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
    if event.key() == Qt.Key.Key_F4:
        return modifiers == Qt.KeyboardModifier.NoModifier
    return event.key() == Qt.Key.Key_Down and modifiers in (
        Qt.KeyboardModifier.NoModifier,
        Qt.KeyboardModifier.AltModifier,
    )


class _TextEditor(QPlainTextEdit):
    """Caja de varias líneas: Intro aplica, Mayús+Intro o Ctrl+Intro salto de línea, Esc
    deshace, salir aplica."""

    enter_pressed = Signal()
    commit_requested = Signal()  # al salir de la caja
    revert_requested = Signal()
    focused = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.leaving_outside = False  # el 'commit_requested' en curso es al salir fuera

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in _ENTER_KEYS:
            event.accept()
            # Mayús+Intro, la habitual donde Intro aplica; Ctrl+Intro, la de Mp3tag
            if event.modifiers() & _NEW_LINE_MODIFIERS:
                # Un párrafo nuevo (no el separador de línea que pondría Qt): en el texto
                # sale como '\n'
                self.textCursor().insertText("\n")
            else:
                self.enter_pressed.emit()
            return
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            self.revert_requested.emit()
            return
        super().keyPressEvent(event)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self.focused.emit()

    def focusOutEvent(self, event: QFocusEvent) -> None:
        super().focusOutEvent(event)
        _request_commit(self, event)


class _Notice(QLabel):
    """El aviso de un valor que no vale, debajo de la caja ('EditableValue.reject').

    Se ve como un texto emergente de Qt (su paleta, la que pone el tema, y su marco),
    pero es propio: los de Qt se ocultan en cuanto cambia el foco, y aplicar lo escrito
    siempre lo cambia (ver la versión 1.4.0). Se va solo a los 'REJECT_NOTICE_MS'.
    """

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent, Qt.WindowType.ToolTip)
        self.setPalette(QToolTip.palette())
        self.setForegroundRole(QPalette.ColorRole.ToolTipText)
        self.setBackgroundRole(QPalette.ColorRole.ToolTipBase)
        # El mismo margen que un texto emergente de Qt ('QTipLabel')
        frame = self.style().pixelMetric(QStyle.PixelMetric.PM_ToolTipLabelFrameWidth, None, self)
        self.setMargin(1 + frame)
        self.setIndent(1)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_below(self, widget: QWidget, text: str) -> None:
        """Muestra el aviso justo debajo de 'widget', 'REJECT_NOTICE_MS' milisegundos."""
        self.setText(text)
        self.adjustSize()
        self.move(widget.mapToGlobal(QPoint(0, widget.height())))
        self.show()
        self._timer.start(REJECT_NOTICE_MS)

    def paintEvent(self, event: QPaintEvent) -> None:
        # El fondo y el marco de un texto emergente, como los pinta el estilo
        painter = QStylePainter(self)
        option = QStyleOptionFrame()
        option.initFrom(self)
        painter.drawPrimitive(QStyle.PrimitiveElement.PE_PanelTipLabel, option)
        painter.end()
        super().paintEvent(event)


class EditableValue(QWidget):
    """Caja editable de una fila del inspector (ver el docstring del módulo).

    Signals:
        committed(object): el usuario ha aplicado un texto distinto del mostrado (str, o
            None si lo ha dejado vacío). Quien escucha responde con 'mark_applied()' o
            'revert()'.
    """

    committed = Signal(object)

    def __init__(self, parent: QWidget | None = None, *, multiline: bool = False) -> None:
        super().__init__(parent)
        self._multiline = multiline
        self._shown = ""  # texto puesto por el programa (el del catálogo o «Varios»)
        self._mixed = False  # se mostró «Varios» (valores distintos en la selección)
        self._updating = False  # el texto lo está poniendo el programa
        self._busy = False  # avisando de un cambio (p. ej. con un aviso abierto)
        self._notice: _Notice | None = None  # el aviso de 'reject' (se crea al usarlo)
        # Pregunta si se guarda un cambio al salir fuera del inspector ('mixed' -> sí/no).
        # Se puede sustituir (p. ej. en las pruebas)
        self.confirm_unapplied: Callable[[bool], bool] = self._ask_unapplied

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._editor: _LineEditor | _TextEditor
        if multiline:
            editor = _TextEditor(self)
            editor.setTabChangesFocus(True)
            editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
            editor.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            editor.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            # Con 2 px, su texto empieza a la misma distancia del borde que en la caja de una
            # línea ('base_section.EDITOR_TEXT_INSET'; lo comprueba la autoprueba)
            editor.document().setDocumentMargin(2)
            self._editor = editor
        else:
            self._editor = _LineEditor(self)
        self._editor.setObjectName("edit_inspector_value")
        self._editor.enter_pressed.connect(self._on_enter_pressed)
        self._editor.commit_requested.connect(self._on_commit_requested)
        self._editor.revert_requested.connect(self.revert)
        self._editor.focused.connect(self._on_focused)
        self._editor.textChanged.connect(self._on_text_changed)
        layout.addWidget(self._editor)
        self._set_mixed_style(False)

    # -------------------------------------------------------------------------
    # API
    # -------------------------------------------------------------------------

    @property
    def mixed(self) -> bool:
        """True si se está mostrando «Varios» (valores distintos en la selección)."""
        return self._mixed

    def text(self) -> str:
        """El texto de la caja, tal como está."""
        if isinstance(self._editor, QPlainTextEdit):
            return self._editor.toPlainText()
        return self._editor.text()

    def set_value(self, text: str | None, *, mixed: bool = False) -> None:
        """Muestra el valor del catálogo (o «Varios», en gris, si 'mixed')."""
        self._mixed = mixed
        self._shown = MIXED_TEXT if mixed else (text or "")
        self._set_text(self._shown)

    def is_editing(self) -> bool:
        """True si el usuario está escribiendo: tiene el foco y ha cambiado el texto."""
        return self._editor.hasFocus() and self.text() != self._shown

    def mark_applied(self) -> None:
        """Lo escrito se ha aplicado: pasa a ser el valor mostrado (hasta el refresco)."""
        self._mixed = False
        self._shown = self.text()
        self._set_mixed_style(False)

    def revert(self) -> None:
        """Vuelve al valor que se mostró (Esc, o un cambio que no se aplica)."""
        self._set_text(self._shown)

    def reject(self, notice: str) -> None:
        """Lo escrito no vale: vuelve al valor mostrado y avisa junto a la caja.

        El aviso sale justo debajo de la caja, unos segundos ('REJECT_NOTICE_MS'), aunque
        el foco se vaya de ella ('_Notice'); se va antes si se vuelve a la caja. No es la
        ayuda al pasar el ratón (las cajas no la tienen).
        """
        self.revert()
        if self._notice is None:
            self._notice = _Notice(self)
        self._notice.show_below(self._editor, notice)

    def editor(self) -> QWidget:
        """La caja de texto (para el orden del tabulador y las pruebas)."""
        return self._editor

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _set_text(self, text: str) -> None:
        """Pone el texto sin que cuente como escrito por el usuario."""
        self._updating = True
        try:
            if isinstance(self._editor, QPlainTextEdit):
                self._editor.setPlainText(text)
            else:
                self._editor.setText(text)
                self._editor.setCursorPosition(0)  # un texto largo se ve desde el principio
        finally:
            self._updating = False
        self._set_mixed_style(self._mixed and text == MIXED_TEXT)

    def _on_text_changed(self, *_args: object) -> None:
        """Al escribir sobre «Varios», el texto deja de ir en gris."""
        if not self._updating:
            self._set_mixed_style(self._mixed and self.text() == self._shown)

    def _on_focused(self) -> None:
        """Al entrar en la caja se va el aviso de 'reject', si lo había. Y en «Varios»,
        se selecciona entero (lo que se escriba lo sustituye), después de que el clic
        coloque el cursor (si no, lo deseleccionaría).
        """
        self._hide_notice()
        if self._mixed and self.text() == self._shown:
            QTimer.singleShot(0, self._editor.selectAll)

    def _on_enter_pressed(self) -> None:
        """Intro: aplica y suelta el foco, para que la caja vuelva a verse como texto.

        Soltar el foco no vuelve a aplicar (aunque quien escucha no haya respondido).
        """
        self._on_commit_requested()
        self._busy = True
        try:
            self._editor.clearFocus()
        finally:
            self._busy = False

    def _on_commit_requested(self) -> None:
        """Intro o salir de la caja: avisa si el texto ha cambiado. Si se sale fuera del
        inspector, antes se pregunta (con «Cancelar», la caja vuelve a lo mostrado)."""
        if self._busy:
            return  # p. ej. el foco se va al aviso que abre quien escucha
        text = self.text()
        if text == self._shown:
            return
        outside = getattr(self._editor, "leaving_outside", False)
        self._busy = True
        try:
            if outside and not self.confirm_unapplied(self._mixed):
                self.revert()
                return
            self.committed.emit(text if text.strip() else None)
        finally:
            self._busy = False

    def _ask_unapplied(self, mixed: bool) -> bool:
        """El aviso «Metadatos modificados» ('unapplied_edit.confirm_unapplied', que recibe
        'mixed' solo por su nombre)."""
        return confirm_unapplied(self, mixed=mixed)

    def _set_mixed_style(self, mixed: bool) -> None:
        """«Varios» en gris (propiedad 'mixed' del QSS; hay que volver a aplicar el estilo)."""
        if self._editor.property("mixed") == mixed:
            return
        self._editor.setProperty("mixed", mixed)
        style = self._editor.style()
        style.unpolish(self._editor)
        style.polish(self._editor)

    def _hide_notice(self) -> None:
        """Quita el aviso de 'reject', si está a la vista."""
        if self._notice is not None and self._notice.isVisible():
            self._notice.hide()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._fit_height()

    def hideEvent(self, event: QHideEvent) -> None:
        # Si la caja deja de verse (otra selección sin canciones, la sección plegada...),
        # su aviso no se queda flotando
        super().hideEvent(event)
        self._hide_notice()

    def _fit_height(self) -> None:
        """Alto fijo de la caja de varias líneas: 'MULTI_LINE_ROWS' líneas de texto."""
        if not isinstance(self._editor, QPlainTextEdit):
            return
        self._editor.ensurePolished()
        metrics = self._editor.fontMetrics()
        margins = self._editor.contentsMargins()
        document = int(2 * self._editor.document().documentMargin())
        frame = 2 * self._editor.frameWidth()
        self._editor.setFixedHeight(
            MULTI_LINE_ROWS * metrics.lineSpacing() + document + frame
            + margins.top() + margins.bottom()
        )


if __name__ == "__main__":
    # Autoprueba sin ventana: la lógica de las dos cajas. Se usa la plataforma 'offscreen'
    # de Qt (las cajas se «muestran» para tener foco, pero no aparece nada en pantalla).
    # Ejecutar desde la raíz del proyecto:  python -m ui_helpers.inspector.editable_row
    import os
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from qtpy.QtTest import QTest
    from qtpy.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    received: list[object] = []

    # 1. Una línea: solo avisa si cambia; tras aplicar, no vuelve a avisar
    line = EditableValue()
    line.committed.connect(received.append)
    line.set_value("Atardecer")
    line.editor().commit_requested.emit()  # sin cambios: nada
    assert received == []
    line.editor().setText("  Nuevo título ")
    QTest.keyClick(line.editor(), Qt.Key.Key_Return)
    assert received == ["  Nuevo título "], received  # el núcleo lo limpia ('normalize_value')
    line.mark_applied()
    line.editor().commit_requested.emit()
    assert received == ["  Nuevo título "]
    # Esc vuelve a lo mostrado; vaciar avisa con None
    line.editor().setText("otro")
    QTest.keyClick(line.editor(), Qt.Key.Key_Escape)
    assert line.text() == "  Nuevo título "
    line.editor().setText("   ")
    line.editor().commit_requested.emit()
    assert received[-1] is None
    print("1. Una línea: Intro aplica, Esc deshace, vaciar = None")

    # 2. «Varios»: en gris; sin tocar, nada; escribir lo sustituye; borrarlo vacía en todos
    received.clear()
    line.set_value("", mixed=True)
    assert line.text() == MIXED_TEXT and line.mixed and line.editor().property("mixed")
    line.editor().commit_requested.emit()
    assert received == []
    line.editor().setText("León")
    assert not line.editor().property("mixed")  # lo escrito, en el color normal
    line.editor().commit_requested.emit()
    assert received == ["León"]
    line.revert()  # p. ej. «Cancelar» en el aviso: vuelve «Varios», en gris
    assert line.text() == MIXED_TEXT and line.editor().property("mixed") and line.mixed
    line.editor().setText("")
    line.editor().commit_requested.emit()
    assert received == ["León", None]
    print("2. «Varios»: como en Lightroom")

    # 3. Varias líneas: Mayús+Intro y Ctrl+Intro, salto de línea; Intro, aplica
    received.clear()
    text = EditableValue(multiline=True)
    text.committed.connect(received.append)
    text.set_value("Primera")
    editor = text.editor()
    editor.moveCursor(editor.textCursor().MoveOperation.End)
    QTest.keyClick(editor, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    QTest.keyClicks(editor, "Segunda")
    QTest.keyClick(editor, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(editor, "Tercera")
    assert text.text() == "Primera\nSegunda\nTercera" and received == []
    QTest.keyClick(editor, Qt.Key.Key_Return)
    assert received == ["Primera\nSegunda\nTercera"], received
    print("3. Varias líneas: Mayús+Intro y Ctrl+Intro, nueva línea; Intro, aplica")

    # 4. Un aviso que se lleva el foco no vuelve a avisar (sin bucles)
    received.clear()
    nested = EditableValue()
    nested.set_value("a")

    def reenter(value: object) -> None:
        received.append(value)
        nested.editor().commit_requested.emit()  # como si saliera de la caja al abrir el aviso

    nested.committed.connect(reenter)
    nested.editor().setText("b")
    nested.editor().commit_requested.emit()
    assert received == ["b"], received
    print("4. Sin avisos repetidos mientras se decide")

    # 5. Con Intro la caja suelta el foco (vuelve a verse como texto) sin avisar dos veces;
    #    con Esc se queda en ella
    received.clear()
    focused = EditableValue()
    focused.committed.connect(received.append)
    focused.set_value("a")
    focused.show()
    focused.activateWindow()
    focused.editor().setFocus()
    app.processEvents()
    if focused.editor().hasFocus():
        QTest.keyClick(focused.editor(), Qt.Key.Key_End)  # el cursor empieza al principio
        QTest.keyClicks(focused.editor(), "bc")
        QTest.keyClick(focused.editor(), Qt.Key.Key_Escape)
        assert focused.editor().hasFocus() and focused.text() == "a" and received == []
        QTest.keyClick(focused.editor(), Qt.Key.Key_End)  # Esc también lo deja al principio
        QTest.keyClicks(focused.editor(), "b")
        assert focused.is_editing()
        QTest.keyClick(focused.editor(), Qt.Key.Key_Return)
        app.processEvents()
        assert received == ["ab"], received  # una sola vez, aunque al soltar el foco se pida otra
        assert not focused.editor().hasFocus()
        print("5. Intro suelta el foco; Esc no")
    else:
        print("5. (sin foco en esta plataforma: no se comprueba)")
    focused.hide()

    # 6. Con el tema, el texto de las dos cajas empieza 'EDITOR_TEXT_INSET' px después que
    #    el de una etiqueta (lo que la rejilla adelanta las cajas): alineados en el inspector
    from qtpy.QtCore import QPoint
    from qtpy.QtGui import QColor, QImage, QPainter
    from qtpy.QtWidgets import QLabel

    import resources.recursos_rc  # noqa: F401 - recursos del tema
    from ui_helpers.helpers.ui_theme import apply_theme
    from ui_helpers.inspector.base_section import EDITOR_TEXT_INSET

    apply_theme()

    def ink_start(widget: QWidget) -> int:
        """Primera columna con texto (claro sobre el fondo oscuro) del widget dibujado."""
        widget.resize(200, max(widget.sizeHint().height(), 20))
        widget.show()
        app.processEvents()
        image = QImage(widget.size(), QImage.Format.Format_ARGB32)
        image.fill(QColor("#000000"))
        painter = QPainter(image)
        widget.render(painter, QPoint(0, 0))
        painter.end()
        widget.hide()
        for x in range(image.width()):
            if any(image.pixelColor(x, y).red() > 100 for y in range(image.height())):
                return x
        raise AssertionError("no se ve el texto")

    label = QLabel("Varios")
    reference = ink_start(label)
    for multiline in (False, True):
        box = EditableValue(multiline=multiline)
        box.editor().setFocusPolicy(Qt.FocusPolicy.NoFocus)  # sin el borde del foco
        box.set_value("Varios")
        inset = ink_start(box) - reference
        assert inset == EDITOR_TEXT_INSET, (multiline, inset)
        box.deleteLater()
    label.deleteLater()
    print(f"6. Con el tema, el texto de las cajas empieza a {EDITOR_TEXT_INSET} px del borde")

    # 7. Un valor que no vale: vuelve al mostrado (y avisa junto a la caja)
    line.set_value("42°40'55\" N 0°4'12\" E")
    line.editor().setText("abc")
    line.reject("No es una ubicación válida.")
    assert line.text() == "42°40'55\" N 0°4'12\" E" and not line.is_editing()
    notice = line._notice
    assert notice is not None and notice.isVisible() and notice.text() == "No es una ubicación válida."
    assert notice._timer.isActive() and notice._timer.interval() == REJECT_NOTICE_MS
    assert notice.palette().color(QPalette.ColorRole.ToolTipBase) == QToolTip.palette().color(
        QPalette.ColorRole.ToolTipBase
    )  # fmt: skip
    # Sigue a la vista aunque el foco cambie (el texto emergente de Qt se ocultaba)
    focused.setFocus()
    line.editor().clearFocus()
    app.processEvents()
    assert notice.isVisible()
    # Se va al volver a la caja
    line.editor().focused.emit()
    assert not notice.isVisible()
    print("7. Valor no válido: vuelve al de antes, con su aviso, aunque cambie el foco")

    # 8. Con una lista de sugerencias: abierta, Intro, Tab y Esc son para ella (la caja ni
    #    aplica ni deshace); salir no aplica; ↓, Alt+↓ y F4 la piden. Sin lista, como antes
    received.clear()
    listed = EditableValue()
    listed.committed.connect(received.append)
    listed.set_value("Rock")
    box = listed.editor()
    requests: list[bool] = []
    box.list_requested.connect(lambda: requests.append(True))
    QTest.keyClick(box, Qt.Key.Key_Down)
    assert requests == []  # sin lista, ↓ no pide nada
    popup = QWidget()
    popup.resize(50, 50)
    box.popup = popup
    for key, modifiers in (
        (Qt.Key.Key_Down, Qt.KeyboardModifier.NoModifier),
        (Qt.Key.Key_Down, Qt.KeyboardModifier.AltModifier),
        (Qt.Key.Key_F4, Qt.KeyboardModifier.NoModifier),
    ):  # fmt: skip
        QTest.keyClick(box, key, modifiers)
    QTest.keyClick(box, Qt.Key.Key_Up)
    QTest.keyClick(box, Qt.Key.Key_Down, Qt.KeyboardModifier.ControlModifier)
    assert requests == [True, True, True], requests
    popup.show()
    box.setText("Ro")
    for key in (Qt.Key.Key_Return, Qt.Key.Key_Tab, Qt.Key.Key_Escape):
        press = QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier)
        box.event(press)  # lo que hace 'QCompleter' con cada tecla
        assert not press.isAccepted(), key
        assert box.chose_with_tab == (key == Qt.Key.Key_Tab)
    assert received == [] and listed.text() == "Ro"  # ni aplica ni deshace
    box.focusOutEvent(QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.MouseFocusReason))
    assert received == []  # con la lista abierta, salir no aplica
    popup.hide()
    box.focusOutEvent(QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.MouseFocusReason))
    assert received == ["Ro"]  # cerrada, sí
    press = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
    box.event(press)  # cerrada, Intro es de la caja
    assert press.isAccepted()
    popup.deleteLater()
    print("8. Con una lista: sus teclas, abierta; ↓, Alt+↓ y F4 la piden")

    # 9. Salir con un cambio sin aplicar (GEN 22; a dónde va el foco lo decide
    #    'unapplied_edit.leave_action', con su autoprueba): fuera del inspector, se pregunta
    #    («Cancelar»: la caja vuelve); con Tab, se aplica; a otro programa, nada
    received.clear()
    edited = EditableValue()
    edited.committed.connect(received.append)
    asked: list[bool] = []
    answers: list[bool] = []

    def fake_confirm(mixed: bool) -> bool:
        asked.append(mixed)
        return answers.pop(0)

    edited.confirm_unapplied = fake_confirm
    edited.show()
    app.processEvents()
    ed = edited.editor()

    def leave_outside() -> None:
        ed.leaving_outside = True  # lo que pone '_request_commit' al salir fuera
        try:
            ed.commit_requested.emit()
        finally:
            ed.leaving_outside = False

    edited.set_value("Rock")
    ed.setText("")
    answers.append(False)
    leave_outside()
    assert asked == [False] and received == [] and edited.text() == "Rock"  # «Cancelar»
    ed.setText("")
    answers.append(True)
    leave_outside()
    assert asked == [False, False] and received == [None]  # «Guardar»
    edited.mark_applied()
    edited.set_value("Rock")
    ed.setText("Pop")
    ed.focusOutEvent(QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.ActiveWindowFocusReason))
    assert received == [None] and edited.text() == "Pop"  # otro programa: se sigue
    ed.focusOutEvent(QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.TabFocusReason))
    assert received == [None, "Pop"] and len(asked) == 2  # Tab: se aplica sin preguntar
    edited.set_value("", mixed=True)
    ed.setText("Jazz")
    answers.append(True)
    leave_outside()
    assert asked[-1] is True and received[-1] == "Jazz"  # con «Varios», se le dice
    # Y con la pregunta DE VERDAD (la de 'unapplied_edit', sustituida solo su función, con
    # la misma firma: 'mixed', por su nombre): el 29/11/2026, una llamada con 'mixed' por
    # posición fallaba en la aplicación y la prueba, con la falsa de arriba, no lo veía
    real_calls: list[tuple[object, bool]] = []
    original = globals()["confirm_unapplied"]

    def same_signature(parent: QWidget, *, mixed: bool) -> bool:
        real_calls.append((parent, mixed))
        return True

    globals()["confirm_unapplied"] = same_signature
    try:
        wired = EditableValue()
        wired.committed.connect(received.append)
        wired.set_value("Rock")
        wired.editor().setText("Pop")
        wired.editor().leaving_outside = True
        wired.editor().commit_requested.emit()
        assert real_calls == [(wired, False)] and received[-1] == "Pop", (real_calls, received)
    finally:
        globals()["confirm_unapplied"] = original
        wired.editor().leaving_outside = False
    print("9. Salir con un cambio sin aplicar: preguntar, aplicar o nada")

    for widget in (line, text, nested, focused, listed, edited, wired):
        widget.deleteLater()
    app.processEvents()
    print("Autoprueba finalizada correctamente.")
