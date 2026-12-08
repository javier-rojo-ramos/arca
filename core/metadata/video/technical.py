"""Los datos técnicos de un vídeo, a partir de lo que dice ffprobe.

Este módulo NO depende de Qt, ni de la base de datos, ni del propio ffprobe: recibe su salida
JSON ('FFmpegRunner.probe_streams' y 'first_frame_side_data', en 'core/video/ffmpeg_runner.py')
y la convierte en lo que se guarda: las columnas técnicas de 'video_details' y las filas de
'video_tracks', una por pista de audio y de subtítulos. Lo usa el extractor de vídeo
('extractor.py').

Una fuente por dato (decidido con el autor el 08/12/2026, VID 1.1): todo lo de aquí sale solo de
ffprobe, también el códec y los fotogramas por segundo (antes, de ExifTool). Sin ffprobe, o si no
entiende el archivo, todo queda vacío ('empty_technical'): en la interfaz, «No disponible».

Valores normalizados, para poder filtrar (el texto en español se pone al mostrarlos):
    container        el formato de ffprobe: 'matroska', 'webm', 'mp4', 'mov', 'avi', 'mpegts',
                     'asf'... (MP4 y QuickTime, por la marca del archivo; WebM, por su extensión)
    video_codec      el nombre de ffprobe: 'hevc', 'h264', 'av1', 'mpeg4', 'vp9'...
    frame_rate       fotogramas por segundo (23.976), con tres decimales
    bit_depth        bits por componente del color: 8, 10, 12
    hdr              las marcas HDR, de la más concreta a la más general, unidas con «; »
                     ('HDR_FORMATS': 'Dolby Vision', 'HDR10+', 'HDR10' y 'HLG'); None si no es HDR
    video_bitrate    bits por segundo del vídeo: el que da ffprobe o, en un MKV, el de sus
                     estadísticas ('BPS', las escribe mkvmerge); None si el archivo no lo dice
    overall_bitrate  bits por segundo del archivo entero
    Las pistas       el idioma, con dos letras ('core/video/languages.py'); el códec de ffprobe
                     ('ac3', 'eac3', 'aac', 'truehd', 'dts'; 'subrip', 'hdmv_pgs_subtitle'...) y la
                     variante aparte ('profile': 'Dolby TrueHD + Dolby Atmos'); canales,
                     frecuencia (Hz) y tasa (bit/s), como números; forzados y predeterminada,
                     como 0 o 1, de las marcas de la pista (no de su nombre)

La pista de vídeo principal es la primera que no es una carátula (algunos MP4 la llevan como si
fuera vídeo). HDR10+ va en cada fotograma: se mira solo el primero, y solo en los vídeos PQ
('needs_frame_data'), los únicos que pueden llevarlo. Un Dolby Vision sin capa compatible (el
perfil 5) no es HDR10 aunque su transferencia sea PQ.

Uso:
    probe = runner.probe_streams(ruta)
    frame = runner.first_frame_side_data(ruta) if needs_frame_data(probe) else []
    data = read_technical(probe, frame)
    data.details    # {'container': 'matroska', 'video_codec': 'hevc', 'frame_rate': 23.976, ...}
    data.tracks     # [{'kind': 'audio', 'position': 1, 'language': 'es', 'codec': 'ac3', ...}]

1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 1.1).

Prueba rápida (desde la raíz del proyecto; con salidas de ffprobe de la muestra del autor):
    python -m core.metadata.video.technical
"""

__version__ = "1.0.0"
__all__ = [
    "HDR_FORMATS",
    "TECHNICAL_COLUMNS",
    "TRACKS_TABLE",
    "TechnicalData",
    "empty_technical",
    "needs_frame_data",
    "read_technical",
]

# Librerías estándar
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

# Módulos del proyecto
from core.audio.tag_map import MULTI_VALUE_SEPARATOR
from core.video.languages import normalize_language

