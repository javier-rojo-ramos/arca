"""Qué tarjetas están elegidas en la cuadrícula y qué archivo se muestra.

    rows = selected_rows(view.selectionModel())     # [3, 4, 5, 12], en su orden
    row = current_or_first_row(view)                # la actual, la primera elegida, la 0...

Las filas elegidas se leen POR TRAMOS ('selection()'), no con 'selectedIndexes()', que
pregunta al modelo por cada fila: con un Ctrl+A de 15 306 tarjetas, unos 35 ms cada vez
frente a 0,3 ms (medido en la auditoría, docs/AUDITORIA.md, AUD 4.1). El resultado es el
mismo porque las tarjetas del modelo de la cuadrícula siempre se pueden elegir
('selectedIndexes' solo deja fuera las que no). Antes, esto estaba copiado en cada sitio,
casi siempre con 'selectedIndexes'.

Lo usan el inspector, la barra inferior, los atajos y el menú de la cuadrícula, un clic en
una tarjeta (estrellas, marca, selección rápida), las colecciones y las vistas del centro
(la cuadrícula y la individual). El mapa lee los tramos por su cuenta y SIN ORDENAR
('MapController._selected_ids'): con varios tracks elegidos, el activo es el primero de esa
lista, y ordenarla cambiaría cuál es.

1.0.0 Primera versión (AUD 4.1): 'selected_rows' y 'current_or_first_row'.
"""

__version__ = "1.0.0"
__all__ = ["current_or_first_row", "selected_rows"]

# Librerías de terceros (Qt)
from qtpy.QtCore import QItemSelectionModel
from qtpy.QtWidgets import QAbstractItemView


def selected_rows(selection_model: QItemSelectionModel | None) -> list[int]:
    """Filas elegidas, de menor a mayor y sin repetir ([] sin modelo de selección)."""
    if selection_model is None:
        return []
    rows = {
        row
        for span in selection_model.selection()
        for row in range(span.top(), span.bottom() + 1)
    }
    return sorted(rows)


def current_or_first_row(view: QAbstractItemView) -> int:
    """Fila que se muestra: la actual de la vista; si no hay, la primera elegida y, si
    tampoco, la primera de todas. -1 si no hay filas (o la vista no tiene modelo)."""
    model = view.model()
    if model is None or model.rowCount() == 0:
        return -1
    current = view.currentIndex()
    if current.isValid():
        return current.row()
    rows = selected_rows(view.selectionModel())
    return rows[0] if rows else 0


if __name__ == "__main__":
    # Autoprueba sin ventana. Desde la raíz del proyecto:
    #     python -m ui_helpers.helpers.grid_selection
    import os
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import QItemSelection, QStringListModel
    from qtpy.QtWidgets import QApplication, QListView

    app = QApplication.instance() or QApplication(sys.argv)
    Flag = QItemSelectionModel.SelectionFlag

    view = QListView()
    view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    # Sin modelo: ni filas elegidas ni fila que mostrar
    assert selected_rows(view.selectionModel()) == [] and selected_rows(None) == []
    assert current_or_first_row(view) == -1

    model = QStringListModel([f"foto {n}" for n in range(20)], view)
    view.setModel(model)
    selection = view.selectionModel()

    def same_as_qt() -> bool:
        """Lo mismo que se leía antes, fila a fila."""
        return selected_rows(selection) == sorted({i.row() for i in selection.selectedIndexes()})

    # Sin nada elegido ni fila actual: la primera
    assert selected_rows(selection) == [] and current_or_first_row(view) == 0
    # Varios tramos, elegidos en desorden y uno dentro de otro: ordenadas y sin repetir
    for first, last in ((12, 12), (3, 5), (4, 4)):
        span = QItemSelection(model.index(first), model.index(last))
        selection.select(span, Flag.Select)
    assert selected_rows(selection) == [3, 4, 5, 12] and same_as_qt()
    # Sin fila actual, la primera elegida; con ella, la actual
    assert current_or_first_row(view) == 3
    selection.setCurrentIndex(model.index(12), Flag.NoUpdate)
    assert current_or_first_row(view) == 12
    # Quitar una del medio de un tramo
    selection.select(model.index(4), Flag.Deselect)
    assert selected_rows(selection) == [3, 5, 12] and same_as_qt()
    # Todo (Ctrl+A) y nada
    view.selectAll()
    assert selected_rows(selection) == list(range(20)) and same_as_qt()
    selection.clearSelection()
    assert selected_rows(selection) == []
    # Las filas que se borran salen de la selección
    selection.select(QItemSelection(model.index(0), model.index(5)), Flag.Select)
    model.removeRows(2, 2)
    assert selected_rows(selection) == [0, 1, 2, 3] and same_as_qt()
    # Sin filas: -1
    model.setStringList([])
    assert current_or_first_row(view) == -1

    view.deleteLater()
    print("Autoprueba finalizada correctamente.")
