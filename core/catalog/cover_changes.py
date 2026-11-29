"""Cambiar la carátula de unas canciones, dentro de sus archivos: el trabajo (MUS 9.3a).

Este módulo NO depende de Qt. Es un TRABAJO LARGO ('JobManager.start'): recibe la conexión,
guarda por tandas ('commit' cada '_BATCH' canciones cambiadas) y obedece su 'cancel_event'
entre canción y canción. Lo lanza el coordinador de trabajos («Cambiando la carátula»;
'controllers/job_coordinator.start_cover_job'), que no deja correr nada más a la vez y, al
terminar, relee las canciones cambiadas y rehace sus miniaturas.

    result = change_covers(conn, [12, 15], CoverEdit(imagen, "image/jpeg"), preferida)
    result = change_covers_from_image(conn, [12, 15], Path("portada.webp"), preferida)
    result.changed      # los 'id' cuya carátula ha cambiado
    result.unchanged    # los que ya la tenían así (el archivo no se toca)
    result.skipped      # (id, nombre, motivo): no se han intentado
    result.errors       # (id, nombre, motivo): no se ha podido (el archivo, como estaba)
    result.cancelled
    result.image_error  # la imagen no se ha podido usar (con 'change_covers_from_image')

    cover_skip_reason(media_type, extension, is_missing, is_online)   # el motivo, o None

POR CADA CANCIÓN (docs/MOD_MUSICA.md §6, «Al guardarla»; acordado con el autor el
29/11/2026):
    - Se salta, sin tocarla ('cover_skip_reason'), si no es una canción, si su disco no está
      conectado, si falta su archivo o si su formato no guarda sus etiquetas en el archivo
      (destino AUDIO_TAGS de 'core/userdata/policy.py': MP3, FLAC, Ogg, Opus y M4A).
    - La carátula, con el motor ('core/audio/tag_writer.write_tags', con la carátula y nada
      más): temporal, comprobación y sustitución; si algo falla, el original, como estaba.
      Con la etiqueta preferida de los MP3 (la de las Opciones), por si le falta el ID3v2.
    - Si el archivo ha cambiado: en el catálogo, su tamaño y su fecha nuevos (así el escáner
      no lo toma por un cambio de fuera) y que se relea ('scan_version = 0': su carátula,
      su huella...) y se rehaga su miniatura ('thumbnail_status = 0'); sus huellas de
      contenido, a NULL. Como cuando la escritura ve un cambio de fuera ('sync', 'rescan').
Nunca lanza una excepción por una canción: lo que falla se anota y el resto sigue.

LA IMAGEN SIN PREPARAR ('change_covers_from_image', MUS 9.3b): la que elige el usuario
(un archivo, el portapapeles...) se prepara ('cover_image.prepare_cover') en el hilo del
trabajo, no en el de la ventana: una foto grande tarda. Si no se puede usar, no se toca
ninguna canción y el motivo va a 'image_error'.

1.1.0 'change_covers_from_image': la imagen se prepara en el trabajo; 'image_error'
      (MUS 9.3b).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 9.3a).

Prueba rápida (desde la raíz del proyecto; un catálogo temporal con MP3 mínimos):
    python -m core.catalog.cover_changes
"""

__version__ = "1.1.0"
__all__ = ["CoverChangeResult", "change_covers", "change_covers_from_image", "cover_skip_reason"]

# Librerías estándar
import sqlite3
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

# Librerías de terceros
from loguru import logger

# Módulos del proyecto
from core.audio.cover_image import CoverImageError, cover_from_file, prepare_cover
from core.audio.tag_set import DEFAULT_MP3_TAGS, TagSet
from core.audio.tag_writer import AudioWriteError, write_tags
from core.audio.write_base import CoverEdit
from core.catalog.media_types import MediaType
from core.jobs.progress import JobProgress
from core.userdata.policy import UserDataDestination, destination_for

