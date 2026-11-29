"""Cambiar o borrar la carátula desde el inspector: los avisos y el trabajo (MUS 9.3b).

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

No sabe nada de la sección: recibe el 'CoverRequest' y usa el coordinador y los mensajes.

1.1.0 El aviso de una imagen que no es cuadrada (acordado con el autor el 29/11/2026).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 9.3b).

Prueba rápida (sin ventana; necesita PySide6):
    python -m controllers.cover_actions
"""

__version__ = "1.1.0"
__all__ = [
    "CHANGE_TITLE",
    "NOT_SQUARE_TITLE",
    "REMOVE_TITLE",
    "CoverActions",
    "change_question",
    "failed_text",
    "not_square_note",
    "not_square_question",
    "remove_question",
]

# Librerías estándar
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtCore import QObject

# Módulos del proyecto
from core.audio.cover_image import image_size, is_image, is_roughly_square
from ui_helpers.helpers.ui_message import MessageBoxHelper
from ui_helpers.inspector.cover_section import CoverRequest

# Los avisos (textos del autor y del asistente, 29/11/2026)
CHANGE_TITLE = "Cambiar la carátula"
REMOVE_TITLE = "Borrar la carátula"
NOT_SQUARE_TITLE = "Carátula no cuadrada"
_CHANGE_BUTTON = "Cambiar"
_ASSIGN_BUTTON = "Asignar"
_REMOVE_BUTTON = "Borrar"
_CANCEL_BUTTON = "Cancelar"
_BAD_IMAGE_TEXT = "La imagen no se puede usar como carátula."


def _songs(count: int) -> str:
    """«1 canción», «12 canciones»."""
    return "1 canción" if count == 1 else f"{count} canciones"


def change_question(count: int, with_cover: int) -> str:
    """El aviso de poner una carátula a varias canciones (ver el docstring del archivo)."""
    text = f"¿Asignar esta carátula a {_songs(count)}?"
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
    return f"¿Borrar la carátula de {_songs(count)}? Se borrará de los archivos."


def failed_text(count: int, removes: bool) -> str:
    """El aviso de las canciones que no se han podido."""
    verb = "borrar" if removes else "cambiar"
    return f"No se ha podido {verb} la carátula de {_songs(count)}."


class CoverActions(QObject):
    """Cambiar o borrar la carátula: avisos y trabajo (ver el docstring del módulo)."""

    def __init__(
        self,
        message_box: MessageBoxHelper,
        jobs: Any,
        *,
        busy_reason: Callable[[], str | None],
        parent: QObject | None = None,
    ) -> None:
        """Args:
        message_box: Ayudante de mensajes de la ventana.
        jobs: El coordinador de los trabajos ('JobCoordinator').
        busy_reason: Por qué ahora no se puede (algo en marcha), o None si se puede.
        parent: Objeto padre.
        """
        super().__init__(parent)
        self._message_box = message_box
        self._jobs = jobs
        self._busy_reason = busy_reason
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

    jobs, box = FakeJobs(), FakeBox()
    busy: list[str | None] = [None]
    actions = CoverActions(box, jobs, busy_reason=lambda: busy[0])  # type: ignore[arg-type]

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
    print("Autoprueba finalizada correctamente.")
