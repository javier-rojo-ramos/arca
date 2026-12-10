"""Lo que se hace con las obras del módulo Vídeo desde la cuadrícula: hoy, cambiar su tipo.

    GridActions.work_kind_change_requested(ids, tipo)   (menú «Tipo de vídeo», VID 2.3)
        └─► VideoWorkActions.request_kind: guarda el tipo en segundo plano
            ('video_works.set_work_kind') → las tarjetas cargadas reciben el tipo nuevo
            (para que el submenú marque el actual) → «Tipo cambiado: 9 vídeos.» en la barra
            de estado (o «No había nada que cambiar.») → la cuadrícula o la barra lateral,
            al día (ver abajo) → 'on_changed' (el inspector, para la fila «Tipo» de «Ficha»,
            VID 3.1b)

El tipo es de la obra (V16): cambiarlo en un episodio lo cambia en toda su serie, así que el
número de vídeos del mensaje puede ser mayor que el de los elegidos. Textos acordados con el
autor el 08/12/2026, como los del menú «Biblioteca». El tipo no sale en la tarjeta, pero sí
en la barra de Vídeo («Tipos» y, sin contar el tipo, «Sin ficha»; VID 5.1a): como con el menú
«Biblioteca», si la cuadrícula muestra una colección fija (una fila de «Tipos») se vuelve a
leer, para que los vídeos salgan o entren (al terminar, la barra se pone al día sola); si
muestra otra cosa, solo se ponen al día los contadores de la barra ('refresh_sidebar').

Aquí irán también, más adelante, «Visto», «Agrupar en una obra» y «Separar» (VID 6).

El controlador principal solo lo crea:
    self._video_work_actions = VideoWorkActions(
        self, self.grid_actions, self.mosaico_model, get_db=lambda: self.db,
        on_error=self._on_grid_save_error,
        on_changed=...,   # vuelve a pedir el inspector
        refresh_sidebar=...,   # los contadores de la barra lateral
    )

1.2.0 Tras cambiar el tipo, la barra de Vídeo al día (VID 5.1a): con una colección fija
      en la cuadrícula (una fila de «Tipos»), se vuelve a leer; si no, 'refresh_sidebar'.
1.1.0 'on_changed': tras cambiar el tipo, el inspector se pone al día (VID 3.1b).
1.0.2 La autoprueba, con la firma de 'set_work_kind_values' de nuevo sin None (VID 3.4a).
1.0.1 La autoprueba, con la firma nueva de 'set_work_kind_values' (admite None).
1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 2.3).

Prueba rápida (desde la raíz del proyecto; sin ventana):
    python -m controllers.video_work_actions
"""

__version__ = "1.2.0"
__all__ = ["NOTHING_CHANGED_TEXT", "VideoWorkActions", "kind_changed_text"]

# Librerías estándar
from collections.abc import Callable
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtCore import QObject
from qtpy.QtWidgets import QWidget

# Módulos del proyecto
from config.app_constants import AppIcons
from core.catalog.grid_source import SourceKind
from core.catalog.video_works import set_work_kind
from ui_helpers.helpers.grid_actions import GridActions
from ui_helpers.helpers.ui_status import message_bar
from ui_helpers.inspector.formatting import media_type_count
from ui_helpers.models.media_grid_model import MediaGridModel

NOTHING_CHANGED_TEXT = "No había nada que cambiar."


def kind_changed_text(count: int) -> str:
    """El mensaje tras cambiar el tipo: «Tipo cambiado: 1 vídeo.», «… 1.204 vídeos.»."""
    return f"Tipo cambiado: {media_type_count('video', count)}."


