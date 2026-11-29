"""Escritura de los comentarios Vorbis (FLAC, Ogg Vorbis y Opus): lo propio de esta familia.

Este módulo NO depende de Qt ni de la base de datos. Es el escritor de la familia Vorbis del
motor de escritura ('tag_writer.py', que hace lo común: el temporal, comprobar que tiene las
etiquetas previstas y sustituir el original; ver su docstring). Solo lo usa el motor.

CÓMO ESCRIBE (docs/MOD_MUSICA.md, «Cómo se escribe en Vorbis»; acordado con el autor el
28/11/2026, tras mirar sus 14 FLAC y 13 Ogg Vorbis):
    1. El nombre de cada campo: el principal ('tag_map.TagField.vorbis[0]': TITLE, ARTIST,
       ALBUM, ALBUMARTIST, TRACKNUMBER, TRACKTOTAL, DISCNUMBER, DISCTOTAL, GENRE, COMPOSER,
       COMMENT, DATE), conservando cómo lo escribe el archivo (mayúsculas o minúsculas). Los
       otros nombres del mismo campo que use el archivo («ALBUM ARTIST», «TOTALTRACKS»,
       «TOTALDISCS», «DESCRIPTION», «YEAR»), también, con el mismo valor; al vaciar un campo
       se quitan todos (si no, al releer volvería el valor antiguo: el lector toma el primero
       que tenga valor).
    2. La pista y su total, en campos separados (TRACKNUMBER=3, TRACKTOTAL=12), como Mp3tag;
       si el archivo usa «3/12» en TRACKNUMBER, se mantiene esa forma (y los otros nombres
       del total que tenga, al día). Sin total, se quitan sus campos. El número, con dos
       cifras al menos («03»: 'tag_map.pair_number_text', decidido con el autor el
       28/11/2026); el total, sin ceros.
    3. Varios valores («Rock; Pop») en el artista, el artista del álbum, el compositor y el
       género, separados de verdad (un GENRE por valor); el título, el álbum, el comentario y
       la fecha, un texto.
    4. Lo demás no se toca: los otros campos (ORGANIZATION, REPLAYGAIN..., ENCODER), el
       «vendor», las imágenes (los bloques PICTURE del FLAC; METADATA_BLOCK_PICTURE en los
       Ogg, que es un campo más) y los demás bloques del FLAC. El orden de los campos puede
       cambiar (mutagen pone al final los que cambia). Un FLAC sin bloque de comentarios
       recibe uno con lo editado.
    5. Comprueba el temporal (además de lo común, en el motor): que lo editado se lee como se
       pidió (como lo lee el catálogo, 'tags_from_vorbis'), que los demás campos y el vendor
       son los de antes y el AUDIO:
         - FLAC: los demás bloques (STREAMINFO, con la huella MD5 del audio; las imágenes...)
           iguales, y la huella de las tramas de audio (todo lo que sigue a los bloques),
           la misma. Sin relleno (los FLAC del autor no tienen), mutagen reescribe el
           archivo entero, y añade relleno para la próxima vez.
         - Ogg: al guardar, mutagen rehace las páginas de las cabeceras (y rellena con ceros
           el paquete de los comentarios) y puede volver a numerar las siguientes: cambian
           sus bytes, no el audio. Se comparan los paquetes de cabecera (menos el de los
           comentarios), cada paquete de audio y la posición (granule) de cada página de
           audio, y lo mismo de cualquier otro flujo del archivo.
Ogg FLAC y Speex (muy raros) no se escriben.

LA CARÁTULA (MUS 9.2b; 'write_base.CoverEdit'; la misma regla que en los MP3): se
sustituye o se borra la imagen de la carátula ('tag_reader.cover_index': la primera
portada o, si no hay, la primera imagen), EN SU SITIO; la nueva, de tipo «Portada» (3),
con la descripción de la que sustituye y su tamaño y profundidad ('cover_image.
image_geometry'). En un FLAC, un bloque PICTURE (si no había, se añade al final); en un
Ogg o un Opus, un valor de METADATA_BLOCK_PICTURE (el bloque en base64; los que no se
pueden leer se conservan y no cuentan, como en el lector). Las demás imágenes no se
tocan. Como el orden se conserva, aquí no hay problema con varias portadas. Se
comprueba: los demás bloques del FLAC, las imágenes (todas juntas) y la carátula.

1.4.0 La carátula: poner una imagen nueva o borrarla, en FLAC, Ogg y Opus (MUS 9.2b).
1.3.0 Acepta la carátula editada ('cover', MUS 9.2a), pero todavía no la escribe
      ('UnsupportedAudioWriteError'; en MUS 9.2b).
1.2.0 El comentario, con los saltos de línea de Windows («\r\n», como Mp3tag:
      'tag_map.tag_text'; MUS 7.1c).
1.1.0 La pista y el disco, con dos cifras al menos («03»; 'tag_map.pair_number_text';
      MUS 7.1b).
1.0.0 Primera versión (28/11/2026; docs/MOD_MUSICA.md, paso MUS 6.3b).

Prueba: la del motor, de punta a punta con archivos mínimos (FLAC, Ogg Vorbis y Opus):
    python -m core.audio.tag_writer
"""

