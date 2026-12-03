"""La carátula de una canción, leída de su archivo, para copiarla o extraerla (MUS 9.4).

Este módulo NO depende de Qt. 'fetch_song_cover' recibe la conexión como primer parámetro
y no hace 'commit' (solo lee; el archivo, con mutagen). El inspector la lanza en segundo
plano ('controllers/cover_actions.py', con 'execute_async'):

    cover = fetch_song_cover(conn, media_id)    # SongCover; si no se puede, CoverUnavailableError
    cover.data, cover.mime, cover.extension     # la imagen TAL CUAL está en el archivo
    cover.folder                                 # la carpeta de la canción
    cover.file_name                              # «folder.jpg»: el nombre que se propone
    save_cover_file(ruta, cover.data)            # «Extraer carátula…»: sin quedar a medias

La carátula es la que enseña el inspector ('tag_reader.read_cover': la primera portada o,
si no hay, la primera imagen), con sus bytes tal cual (sin recomprimir: la caché solo
guarda miniaturas reducidas). Su tipo, por sus bytes. Al extraerla se propone su carpeta y
«folder» con su extensión (el nombre que usan muchos reproductores; pedido por el autor el
29/11/2026, en lugar de «cover»).

Si no se puede, 'CoverUnavailableError' dice por qué, para el aviso: «su disco no está
conectado», «no se encuentra su archivo», «no se puede leer su archivo», «su archivo no
tiene carátula» (el catálogo no estaba al día) o «no es una imagen conocida».

'save_cover_file' escribe en un temporal de la misma carpeta ('.folder.jpg.arca.tmp': el
escáner no lo cataloga), lo fuerza al disco ('os.fsync') y, comprobado, pasa a ser el
archivo (si ya había uno, el usuario lo ha aceptado en la ventana de guardar). Es una
imagen: se llama desde la interfaz.

1.0.1 El temporal se fuerza al disco antes de sustituir el archivo (AUD 1.5).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 9.4).

Prueba rápida (desde la raíz del proyecto; un catálogo en memoria y un MP3 mínimo):
    python -m core.catalog.cover_export
"""

__version__ = "1.0.1"
__all__ = [
    "COVER_FILE_STEM",
    "CoverUnavailableError",
    "SongCover",
    "fetch_song_cover",
    "save_cover_file",
]

# Librerías estándar
import io
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path

# Librerías de terceros
from loguru import logger
from PIL import Image, UnidentifiedImageError

# Módulos del proyecto
from core.audio.tag_reader import AudioReadError, UnsupportedAudioError, read_cover
from core.catalog.media_types import MediaType

# El nombre que se propone al extraerla (con su extensión): el que leen muchos reproductores
COVER_FILE_STEM = "folder"

# El temporal al guardarla: oculto por el punto y con '.tmp' (el escáner lo salta)
_TEMP_SUFFIX = ".arca.tmp"

# El tipo de cada formato de imagen que se reconoce (el de Pillow): MIME y extensión
_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "GIF": ("image/gif", "gif"),
    "BMP": ("image/bmp", "bmp"),
    "WEBP": ("image/webp", "webp"),
}


class CoverUnavailableError(Exception):
    """No se puede leer la carátula de una canción; el mensaje dice por qué («su disco no
    está conectado»), para el aviso."""


@dataclass(frozen=True, slots=True)
class SongCover:
    """La carátula de una canción (ver el docstring del archivo).

    Attributes:
        data: La imagen, tal cual está en el archivo.
        mime: Su tipo («image/jpeg»).
        extension: Su extensión, sin punto («jpg»).
        folder: La carpeta de la canción.
    """

    data: bytes
    mime: str
    extension: str
    folder: Path

    @property
    def file_name(self) -> str:
        """El nombre que se propone al extraerla: «folder.jpg»."""
        return f"{COVER_FILE_STEM}.{self.extension}"


def fetch_song_cover(conn: sqlite3.Connection, media_id: int) -> SongCover:
    """La carátula de una canción, de su archivo (ver el docstring del archivo).

    Raises:
        CoverUnavailableError: Si no se puede, con el porqué.
    """
    row = conn.execute(
        """SELECT l.absolute_path, m.relative_path, l.is_online, m.is_missing
             FROM media_items AS m
             JOIN storage_locations AS l ON l.id = m.storage_location_id
            WHERE m.id = ? AND m.media_type = ?""",
        (int(media_id), MediaType.AUDIO.value),
    ).fetchone()
    if row is None:
        raise CoverUnavailableError("no es una canción del catálogo")
    root, relative, online, missing = row
    if not online:
        raise CoverUnavailableError("su disco no está conectado")
    if missing:
        raise CoverUnavailableError("no se encuentra su archivo")
    path = Path(root) / relative
    try:
        data = read_cover(path)
    except (AudioReadError, UnsupportedAudioError, OSError) as error:
        logger.warning(f"No se ha podido leer la carátula de {path}: {error}")
        raise CoverUnavailableError("no se puede leer su archivo") from error
    if not data:
        raise CoverUnavailableError("su archivo no tiene carátula")
    try:
        with Image.open(io.BytesIO(data)) as image:
            known = _FORMATS.get(image.format or "")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        known = None
    if known is None:
        logger.warning(f"La carátula de {path} no es una imagen conocida")
        raise CoverUnavailableError("no es una imagen conocida")
    mime, extension = known
    return SongCover(data, mime, extension, path.parent)