class VideoWorkActions(QObject):
    """Atiende lo que se pide desde la cuadrícula sobre las obras de Vídeo."""

    def __init__(
        self,
        window: QWidget,
        grid_actions: GridActions,
        model: MediaGridModel,
        *,
        get_db: Callable[[], Any],
        on_error: Callable[[Exception], None],
        on_changed: Callable[[], None] | None = None,
        refresh_sidebar: Callable[[], None] | None = None,
    ) -> None:
        """Conecta las señales del menú de la cuadrícula.

        Args:
            window: Ventana principal (padre de este objeto; tiene la barra de estado).
            grid_actions: Atajos y menú contextual de la cuadrícula.
            model: Modelo de la cuadrícula (las tarjetas cargadas).
            get_db: Devuelve el gestor de la base de datos del catálogo abierto, o None.
            on_error: Qué hacer si no se puede guardar (el del controlador principal: avisa y
                recarga la cuadrícula).
            on_changed: Qué hacer tras cambiar el tipo de algo (volver a pedir el
                inspector: la fila «Tipo» de «Ficha»). Sin cambios, no se llama.
            refresh_sidebar: Pone al día los contadores de la barra lateral (los de «Tipos»),
                si no se vuelve a leer la cuadrícula. Sin cambios, no se llama.
        """
        super().__init__(window)
        self._window = window
        self._model = model
        self._get_db = get_db
        self._on_error = on_error
        self._on_changed = on_changed
        self._refresh_sidebar = refresh_sidebar
        grid_actions.work_kind_change_requested.connect(self.request_kind)

    def request_kind(self, media_ids: list, kind: str) -> None:
        """Menú «Tipo de vídeo»: guarda el tipo de las obras de esos archivos."""
        db = self._get_db()
        if db is None or not media_ids:
            return
        db.execute_async(
            set_work_kind,
            list(media_ids),
            kind,
            on_result=self._on_kind_changed,
            on_error=self._on_error,
        )

    def _on_kind_changed(self, changes: dict[int, str]) -> None:
        """El tipo ya está guardado: las tarjetas cargadas lo reciben y se dice en la barra."""
        if self._get_db() is None:
            return  # el catálogo se ha cerrado mientras tanto
        if not changes:
            message_bar(self._window, NOTHING_CHANGED_TEXT, AppIcons.INFO)
            return
        self._model.set_work_kind_values(changes)
        message_bar(self._window, kind_changed_text(len(changes)), AppIcons.CHECK_CIRCLE)
        # La barra de Vídeo cuenta por tipo (VID 5.1a). Con una colección fija en la
        # cuadrícula (una fila de «Tipos»), los vídeos pueden salir o entrar: se vuelve a leer
        # (al terminar, la barra se pone al día sola, como con el menú «Biblioteca»)
        if self._model.source.kind == SourceKind.SMART:
            self._model.reload()
        elif self._refresh_sidebar is not None:
            self._refresh_sidebar()
        if self._on_changed is not None:
            self._on_changed()


