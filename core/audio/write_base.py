"""Lo común a los escritores de etiquetas de cada formato: interfaz, errores, lo editado.

Este módulo NO depende de Qt ni de la base de datos. Lo usan el motor de escritura
('tag_writer.py': el recorrido común de toda escritura, que elige la familia) y el escritor
de cada familia de etiquetas ('id3_writer.py', el MP3; 'vorbis_writer.py', FLAC, Ogg y Opus;
'mp4_writer.py', M4A).

    FormatWriter      la interfaz de una familia: qué archivos atiende, su etiqueta
                      preferida, y preparar, guardar y comprobar lo editado
    PreparedWrite     lo preparado para escribir un archivo (cada familia añade lo suyo)
    clean_changes     lo editado, comprobado y limpio: igual para todas las familias
    TagWriteResult, AudioWriteError, UnsupportedAudioWriteError
    CoverEdit         la carátula editada: la imagen nueva o borrarla (MUS 9.2)
    picture_signature, check_pictures   comprobar las imágenes de un temporal

LO EDITADO ('changes'): las claves de 'tag_map.TAG_FIELDS' y None para vaciar. Los textos y
la fecha («2001», «2001-05» o «2001-05-04»), como texto; la pista y el disco, como la pareja
(número, total), con None en lo que falte (sin número, se borra la pareja entera). Lo que no
vale (una clave que no es de la tabla, una fecha mal escrita, un número que no es positivo)
es 'ValueError' ('TypeError' si no es un texto): es un error de quien llama, no del archivo.
Varios valores («Rock; Pop») en el artista, el artista del álbum, el compositor y el género
('LIST_FIELDS'), separados por «;» con o sin espacios y sin repetidos ('tag_map.
normalize_values': quedan con «; »); cada familia decide cómo los guarda.

1.3.0 La comprobación de las imágenes, común a las familias ('picture_signature',
      'check_pictures', 'cover_digest'; antes, en 'id3_writer'; MUS 9.2b).
1.2.0 La carátula editada ('CoverEdit'; el parámetro 'cover' de 'FormatWriter.prepare';
      MUS 9.2a).
1.1.0 Varios valores, con 'tag_map.normalize_values' (MUS 7.1b): un «;» sin espacio
      detrás o al final ya no se queda pegado al valor («Rock;Pop», «Pop;»).
1.0.1 Los comentarios, al día con las familias que se escriben (MUS 6.4).
1.0.0 Primera versión (28/11/2026; docs/MOD_MUSICA.md, paso MUS 6.3a): lo común de
      'tag_writer.py' 1.0.0 (MUS 6.1c), movido sin cambiar lo que hace, y la interfaz de una
      familia ('FormatWriter', 'PreparedWrite').

Prueba rápida (desde la raíz del proyecto; sin archivos):
    python -m core.audio.write_base
"""

__version__ = "1.3.0"
__all__ = [
    "COVER_MIMES",
    "DATE_PATTERN",
    "LIST_FIELDS",
    "WRITE_ERRORS",
    "AudioWriteError",
    "CoverEdit",
    "FormatWriter",
    "PreparedWrite",
    "TagWriteResult",
    "UnsupportedAudioWriteError",
    "check_pictures",
    "clean_changes",
    "cover_digest",
    "picture_signature",
]

# Librerías estándar
import re
import struct
from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

# Librerías de terceros
from mutagen import MutagenError

# Módulos del proyecto
from core.audio.tag_map import DATE, PAIR, normalize_values, tag_field
from core.audio.tag_reader import AudioPicture, AudioReadError, cover_index, picture_digest
from core.audio.tag_set import TagSet

