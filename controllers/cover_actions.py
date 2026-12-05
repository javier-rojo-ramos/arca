"""Cambiar, borrar, copiar o extraer la carátula desde el inspector (MUS 9.3b y 9.4).

La sección «Carátula» pide el cambio (un 'CoverRequest', que reenvía
'InspectorController.cover_requested'); aquí se atiende:

    1. Si hay algo en marcha (se añade una carpeta, otro trabajo), se avisa y no se hace nada
       ('busy_reason').
    2. Si lo que se ha soltado o elegido no es una imagen, «La imagen no se puede usar como
       carátula.» ('cover_image.is_image': solo mira la cabecera; la imagen se prepara en el
       trabajo, que también avisa si está dañada).
    3. Los avisos (textos acordados con el autor el 29/11/2026; docs/MOD_MUSICA.md §6):
         - Poner con una canción: sin preguntar (como Mp3tag: se ve al momento).
         - Poner con varias: «Cambiar la carátula», «¿Asignar esta carátula a 12 canciones?»
           y, si alguna tiene, «Se sustituirá la que tienen.» (todas) o «3 tienen otra, que
           se sustituirá.» (algunas); [Cambiar] [Cancelar].
         - Borrar, siempre: «Borrar la carátula», «¿Borrar la carátula de «Vino Tinto»? Se
           borrará del archivo.» o «¿Borrar la carátula de 12 canciones? Se borrará de los
           archivos.»; [Borrar] [Cancelar].
         - Una imagen que NO ES CUADRADA (más de un 10 % de diferencia entre sus lados:
           'cover_image.is_roughly_square'; acordado con el autor el 29/11/2026): con una
           canción, «Carátula no cuadrada», «La imagen no es cuadrada (1 500 × 1 000). Las
           carátulas suelen serlo: en muchos reproductores se verá con bandas o recortada.
           ¿Asignarla igualmente?», [Asignar] [Cancelar]; con varias, en el mismo aviso de
           «Cambiar la carátula», detrás, «La imagen no es cuadrada (1 500 × 1 000): en muchos
           reproductores se verá con bandas o recortada.» (un solo aviso, no dos). Hacerla
           cuadrada (M9), más adelante.
    4. El trabajo «Cambiando la carátula» ('JobCoordinator.start_cover_job'); el
       coordinador relee después las cambiadas y rehace sus miniaturas (y el inspector se
       pone al día al recargarse la cuadrícula).
    5. Al terminar ('covers_finished'), si la imagen no valía, su aviso; si alguna canción no
       se ha podido, «No se ha podido cambiar la carátula de 2 canciones.», con los motivos
       en «Mostrar los detalles...». Cómo ha ido, en la barra de estado (el coordinador).

COPIARLA O EXTRAERLA (MUS 9.4; 'export', con un 'CoverExport' que reenvía
'InspectorController.cover_export_requested'): se lee la carátula del archivo, tal cual
('core/catalog/cover_export.fetch_song_cover', en segundo plano) y:
    - «Copiar carátula»: al portapapeles ('image_sources.copy_cover': pegada en la
      aplicación, la misma imagen; en otros programas, como imagen); «Carátula copiada» en
      la barra de estado.
    - «Extraer carátula…»: la ventana de guardar, en la carpeta de la canción y con
      «folder.jpg» (o la extensión que tenga; pedido por el autor el 29/11/2026). Si ya
      existe, la ventana pregunta. Se guarda tal cual ('save_cover_file', sin quedar a
      medias); «Carátula extraída: «folder.jpg»» en la barra de estado.
    - Si no se puede leer: «No se ha podido copiar la carátula: su disco no está
      conectado.» (o «extraer»; el porqué, de 'CoverUnavailableError'). Si no se puede
      guardar: «No se ha podido guardar la carátula en «folder.jpg».», con el error en
      «Mostrar los detalles...».
No hace falta que se pueda escribir la canción (un WAV, p. ej.), ni espera a otros trabajos.

No sabe nada de la sección: recibe el 'CoverRequest' o el 'CoverExport' y usa el
coordinador, la base de datos y los mensajes.

1.2.1 «1 canción» / «1.204 canciones», con 'formatting.format_songs': los avisos llevan
      el punto de los miles, como el resto de la aplicación (antes, «1204»; AUD 6.3).
1.2.0 Copiar y extraer la carátula ('export', MUS 9.4): 'get_db' y 'window', nuevos.
1.1.0 El aviso de una imagen que no es cuadrada (acordado con el autor el 29/11/2026).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 9.3b).

Prueba rápida (sin ventana; necesita PySide6):
    python -m controllers.cover_actions
"""