__version__ = "1.4.0"
__all__ = ["VorbisWriter"]

# Librerías estándar
import base64
import binascii
import hashlib
import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, ClassVar

# Librerías de terceros
import mutagen
from mutagen.flac import FLAC, Picture
from mutagen.ogg import OggPage
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis

# Módulos del proyecto
from core.audio.cover_image import image_geometry
from core.audio.picture_types import picture_type_key
from core.audio.tag_map import (
    COMMENT,
    MULTI_VALUE_SEPARATOR,
    PAIR,
    TagField,
    pair_number_text,
    tag_field,
    tag_text,
)
from core.audio.tag_reader import (
    AudioPicture,
    AudioTags,
    cover_index,
    pictures_from_flac,
    pictures_from_vorbis,
    tags_from_vorbis,
)
from core.audio.tag_set import TagSet
from core.audio.write_base import (
    LIST_FIELDS,
    AudioWriteError,
    CoverEdit,
    FormatWriter,
    PictureSignature,
    PreparedWrite,
    check_pictures,
    cover_digest,
    picture_signature,
)

# La etiqueta de esta familia (no hay nada que elegir en las Opciones)
_VORBIS_TAGS = TagSet(vorbis=True)
# Los formatos que escribe
_FORMATS: tuple[type, ...] = (FLAC, OggVorbis, OggOpus)
# FLAC: su marca, los bloques que se rehacen (los comentarios y el relleno) y el bit de
# «último bloque» de la cabecera de cada uno
_FLAC_MARK = b"fLaC"
_FLAC_REWRITTEN_BLOCKS: frozenset[int] = frozenset({1, 4})  # relleno, comentarios
_FLAC_LAST_BLOCK = 0x80
_ID3V2_HEADER_SIZE = 10
# Ogg: cuántos paquetes de cabecera tiene cada formato; el de los comentarios es el segundo
_OGG_HEADER_PACKETS: dict[type, int] = {OggVorbis: 3, OggOpus: 2}
_OGG_COMMENT_PACKET = 1
# Bloques de lectura para la huella del audio
_CHUNK_SIZE = 1 << 20
# Las imágenes de un Ogg o un Opus: un campo con el bloque PICTURE de FLAC en base64
_PICTURE_KEY = "METADATA_BLOCK_PICTURE"
# El número de tipo de la portada
_FRONT_COVER_TYPE = 3
# Lo que puede fallar al leer un bloque PICTURE en base64 (como en el lector)
_PICTURE_ERRORS = (binascii.Error, mutagen.MutagenError, struct.error, ValueError)


@dataclass(slots=True)
class _VorbisPrepared(PreparedWrite):
    """Lo preparado para escribir un FLAC, un Ogg Vorbis o un Opus, y lo que se espera
    encontrar en el temporal."""

    audio: Any  # el objeto de mutagen (FLAC, OggVorbis u OggOpus), ya con lo editado
    expected_view: AudioTags  # cómo lo leerá el catálogo
    untouched: list[tuple[str, str]]  # los campos no editados (clave, valor), ordenados
    vendor: str
    flac_blocks: list[tuple[int, bytes]] | None  # FLAC: los bloques que no se rehacen
    audio_digest: str
    # Solo si se edita la carátula: si se comparan aparte las imágenes de los comentarios (un
    # Ogg), las imágenes previstas y la huella de la carátula nueva (None al borrarla)
    ogg_pictures_edited: bool
    expected_pictures: PictureSignature | None
    expected_cover: str | None


