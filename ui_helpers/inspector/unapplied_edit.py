"""Cambios sin aplicar en el editor (el inspector): qué pasa al salir de una caja (GEN 22).

Reglas (acordadas con el autor el 29/11/2026; docs/DECISIONES.md). Al salir de una caja
con un cambio sin aplicar ('leave_action'):

    Intro, Tab o clic en otra caja del inspector     APPLY: se aplica, como siempre
    Clic fuera del inspector (otra tarjeta, la       ASK: se pregunta («Metadatos
      barra, el mapa, otro módulo...)                  modificados»; 'confirm_unapplied')
    Cambiar de programa, abrirse otra ventana, un    STAY: nada; al volver, se sigue
      menú o la lista de la caja                       escribiendo
    Esc                                              (lo atiende la caja: se deshace)

«Guardar» aplica el cambio a lo que se mostraba; «Cancelar» deja el campo como estaba. Con
«Varios» no se pregunta si está activado el aviso «Edición múltiple» (ya pregunta ese).
La pregunta se puede desactivar: su casilla «No volver a mostrar» o la opción de Opciones >
Metadatos ('SETTING_CONFIRM_UNAPPLIED_EDIT'); sin ella, el cambio se guarda.

«Dentro del inspector» es lo que hay dentro del widget marcado con 'mark_edit_scope' (el
panel del inspector): así las cajas no necesitan conocer el panel. Una caja fuera de
cualquier zona marcada (p. ej. en una prueba) aplica siempre, como antes.

Uso:
    mark_edit_scope(panel)                                # el inspector
    action = leave_action(caja, event.reason(), QApplication.focusWidget())
    if action == ASK and not confirm_unapplied(caja, mixed=False): ...  # Cancelar

1.0.0 Primera versión (29/11/2026; GEN 22.1).

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.inspector.unapplied_edit
"""

__version__ = "1.0.0"
__all__ = [
    "APPLY",
    "ASK",
    "STAY",
    "UNAPPLIED_CANCEL",
    "UNAPPLIED_DONT_ASK",
    "UNAPPLIED_QUESTION",
    "UNAPPLIED_SAVE",
    "UNAPPLIED_TITLE",
    "confirm_unapplied",
    "leave_action",
    "mark_edit_scope",
]

# Librerías estándar
from collections.abc import Callable
from typing import Any, Protocol

# Librerías de terceros (Qt)
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QWidget

# Módulos del proyecto
from config.app_config import config
from config.app_constants import SETTING_CONFIRM_MULTI_EDIT, SETTING_CONFIRM_UNAPPLIED_EDIT
from ui_helpers.helpers.ui_message import MessageBoxHelper

# Qué hacer al salir de una caja con un cambio sin aplicar
APPLY = "apply"
ASK = "ask"
STAY = "stay"

# El aviso (textos del autor, 29/11/2026)
UNAPPLIED_TITLE = "Metadatos modificados"
UNAPPLIED_QUESTION = "Se han modificado metadatos. ¿Guardar cambios?"
UNAPPLIED_SAVE = "Guardar"
UNAPPLIED_CANCEL = "Cancelar"
UNAPPLIED_DONT_ASK = "No volver a mostrar"

# Propiedad dinámica de Qt que marca la zona «dentro del editor»
_SCOPE_PROPERTY = "arca_edit_scope"

# Salidas que no son dejar la caja: el foco se va a otro programa o a otra ventana (y
# vuelve), a un menú, a la lista de la propia caja o a la barra de menús
_STAY_REASONS = (
    Qt.FocusReason.ActiveWindowFocusReason,
    Qt.FocusReason.PopupFocusReason,
    Qt.FocusReason.MenuBarFocusReason,
)
# Salidas con el teclado a la caja siguiente o a la anterior: se aplica
_TAB_REASONS = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)


class _Settings(Protocol):
    """Lo que se usa de la configuración (la de la aplicación o una de prueba)."""

    def get(self, key: str, default: Any = None) -> Any: ...

    def set(self, key: str, value: Any) -> None: ...