__version__ = "1.2.1"
__all__ = [
    "CHANGE_TITLE",
    "EXTRACT_TITLE",
    "NOT_SQUARE_TITLE",
    "REMOVE_TITLE",
    "CoverActions",
    "change_question",
    "export_failed_text",
    "failed_text",
    "not_square_note",
    "not_square_question",
    "remove_question",
]

# Librerías estándar
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import QObject
from qtpy.QtWidgets import QWidget

# Módulos del proyecto
from core.audio.cover_image import image_size, is_image, is_roughly_square
from core.catalog.cover_export import (
    CoverUnavailableError,
    SongCover,
    fetch_song_cover,
    save_cover_file,
)
from ui_helpers.helpers.image_sources import copy_cover
from ui_helpers.helpers.ui_file_dialogs import save_file
from ui_helpers.helpers.ui_message import MessageBoxHelper
from ui_helpers.helpers.ui_status import message_bar
from ui_helpers.inspector.cover_section import CoverExport, CoverRequest
from ui_helpers.inspector.formatting import format_songs

# Los avisos (textos del autor y del asistente, 29/11/2026)
CHANGE_TITLE = "Cambiar la carátula"
REMOVE_TITLE = "Borrar la carátula"
NOT_SQUARE_TITLE = "Carátula no cuadrada"
_CHANGE_BUTTON = "Cambiar"
_ASSIGN_BUTTON = "Asignar"
_REMOVE_BUTTON = "Borrar"
_CANCEL_BUTTON = "Cancelar"
_BAD_IMAGE_TEXT = "La imagen no se puede usar como carátula."
# Copiarla y extraerla (MUS 9.4)
EXTRACT_TITLE = "Extraer carátula"
_COPIED_TEXT = "Carátula copiada"
_UNREADABLE_REASON = "no se puede leer su archivo"


def change_question(count: int, with_cover: int) -> str:
    """El aviso de poner una carátula a varias canciones (ver el docstring del archivo)."""
    text = f"¿Asignar esta carátula a {format_songs(count)}?"
    if with_cover >= count:
        return f"{text} Se sustituirá la que tienen."
    if with_cover == 1:
        return f"{text} 1 tiene otra, que se sustituirá."
    if with_cover:
        return f"{text} {with_cover} tienen otra, que se sustituirá."
    return text


def _size_text(size: tuple[int, int]) -> str:
    """«1 500 × 1 000» (los miles con espacio, como en el resto de la aplicación)."""
    return " × ".join(f"{side:,}".replace(",", " ") for side in size)


def not_square_question(size: tuple[int, int]) -> str:
    """El aviso de una imagen que no es cuadrada, con una canción."""
    return (
        f"La imagen no es cuadrada ({_size_text(size)}). Las carátulas suelen serlo: en "
        "muchos reproductores se verá con bandas o recortada. ¿Asignarla igualmente?"
    )


def not_square_note(size: tuple[int, int]) -> str:
    """Lo que se añade al aviso de varias canciones si la imagen no es cuadrada."""
    return (
        f"La imagen no es cuadrada ({_size_text(size)}): en muchos reproductores se verá "
        "con bandas o recortada."
    )


def remove_question(count: int, title: str) -> str:
    """El aviso de borrar la carátula (ver el docstring del archivo)."""
    if count == 1:
        return f"¿Borrar la carátula de «{title}»? Se borrará del archivo."
    return f"¿Borrar la carátula de {format_songs(count)}? Se borrará de los archivos."


def export_failed_text(to_file: bool, reason: str) -> str:
    """El aviso de una carátula que no se puede copiar o extraer, con el porqué."""
    verb = "extraer" if to_file else "copiar"
    return f"No se ha podido {verb} la carátula: {reason}."


def failed_text(count: int, removes: bool) -> str:
    """El aviso de las canciones que no se han podido."""
    verb = "borrar" if removes else "cambiar"
    return f"No se ha podido {verb} la carátula de {format_songs(count)}."