# Cuántas canciones cambiadas se guardan en el catálogo de una vez
_BATCH = 20
# Cuántos 'id' van en cada consulta (SQLite limita los parámetros de una sentencia)
_CHUNK = 500


@dataclass(slots=True)
class CoverChangeResult:
    """Cómo ha ido cambiar la carátula (ver el docstring del archivo).

    Attributes:
        removes: True si se borraba la carátula (para los textos).
        changed: Los 'id' cuya carátula ha cambiado.
        unchanged: Los que ya la tenían así.
        skipped: (id, nombre del archivo, motivo) de los que no se han intentado.
        errors: (id, nombre del archivo, motivo) de los que no se ha podido.
        cancelled: True si se canceló (lo que faltaba, sin tocar).
        image_error: Por qué la imagen no se ha podido usar (no se ha tocado ninguna); None
            si se ha podido.
    """

    removes: bool = False
    changed: list[int] = field(default_factory=list)
    unchanged: list[int] = field(default_factory=list)
    skipped: list[tuple[int, str, str]] = field(default_factory=list)
    errors: list[tuple[int, str, str]] = field(default_factory=list)
    cancelled: bool = False
    image_error: str | None = None

    @property
    def has_warnings(self) -> bool:
        """True si algo no se ha podido (se avisa con otro icono)."""
        return bool(self.errors) or self.image_error is not None

    def status_text(self) -> str:
        """El mensaje de la barra de estado al terminar (vacío si no había nada que hacer)."""
        if self.image_error is not None:
            return "La imagen no se puede usar como carátula"
        done = len(self.changed)
        if done:
            verb = "borrada" if self.removes else "cambiada"
            parts = [f"Carátula {verb}: {done} {_songs_text(done)}"]
        elif self.errors:
            verb = "borrar" if self.removes else "cambiar"
            parts = [f"No se ha podido {verb} la carátula"]
        elif self.unchanged:
            parts = ["Ya no tenían carátula" if self.removes else "Ya tenían esa carátula"]
        else:
            parts = []
        if done and self.errors:
            parts.append(f"{len(self.errors)} sin poder")
        if self.cancelled:
            parts.append("cancelado")
        return ", ".join(parts)


def _songs_text(count: int) -> str:
    """«canción» o «canciones», según cuántas."""
    return "canción" if count == 1 else "canciones"


@dataclass(frozen=True, slots=True)
class _Song:
    """Lo que hace falta de una canción para cambiar su carátula."""

    media_id: int
    file_name: str
    path: Path
    skip_reason: str | None


def cover_skip_reason(
    media_type: str | None, extension: str | None, is_missing: bool, is_online: bool
) -> str | None:
    """Por qué no se puede cambiar la carátula de un archivo del catálogo; None si se puede.
    También para la interfaz (MUS 9.3b), que lo enseña al pasar el ratón."""
    if media_type != MediaType.AUDIO.value:
        return "no es una canción"
    if not is_online:
        return "su disco no está conectado"
    if is_missing:
        return "no se encuentra su archivo"
    if destination_for(extension or "") != UserDataDestination.AUDIO_TAGS:
        kind = (extension or "").upper() or "archivos sin extensión"
        return f"no se escribe la carátula de los {kind}"
    return None