if __name__ == "__main__":
    # Autoprueba sin ventana: la base de datos (en memoria), de verdad; el modelo y el menú,
    # de mentira. Ejecutar desde la raíz del proyecto:
    #     python -m controllers.video_work_actions
    import os
    import sqlite3
    import sys

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import Signal
    from qtpy.QtWidgets import QApplication, QLabel, QMainWindow

    import resources.recursos_rc  # noqa: F401 - los iconos de la barra de estado (:/img/...)
    from core.catalog.catalog_schema import apply_migrations, configure_connection
    from core.catalog.video_works import refresh_video_works

    app = QApplication.instance() or QApplication(sys.argv)

    class FakeDb:
        """'execute_async' (con la firma del gestor) que ejecuta al momento sobre una base de
        datos de verdad, con el commit o el rollback del gestor."""

        def __init__(self, conn: sqlite3.Connection) -> None:
            self.conn = conn

        def execute_async(
            self,
            db_func: Callable[..., Any],
            *args: Any,
            on_result: Callable[[Any], None] | None = None,
            on_error: Callable[[Exception], None] | None = None,
            on_finished: Callable[[], None] | None = None,
            **kwargs: Any,
        ) -> None:
            try:
                result = db_func(self.conn, *args, **kwargs)
                self.conn.commit()
            except Exception as error:  # noqa: BLE001 - como el gestor: va a 'on_error'
                self.conn.rollback()
                if on_error is not None:
                    on_error(error)
            else:
                if on_result is not None:
                    on_result(result)
            if on_finished is not None:
                on_finished()

    class FakeGridActions(QObject):
        work_kind_change_requested = Signal(list, str)

    from core.catalog.grid_source import GridSource, folder_source
    from core.catalog.video_browse import kind_source

    class FakeModel:
        """Apunta lo que recibe 'set_work_kind_values' y las veces que se vuelve a leer
        (con sus firmas); 'source', lo que muestra."""

        def __init__(self) -> None:
            self.received: list[dict[int, str]] = []
            self.reloads = 0
            self.source: GridSource = folder_source(1, "")

        def set_work_kind_values(self, changes: dict[int, str]) -> None:
            self.received.append(dict(changes))

        def reload(self) -> None:
            self.reloads += 1

    conn = sqlite3.connect(":memory:")
    configure_connection(conn)
    apply_migrations(conn)
    conn.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', 'D:/VIDEOS')")
    for relative in ("Series/Alonso/Alonso 1x01.mkv", "Series/Alonso/Alonso 1x02.mkv",
                     "Documentales/Free Solo.mkv"):  # fmt: skip
        conn.execute(
            """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
                   mime_type, file_size, file_mtime_ns, title, library)
               VALUES (1, ?, ?, 'video', 'video/x-matroska', 1, 0, 't', 'video')""",
            (relative, relative.rpartition("/")[2]),
        )
    refresh_video_works(conn)
    conn.commit()

    window = QMainWindow()
    grid = FakeGridActions()
    model = FakeModel()
    db: FakeDb | None = FakeDb(conn)
    errors: list[Exception] = []
    changed: list[bool] = []  # las veces que se avisa (al inspector)
    sidebar_refreshes: list[bool] = []
    actions = VideoWorkActions(
        window, grid, model, get_db=lambda: db, on_error=errors.append,  # type: ignore[arg-type]
        on_changed=lambda: changed.append(True),
        refresh_sidebar=lambda: sidebar_refreshes.append(True),
    )

    def status_text() -> str:
        label = window.statusBar().findChild(QLabel, "CustomMessageText")
        return label.text() if label is not None else ""

    # Un episodio: cambia la serie entera (los dos vídeos)
    grid.work_kind_change_requested.emit([1], "documentary")
    assert model.received == [{1: "documentary", 2: "documentary"}], model.received
    assert status_text() == "Tipo cambiado: 2 vídeos.", status_text()
    assert changed == [True]  # el inspector, avisado
    # Con una carpeta en la cuadrícula, solo los contadores de la barra (VID 5.1a)
    assert sidebar_refreshes == [True] and model.reloads == 0
    # Otra vez lo mismo: nada que cambiar (ni que avisar)
    grid.work_kind_change_requested.emit([2], "documentary")
    assert len(model.received) == 1 and status_text() == NOTHING_CHANGED_TEXT
    assert changed == [True] and sidebar_refreshes == [True] and model.reloads == 0
    # Uno solo, en singular. Con una fila de «Tipos» en la cuadrícula, se vuelve a leer (la
    # barra, al terminar), sin pedir aparte los contadores
    model.source = kind_source("video", "movie")
    grid.work_kind_change_requested.emit([3], "documentary")
    assert model.received[-1] == {3: "documentary"} and status_text() == "Tipo cambiado: 1 vídeo."
    assert model.reloads == 1 and sidebar_refreshes == [True]
    assert kind_changed_text(1204) == "Tipo cambiado: 1.204 vídeos."
    # Un tipo que no está en la lista: al 'on_error' del controlador principal, sin cambios
    grid.work_kind_change_requested.emit([3], "Documental")
    assert len(errors) == 1 and isinstance(errors[0], ValueError) and len(model.received) == 2
    assert len(changed) == 2  # con el error, no se avisa
    # Con el catálogo cerrado, nada
    db = None
    grid.work_kind_change_requested.emit([1], "movie")
    assert len(model.received) == 2 and len(errors) == 1

    actions.deleteLater()
    window.deleteLater()
    conn.close()
    print("Autoprueba finalizada correctamente.")