class CoverActions(QObject):
    """Cambiar, borrar, copiar o extraer la carátula (ver el docstring del módulo)."""

    def __init__(
        self,
        message_box: MessageBoxHelper,
        jobs: Any,
        *,
        busy_reason: Callable[[], str | None],
        get_db: Callable[[], Any],
        window: QWidget | None,
        parent: QObject | None = None,
    ) -> None:
        """Args:
        message_box: Ayudante de mensajes de la ventana.
        jobs: El coordinador de los trabajos ('JobCoordinator').
        busy_reason: Por qué ahora no se puede (algo en marcha), o None si se puede.
        get_db: Devuelve el gestor de la base de datos del catálogo abierto, o None.
        window: La ventana principal (la de guardar se centra en ella; su barra de
            estado). None en las autopruebas: sin barra de estado.
        parent: Objeto padre.
        """
        super().__init__(parent)
        self._message_box = message_box
        self._jobs = jobs
        self._busy_reason = busy_reason
        self._get_db = get_db
        self._window = window
        jobs.covers_finished.connect(self._on_finished)

    def request(self, request: object) -> None:
        """La sección pide cambiar o borrar la carátula (un 'CoverRequest')."""
        if not isinstance(request, CoverRequest) or not request.media_ids:
            return
        if not getattr(self._jobs, "is_attached", True):
            return  # el catálogo se ha cerrado mientras tanto
        reason = self._busy_reason()
        if reason:
            self._message_box.info(f"Ahora no se puede cambiar la carátula. {reason}")
            return
        image = request.image
        if image is not None and not is_image(image):
            self._message_box.warning(_BAD_IMAGE_TEXT)
            return
        if not self._confirm(request, _not_square_size(image)):
            return
        self._jobs.start_cover_job(list(request.media_ids), image)

    def _confirm(self, request: CoverRequest, not_square: tuple[int, int] | None) -> bool:
        """Los avisos (ver el docstring del módulo); True si se sigue. 'not_square': el
        tamaño de la imagen si no es cuadrada; None si lo es (o se borra)."""
        count = len(request.media_ids)
        if request.image is None:
            clicked = self._message_box.question(
                remove_question(count, request.title),
                title=REMOVE_TITLE,
                buttons=[_REMOVE_BUTTON, _CANCEL_BUTTON],
            )
            return clicked == _REMOVE_BUTTON
        if count == 1:
            if not_square is None:
                return True  # una canción: sin preguntar
            clicked = self._message_box.question(
                not_square_question(not_square),
                title=NOT_SQUARE_TITLE,
                buttons=[_ASSIGN_BUTTON, _CANCEL_BUTTON],
            )
            return clicked == _ASSIGN_BUTTON
        text = change_question(count, request.with_cover)
        if not_square is not None:
            text += "\n\n" + not_square_note(not_square)  # un solo aviso, no dos
        clicked = self._message_box.question(
            text, title=CHANGE_TITLE, buttons=[_CHANGE_BUTTON, _CANCEL_BUTTON]
        )
        return clicked == _CHANGE_BUTTON

    # -------------------------------------------------------------------------
    # Copiarla o extraerla (MUS 9.4)
    # -------------------------------------------------------------------------

    def export(self, request: object) -> None:
        """La sección pide copiar o extraer la carátula (un 'CoverExport'): se lee del
        archivo en segundo plano."""
        if not isinstance(request, CoverExport):
            return
        db = self._get_db()
        if db is None:
            return
        to_file = request.to_file
        db.execute_async(
            fetch_song_cover,
            request.media_id,
            on_result=lambda cover: self._on_cover(cover, to_file),
            on_error=lambda error: self._on_cover_error(error, to_file),
        )

    def _on_cover(self, cover: SongCover, to_file: bool) -> None:
        """Ha llegado la carátula: al portapapeles o, con la ventana de guardar, a un
        archivo."""
        if self._get_db() is None:
            return  # el catálogo se ha cerrado mientras tanto
        if not to_file:
            if copy_cover(cover.data):
                self._status(_COPIED_TEXT)
            else:  # Qt no sabe abrirla (Pillow sí): no debería pasar
                self._message_box.warning(export_failed_text(False, "no es una imagen conocida"))
            return
        kind = cover.mime.split("/")[-1].upper()  # «JPEG»
        chosen = save_file(
            self._window,
            EXTRACT_TITLE,
            f"Imagen {kind} (*.{cover.extension})",
            initial_path=str(cover.folder / cover.file_name),
        )
        if not chosen:
            return
        path = Path(chosen)
        if not path.suffix:  # sin extensión (otros sistemas no la añaden): la suya
            path = path.with_name(f"{path.name}.{cover.extension}")
        try:
            save_cover_file(path, cover.data)
        except OSError as error:
            logger.warning(f"No se ha podido guardar la carátula en {path}: {error}")
            self._message_box.warning(
                f"No se ha podido guardar la carátula en «{path.name}».", details=str(error)
            )
            return
        logger.info(f"Carátula extraída en {path}")
        self._status(f"Carátula extraída: «{path.name}»")

    def _on_cover_error(self, error: Exception, to_file: bool) -> None:
        """No se ha podido leer la carátula: el aviso, con el porqué."""
        if self._get_db() is None:
            return
        if isinstance(error, CoverUnavailableError):
            reason = str(error)
        else:
            logger.error(f"No se ha podido leer la carátula: {error}")
            reason = _UNREADABLE_REASON
        self._message_box.warning(export_failed_text(to_file, reason))

    def _status(self, text: str) -> None:
        """Un mensaje en la barra de estado de la ventana (si la hay)."""
        if self._window is not None:
            message_bar(self._window, text)

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _on_finished(self, result: object) -> None:
        """Terminó el trabajo: los avisos de lo que no se ha podido."""
        image_error = getattr(result, "image_error", None)
        if image_error:
            self._message_box.warning(_BAD_IMAGE_TEXT, details=str(image_error))
            return
        errors = list(getattr(result, "errors", ()))
        if errors:
            details = "\n".join(f"{name}: {reason}" for _media_id, name, reason in errors)
            removes = bool(getattr(result, "removes", False))
            self._message_box.warning(failed_text(len(errors), removes), details=details)