def change_covers(
    conn: sqlite3.Connection,
    media_ids: Sequence[int],
    cover: CoverEdit,
    preferred: TagSet = DEFAULT_MP3_TAGS,
    *,
    progress: Callable[[JobProgress], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> CoverChangeResult:
    """Pone (o borra) la carátula de esas canciones, en sus archivos (un trabajo para
    'JobManager.start'; ver el docstring del archivo).

    Args:
        conn: Conexión al catálogo (se guarda por tandas).
        media_ids: Las canciones ('id' de 'media_items'); los repetidos cuentan una vez.
        cover: La carátula nueva, ya preparada ('cover_image.prepare_cover'), o borrarla.
        preferred: La etiqueta preferida de los MP3 (la de las Opciones).
    """
    result = CoverChangeResult(removes=cover.removes)
    songs = _songs(conn, media_ids)
    total = len(songs)
    if progress:
        progress(JobProgress(0, total))
    unsaved = 0
    for done, song in enumerate(songs, start=1):
        if cancel_event is not None and cancel_event.is_set():
            result.cancelled = True
            break
        if song.skip_reason is not None:
            result.skipped.append((song.media_id, song.file_name, song.skip_reason))
        else:
            try:
                written = write_tags(song.path, {}, preferred, cover=cover).written
            except AudioWriteError as error:
                result.errors.append((song.media_id, song.file_name, str(error)))
            except Exception as error:  # noqa: BLE001 - una canción no debe parar a las demás
                logger.opt(exception=True).error(f"Error inesperado con la carátula de {song.path}")
                result.errors.append((song.media_id, song.file_name, str(error)))
            else:
                if written:
                    _mark_changed(conn, song)
                    result.changed.append(song.media_id)
                    unsaved += 1
                else:
                    result.unchanged.append(song.media_id)
        if unsaved >= _BATCH:
            conn.commit()
            unsaved = 0
        if progress:
            progress(JobProgress(done, total, song.file_name))
    conn.commit()

    logger.info(f"Cambiar la carátula: {result.status_text()}")
    for _media_id, name, reason in result.skipped:
        logger.info(f"Carátula: omitido {name}: {reason}")
    for _media_id, name, reason in result.errors:
        logger.warning(f"Carátula: no se pudo en {name}: {reason}")
    return result


def change_covers_from_image(
    conn: sqlite3.Connection,
    media_ids: Sequence[int],
    image: bytes | Path | None,
    preferred: TagSet = DEFAULT_MP3_TAGS,
    *,
    progress: Callable[[JobProgress], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> CoverChangeResult:
    """Lo mismo que 'change_covers', preparando antes la imagen en el hilo del trabajo.

    Args:
        image: La imagen que ha elegido el usuario (sus bytes o su archivo), sin preparar;
            None para borrar la carátula. Si no se puede usar, no se toca ninguna canción
            ('image_error').
    """
    if image is None:
        cover = CoverEdit(None)
    else:
        try:
            prepared = cover_from_file(image) if isinstance(image, Path) else prepare_cover(image)
        except CoverImageError as error:
            logger.warning(f"Carátula: la imagen no se puede usar: {error}")
            return CoverChangeResult(image_error=str(error))
        cover = CoverEdit(prepared.data, prepared.mime)
    return change_covers(
        conn, media_ids, cover, preferred, progress=progress, cancel_event=cancel_event
    )


def _songs(conn: sqlite3.Connection, media_ids: Sequence[int]) -> list[_Song]:
    """Las canciones de esos 'id', en su orden y sin repetir, con su ruta y si se saltan."""
    ids = list(dict.fromkeys(int(media_id) for media_id in media_ids))
    found: dict[int, _Song] = {}
    for start in range(0, len(ids), _CHUNK):
        chunk = ids[start : start + _CHUNK]
        marks = ",".join("?" * len(chunk))
        rows = conn.execute(
            f"""SELECT m.id, m.file_name, m.media_type, m.file_extension, m.is_missing,
                       l.is_online, l.absolute_path, m.relative_path
                  FROM media_items AS m
                  JOIN storage_locations AS l ON l.id = m.storage_location_id
                 WHERE m.id IN ({marks})""",  # solo se interpolan '?'
            chunk,
        )
        for media_id, name, media_type, extension, missing, online, root, relative in rows:
            reason = cover_skip_reason(media_type, extension, bool(missing), bool(online))
            found[media_id] = _Song(media_id, name, Path(root) / relative, reason)
    return [found[media_id] for media_id in ids if media_id in found]


def _mark_changed(conn: sqlite3.Connection, song: _Song) -> None:
    """Lo que cambia en el catálogo cuando se ha escrito la carátula (ver el docstring)."""
    try:
        state = song.path.stat()
        size, mtime = state.st_size, state.st_mtime_ns
    except OSError:
        size, mtime = None, None  # se verá al releerlo
    conn.execute(
        """UPDATE media_items
              SET file_size = COALESCE(?, file_size),
                  file_mtime_ns = COALESCE(?, file_mtime_ns),
                  scan_version = 0,
                  thumbnail_status = 0, thumbnail_mtime_ns = NULL,
                  hash_partial = NULL, hash_full = NULL, hash_verified_at = NULL
            WHERE id = ?""",
        (size, mtime, song.media_id),
    )


if __name__ == "__main__":
    # Autoprueba con un catálogo en memoria y MP3 mínimos en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.cover_changes
    import os
    import stat
    import tempfile

    from core.audio.tag_reader import read_cover
    from core.catalog.catalog_schema import apply_migrations, configure_connection

    jpeg = b"\xff\xd8\xff\xe0" + b"nueva" * 50
    new_cover = CoverEdit(jpeg, "image/jpeg")
    audio = b"\xff\xfb\x90\x00" + bytes(413)  # una trama de silencio (MPEG-1 Layer III)

    with tempfile.TemporaryDirectory(prefix="arca_cover_changes_") as folder:
        root = Path(folder)
        offline_root = root / "desconectado"
        db = sqlite3.connect(":memory:")
        configure_connection(db)
        apply_migrations(db)
        db.execute(
            "INSERT INTO storage_locations(id, name, absolute_path) VALUES (1, 'M', ?)",
            (str(root),),
        )
        db.execute(
            "INSERT INTO storage_locations(id, name, absolute_path, is_online) "
            "VALUES (2, 'D', ?, 0)",
            (str(offline_root),),
        )

        def add(media_id: int, name: str, media_type: str = "audio", *, location: int = 1,
                missing: int = 0, content: bytes | None = audio) -> Path:
            """Un elemento del catálogo y, si se da su contenido, su archivo."""
            path = (root if location == 1 else offline_root) / name
            if content is not None and location == 1:
                path.write_bytes(content * 40)
            db.execute(
                """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                        title, file_extension, media_type, mime_type, file_size,
                        file_mtime_ns, is_missing, scan_version, thumbnail_status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'x/x', 1, 1, ?, 5, 2)""",
                (media_id, location, name, name, name, Path(name).suffix[1:], media_type, missing),
            )
            return path

        first = add(1, "una.mp3")
        second = add(2, "dos.mp3")
        add(3, "sonido.wav", content=b"RIFF")  # un formato que no se escribe
        add(4, "foto.jpg", "photo", content=b"x")  # no es una canción
        add(5, "ausente.mp3", missing=1, content=None)
        add(6, "lejos.mp3", location=2, content=None)
        locked = add(7, "solo_lectura.mp3")
        os.chmod(locked, stat.S_IREAD)  # no se puede escribir: un error, no se para
        db.commit()

        # --- 1. Las que se pueden, cambiadas; las demás, saltadas con su motivo o con error
        seen: list[JobProgress] = []
        result = change_covers(db, [1, 2, 3, 4, 5, 6, 7, 1], new_cover, progress=seen.append)
        assert result.changed == [1, 2] and result.unchanged == [], result
        assert [(i, reason) for i, _name, reason in result.skipped] == [
            (3, "no se escribe la carátula de los WAV"), (4, "no es una canción"),
            (5, "no se encuentra su archivo"), (6, "su disco no está conectado"),
        ], result.skipped  # fmt: skip
        assert [i for i, _name, _reason in result.errors] == [7] and result.has_warnings
        assert "de solo lectura" in result.errors[0][2], result.errors
        assert read_cover(first) == jpeg and read_cover(second) == jpeg
        assert seen[0] == JobProgress(0, 7) and seen[-1].done == 7  # los repetidos, una vez
        assert result.status_text() == "Carátula cambiada: 2 canciones, 1 sin poder"
        # En el catálogo: su tamaño y su fecha nuevos, que se relean y su miniatura de nuevo
        size, mtime, version, thumb = db.execute(
            "SELECT file_size, file_mtime_ns, scan_version, thumbnail_status "
            "FROM media_items WHERE id = 1"
        ).fetchone()
        assert (size, mtime) == (first.stat().st_size, first.stat().st_mtime_ns)
        assert (version, thumb) == (0, 0)
        untouched = db.execute(
            "SELECT scan_version, thumbnail_status FROM media_items WHERE id IN (3, 7)"
        ).fetchall()
        assert untouched == [(5, 2), (5, 2)], untouched  # las no cambiadas, igual
        print("1. Cambiadas, saltadas con su motivo y con error, y el catálogo al día")

        # --- 2. Otra vez lo mismo: ya la tienen (no se tocan); borrarla; cancelar
        db.execute("UPDATE media_items SET scan_version = 5, thumbnail_status = 2")
        again = change_covers(db, [1, 2], new_cover)
        assert again.changed == [] and again.unchanged == [1, 2]
        assert db.execute("SELECT scan_version FROM media_items WHERE id = 1").fetchone() == (5,)
        removed = change_covers(db, [1], CoverEdit(None))
        assert removed.changed == [1] and read_cover(first) is None and read_cover(second) == jpeg
        assert removed.status_text() == "Carátula borrada: 1 canción"
        cancel = threading.Event()
        cancel.set()
        stopped = change_covers(db, [2], CoverEdit(None), cancel_event=cancel)
        assert stopped.cancelled and stopped.changed == [] and read_cover(second) == jpeg
        assert change_covers(db, [], new_cover).status_text() == ""  # nada que hacer: sin aviso
        assert again.status_text() == "Ya tenían esa carátula"
        assert stopped.status_text() == "cancelado"
        failed = CoverChangeResult(errors=[(9, "x.mp3", "roto")])
        assert failed.status_text() == "No se ha podido cambiar la carátula"
        print("2. Lo mismo otra vez, borrarla y cancelar")

        # --- 3. Por qué no se puede (también para la interfaz)
        assert cover_skip_reason("audio", "flac", False, True) is None
        assert cover_skip_reason("audio", "M4A", False, True) is None
        aiff = cover_skip_reason("audio", "aiff", False, True)
        assert aiff == "no se escribe la carátula de los AIFF", aiff
        assert cover_skip_reason("video", "mp4", False, True) == "no es una canción"
        print("3. Por qué no se puede")

        # --- 4. Con la imagen sin preparar (MUS 9.3b): un archivo o unos bytes, preparados
        #     en el trabajo; lo que no es una imagen, sin tocar ninguna canción
        import io

        from PIL import Image

        buffer = io.BytesIO()
        Image.new("RGB", (2400, 2400), (0, 90, 200)).save(buffer, "JPEG")
        big_path = root / "portada_grande.jpg"
        big_path.write_bytes(buffer.getvalue())
        from_file = change_covers_from_image(db, [1], big_path)
        assert from_file.changed == [1] and from_file.image_error is None
        with Image.open(io.BytesIO(read_cover(first))) as written:
            assert written.size == (1200, 1200)  # preparada: reducida a 1 200
        removed_again = change_covers_from_image(db, [1], None)
        assert removed_again.changed == [1] and read_cover(first) is None
        bad = change_covers_from_image(db, [1, 2], b"no es una imagen")
        assert bad.image_error and bad.changed == [] and bad.has_warnings
        assert bad.status_text() == "La imagen no se puede usar como carátula"
        assert read_cover(second) == jpeg  # sin tocar
        missing_file = change_covers_from_image(db, [2], root / "no_existe.png")
        assert missing_file.image_error and read_cover(second) == jpeg
        print("4. Con la imagen sin preparar: un archivo, borrar y lo que no es una imagen")
        os.chmod(locked, stat.S_IREAD | stat.S_IWRITE)  # para poder borrar la carpeta
        db.close()
    print("Autoprueba finalizada correctamente.")