# Los campos que pueden tener varios valores (cada familia decide cómo los guarda)
LIST_FIELDS: frozenset[str] = frozenset({"artist", "album_artist", "composer", "genre"})
# Una fecha: el año y, si los trae, el mes y el día
DATE_PATTERN = re.compile(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?")
# Un año menor no es un año («0000» es lo que escriben algunos programas sin dato)
_FIRST_YEAR = 1000
# Los tipos de imagen de una carátula que se escribe ('cover_image.py' solo da estos)
COVER_MIMES: frozenset[str] = frozenset({"image/jpeg", "image/png"})

# Errores que pueden dar mutagen o el disco al preparar o escribir (se dan como
# 'AudioWriteError'; lo que no vale de lo editado se comprueba antes, como 'ValueError')
WRITE_ERRORS = (
    MutagenError, AudioReadError, OSError, ValueError, TypeError, KeyError, EOFError,
    struct.error,
)  # fmt: skip


class AudioWriteError(Exception):
    """No se ha podido escribir: el original queda como estaba."""


class UnsupportedAudioWriteError(AudioWriteError):
    """Las etiquetas de ese formato todavía no se escriben (hoy, WAV, AIFF y lo que no es
    MP3, FLAC, Ogg, Opus ni M4A)."""


@dataclass(frozen=True, slots=True)
class TagWriteResult:
    """Cómo ha ido una escritura.

    Attributes:
        written: True si se ha cambiado el archivo; False si ya tenía lo pedido.
        tags_before: Las etiquetas que tenía.
        tags_after: Las que tiene ahora (las mismas, salvo que le faltara el ID3v2).
    """

    written: bool
    tags_before: TagSet
    tags_after: TagSet

    @property
    def tags_changed(self) -> bool:
        """True si ha cambiado el tipo de etiqueta (el catálogo tiene que releerlo)."""
        return self.tags_before != self.tags_after


@dataclass(frozen=True, slots=True)
class CoverEdit:
    """La carátula editada (MUS 9.2): una imagen nueva o borrarla.

    Se cambia LA carátula, la imagen que enseña el inspector ('tag_reader.cover_index': la
    primera portada o, si no hay, la primera imagen); la nueva, de tipo «Portada». Las
    demás imágenes no se tocan. Reglas: docs/MOD_MUSICA.md §6.

    Attributes:
        data: Los bytes de la imagen nueva, ya preparada ('cover_image.prepare_cover');
            None para borrar la carátula.
        mime: Su tipo («image/jpeg» o «image/png»); vacío al borrar.

    Raises:
        ValueError: Si la imagen está vacía o su tipo no es uno de 'COVER_MIMES'.
    """

    data: bytes | None
    mime: str = ""

    def __post_init__(self) -> None:
        if self.data is not None and (not self.data or self.mime not in COVER_MIMES):
            raise ValueError(f"Carátula no válida: {len(self.data)} bytes, «{self.mime}»")

    @property
    def removes(self) -> bool:
        """True si borra la carátula."""
        return self.data is None


@dataclass(slots=True)
class PreparedWrite:
    """Lo preparado para escribir un archivo, lo común; cada familia lo amplía con lo suyo
    (su etiqueta ya con lo editado, lo que espera encontrar en el temporal...)."""

    wanted: dict[str, Any]  # lo editado, ya limpio ('clean_changes')
    current: TagSet  # las etiquetas que tiene
    target: TagSet  # las que tendrá ('tag_set.tags_for_edit')


class FormatWriter(ABC):
    """Lo propio de una familia de etiquetas (ID3, Vorbis, MP4). El motor ('tag_writer')
    hace lo demás: el temporal (una copia del original), comprobar que tiene las etiquetas
    previstas y sustituir el original. Ningún método toca el original.

    Attributes:
        name: Nombre corto de la familia, para el registro.
    """

    name: ClassVar[str] = ""

    @abstractmethod
    def handles(self, audio: Any) -> bool:
        """True si escribe en ese archivo (el objeto de mutagen de 'tag_reader.open_audio')."""

    @abstractmethod
    def preferred(self, preferred_mp3: TagSet) -> TagSet:
        """Su etiqueta preferida, la que se crea si le falta la principal
        ('preferred_mp3' es la de los MP3, la de las Opciones)."""

    @abstractmethod
    def prepare(
        self,
        path: Path,
        wanted: dict[str, Any],
        current: TagSet,
        target: TagSet,
        cover: CoverEdit | None = None,
    ) -> PreparedWrite | None:
        """Prepara lo editado y lo que se espera encontrar después; None si el archivo ya
        tenía lo pedido (entonces no se toca). 'cover': la carátula editada, o None si no
        se toca.

        Raises:
            UnsupportedAudioWriteError: Si la familia todavía no escribe carátulas.
            AudioWriteError: Si no se puede escribir sin perder algo. Los errores de
                mutagen o del disco salen tal cual: el motor los da como 'AudioWriteError'.
        """

    @abstractmethod
    def save(self, prepared: PreparedWrite, temp: Path) -> None:
        """Escribe lo preparado en el temporal (una copia del original)."""

    @abstractmethod
    def verify(self, prepared: PreparedWrite, temp: Path) -> str | None:
        """Comprueba el temporal (lo editado, lo demás, el audio): qué no es lo previsto, o
        None si todo lo es."""


# Las imágenes de un archivo, para compararlas: tipo, tipo MIME, descripción y huella
PictureSignature = list[tuple[str, str, str, str]]


def picture_signature(pictures: Iterable[AudioPicture]) -> PictureSignature:
    """Las imágenes, para comparar las previstas con las del temporal SIN DEPENDER DE SU
    ORDEN (mutagen reordena los marcos de un MP3 al guardar): su tipo, su tipo MIME, su
    descripción y su huella."""
    return sorted(
        (p.type_key or "", p.mime or "", p.description, p.digest or "") for p in pictures
    )


def cover_digest(cover: CoverEdit | None) -> str | None:
    """La huella de la carátula nueva (la de 'tag_reader'); None si no se pone ninguna."""
    return None if cover is None or cover.data is None else picture_digest(cover.data)


def check_pictures(
    pictures: Sequence[AudioPicture], expected: PictureSignature, expected_cover: str | None
) -> str | None:
    """Comprueba las imágenes de un temporal: las previstas ('picture_signature') y, si se ha
    puesto una carátula, que es la carátula ('tag_reader.cover_index'). Qué no es lo
    previsto, o None si todo lo es."""
    if picture_signature(pictures) != expected:
        return "las imágenes no son las previstas"
    if expected_cover is not None:
        position = cover_index([picture.type_key for picture in pictures])
        if position is None or pictures[position].digest != expected_cover:
            return "la carátula no es la prevista"
    return None


def clean_changes(changes: Mapping[str, Any]) -> dict[str, Any]:
    """Lo editado, comprobado y limpio (textos sin espacios a los lados; vacío = None;
    varios valores sin repetir; la pareja sin número = None).

    Raises:
        ValueError, TypeError: Si algo no vale.
    """
    cleaned: dict[str, Any] = {}
    for key, value in changes.items():
        try:
            field = tag_field(key)
        except KeyError:
            raise ValueError(f"Campo desconocido: «{key}»") from None
        if field.kind == PAIR:
            cleaned[key] = _clean_pair(key, value)
        elif field.kind == DATE:
            cleaned[key] = _clean_date(value)
        else:
            text = _clean_text(key, value)
            if text is not None and key in LIST_FIELDS:
                text = normalize_values(text)
            cleaned[key] = text
    return cleaned


def _clean_text(key: str, value: object) -> str | None:
    """Un texto editado: sin caracteres nulos ni espacios a los lados; vacío, None."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f"«{key}» tiene que ser un texto: {value!r}")
    return value.replace("\x00", "").strip() or None


def _clean_date(value: object) -> str | None:
    """Una fecha editada: «2001», «2001-05» o «2001-05-04»; vacía, None."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f"La fecha tiene que ser un texto: {value!r}")
    text = value.strip()
    if not text:
        return None
    match = DATE_PATTERN.fullmatch(text)
    if (
        not match
        or int(match[1]) < _FIRST_YEAR
        or (match[2] is not None and not 1 <= int(match[2]) <= 12)
        or (match[3] is not None and not 1 <= int(match[3]) <= 31)
    ):
        raise ValueError(f"Fecha no válida: «{value}»")
    return text


def _clean_pair(key: str, value: object) -> tuple[int, int | None] | None:
    """Una pareja editada (número, total); sin número, None (se borra entera)."""
    if value is None:
        return None
    if not isinstance(value, tuple) or len(value) != 2:
        raise ValueError(f"«{key}» tiene que ser la pareja (número, total): {value!r}")
    for item in value:
        positive = isinstance(item, int) and not isinstance(item, bool) and item > 0
        if item is not None and not positive:
            raise ValueError(f"«{key}» tiene que llevar números positivos: {value!r}")
    number, total = value
    return None if number is None else (number, total)


if __name__ == "__main__":
    # Autoprueba (sin Qt ni archivos). Desde la raíz del proyecto:
    #     python -m core.audio.write_base

    # --- Lo editado, limpio: textos sin espacios a los lados (vacío, None), varios valores
    # sin repetidos, la pareja sin número = None, la fecha comprobada
    assert clean_changes({
        "title": "  Vino Tinto ", "comment": "   ", "genre": " Rock; Pop; Rock ",
        "track": (3, None), "disc": (None, 2), "date": " 2001-05 ", "album": None,
    }) == {
        "title": "Vino Tinto", "comment": None, "genre": "Rock; Pop", "track": (3, None),
        "disc": None, "date": "2001-05", "album": None,
    }  # fmt: skip
    assert clean_changes({"artist": "a\x00b"}) == {"artist": "ab"}
    # El «;» sin espacio o al final no se queda pegado (MUS 7.1b); en un título, no separa
    assert clean_changes({"genre": "Rock;Pop;", "composer": " ; ", "title": "A;B"}) == {
        "genre": "Rock; Pop", "composer": None, "title": "A;B",
    }  # fmt: skip
    assert set(LIST_FIELDS) == {"artist", "album_artist", "composer", "genre"}
    for bad, error in (
        ({"titulo": "x"}, ValueError), ({"date": "05/2001"}, ValueError),
        ({"date": "0000"}, ValueError), ({"date": "2001-13"}, ValueError),
        ({"track": (0, 1)}, ValueError), ({"track": "3/12"}, ValueError),
        ({"disc": (True, None)}, ValueError), ({"title": 3}, TypeError),
        ({"date": 2001}, TypeError),
    ):  # fmt: skip
        try:
            clean_changes(bad)
            raise AssertionError(f"debía fallar: {bad}")
        except error:
            pass

    # --- El resultado y la interfaz de una familia
    assert TagWriteResult(True, TagSet(id3v1=True), TagSet(id3v2=3, id3v1=True)).tags_changed
    assert not TagWriteResult(False, TagSet(id3v2=3), TagSet(id3v2=3)).tags_changed
    try:
        FormatWriter()  # type: ignore[abstract]
        raise AssertionError("debía fallar: FormatWriter es una interfaz")
    except TypeError:
        pass
    assert issubclass(UnsupportedAudioWriteError, AudioWriteError)

    print("Autoprueba finalizada correctamente.")