class VorbisWriter(FormatWriter):
    """La familia Vorbis: FLAC, Ogg Vorbis y Opus (ver el docstring del archivo)."""

    name: ClassVar[str] = "vorbis"

    def handles(self, audio: Any) -> bool:
        return isinstance(audio, _FORMATS)

    def preferred(self, preferred_mp3: TagSet) -> TagSet:
        return _VORBIS_TAGS

    def prepare(
        self,
        path: Path,
        wanted: dict[str, Any],
        current: TagSet,
        target: TagSet,
        cover: CoverEdit | None = None,
    ) -> PreparedWrite | None:
        audio = mutagen.File(path)
        if not isinstance(audio, _FORMATS):
            raise AudioWriteError(f"«{path.name}» ya no es un FLAC, un Ogg Vorbis ni un Opus")
        if audio.tags is None:
            audio.add_tags()  # un FLAC sin bloque de comentarios
        tags = audio.tags
        base_view = tags_from_vorbis(tags)
        # En un Ogg, las imágenes son un campo más: si se edita la carátula, van aparte
        ogg_pictures_edited = cover is not None and not isinstance(audio, FLAC)
        names = _edited_names(wanted, ogg_pictures_edited)
        untouched = _untouched(tags, names)
        expected_view = replace(base_view, **_apply(tags, wanted))
        cover_changed = cover is not None and _apply_cover(audio, tags, cover)
        if current == target and expected_view == base_view and not cover_changed:
            return None  # ya tenía lo pedido: no se toca
        return _VorbisPrepared(
            wanted=wanted,
            current=current,
            target=target,
            audio=audio,
            expected_view=expected_view,
            untouched=untouched,
            vendor=tags.vendor,
            flac_blocks=_flac_blocks(audio),  # con la carátula ya editada
            audio_digest=_audio_digest(path, type(audio)),
            ogg_pictures_edited=ogg_pictures_edited,
            expected_pictures=None if cover is None else picture_signature(_pictures(audio)),
            expected_cover=cover_digest(cover),
        )

    def save(self, prepared: PreparedWrite, temp: Path) -> None:
        assert isinstance(prepared, _VorbisPrepared)
        prepared.audio.save(temp)

    def verify(self, prepared: PreparedWrite, temp: Path) -> str | None:
        assert isinstance(prepared, _VorbisPrepared)
        written = type(prepared.audio)(temp)
        tags = written.tags
        if tags is None:
            return "no tiene comentarios"
        if tags_from_vorbis(tags) != prepared.expected_view:
            return "lo escrito no se lee como se pidió"
        names = _edited_names(prepared.wanted, prepared.ogg_pictures_edited)
        if _untouched(tags, names) != prepared.untouched or tags.vendor != prepared.vendor:
            return "ha cambiado algo que no se había editado"
        if prepared.flac_blocks is not None and _flac_blocks(written) != prepared.flac_blocks:
            return "ha cambiado un bloque del FLAC que no se había editado (una imagen...)"
        if prepared.expected_pictures is not None:
            problem = check_pictures(
                _pictures(written), prepared.expected_pictures, prepared.expected_cover
            )
            if problem is not None:
                return problem
        if _audio_digest(temp, type(written)) != prepared.audio_digest:
            return "el audio no es el mismo"
        return None


# =============================================================================
# Lo editado
# =============================================================================


def _apply(tags: Any, wanted: Mapping[str, Any]) -> dict[str, Any]:
    """Pone lo editado en los comentarios y devuelve cómo lo leerá el catálogo (los
    atributos de 'AudioTags' que cambian)."""
    expected: dict[str, Any] = {}
    for key, value in wanted.items():
        field = tag_field(key)
        if field.kind == PAIR:
            number, total = value if value is not None else (None, None)
            _set_pair(tags, field, number, total)
            expected[f"{key}_number"], expected[f"{key}_total"] = number, total
        else:
            values: list[str] | None = None
            if value is not None:
                if key in LIST_FIELDS:
                    values = value.split(MULTI_VALUE_SEPARATOR)
                else:  # el comentario, con los saltos de línea de Windows (como Mp3tag)
                    values = [tag_text(value) if field.kind == COMMENT else value]
            _set_values(tags, field.vorbis, values)
            expected[key] = value
    return expected


def _set_values(tags: Any, names: Sequence[str], values: list[str] | None) -> None:
    """Pone un campo (todos sus nombres) a unos valores; None lo quita (todos sus nombres).

    El principal se escribe siempre (con la forma que tenga en el archivo, si está); los
    otros nombres, solo si el archivo ya los usa.
    """
    existing = _present(tags, names)
    if values is None:
        for key in existing:
            del tags[key]
        return
    primary = next((key for key in existing if key.upper() == names[0]), names[0])
    for key in [primary, *(key for key in existing if key.upper() != names[0])]:
        tags[key] = list(values)