def save_cover_file(path: Path, data: bytes) -> None:
    """Guarda la carátula extraída en 'path', sin que quede a medias (ver el docstring
    del archivo).

    Raises:
        OSError: Si no se puede (el temporal se borra; lo que hubiera en 'path' sigue igual).
    """
    temp = path.with_name(f".{path.name}{_TEMP_SUFFIX}")
    try:
        with open(temp, "wb") as handle:
            handle.write(data)
            handle.flush()
            # Al disco antes de sustituir: tras un corte de luz, el archivo que hubiera en
            # 'path' no puede quedar con su nombre y vacío (AUD 1.5)
            os.fsync(handle.fileno())
        if temp.stat().st_size != len(data):
            raise OSError(f"no se ha escrito entera en {temp}")
        os.replace(temp, path)
    except OSError:
        temp.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    # Autoprueba con un catálogo en memoria y MP3 mínimos en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.cover_export
    import tempfile

    from mutagen.id3 import APIC, ID3

    from core.catalog.catalog_schema import apply_migrations, configure_connection

    def encoded(image_format: str) -> bytes:
        buffer = io.BytesIO()
        Image.new("RGB", (30, 30), (200, 30, 30)).save(buffer, image_format)
        return buffer.getvalue()

    frame = b"\xff\xfb\x90\x00" + bytes(413)  # una trama de silencio (MPEG-1 Layer III)
    with tempfile.TemporaryDirectory(prefix="arca_cover_export_") as folder:
        root = Path(folder)
        db = sqlite3.connect(":memory:")
        configure_connection(db)
        apply_migrations(db)
        db.execute(
            "INSERT INTO storage_locations(id, name, absolute_path) VALUES (1, 'M', ?)", (folder,)
        )
        db.execute(
            "INSERT INTO storage_locations(id, name, absolute_path, is_online) "
            "VALUES (2, 'D', 'X:/no', 0)"
        )

        def add(media_id: int, name: str, cover: bytes | None, *, location: int = 1,
                missing: int = 0, media_type: str = "audio") -> None:
            """Una canción (con su archivo y, si se da, su carátula) en el catálogo."""
            if location == 1 and not missing:
                path = root / "Disco" / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(frame * 20)
                if cover is not None:
                    tags = ID3()
                    tags.add(APIC(encoding=0, mime="image/jpeg", type=3, desc="", data=cover))
                    tags.save(path, v2_version=3)
            db.execute(
                """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                        title, file_extension, media_type, mime_type, file_size,
                        file_mtime_ns, is_missing)
                   VALUES (?, ?, ?, ?, ?, 'mp3', ?, 'x/x', 1, 1, ?)""",
                (media_id, location, f"Disco/{name}", name, name, media_type, missing),
            )

        jpeg, png = encoded("JPEG"), encoded("PNG")
        add(1, "jpeg.mp3", jpeg)
        add(2, "png.mp3", png)
        add(3, "sin.mp3", None)
        add(4, "rara.mp3", b"no es una imagen")
        add(5, "ausente.mp3", jpeg, missing=1)
        add(6, "lejos.mp3", jpeg, location=2)
        add(7, "foto.jpg", jpeg, media_type="photo")

        # 1. La carátula, tal cual, con su carpeta y el nombre que se propone
        cover = fetch_song_cover(db, 1)
        assert cover == SongCover(jpeg, "image/jpeg", "jpg", root / "Disco"), cover
        assert cover.file_name == "folder.jpg"
        png_cover = fetch_song_cover(db, 2)
        assert png_cover.data == png and png_cover.file_name == "folder.png"
        print("1. La carátula, tal cual, y «folder.jpg»")

        # 2. Si no se puede, el porqué
        expected = {
            3: "su archivo no tiene carátula",
            4: "no es una imagen conocida",
            5: "no se encuentra su archivo",
            6: "su disco no está conectado",
            7: "no es una canción del catálogo",
            999: "no es una canción del catálogo",
        }
        for media_id, reason in expected.items():
            try:
                fetch_song_cover(db, media_id)
            except CoverUnavailableError as error:
                assert str(error) == reason, (media_id, error)
            else:
                raise AssertionError(f"{media_id}: debería fallar")
        print("2. Si no se puede, el porqué")

        # 3. Guardarla: nueva o sustituyendo a otra, sin dejar el temporal
        target = root / "Disco" / cover.file_name
        save_cover_file(target, cover.data)
        assert target.read_bytes() == jpeg
        save_cover_file(target, png)
        assert target.read_bytes() == png
        assert not any(name.name.endswith(_TEMP_SUFFIX) for name in target.parent.iterdir())
        try:
            save_cover_file(root / "no existe" / "folder.jpg", jpeg)
        except OSError:
            pass
        else:
            raise AssertionError("debería fallar: la carpeta no existe")
        print("3. Guardarla, sin dejar el temporal")
        db.close()
    print("Autoprueba finalizada correctamente.")