def mark_edit_scope(widget: QWidget) -> None:
    """Marca 'widget' (el panel del inspector) como «dentro del editor»: pasar de una caja a
    cualquier cosa que haya dentro no pregunta."""
    widget.setProperty(_SCOPE_PROPERTY, True)


def _edit_scope(widget: QWidget) -> QWidget | None:
    """La zona marcada que contiene a 'widget'; None si no está en ninguna."""
    current: QWidget | None = widget
    while current is not None:
        if current.property(_SCOPE_PROPERTY) is True:
            return current
        current = current.parentWidget()
    return None


def leave_action(box: QWidget, reason: Qt.FocusReason, new_focus: QWidget | None) -> str:
    """Qué hacer al salir de la caja 'box' con un cambio sin aplicar (ver el docstring).

    Args:
        box: La caja de la que sale el foco.
        reason: Por qué sale ('QFocusEvent.reason()').
        new_focus: A dónde va: en el 'focusOutEvent' de la caja, Qt ya lo ha puesto como
            'QApplication.focusWidget()' (None si no va a ninguna parte).
    """
    if reason in _STAY_REASONS:
        # Salvo que la ventana se esté cerrando (ya no se ve): entonces, como siempre
        return STAY if box.window().isVisible() else APPLY
    if reason in _TAB_REASONS:
        return APPLY
    scope = _edit_scope(box)
    if scope is None:
        return APPLY  # una caja fuera del editor: como siempre
    if new_focus is not None and (new_focus is scope or scope.isAncestorOf(new_focus)):
        return APPLY  # a otra caja (u otra cosa) del editor: se sigue editando
    return ASK


def confirm_unapplied(
    parent: QWidget,
    *,
    mixed: bool,
    settings: _Settings = config,
    ask: Callable[[], tuple[str | None, bool]] | None = None,
) -> bool:
    """Pregunta si se guarda un cambio sin aplicar (el aviso «Metadatos modificados»).

    Args:
        parent: La caja (el aviso sale sobre su ventana).
        mixed: La caja mostraba «Varios»: si el aviso «Edición múltiple» está activado, no
            se pregunta aquí (ya pregunta ese).
        settings: La configuración (para las pruebas, una propia).
        ask: Muestra el aviso y devuelve (botón pulsado, casilla marcada); por defecto, el
            de la aplicación (para las pruebas, uno propio).

    Returns:
        True si se guarda (también si no se pregunta); False con «Cancelar» o al cerrarlo.
    """
    if settings.get(SETTING_CONFIRM_UNAPPLIED_EDIT, True) is False:
        return True
    if mixed and settings.get(SETTING_CONFIRM_MULTI_EDIT, True) is not False:
        return True
    if ask is None:

        def ask() -> tuple[str | None, bool]:
            return MessageBoxHelper(parent).question_with_checkbox(
                UNAPPLIED_QUESTION,
                UNAPPLIED_DONT_ASK,
                title=UNAPPLIED_TITLE,
                buttons=[UNAPPLIED_SAVE, UNAPPLIED_CANCEL],  # Intro, «Guardar»; Esc, «Cancelar»
            )

    clicked, dont_ask = ask()
    accepted = clicked == UNAPPLIED_SAVE
    # «No volver a mostrar» solo cuenta si se guardó (como en «Edición múltiple»)
    if accepted and dont_ask:
        settings.set(SETTING_CONFIRM_UNAPPLIED_EDIT, False)
    return accepted