def _not_square_size(image: Path | bytes | None) -> tuple[int, int] | None:
    """El tamaño de la imagen si no es cuadrada (para el aviso); None si lo es, si no se
    sabe o si se borra la carátula."""
    if image is None:
        return None
    size = image_size(image)
    return size if size is not None and not is_roughly_square(size) else None


if __name__ == "__main__":
    # Autoprueba sin ventana: el coordinador y los mensajes son de mentira.
    # Ejecutar desde la raíz del proyecto:  python -m controllers.cover_actions
    import os
    import sys
    import tempfile
    from types import SimpleNamespace

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import Signal
    from qtpy.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)

    # 1. Los textos
    ask = "¿Asignar esta carátula a 12 canciones?"
    assert change_question(12, 12) == f"{ask} Se sustituirá la que tienen."
    assert change_question(12, 3) == f"{ask} 3 tienen otra, que se sustituirá."
    assert change_question(12, 1) == f"{ask} 1 tiene otra, que se sustituirá."
    assert change_question(2, 0) == "¿Asignar esta carátula a 2 canciones?"
    assert change_question(1204, 0) == "¿Asignar esta carátula a 1.204 canciones?"
    one = remove_question(1, "Vino Tinto")
    assert one == "¿Borrar la carátula de «Vino Tinto»? Se borrará del archivo.", one
    many = remove_question(12, "")
    assert many == "¿Borrar la carátula de 12 canciones? Se borrará de los archivos.", many
    assert failed_text(2, False) == "No se ha podido cambiar la carátula de 2 canciones."
    assert failed_text(1, True) == "No se ha podido borrar la carátula de 1 canción."
    print("1. Los textos")

    class FakeJobs(QObject):
        covers_finished = Signal(object)

        def __init__(self) -> None:
            super().__init__()
            self.is_attached = True
            self.started: list[tuple[list[int], object]] = []

        def start_cover_job(self, media_ids: list[int], image: object) -> None:
            self.started.append((media_ids, image))

    class FakeBox:
        def __init__(self) -> None:
            self.shown: list[tuple[str, str, str | None]] = []
            self.answer: str | None = None

        def question(self, text: str, title: str | None = None, **_kwargs: object) -> str | None:
            self.shown.append(("question", text, title))
            return self.answer

        def warning(self, text: str, details: str | None = None, **_kwargs: object) -> None:
            self.shown.append(("warning", text, details))

        def info(self, text: str, **_kwargs: object) -> None:
            self.shown.append(("info", text, None))

    class FakeDB:
        """Como 'DBManager.execute_async', pero en el acto y con una conexión dada."""

        def __init__(self, conn: Any) -> None:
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
            except (CoverUnavailableError, RuntimeError) as error:  # los de la prueba
                if on_error is not None:
                    on_error(error)
            else:
                if on_result is not None:
                    on_result(result)
            if on_finished is not None:
                on_finished()

    jobs, box = FakeJobs(), FakeBox()
    busy: list[str | None] = [None]
    database: list[Any] = [None]
    actions = CoverActions(
        box, jobs, busy_reason=lambda: busy[0], get_db=lambda: database[0], window=None,
    )  # type: ignore[arg-type]  # fmt: skip

    with tempfile.TemporaryDirectory(prefix="arca_cover_actions_") as folder:
        from PIL import Image

        image_path = Path(folder) / "portada.png"
        Image.new("RGB", (8, 8)).save(image_path)
        wide_path = Path(folder) / "apaisada.png"
        Image.new("RGB", (1500, 1000)).save(wide_path)
        text_path = Path(folder) / "nota.txt"
        text_path.write_text("hola")

        # 2. Una canción: sin preguntar; varias: pregunta (con «Cancelar», nada)
        actions.request(CoverRequest((5,), image_path, 1, "Vino Tinto"))
        assert jobs.started == [([5], image_path)] and box.shown == []
        box.answer = "Cancelar"
        actions.request(CoverRequest((5, 6, 7), image_path, 3, ""))
        assert len(jobs.started) == 1 and box.shown[-1][2] == CHANGE_TITLE
        assert box.shown[-1][1].endswith("Se sustituirá la que tienen.")
        box.answer = "Cambiar"
        actions.request(CoverRequest((5, 6, 7), image_path, 3, ""))
        assert jobs.started[-1] == ([5, 6, 7], image_path)
        print("2. Poner: una sin preguntar; varias, con su aviso")

        # 3. Borrar: siempre pregunta (aquí, con el título)
        box.answer = "Borrar"
        actions.request(CoverRequest((5,), None, 1, "Vino Tinto"))
        assert box.shown[-1] == ("question", remove_question(1, "Vino Tinto"), REMOVE_TITLE)
        assert jobs.started[-1] == ([5], None)
        print("3. Borrar: siempre pregunta")

        # 4. Lo que no es una imagen, o algo en marcha: el aviso y nada más
        started = len(jobs.started)
        actions.request(CoverRequest((5,), text_path, 1, "Vino Tinto"))
        assert box.shown[-1] == ("warning", _BAD_IMAGE_TEXT, None)
        busy[0] = "Hay un trabajo en marcha: «Eliminando»."
        actions.request(CoverRequest((5,), image_path, 1, "Vino Tinto"))
        assert box.shown[-1][0] == "info" and "«Eliminando»" in box.shown[-1][1]
        assert len(jobs.started) == started
        busy[0] = None
        print("4. Lo que no es una imagen, o algo en marcha: aviso")

        # 4b. Una imagen que no es cuadrada: con una canción, su aviso; con varias, en el
        #     mismo aviso de «Cambiar la carátula»
        assert not_square_question((1500, 1000)).startswith(
            "La imagen no es cuadrada (1 500 × 1 000). Las carátulas suelen serlo:"
        )
        started = len(jobs.started)
        box.answer = "Cancelar"
        actions.request(CoverRequest((5,), wide_path, 1, "Vino Tinto"))
        assert box.shown[-1] == ("question", not_square_question((1500, 1000)), NOT_SQUARE_TITLE)
        assert len(jobs.started) == started
        box.answer = "Asignar"
        actions.request(CoverRequest((5,), wide_path, 1, "Vino Tinto"))
        assert jobs.started[-1] == ([5], wide_path)
        box.answer = "Cambiar"
        actions.request(CoverRequest((5, 6), wide_path, 2, ""))
        kind, text, title = box.shown[-1]
        assert title == CHANGE_TITLE and text.endswith(not_square_note((1500, 1000)))
        assert text.startswith(change_question(2, 2)) and jobs.started[-1] == ([5, 6], wide_path)
        print("4b. Una imagen que no es cuadrada: su aviso")

    # 5. Al terminar: lo que no se ha podido, con los motivos; la imagen dañada
    jobs.covers_finished.emit(SimpleNamespace(
        image_error=None, removes=False, errors=[(5, "a.mp3", "de solo lectura")],
    ))  # fmt: skip
    assert box.shown[-1] == ("warning", failed_text(1, False), "a.mp3: de solo lectura")
    jobs.covers_finished.emit(SimpleNamespace(image_error="La imagen está dañada", errors=[]))
    assert box.shown[-1] == ("warning", _BAD_IMAGE_TEXT, "La imagen está dañada")
    count = len(box.shown)
    jobs.covers_finished.emit(SimpleNamespace(image_error=None, errors=[]))
    assert len(box.shown) == count  # todo bien: sin aviso (lo dice la barra de estado)
    print("5. Al terminar: los avisos de lo que no se ha podido")

    # 6. Copiar y extraer: se lee del archivo (aquí, 'fetch_song_cover' de mentira)
    from qtpy.QtGui import QGuiApplication

    import core.catalog.cover_export as cover_export_module

    with tempfile.TemporaryDirectory(prefix="arca_cover_actions_") as folder:
        import io

        buffer = io.BytesIO()
        Image.new("RGB", (16, 16), (200, 30, 30)).save(buffer, "JPEG")
        jpeg = buffer.getvalue()
        album = Path(folder) / "Disco"
        album.mkdir()

        def fake_fetch(conn: Any, media_id: int) -> SongCover:
            if media_id == 66:
                raise CoverUnavailableError("su disco no está conectado")
            if media_id == 67:
                raise RuntimeError("algo raro")
            return SongCover(jpeg, "image/jpeg", "jpg", album)

        fetch_song_cover = fake_fetch  # el que usa 'export' (este es el módulo principal)
        database[0] = FakeDB(None)
        chosen: list[tuple[str, str, str | None]] = []
        answer: list[str | None] = [None]

        def fake_save(parent: Any, title: str = "", file_filter: str = "",
                      initial_path: str | None = None) -> str | None:  # fmt: skip
            chosen.append((title, file_filter, initial_path))
            return answer[0]

        save_file = fake_save
        # Copiar: al portapapeles (el de 'offscreen'), tal cual
        actions.export(CoverExport(5, False))
        assert bytes(QGuiApplication.clipboard().mimeData().data("application/x-arca-cover")
                     .data()) == jpeg  # fmt: skip
        # Extraer: la ventana, en la carpeta de la canción y con «folder.jpg»; cancelada, nada
        actions.export(CoverExport(5, True))
        assert chosen[-1] == (EXTRACT_TITLE, "Imagen JPEG (*.jpg)", str(album / "folder.jpg"))
        assert not (album / "folder.jpg").exists()
        answer[0] = (album / "folder.jpg").as_posix()
        actions.export(CoverExport(5, True))
        assert (album / "folder.jpg").read_bytes() == jpeg
        answer[0] = (album / "sin extension").as_posix()  # sin extensión: la suya
        actions.export(CoverExport(5, True))
        assert (album / "sin extension.jpg").read_bytes() == jpeg
        answer[0] = (album / "no existe" / "folder.jpg").as_posix()
        actions.export(CoverExport(5, True))
        assert box.shown[-1][0] == "warning"
        assert box.shown[-1][1] == "No se ha podido guardar la carátula en «folder.jpg»."
        # Si no se puede leer: el porqué (o, si es otra cosa, el genérico)
        actions.export(CoverExport(66, False))
        assert box.shown[-1][1] == "No se ha podido copiar la carátula: su disco no está conectado."
        actions.export(CoverExport(67, True))
        assert box.shown[-1][1] == export_failed_text(True, _UNREADABLE_REASON)
        # Con el catálogo cerrado, nada
        count = len(box.shown)
        database[0] = None
        actions.export(CoverExport(66, True))
        assert len(box.shown) == count
        QGuiApplication.clipboard().clear()
        assert cover_export_module.fetch_song_cover is not fake_fetch  # el del módulo, intacto
    print("6. Copiar y extraer: tal cual, en «folder.jpg»; si no se puede, el porqué")
    print("Autoprueba finalizada correctamente.")