# La tabla de las pistas (1:N con el archivo; migración 8)
TRACKS_TABLE = "video_tracks"

# Las columnas de 'video_details' que salen de aquí (todas, siempre: None si no se sabe)
TECHNICAL_COLUMNS: tuple[str, ...] = (
    "container",
    "video_codec",
    "frame_rate",
    "bit_depth",
    "hdr",
    "video_bitrate",
    "overall_bitrate",
)

# Las marcas HDR, en el orden en que se guardan (de la más concreta a la más general)
HDR_FORMATS: tuple[str, ...] = ("Dolby Vision", "HDR10+", "HDR10", "HLG")
_DOLBY_VISION, _HDR10_PLUS, _HDR10, _HLG = HDR_FORMATS

# Transferencias de color de ffprobe: PQ (HDR10, HDR10+, Dolby Vision) y HLG
_PQ = "smpte2084"
_HLG_TRANSFER = "arib-std-b67"

# Los metadatos de Dolby Vision de la pista; y los de HDR10+ del fotograma («HDR Dynamic
# Metadata SMPTE2094-40 (HDR10+)»), por su norma
_DOVI_RECORD = "DOVI configuration record"
_HDR10_PLUS_MARK = "2094-40"

# Clases de pista que se guardan, cada una con su numeración
_TRACK_KINDS: tuple[str, ...] = ("audio", "subtitle")

# La profundidad de color al final del formato de píxel ('yuv420p10le' -> 10, 'p010le' -> 10);
# los de 8 bits no la llevan ('yuv420p', 'nv12')
_PIXEL_DEPTH = re.compile(r"(\d+)(?:le|be)$")


@dataclass(frozen=True, slots=True)
class TechnicalData:
    """Los datos técnicos de un vídeo, listos para guardar.

    Attributes:
        details: Las columnas de 'TECHNICAL_COLUMNS' (None si no se sabe).
        tracks: Las filas de 'video_tracks' (sin 'media_id'), en el orden del archivo.
    """

    details: dict[str, Any] = field(default_factory=dict)
    tracks: list[dict[str, Any]] = field(default_factory=list)


def empty_technical() -> TechnicalData:
    """Los datos técnicos de un vídeo que no se ha podido leer: todo vacío, sin pistas."""
    return TechnicalData(dict.fromkeys(TECHNICAL_COLUMNS), [])


def needs_frame_data(probe: Mapping[str, Any]) -> bool:
    """True si hay que mirar el primer fotograma (ver la cabecera: solo los vídeos PQ)."""
    video = _main_video(probe)
    return video is not None and video.get("color_transfer") == _PQ


def read_technical(
    probe: Mapping[str, Any], frame_side_data: Sequence[Mapping[str, Any]] = ()
) -> TechnicalData:
    """Convierte la salida de ffprobe en los datos técnicos que se guardan.

    Args:
        probe: La salida JSON de ffprobe con '-show_format -show_streams'.
        frame_side_data: Los metadatos del primer fotograma de la pista de vídeo principal
            ('side_data_list'), si se han pedido ('needs_frame_data').

    Returns:
        Las columnas de 'video_details' y las pistas (ver 'TechnicalData').
    """
    details = dict.fromkeys(TECHNICAL_COLUMNS)
    container = probe.get("format")
    if isinstance(container, Mapping):
        details["container"] = _container(container)
        details["overall_bitrate"] = _positive_int(container.get("bit_rate"))

    video = _main_video(probe)
    if video is not None:
        details["video_codec"] = _text(video.get("codec_name"))
        details["frame_rate"] = _frame_rate(video)
        details["bit_depth"] = _bit_depth(video)
        details["hdr"] = _hdr(video, frame_side_data)
        details["video_bitrate"] = _bitrate(video)

    tracks: list[dict[str, Any]] = []
    positions = dict.fromkeys(_TRACK_KINDS, 0)
    for stream in _streams(probe):
        kind = stream.get("codec_type")
        if kind in positions:
            positions[kind] += 1
            tracks.append(_track(stream, kind, positions[kind]))
    return TechnicalData(details, tracks)