if __name__ == "__main__":
    # Autoprueba sin ventana (plataforma 'offscreen' de Qt; no se toca settings.json).
    # Ejecutar desde la raíz del proyecto:  python -m ui_helpers.inspector.unapplied_edit
    import os
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from qtpy.QtWidgets import QApplication, QLineEdit, QVBoxLayout

    app = QApplication.instance() or QApplication(sys.argv)

    # Una ventana con el «inspector» (marcado), dos cajas dentro y una cuadrícula fuera
    window = QWidget()
    layout = QVBoxLayout(window)
    panel = QWidget(window)
    panel_layout = QVBoxLayout(panel)
    box, other_box = QLineEdit(panel), QLineEdit(panel)
    panel_layout.addWidget(box)
    panel_layout.addWidget(other_box)
    grid = QLineEdit(window)
    layout.addWidget(panel)
    layout.addWidget(grid)
    mark_edit_scope(panel)
    window.show()
    app.processEvents()
    mouse = Qt.FocusReason.MouseFocusReason

    # 1. Qué hacer según a dónde va el foco y por qué
    assert leave_action(box, mouse, other_box) == APPLY  # otra caja del inspector
    assert leave_action(box, mouse, panel) == APPLY
    assert leave_action(box, mouse, grid) == ASK  # una tarjeta, fuera
    assert leave_action(box, mouse, None) == ASK
    assert leave_action(box, Qt.FocusReason.OtherFocusReason, grid) == ASK  # otro módulo
    assert leave_action(box, Qt.FocusReason.ShortcutFocusReason, grid) == ASK  # Ctrl+F
    assert leave_action(box, Qt.FocusReason.TabFocusReason, grid) == APPLY
    assert leave_action(box, Qt.FocusReason.BacktabFocusReason, None) == APPLY
    for reason in _STAY_REASONS:
        assert leave_action(box, reason, grid) == STAY, reason  # otro programa, un menú...
    assert leave_action(grid, mouse, None) == APPLY  # una caja fuera del inspector
    window.hide()  # la ventana se cierra: como siempre
    assert leave_action(box, Qt.FocusReason.ActiveWindowFocusReason, None) == APPLY
    print("1. Al salir: aplicar, preguntar o nada")

    # 2. La pregunta: con su opción, con «Varios» y con la casilla
    class _Memory:
        def __init__(self) -> None:
            self.data: dict[str, Any] = {}

        def get(self, key: str, default: Any = None) -> Any:
            return self.data.get(key, default)

        def set(self, key: str, value: Any) -> None:
            self.data[key] = value

    asked: list[bool] = []

    def answer(clicked: str | None, dont_ask: bool = False) -> Callable[[], tuple[str | None, bool]]:
        def ask() -> tuple[str | None, bool]:
            asked.append(True)
            return clicked, dont_ask

        return ask

    memory = _Memory()
    assert confirm_unapplied(box, mixed=False, settings=memory, ask=answer(UNAPPLIED_SAVE))
    assert not confirm_unapplied(box, mixed=False, settings=memory, ask=answer(UNAPPLIED_CANCEL))
    assert not confirm_unapplied(box, mixed=False, settings=memory, ask=answer(None))  # cerrado
    assert len(asked) == 3
    # Con «Varios», ya pregunta «Edición múltiple»; si ese está desactivado, este
    assert confirm_unapplied(box, mixed=True, settings=memory, ask=answer(UNAPPLIED_CANCEL))
    assert len(asked) == 3
    memory.set(SETTING_CONFIRM_MULTI_EDIT, False)
    assert not confirm_unapplied(box, mixed=True, settings=memory, ask=answer(UNAPPLIED_CANCEL))
    assert len(asked) == 4
    # «No volver a mostrar» solo cuenta si se guardó
    confirm_unapplied(box, mixed=False, settings=memory, ask=answer(UNAPPLIED_CANCEL, True))
    assert SETTING_CONFIRM_UNAPPLIED_EDIT not in memory.data
    confirm_unapplied(box, mixed=False, settings=memory, ask=answer(UNAPPLIED_SAVE, True))
    assert memory.data[SETTING_CONFIRM_UNAPPLIED_EDIT] is False
    # Desactivada: se guarda sin preguntar
    count = len(asked)
    assert confirm_unapplied(box, mixed=False, settings=memory, ask=answer(UNAPPLIED_CANCEL))
    assert len(asked) == count
    print("2. La pregunta: su opción, «Varios» y «No volver a mostrar»")

    window.deleteLater()
    app.processEvents()
    print("Autoprueba finalizada correctamente.")