def _set_pair(tags: Any, field: TagField, number: int | None, total: int | None) -> None:
    """Pone una pareja (la pista o el disco) con su total; sin número, la quita entera."""
    number_keys = _present(tags, field.vorbis)
    if number is None:
        for key in [*number_keys, *_present(tags, field.vorbis_total)]:
            del tags[key]
        return
    slash = any("/" in value for key in number_keys for value in tags[key])
    if slash:
        # «3/12» en el número: se mantiene esa forma; los otros nombres del total, al día
        text = pair_number_text(number)
        _set_values(tags, field.vorbis, [f"{text}/{total}" if total else text])
        total_values = None if total is None else [str(total)]
        for key in _present(tags, field.vorbis_total):
            if total_values is None:
                del tags[key]
            else:
                tags[key] = total_values
    else:
        _set_values(tags, field.vorbis, [pair_number_text(number)])
        _set_values(tags, field.vorbis_total, None if total is None else [str(total)])


def _present(tags: Any, names: Sequence[str]) -> list[str]:
    """Los nombres de un campo que usa el archivo, escritos como en él (en el orden de
    'names'; sin distinguir mayúsculas)."""
    spelled: dict[str, str] = {}
    for key, _value in tags:
        spelled.setdefault(key.upper(), key)
    return [spelled[name] for name in names if name in spelled]


def _edited_names(wanted: Mapping[str, Any], ogg_pictures: bool = False) -> frozenset[str]:
    """Todos los nombres (en mayúsculas) de los campos editados; con 'ogg_pictures', también
    el de las imágenes de un Ogg (se edita la carátula)."""
    names: set[str] = set()
    for key in wanted:
        field = tag_field(key)
        names.update(field.vorbis, field.vorbis_total)
    if ogg_pictures:
        names.add(_PICTURE_KEY)
    return frozenset(names)


# =============================================================================
# La carátula
# =============================================================================


def _apply_cover(audio: Any, tags: Any, cover: CoverEdit) -> bool:
    """Pone o borra la carátula (ver el docstring del archivo); False si ya era así."""
    if isinstance(audio, FLAC):
        return _apply_flac_cover(audio, cover)
    return _apply_ogg_cover(tags, cover)


def _apply_flac_cover(audio: FLAC, cover: CoverEdit) -> bool:
    """La carátula de un FLAC: su bloque PICTURE, en su sitio (o uno nuevo, al final)."""
    blocks = audio.metadata_blocks
    positions = [index for index, block in enumerate(blocks) if block.code == Picture.code]
    position = cover_index([picture_type_key(blocks[index].type) for index in positions])
    old = None if position is None else blocks[positions[position]]
    if cover.data is None:
        if position is None:
            return False
        del blocks[positions[position]]
        return True
    new = _picture_block(cover, old.desc if old is not None else "")
    if old is None:
        audio.add_picture(new)
        return True
    if _same_picture(old, new):
        return False  # ya la tiene
    blocks[positions[position]] = new
    return True


def _apply_ogg_cover(tags: Any, cover: CoverEdit) -> bool:
    """La carátula de un Ogg o un Opus: su valor de METADATA_BLOCK_PICTURE, en su sitio (o
    uno nuevo, al final). Los valores que no se pueden leer se conservan y no cuentan."""
    values = list(tags.get(_PICTURE_KEY, []))
    readable: list[tuple[int, Picture]] = []
    for index, value in enumerate(values):
        try:
            readable.append((index, Picture(base64.b64decode(value))))
        except _PICTURE_ERRORS:
            continue
    position = cover_index([picture_type_key(picture.type) for _index, picture in readable])
    old_index, old = (None, None) if position is None else readable[position]
    if cover.data is None:
        if old_index is None:
            return False
        del values[old_index]
    else:
        new = _picture_block(cover, old.desc if old is not None else "")
        if old is not None and _same_picture(old, new):
            return False  # ya la tiene
        encoded = base64.b64encode(new.write()).decode("ascii")
        if old_index is None:
            values.append(encoded)
        else:
            values[old_index] = encoded
    if values:
        tags[_PICTURE_KEY] = values
    else:
        del tags[_PICTURE_KEY]
    return True


def _picture_block(cover: CoverEdit, description: str) -> Picture:
    """El bloque PICTURE de la carátula nueva: «Portada», con la descripción de la que
    sustituye y el tamaño y la profundidad de la imagen."""
    assert cover.data is not None
    picture = Picture()
    picture.type = _FRONT_COVER_TYPE
    picture.mime = cover.mime
    picture.desc = description
    picture.data = cover.data
    picture.width, picture.height, picture.depth, picture.colors = image_geometry(cover.data)
    return picture


def _same_picture(old: Picture, new: Picture) -> bool:
    """True si la carátula que hay ya es la nueva (el tipo, el formato y la imagen)."""
    return old.type == _FRONT_COVER_TYPE and old.mime == new.mime and old.data == new.data