def _streams(probe: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Las pistas de la salida de ffprobe (las que se entienden)."""
    streams = probe.get("streams")
    if not isinstance(streams, list):
        return []
    return [stream for stream in streams if isinstance(stream, Mapping)]


def _main_video(probe: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """La pista de vídeo principal: la primera que no es una carátula."""
    for stream in _streams(probe):
        disposition = stream.get("disposition") or {}
        if stream.get("codec_type") == "video" and not disposition.get("attached_pic"):
            return stream
    return None


def _container(container: Mapping[str, Any]) -> str | None:
    """El contenedor ('format_name' de ffprobe es una lista: 'mov,mp4,m4a,3gp,3g2,mj2')."""
    name = str(container.get("format_name") or "").partition(",")[0].strip().lower()
    if name == "mov":
        # MP4 y QuickTime comparten lector: los distingue la marca del archivo ('qt  ')
        brand = str(_tag(container.get("tags"), "major_brand") or "").strip().lower()
        return "mov" if brand.startswith("qt") else "mp4"
    if name == "matroska":
        # MKV y WebM comparten lector y ffprobe no los distingue: su extensión, sí
        filename = str(container.get("filename") or "").lower()
        return "webm" if filename.endswith(".webm") else "matroska"
    return name or None


def _frame_rate(stream: Mapping[str, Any]) -> float | None:
    """Fotogramas por segundo: el promedio ('24000/1001') o, si no lo dice, el nominal."""
    for key in ("avg_frame_rate", "r_frame_rate"):
        numerator, _, denominator = str(stream.get(key) or "").partition("/")
        try:
            rate = float(numerator) / float(denominator or 1)
        except (ValueError, ZeroDivisionError):  # '0/0' o 'N/A': no lo dice
            continue
        if rate > 0:
            return round(rate, 3)
    return None


def _bit_depth(stream: Mapping[str, Any]) -> int | None:
    """Bits por componente del color: los que dice la pista o, si no, su formato de píxel."""
    depth = _positive_int(stream.get("bits_per_raw_sample"))
    if depth is not None:
        return depth
    pixel_format = str(stream.get("pix_fmt") or "")
    if not pixel_format:
        return None
    match = _PIXEL_DEPTH.search(pixel_format)
    if match is None:
        return 8
    depth = int(match.group(1))
    # Un número que no es de un componente ('rgb48le', 16 x 3) no se entiende: sin dato
    return depth if 8 < depth <= 16 else None


def _hdr(stream: Mapping[str, Any], frame_side_data: Sequence[Mapping[str, Any]]) -> str | None:
    """Las marcas HDR de la pista de vídeo (ver la cabecera), o None si no es HDR."""
    found: list[str] = []
    dovi = next(
        (
            side_data
            for side_data in stream.get("side_data_list") or []
            if isinstance(side_data, Mapping) and side_data.get("side_data_type") == _DOVI_RECORD
        ),
        None,
    )
    if dovi is not None:
        found.append(_DOLBY_VISION)
    transfer = stream.get("color_transfer")
    if transfer == _PQ:
        if any(
            _HDR10_PLUS_MARK in str(side_data.get("side_data_type") or "")
            for side_data in frame_side_data
            if isinstance(side_data, Mapping)
        ):
            found.append(_HDR10_PLUS)
        # La compatibilidad 0 es la de un Dolby Vision sin capa HDR10 (el perfil 5)
        if dovi is None or dovi.get("dv_bl_signal_compatibility_id") != 0:
            found.append(_HDR10)
    elif transfer == _HLG_TRANSFER:
        found.append(_HLG)
    return MULTI_VALUE_SEPARATOR.join(found) or None


def _bitrate(stream: Mapping[str, Any]) -> int | None:
    """Bits por segundo de una pista: los que da ffprobe o los de las estadísticas de un MKV."""
    rate = _positive_int(stream.get("bit_rate"))
    if rate is not None:
        return rate
    # mkvmerge escribe 'BPS' (a veces con el idioma detrás: 'BPS-eng')
    tags = stream.get("tags")
    if isinstance(tags, Mapping):
        for key, value in tags.items():
            if str(key).upper().partition("-")[0] == "BPS":
                rate = _positive_int(value)
                if rate is not None:
                    return rate
    return None


def _track(stream: Mapping[str, Any], kind: str, position: int) -> dict[str, Any]:
    """La fila de 'video_tracks' de una pista de audio o de subtítulos."""
    disposition = stream.get("disposition") or {}
    tags = stream.get("tags")
    audio = kind == "audio"
    return {
        "kind": kind,
        "position": position,
        "language": normalize_language(_tag(tags, "language")),
        "codec": _text(stream.get("codec_name")),
        "profile": _text(stream.get("profile")) if audio else None,
        "channels": _positive_int(stream.get("channels")) if audio else None,
        "sample_rate": _positive_int(stream.get("sample_rate")) if audio else None,
        "bitrate": _bitrate(stream) if audio else None,
        "is_forced": 1 if disposition.get("forced") else 0,
        "is_default": 1 if disposition.get("default") else 0,
        "title": _text(_tag(tags, "title")),
    }


def _tag(tags: object, name: str) -> object:
    """Una etiqueta de ffprobe, sin mirar mayúsculas ('title' o 'TITLE', según el formato)."""
    if not isinstance(tags, Mapping):
        return None
    if name in tags:
        return tags[name]
    return next((value for key, value in tags.items() if str(key).lower() == name), None)


def _text(value: object) -> str | None:
    """Un texto sin espacios de más; None si está vacío o es 'unknown' (ffprobe no lo sabe)."""
    text = str(value or "").strip()
    return text if text and text.lower() != "unknown" else None


def _positive_int(value: object) -> int | None:
    """Un número entero mayor que 0 ('448000', 6, '24'); None si no lo es ('N/A', 0)."""
    try:
        number = int(float(str(value)))
    except (TypeError, ValueError, OverflowError):
        return None
    return number if number > 0 else None


if __name__ == "__main__":
    # Autoprueba con salidas reales de ffprobe de la muestra del autor (solo los campos que se
    # usan) y algunos casos inventados (carátula, Dolby Vision del iPhone y de perfil 5).
    # Ejecutar desde la raíz del proyecto:  python -m core.metadata.video.technical
    def stream(codec_type: str, codec_name: str, **extra: Any) -> dict[str, Any]:
        """Una pista de ffprobe con lo que se le diga."""
        return {"codec_type": codec_type, "codec_name": codec_name, **extra}

    def audio(codec: str, language: str | None, channels: int, rate: int, **extra: Any) -> dict:
        tags = {"language": language} if language else {}
        tags |= extra.pop("tags", {})
        return stream("audio", codec, channels=channels, sample_rate=str(rate), tags=tags, **extra)

    def subtitle(codec: str, language: str, title: str | None = None, **extra: Any) -> dict:
        tags = {"language": language} | ({"title": title} if title else {})
        return stream("subtitle", codec, tags=tags, **extra)

    forced = {"disposition": {"default": 1, "forced": 1}}
    default = {"disposition": {"default": 1}}

    # 1. «Joker - 4K HDR.mkv»: AV1 HDR10 en 4K, dos audios y tres subtítulos (como el listado:
    #    «ES AC-3 448 kb/s 48 kHz 6 ch», «EN AAC 160 kb/s», «ES Forzados», «ES PGS», «EN PGS»)
    joker = {
        "format": {"format_name": "matroska,webm", "bit_rate": "4199509",
                   "filename": "C:/9 Vídeos/Películas 4K/Joker - 4K HDR.mkv"},
        "streams": [
            stream("video", "av1", profile="Main", pix_fmt="yuv420p10le",
                   avg_frame_rate="24000/1001", color_transfer="smpte2084",
                   tags={"BPS": "3569806"}, **default),
            audio("ac3", "spa", 6, 48000, bit_rate="448000", tags={"BPS": "448000"}, **default),
            audio("aac", "eng", 2, 48000, profile="LC", tags={"BPS": "159783"}),
            subtitle("subrip", "spa", "Forzados", **forced),
            subtitle("hdmv_pgs_subtitle", "spa", "Español PGS"),
            subtitle("hdmv_pgs_subtitle", "eng", "Inglés PGS"),
        ],
    }  # fmt: skip
    hdr10_frame = [{"side_data_type": "Mastering display metadata"},
                   {"side_data_type": "Content light level metadata"}]  # fmt: skip
    assert needs_frame_data(joker)
    data = read_technical(joker, hdr10_frame)
    assert data.details == {
        "container": "matroska", "video_codec": "av1", "frame_rate": 23.976, "bit_depth": 10,
        "hdr": "HDR10", "video_bitrate": 3569806, "overall_bitrate": 4199509,
    }, data.details  # fmt: skip
    summary = [(t["kind"], t["position"], t["language"], t["codec"], t["channels"],
                t["sample_rate"], t["bitrate"], t["is_forced"], t["is_default"], t["title"])
               for t in data.tracks]  # fmt: skip
    assert summary == [
        ("audio", 1, "es", "ac3", 6, 48000, 448000, 0, 1, None),
        ("audio", 2, "en", "aac", 2, 48000, 159783, 0, 0, None),
        ("subtitle", 1, "es", "subrip", None, None, None, 1, 1, "Forzados"),
        ("subtitle", 2, "es", "hdmv_pgs_subtitle", None, None, None, 0, 0, "Español PGS"),
        ("subtitle", 3, "en", "hdmv_pgs_subtitle", None, None, None, 0, 0, "Inglés PGS"),
    ], summary  # fmt: skip
    assert data.tracks[1]["profile"] == "LC" and data.tracks[0]["profile"] is None
    assert data.tracks[2]["profile"] is None  # un subtítulo no tiene variante
    # Sin mirar el fotograma, el mismo HDR10 (HDR10+ es lo único que va en él)
    assert read_technical(joker).details["hdr"] == "HDR10"
    print("1. «Joker - 4K HDR»: AV1, 10 bits, HDR10, 3570 kb/s; dos audios y tres subtítulos")

    # 2. «Lucky 1x01.mkv»: Dolby Vision (perfil 8, compatible con HDR10), HDR10+ y HDR10
    lucky_video = stream(
        "video", "hevc", profile="Main 10", pix_fmt="yuv420p10le", avg_frame_rate="24000/1001",
        color_transfer="smpte2084", tags={"BPS": "1103535"},
        side_data_list=[{"side_data_type": "Content light level metadata"},
                        {"side_data_type": "Mastering display metadata"},
                        {"side_data_type": "DOVI configuration record", "dv_profile": 8,
                         "dv_bl_signal_compatibility_id": 1}],
    )  # fmt: skip
    lucky = {"format": {"format_name": "matroska,webm", "bit_rate": "1745364"},
             "streams": [lucky_video, audio("eac3", "spa", 6, 48000, bit_rate="640000")]}  # fmt: skip
    lucky_frame = [*hdr10_frame, {"side_data_type": "Dolby Vision RPU Data"},
                   {"side_data_type": "HDR Dynamic Metadata SMPTE2094-40 (HDR10+)"}]  # fmt: skip
    assert read_technical(lucky, lucky_frame).details["hdr"] == "Dolby Vision; HDR10+; HDR10"
    assert read_technical(lucky).details["hdr"] == "Dolby Vision; HDR10"  # sin el fotograma
    print("2. «Lucky 1x01»: Dolby Vision; HDR10+; HDR10")

    # 3. «El Faro (2020) [...].avi»: AVI con Xvid (MPEG-4) y AC-3 sin idioma, tasas de ffprobe
    faro = {
        "format": {"format_name": "avi", "bit_rate": "2535505"},
        "streams": [
            stream("video", "mpeg4", profile="Advanced Simple Profile", pix_fmt="yuv420p",
                   avg_frame_rate="2997/125", bit_rate="2078140"),
            audio("ac3", None, 6, 48000, bit_rate="448000"),
        ],
    }  # fmt: skip
    data = read_technical(faro)
    assert not needs_frame_data(faro)
    assert data.details == {
        "container": "avi", "video_codec": "mpeg4", "frame_rate": 23.976, "bit_depth": 8,
        "hdr": None, "video_bitrate": 2078140, "overall_bitrate": 2535505,
    }, data.details  # fmt: skip
    assert data.tracks[0]["language"] is None and data.tracks[0]["bitrate"] == 448000
    assert data.tracks[0]["is_default"] == 0
    print("3. «El Faro»: AVI, MPEG-4, sin idioma en el audio")

    # 4. «F1 2003 03 Brasil.mp4»: MP4 (marca 'mp42') con el idioma 'und' -> sin idioma
    f1 = {
        "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "bit_rate": "362613",
                   "tags": {"major_brand": "mp42"}},
        "streams": [
            stream("video", "hevc", pix_fmt="yuv420p", avg_frame_rate="25/1", bit_rate="258226",
                   color_transfer="bt709", tags={"language": "und"}),
            audio("aac", "und", 2, 44100, profile="LC", bit_rate="96000"),
        ],
    }  # fmt: skip
    data = read_technical(f1)
    assert (data.details["container"], data.details["video_bitrate"]) == ("mp4", 258226)
    assert data.details["frame_rate"] == 25.0 and data.tracks[0]["language"] is None
    print("4. «F1 2003»: MP4, 258 kb/s; el idioma 'und', sin idioma")

    # 5. «Manhunt Unabomber 2x01.mkv»: un MKV sin estadísticas: sin tasa de vídeo ni de
    #    audio (se queda vacía: «No disponible»); la del archivo, sí
    manhunt = {
        "format": {"format_name": "matroska,webm", "bit_rate": "1470775"},
        "streams": [
            stream("video", "hevc", pix_fmt="yuv420p10le", avg_frame_rate="25/1",
                   color_transfer="bt709"),
            audio("aac", "spa", 2, 44100, profile="LC"),
        ],
    }  # fmt: skip
    data = read_technical(manhunt)
    assert data.details["video_bitrate"] is None and data.details["overall_bitrate"] == 1470775
    assert data.tracks[0]["bitrate"] is None and data.tracks[0]["language"] == "es"
    print("5. «Manhunt»: sin estadísticas, sin tasa de vídeo; la del archivo, sí")

    # 6. «Dune BDR1080...mkv»: TrueHD con Atmos (la variante aparte) y un subtítulo forzado
    #    sin nombre (la marca de la pista, no su nombre); el idioma del vídeo no cuenta
    dune = {
        "format": {"format_name": "matroska,webm", "bit_rate": "27048744"},
        "streams": [
            stream("video", "h264", profile="High", pix_fmt="yuv420p", bits_per_raw_sample="8",
                   avg_frame_rate="24000/1001", tags={"language": "spa", "BPS": "22825915"}),
            audio("truehd", "eng", 8, 48000, profile="Dolby TrueHD + Dolby Atmos",
                  tags={"BPS": "3242671"}, **default),
            audio("ac3", "spa", 6, 48000, bit_rate="448000"),
            subtitle("hdmv_pgs_subtitle", "eng"),
            subtitle("subrip", "spa", **forced),
        ],
    }  # fmt: skip
    data = read_technical(dune)
    assert data.details["hdr"] is None and data.details["bit_depth"] == 8
    assert data.tracks[0]["codec"] == "truehd" and data.tracks[0]["profile"].endswith("Atmos")
    assert (data.tracks[0]["channels"], data.tracks[0]["bitrate"]) == (8, 3242671)
    assert data.tracks[3] == {
        "kind": "subtitle", "position": 2, "language": "es", "codec": "subrip", "profile": None,
        "channels": None, "sample_rate": None, "bitrate": None, "is_forced": 1, "is_default": 1,
        "title": None,
    }, data.tracks[3]  # fmt: skip
    print("6. «Dune»: TrueHD + Atmos, aparte; el forzado sin nombre, por su marca")

    # 7. Casos inventados: la carátula de un MP4 no es el vídeo; un vídeo del iPhone (MOV,
    #    Dolby Vision 8.4 compatible con HLG); Dolby Vision de perfil 5 (sin capa HDR10)
    iphone = {
        "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "tags": {"major_brand": "qt  "}},
        "streams": [
            stream("video", "mjpeg", disposition={"attached_pic": 1}, pix_fmt="yuvj420p"),
            stream("video", "hevc", pix_fmt="yuv420p10le", avg_frame_rate="0/0",
                   r_frame_rate="30/1", color_transfer="arib-std-b67",
                   side_data_list=[{"side_data_type": "DOVI configuration record",
                                    "dv_bl_signal_compatibility_id": 4}]),
        ],
    }  # fmt: skip
    data = read_technical(iphone)
    assert data.details["container"] == "mov" and data.details["video_codec"] == "hevc"
    assert data.details["hdr"] == "Dolby Vision; HLG" and data.details["frame_rate"] == 30.0
    assert data.details["overall_bitrate"] is None and data.tracks == []
    assert not needs_frame_data(iphone)  # HLG: no puede llevar HDR10+
    profile5 = {"streams": [stream("video", "hevc", color_transfer="smpte2084", side_data_list=[
        {"side_data_type": "DOVI configuration record", "dv_bl_signal_compatibility_id": 0}])]}  # fmt: skip
    assert read_technical(profile5).details["hdr"] == "Dolby Vision"
    webm = {"format": {"format_name": "matroska,webm", "filename": "/v/clip.WEBM"},
            "streams": [stream("video", "vp9", pix_fmt="yuv420p")]}  # fmt: skip
    assert read_technical(webm).details["container"] == "webm"
    print("7. Carátula de un MP4, iPhone (Dolby Vision; HLG), Dolby Vision 5 y WebM")

    # 8. Lo que no se entiende queda vacío; sin vídeo, solo lo del contenedor y las pistas
    assert read_technical({}) == empty_technical() == TechnicalData(
        dict.fromkeys(TECHNICAL_COLUMNS), []
    )
    assert read_technical({"streams": "nada", "format": "nada"}) == empty_technical()
    only_audio = read_technical({"format": {"format_name": "matroska,webm"},
                                 "streams": [audio("aac", "spa", 2, 48000)]})  # fmt: skip
    assert only_audio.details["video_codec"] is None and len(only_audio.tracks) == 1
    for pixel_format, depth in (("yuv420p", 8), ("nv12", 8), ("p010le", 10), ("gray12be", 12),
                                ("rgb48le", None), ("", None)):  # fmt: skip
        assert _bit_depth({"pix_fmt": pixel_format}) == depth, pixel_format
    for value, number in (("448000", 448000), (6, 6), ("N/A", None), (0, None), (None, None)):
        assert _positive_int(value) == number, value
    assert _text("unknown") is None and _text("  Main 10 ") == "Main 10"
    print("8. Lo que no se entiende, vacío: «No disponible»")
    print("Autoprueba finalizada correctamente.")