def _pictures(audio: Any) -> tuple[AudioPicture, ...]:
    """Las imágenes de un archivo, como las lee el catálogo: en un FLAC, sus bloques; en un
    Ogg o un Opus, las de sus comentarios."""
    if isinstance(audio, FLAC):
        return pictures_from_flac(audio.pictures)
    return pictures_from_vorbis(audio.tags) if audio.tags is not None else ()


def _untouched(tags: Any, names: frozenset[str]) -> list[tuple[str, str]]:
    """Los campos que no son de lo editado (clave, valor), ordenados: para comparar antes y
    después (mutagen puede cambiar su orden)."""
    return sorted((key, value) for key, value in tags if key.upper() not in names)


# =============================================================================
# El archivo
# =============================================================================


def _flac_blocks(audio: Any) -> list[tuple[int, bytes]] | None:
    """Los bloques de un FLAC que no se rehacen al escribir (todos salvo los comentarios y
    el relleno), con todo su contenido; None si no es un FLAC."""
    if not isinstance(audio, FLAC):
        return None
    return [
        (block.code, block.write())
        for block in audio.metadata_blocks
        if block.code not in _FLAC_REWRITTEN_BLOCKS
    ]


def _audio_digest(path: Path, kind: type) -> str:
    """La huella del audio, la misma antes y después de escribir (ver el paso 5)."""
    if kind is FLAC:
        return _flac_audio_digest(path)
    return _ogg_audio_digest(path, _OGG_HEADER_PACKETS[kind])


def _flac_audio_digest(path: Path) -> str:
    """La huella de las tramas de audio de un FLAC: todo lo que sigue a sus bloques."""
    digest = hashlib.blake2b(digest_size=16)
    with path.open("rb") as file:
        file.seek(_flac_audio_offset(file.read(_ID3V2_HEADER_SIZE), file))
        while chunk := file.read(_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def _flac_audio_offset(start: bytes, file: Any) -> int:
    """Dónde empiezan las tramas de un FLAC (tras un ID3v2 al principio, si lo hay, la marca
    «fLaC» y sus bloques).

    Raises:
        ValueError: Si no es un FLAC.
    """
    offset = 0
    if start.startswith(b"ID3") and len(start) == _ID3V2_HEADER_SIZE:
        size = 0
        for byte in start[6:10]:  # cuatro bytes de 7 bits («synchsafe»)
            size = (size << 7) | (byte & 0x7F)
        offset = _ID3V2_HEADER_SIZE + size
    file.seek(offset)
    if file.read(len(_FLAC_MARK)) != _FLAC_MARK:
        raise ValueError("no es un FLAC")
    offset += len(_FLAC_MARK)
    while True:
        header = file.read(4)
        if len(header) < 4:
            raise ValueError("FLAC cortado")
        offset += 4 + int.from_bytes(header[1:4], "big")
        file.seek(offset)
        if header[0] & _FLAC_LAST_BLOCK:
            return offset


def _ogg_audio_digest(path: Path, header_packets: int) -> str:
    """La huella del audio de un Ogg: sus paquetes (menos el de los comentarios) y la
    posición de cada página de audio, flujo a flujo (ver el paso 5)."""
    pages: list[OggPage] = []
    with path.open("rb") as file:
        while True:
            try:
                pages.append(OggPage(file))
            except EOFError:
                break
    digest = hashlib.blake2b(digest_size=16)
    main_serial = pages[0].serial if pages else None
    for serial in dict.fromkeys(page.serial for page in pages):
        stream = [page for page in pages if page.serial == serial]
        packets = OggPage.to_packets(stream)
        if serial == main_serial:
            del packets[_OGG_COMMENT_PACKET]  # el único que cambia
            # Las páginas de las cabeceras se rehacen; las de audio, no
            stream = _audio_pages(stream, header_packets)
        digest.update(repr(serial).encode())
        for packet in packets:
            digest.update(len(packet).to_bytes(8, "big") + packet)
        digest.update(repr([(page.position, page.last) for page in stream]).encode())
    return digest.hexdigest()


def _audio_pages(stream: list[OggPage], header_packets: int) -> list[OggPage]:
    """Las páginas de audio de un flujo: las que siguen a la que termina su última cabecera
    (el audio empieza siempre en una página nueva). Se cuentan los paquetes que termina cada
    página: no basta su posición, porque las de un paquete de comentarios grande (con la
    carátula) pueden llevar -1."""
    completed = 0
    for index, page in enumerate(stream):
        completed += len(page.packets) - (0 if page.complete else 1)
        if completed >= header_packets:
            return stream[index + 1 :]
    return []
