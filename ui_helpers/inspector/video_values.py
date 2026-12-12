"""Los textos de las secciones «Vídeo» y «Ficha» del inspector: una fila por dato.

Este módulo NO depende de Qt ni de la base de datos: cada sección ('video_section.py',
'work_section.py') le pasa los datos de los vídeos seleccionados
('core/catalog/video_stats': 'VideoStats', 'WorkStats') y recibe el texto de cada fila,
con su texto emergente y si va en gris. Así las reglas se prueban sin ventana.

Las filas (acordadas con el autor el 09/12/2026, docs/MOD_VIDEO.md, VID 3.1):

    Contenedor     Matroska (MKV)
    Vídeo          HEVC (H.265) · 23,976 fps
    Resolución     1920 × 818                                         [FHD]
    Color          10 bits · HDR10                       («8 bits · SDR»)
    Tasa de bits   1.557 kbps · 2.007 kbps en total
    Duración       2:10:00
    ─────────────────────────
    Audio 1        Español · AC-3 5.1 · 640 kbps · 48 kHz
    Subtítulos 1   Español · Forzados · SRT

Con VARIOS vídeos, cada fila enseña lo que tienen igual todos (lo demás no sale, como la
fila «Calidad» de «Audio»); si no queda nada, «Varios» en gris. La duración se suma. Cada
pista, por su número: «Audio 1» es la primera pista de audio de cada vídeo (un vídeo sin
ella cuenta como distinto). Sin el dato, «No disponible» en gris: los datos técnicos los
lee ffprobe y, sin él, no hay ninguno. Sin pistas de un tipo, una fila sin número:
«Subtítulos · Ninguno» (solo si todos están leídos; si no, no se sabe).

En el texto emergente de una pista, lo que no cabe en la línea: su nombre («Español AC3 5.1
@ 640 Kbps»), si es la predeterminada y cuántos vídeos la tienen.

La insignia de «Resolución» ('resolution_badge', VID 3.6): la clase de resolución de los
vídeos (4K, FHD, HD o SD; 'core/video/resolution.py'), con su nombre en el emergente. Con
varios vídeos de tamaños distintos pero de la misma clase, el tamaño es «Varios» y la
insignia sale; de clases distintas, o sin el tamaño de alguno, no sale.

«Ficha» ('work_rows', VID 3.1b): lo de la obra y, debajo de una raya, lo del archivo en
ella. Con varios vídeos, el valor común o «Varios» en gris; sin el dato, en blanco:

    Título         Breaking Bad
    Tipo           Serie
    Año            2008
    ─────────────────────────
    Episodio       S01E01 · Pilot                        («S01E02-E03»)
    Parte          1
    Versión        4K HDR

Los nombres: los códecs de vídeo, de 'formatting.format_codec'; los contenedores y los
códecs de audio, de 'core/video/codecs.py' (los usan también los filtros); el idioma, de
'core/video/languages.language_name'; los formatos de subtítulos, aquí (las claves son las
de ffprobe, como las guarda 'technical.py'; una que no está, en mayúsculas).

Las etiquetas de las filas («Contenedor», «Episodio», «Audio 1»...) también están aquí
('TECHNICAL_LABELS', 'WORK_LABELS' y 'TRACK_KIND_LABELS'): las secciones las toman de este
módulo y también la ficha de la vista individual (VID 8.1), para que digan lo mismo.

Los textos que solo usa la ficha (VID 8.1a2; 'ui_helpers/record/record_context.py'), aquí
también, junto a los demás:

    in_work_text(rows)         lo que es el archivo en su obra, en una línea, con las filas
                               de 'work_rows': «S01E01 · Pilot», «Parte 2 · Montaje del
                               director», «4K HDR»
    long_duration_text(s)      la duración en la ficha: «2 h 57 min», «58 min», «45 s» (en
                               el inspector, «2:57:08»)
    FILE_LABELS                las filas de su apartado «Archivo»: Nombre, Tamaño, Carpeta

1.4.0 Los textos de la ficha de VID 8.1 ('in_work_text', 'long_duration_text' y
      'FILE_LABELS'); 'track_rows' puede dar solo las pistas de un tipo ('kinds'), porque
      la ficha las pone en apartados distintos (VID 8.1a2).
1.3.0 Las etiquetas de las filas de «Vídeo» y «Ficha» ('TECHNICAL_LABELS' y
      'WORK_LABELS'), aquí, desde 'video_section.py' y 'work_section.py', para que la
      ficha de VID 8.1 use los mismos textos (paso VID 8.1a1); nada cambia.
1.2.1 Los nombres de los contenedores y de los códecs de audio ('container_name' y
      'audio_codec_name'), a 'core/video/codecs.py' (VID 3.3a); nada cambia.
1.2.0 La fila «Resolución» (el tamaño, que deja la fila «Vídeo») y su insignia,
      'resolution_badge' (VID 3.6).
1.1.0 'work_rows': los textos de «Ficha» (VID 3.1b).
1.0.0 Primera versión (09/12/2026; docs/MOD_VIDEO.md, paso VID 3.1a).

Prueba rápida (sin Qt):
    python -m ui_helpers.inspector.video_values
"""

__version__ = "1.4.0"
__all__ = [
    "FILE_LABELS",
    "NOT_AVAILABLE_TEXT",
    "NO_TRACKS_TEXT",
    "TECHNICAL_LABELS",
    "TRACK_KIND_LABELS",
    "WORK_LABELS",
    "RowText",
    "channel_layout",
    "in_work_text",
    "long_duration_text",
    "resolution_badge",
    "subtitle_format_name",
    "technical_rows",
    "track_rows",
    "work_rows",
]

# Librerías estándar
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

# Módulos del proyecto
from core.catalog.selection_metadata import MIXED, VALUE, FieldValue
from core.catalog.video_stats import TRACK_KINDS, TrackStats, VideoStats, WorkStats
from core.video.codecs import audio_codec_name, container_name
from core.video.kinds import kind_label
from core.video.languages import language_name
from core.video.resolution import RESOLUTION_CLASSES
from ui_helpers.inspector.formatting import (
    format_bitrate,
    format_codec,
    format_count,
    format_duration,
    format_sample_rate,
)
from ui_helpers.inspector.metadata_fields import MIXED_TEXT
from ui_helpers.models.video_cards import episode_code

# Sin el dato (sin ffprobe, o el archivo no lo dice)
NOT_AVAILABLE_TEXT = "No disponible"
# Un vídeo sin pistas de un tipo (p. ej. sin subtítulos)
NO_TRACKS_TEXT = "Ninguno"
# Separador de las partes de una fila (como en «Audio»)
_SEPARATOR = " · "
# Las etiquetas de las filas de «Vídeo», por la clave de 'technical_rows', en el orden en
# que salen en el inspector
TECHNICAL_LABELS: dict[str, str] = {
    "container": "Contenedor",
    "video": "Vídeo",
    "resolution": "Resolución",
    "color": "Color",
    "bitrate": "Tasa de bits",
    "duration": "Duración",
}
# Las etiquetas de las filas de «Ficha», por la clave de 'work_rows' ('WORK_FIELD_KEYS'):
# lo de la obra y lo del archivo en ella (dónde va la raya lo decide el inspector)
WORK_LABELS: dict[str, str] = {
    "title": "Título",
    "kind": "Tipo",
    "year": "Año",
    "episode": "Episodio",
    "part": "Parte",
    "edition": "Versión",
}
# Un tipo de pista -> la etiqueta de su fila («Audio 1», «Subtítulos 2»)
TRACK_KIND_LABELS: dict[str, str] = {"audio": "Audio", "subtitle": "Subtítulos"}
# Las filas del apartado «Archivo» de la ficha (VID 8.1), en su orden: los mismos nombres
# que la sección «Selección» del inspector
FILE_LABELS: dict[str, str] = {"name": "Nombre", "size": "Tamaño", "folder": "Carpeta"}

# Formatos de subtítulos (ffprobe) -> nombre
_SUBTITLE_FORMATS: dict[str, str] = {
    "subrip": "SRT",
    "srt": "SRT",
    "hdmv_pgs_subtitle": "PGS",
    "ass": "ASS",
    "ssa": "SSA",
    "dvd_subtitle": "VobSub",
    "dvb_subtitle": "DVB",
    "mov_text": "Texto MP4",
    "webvtt": "WebVTT",
}
# Canales -> la disposición habitual (6 son 5.1; 8, 7.1); los demás, «N canales»
_CHANNEL_LAYOUTS: dict[int, str] = {1: "Mono", 2: "Estéreo", 6: "5.1", 7: "6.1", 8: "7.1"}


@dataclass(frozen=True, slots=True)
class RowText:
    """El texto de una fila: lo que se ve, su texto emergente y si va en gris («Varios»,
    «No disponible»)."""

    text: str
    tooltip: str = ""
    secondary: bool = False


# -------------------------------------------------------------------------
# Nombres
# -------------------------------------------------------------------------


def channel_layout(channels: int | None) -> str:
    """'Mono', 'Estéreo', '5.1', '7.1' o '4 canales'."""
    if not channels or channels <= 0:
        return ""
    return _CHANNEL_LAYOUTS.get(channels, f"{channels} canales")


def subtitle_format_name(codec: str | None) -> str:
    """'subrip' -> 'SRT', 'hdmv_pgs_subtitle' -> 'PGS'; uno que no está, en mayúsculas."""
    if not codec or not codec.strip():
        return ""
    key = codec.strip().lower()
    return _SUBTITLE_FORMATS.get(key, key.upper())


def _frame_rate(fps: float) -> str:
    """Los fotogramas con hasta tres decimales, como se dicen en vídeo: '23,976 fps', '25 fps'."""
    text = f"{fps:.3f}".rstrip("0").rstrip(".")
    return f"{text.replace('.', ',')} fps"


# -------------------------------------------------------------------------
# Las filas
# -------------------------------------------------------------------------


def _common(value: FieldValue) -> Any:
    """El valor de un campo de una sola columna si es el mismo en todos; si no, None."""
    return value.value[0] if value.state == VALUE and value.value else None


def _join(parts: list[str], values: list[FieldValue], tooltip: str = "") -> RowText:
    """Una fila con las partes comunes. Sin ninguna: «Varios» si los vídeos difieren y, si
    no, «No disponible». Si falta alguna porque difiere, el emergente lo dice."""
    shown = [part for part in parts if part]
    mixed = any(value.state == MIXED for value in values)
    if not shown:
        return RowText(MIXED_TEXT if mixed else NOT_AVAILABLE_TEXT, tooltip, secondary=True)
    if mixed:
        note = "Lo que no es igual en todos los vídeos no sale"
        tooltip = f"{tooltip}\n{note}" if tooltip else note
    return RowText(_SEPARATOR.join(shown), tooltip)


def _field_row(
    stats: VideoStats, keys: tuple[str, ...], text: Callable[..., str], tooltip: str = ""
) -> RowText:
    """Una fila de una sola parte (el contenedor): su texto o «Varios» / «No disponible»."""
    values = [stats.value(key) for key in keys]
    common = [_common(value) for value in values]
    part = text(*common) if all(value is not None for value in common) else ""
    return _join([part], values, tooltip)


def technical_rows(stats: VideoStats) -> dict[str, RowText]:
    """Las filas de los datos del vídeo: 'container', 'video', 'resolution', 'color',
    'bitrate' y 'duration' (ver el docstring del módulo). Sin vídeos, todas vacías."""
    if stats.count == 0:
        return {key: RowText("") for key in TECHNICAL_LABELS}
    rows: dict[str, RowText] = {}
    rows["container"] = _field_row(stats, ("container",), container_name)

    codec, fps = stats.value("video_codec"), stats.value("frame_rate")
    rows["video"] = _join(
        [format_codec(_common(codec)), _frame_rate(_common(fps)) if _common(fps) else ""],
        [codec, fps],
    )

    # El tamaño, en su fila (VID 3.6): su clase va en la insignia ('resolution_badge')
    dimensions = stats.value("dimensions")
    size = dimensions.value if dimensions.state == VALUE and dimensions.value else None
    rows["resolution"] = _join(
        [f"{size[0]} × {size[1]}" if size and size[0] and size[1] else ""], [dimensions]
    )

    bits, hdr = stats.value("bit_depth"), stats.value("hdr")
    if hdr.state == VALUE:
        # Las marcas, de la más concreta a la más general («Dolby Vision; HDR10+; HDR10»)
        dynamic = ", ".join(part.strip() for part in str(_common(hdr)).split(";") if part.strip())
    elif hdr.state != MIXED and stats.read == stats.count:
        dynamic = "SDR"  # leídos todos y ninguno con marca HDR
    else:
        dynamic = ""
    rows["color"] = _join(
        [f"{_common(bits)} bits" if _common(bits) else "", dynamic],
        [bits, hdr],
        "Profundidad de color y rango dinámico (HDR o SDR)",
    )

    video_bps, overall_bps = stats.value("video_bitrate"), stats.value("overall_bitrate")
    video_text = format_bitrate(_common(video_bps))
    overall_text = format_bitrate(_common(overall_bps))
    lines = [
        f"Del vídeo: {video_text}" if video_text else "",
        f"Del archivo entero (vídeo, audio y subtítulos): {overall_text}" if overall_text else "",
    ]
    rows["bitrate"] = _join(
        [video_text, f"{overall_text} en total" if overall_text else ""],
        [video_bps, overall_bps],
        "\n".join(line for line in lines if line),
    )

    tooltip = ""
    if stats.count > 1 and stats.duration_s is not None:
        if stats.with_duration < stats.count:
            tooltip = (
                f"Suma de {format_count(stats.with_duration)} de los "
                f"{format_count(stats.count)} vídeos (los demás no tienen duración)"
            )
        else:
            tooltip = f"Suma de los {format_count(stats.count)} vídeos"
    duration = format_duration(stats.duration_s)
    rows["duration"] = (
        RowText(duration, tooltip) if duration else RowText(NOT_AVAILABLE_TEXT, secondary=True)
    )
    return rows


def resolution_badge(stats: VideoStats) -> RowText | None:
    """La insignia de la fila «Resolución»: la clase común de los vídeos («FHD») y, en su
    emergente, su nombre («Full HD (1080p)»; con varios, «Los 9 vídeos son HD (720p)»).
    None si no es la misma en todos o no se sabe (sin el tamaño de alguno)."""
    value = stats.resolution_class
    if value.state != VALUE or not value.value:
        return None
    found = next((item for item in RESOLUTION_CLASSES if item.key == value.value[0]), None)
    if found is None:
        return None
    if stats.count > 1:
        tooltip = f"Los {format_count(stats.count)} vídeos son {found.description}"
        return RowText(found.label, tooltip)
    return RowText(found.label, found.description)


def _track_text(track: TrackStats) -> RowText:
    """La línea de una pista: «Español · AC-3 5.1 · 640 kbps · 48 kHz» (audio) o «Español ·
    Forzados · SRT» (subtítulos), con lo que tienen igual todos los vídeos."""
    value = track.value
    language = language_name(_common(value("language")))
    if track.kind == "audio":
        columns = ("language", "codec", "profile", "channels", "bitrate", "sample_rate")
        codec = audio_codec_name(_common(value("codec")), _common(value("profile")))
        layout = channel_layout(_common(value("channels")))
        parts = [
            language,
            " ".join(part for part in (codec, layout) if part),
            format_bitrate(_common(value("bitrate"))),
            format_sample_rate(_common(value("sample_rate"))),
        ]
    else:
        columns = ("language", "codec", "is_forced")
        parts = [
            language,
            "Forzados" if _common(value("is_forced")) == 1 else "",
            subtitle_format_name(_common(value("codec"))),
        ]
    lines = []
    title = _common(value("title"))
    if title:
        lines.append(f"Nombre de la pista: {title}")
    if _common(value("is_default")) == 1:
        lines.append("Pista predeterminada")
    if value("language").state != MIXED and not language:
        lines.append("El archivo no dice su idioma")
    return _join(parts, [value(column) for column in columns], "\n".join(lines))


def track_rows(
    stats: VideoStats, kinds: Sequence[str] = TRACK_KINDS
) -> list[tuple[str, RowText]]:
    """Las filas de las pistas: (etiqueta, texto), las de audio y después las de subtítulos
    (o solo las de los tipos de 'kinds': la ficha pone cada tipo en su apartado).

    Cada pista, con su número («Audio 1»). Sin pistas de un tipo, una fila sin número:
    «Ninguno» si todos los vídeos están leídos, «No disponible» si ninguno lo está y
    «Varios» si unos sí y otros no. Si no todos tienen una pista, el emergente lo dice.
    """
    if stats.count == 0:
        return []
    rows: list[tuple[str, RowText]] = []
    for kind in kinds:
        label = TRACK_KIND_LABELS[kind]
        tracks = stats.tracks_of(kind)
        if not tracks:
            if stats.read == stats.count:
                rows.append((label, RowText(NO_TRACKS_TEXT)))
            elif stats.read == 0:
                rows.append((label, RowText(NOT_AVAILABLE_TEXT, secondary=True)))
            else:
                rows.append((label, RowText(MIXED_TEXT, secondary=True)))
            continue
        for track in tracks:
            row = _track_text(track)
            if track.present < stats.count:
                note = (
                    f"La tienen {format_count(track.present)} de los "
                    f"{format_count(stats.count)} vídeos"
                )
                tooltip = f"{row.tooltip}\n{note}" if row.tooltip else note
                row = RowText(row.text, tooltip, row.secondary)
            rows.append((f"{label} {track.position}", row))
    return rows


def _episode_text(season: int, episode: int, episode_end: int | None, title: str | None) -> str:
    """«S01E01 · Pilot», como dentro de su serie en la tarjeta; sin título, «S01E02-E03»."""
    code = episode_code(season, episode, episode_end)
    return f"{code}{_SEPARATOR}{title}" if title else code


# Cómo se escribe el valor común de cada campo de la ficha (la tupla de sus columnas)
_WORK_TEXTS: dict[str, Callable[..., str]] = {
    "title": str,
    "kind": kind_label,
    "year": str,
    "episode": _episode_text,
    "part": str,
    "edition": str,
}


def work_rows(stats: WorkStats) -> dict[str, RowText]:
    """Las filas de «Ficha», por la clave de su campo ('WORK_FIELD_KEYS'): el valor común,
    «Varios» en gris si los vídeos difieren (o unos lo tienen y otros no) y, sin el dato,
    en blanco (una película no tiene episodio; aún no hay fichas descargadas)."""
    rows: dict[str, RowText] = {}
    for key, text in _WORK_TEXTS.items():
        value = stats.value(key)
        if value.state == MIXED:
            rows[key] = RowText(MIXED_TEXT, secondary=True)
        elif value.state == VALUE and value.value:
            rows[key] = RowText(text(*value.value))
        else:
            rows[key] = RowText("")
    return rows


# -------------------------------------------------------------------------
# Los textos que solo usa la ficha (VID 8.1)
# -------------------------------------------------------------------------


def in_work_text(rows: Mapping[str, RowText]) -> str:
    """Lo que es el archivo en su obra, en una línea igual para todos (V38): el episodio,
    la parte y la versión que haya, de las filas de 'work_rows' («S01E01 · Pilot», «Parte 2 ·
    Montaje del director», «4K HDR»). Vacía si no es nada (una película de un solo archivo)
    o si el dato no es uno solo («Varios»: la ficha es de un archivo)."""
    episode, part, edition = (rows[key] for key in ("episode", "part", "edition"))
    parts = [
        episode.text if not episode.secondary else "",
        f"{WORK_LABELS['part']} {part.text}" if part.text and not part.secondary else "",
        edition.text if not edition.secondary else "",
    ]
    return _SEPARATOR.join(text for text in parts if text)


def long_duration_text(seconds: float | None) -> str:
    """La duración en la ficha, redondeada al minuto: «2 h 57 min», «2 h», «58 min»; por
    debajo de un minuto, «45 s». Vacía sin ella (en el inspector, «2:57:08»)."""
    if seconds is None or seconds < 0:
        return ""
    if round(seconds) < 60:
        return f"{round(seconds)} s"
    hours, minutes = divmod(round(seconds / 60), 60)
    if not hours:
        return f"{minutes} min"
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


if __name__ == "__main__":
    # Autoprueba (sin Qt). Ejecutar desde la raíz del proyecto:
    #   python -m ui_helpers.inspector.video_values
    from core.catalog.selection_metadata import EMPTY

    def fv(*values: Any) -> FieldValue:
        """Un valor común (o vacío, sin argumentos)."""
        return FieldValue(VALUE, values) if values else FieldValue(EMPTY)

    varios = FieldValue(MIXED)

    # --- Los nombres (los contenedores y los códecs de audio, en la de 'core/video/codecs')
    assert [channel_layout(n) for n in (1, 2, 6, 8, 4, None)] == [
        "Mono", "Estéreo", "5.1", "7.1", "4 canales", ""
    ]  # fmt: skip
    assert subtitle_format_name("subrip") == "SRT" and subtitle_format_name("hdmv_pgs_subtitle") == "PGS"
    assert subtitle_format_name("eia_608") == "EIA_608" and subtitle_format_name("") == ""
    assert _frame_rate(23.976) == "23,976 fps" and _frame_rate(25.0) == "25 fps"
    assert _frame_rate(29.97) == "29,97 fps"

    # --- Una película (Skyfall, de la muestra del autor)
    skyfall = VideoStats(
        count=1, read=1, duration_s=8589.957, with_duration=1,
        fields={"container": fv("matroska"), "video_codec": fv("hevc"), "dimensions": fv(1916, 800),
                "frame_rate": fv(23.976), "bit_depth": fv(10), "hdr": fv(),
                "video_bitrate": fv(1836088), "overall_bitrate": fv(2477911)},
        tracks=(
            TrackStats("audio", 1, 1, {"language": fv("es"), "codec": fv("ac3"), "profile": fv(),
                                       "channels": fv(6), "sample_rate": fv(48000),
                                       "bitrate": fv(640000), "is_forced": fv(0),
                                       "is_default": fv(1), "title": fv()}),
            TrackStats("subtitle", 1, 1, {"language": fv("es"), "codec": fv("subrip"),
                                          "is_forced": fv(1), "is_default": fv(1),
                                          "title": fv("Forzados")}),
            TrackStats("subtitle", 2, 1, {"language": fv("es"), "codec": fv("subrip"),
                                          "is_forced": fv(0), "is_default": fv(0),
                                          "title": fv("Español")}),
        ),
    )  # fmt: skip
    rows = technical_rows(skyfall)
    # Cada fila, con su etiqueta, en el orden del inspector
    assert list(rows) == list(TECHNICAL_LABELS), list(rows)
    assert rows["container"] == RowText("Matroska (MKV)")
    assert rows["video"] == RowText("HEVC (H.265) · 23,976 fps")
    assert rows["resolution"] == RowText("1916 × 800")
    from dataclasses import replace

    skyfall_fhd = replace(skyfall, resolution_class=fv("fhd"))
    assert resolution_badge(skyfall_fhd) == RowText("FHD", "Full HD (1080p)")
    assert resolution_badge(skyfall) is None  # sin la clase (no se ha pedido)
    assert rows["color"].text == "10 bits · SDR" and not rows["color"].secondary
    assert rows["bitrate"].text == "1.836 kbps · 2.478 kbps en total"
    assert rows["bitrate"].tooltip.startswith("Del vídeo: 1.836 kbps\n")
    assert rows["duration"] == RowText("2:23:10")
    tracks = track_rows(skyfall)
    assert [label for label, _row in tracks] == ["Audio 1", "Subtítulos 1", "Subtítulos 2"]
    audio = tracks[0][1]
    assert audio.text == "Español · AC-3 5.1 · 640 kbps · 48 kHz" and audio.tooltip == "Pista predeterminada"
    assert tracks[1][1].text == "Español · Forzados · SRT"
    assert tracks[1][1].tooltip == "Nombre de la pista: Forzados\nPista predeterminada"
    assert tracks[2][1] == RowText("Español · SRT", "Nombre de la pista: Español")
    # Solo las de un tipo (la ficha pone cada uno en su apartado)
    assert track_rows(skyfall, ("subtitle",)) == tracks[1:]
    assert track_rows(skyfall, ("audio",)) == tracks[:1]

    # --- HDR, sin tasa del vídeo y sin subtítulos
    joker = VideoStats(
        count=1, read=1,
        fields={"container": fv("matroska"), "video_codec": fv("av1"), "bit_depth": fv(10),
                "hdr": fv("Dolby Vision; HDR10+; HDR10"), "overall_bitrate": fv(15_000_000)},
        tracks=(TrackStats("audio", 1, 1, {"language": fv(), "codec": fv("truehd"),
                                           "profile": fv("Dolby TrueHD + Dolby Atmos"),
                                           "channels": fv(8)}),),
    )  # fmt: skip
    rows = technical_rows(joker)
    assert rows["color"].text == "10 bits · Dolby Vision, HDR10+, HDR10"
    assert rows["video"].text == "AV1" and rows["bitrate"].text == "15.000 kbps en total"
    assert rows["resolution"] == RowText(NOT_AVAILABLE_TEXT, secondary=True)  # sin tamaño
    assert rows["duration"] == RowText(NOT_AVAILABLE_TEXT, secondary=True)
    tracks = track_rows(joker)
    assert tracks[0] == ("Audio 1", RowText("TrueHD Atmos 7.1", "El archivo no dice su idioma"))
    assert tracks[1] == ("Subtítulos", RowText(NO_TRACKS_TEXT))

    # --- Varios: lo común sale; lo demás no (y el emergente lo dice); sin nada, «Varios»
    several = VideoStats(
        count=3, read=3, duration_s=30000.0, with_duration=2,
        fields={"container": varios, "video_codec": fv("hevc"), "dimensions": varios,
                "frame_rate": fv(23.976), "bit_depth": varios, "hdr": varios,
                "video_bitrate": varios, "overall_bitrate": varios},
        tracks=(TrackStats("audio", 1, 3, {"language": fv("es"), "codec": fv("ac3"),
                                           "channels": fv(6), "bitrate": varios,
                                           "sample_rate": fv(48000), "is_default": varios}),
                TrackStats("audio", 2, 1, {"language": varios, "codec": varios})),
    )  # fmt: skip
    rows = technical_rows(several)
    assert rows["container"] == RowText(MIXED_TEXT, secondary=True)
    # El tamaño ya no está en «Vídeo»: lo que se ve en ella es igual en todos
    assert rows["video"] == RowText("HEVC (H.265) · 23,976 fps")
    assert rows["resolution"] == RowText(MIXED_TEXT, secondary=True)
    # La insignia: de la misma clase todos, aunque el tamaño sea «Varios»; si no, nada
    several_hd = VideoStats(count=9, read=9, resolution_class=fv("hd"))
    assert resolution_badge(several_hd) == RowText("HD", "Los 9 vídeos son HD (720p)")
    assert resolution_badge(VideoStats(count=2, resolution_class=varios)) is None
    assert resolution_badge(VideoStats(count=1, resolution_class=fv("sd"))) == RowText(
        "SD", "SD (definición estándar)"
    )
    assert resolution_badge(VideoStats(count=1, resolution_class=fv("8k"))) is None  # desconocida
    assert rows["color"].text == MIXED_TEXT and rows["color"].secondary
    assert rows["bitrate"] == RowText(MIXED_TEXT, "", secondary=True)
    assert rows["duration"].text == "8:20:00"
    assert rows["duration"].tooltip == "Suma de 2 de los 3 vídeos (los demás no tienen duración)"
    tracks = track_rows(several)
    assert tracks[0][1].text == "Español · AC-3 5.1 · 48 kHz"
    assert tracks[1] == ("Audio 2", RowText(MIXED_TEXT, "La tienen 1 de los 3 vídeos", secondary=True))
    assert tracks[2] == ("Subtítulos", RowText(NO_TRACKS_TEXT))  # ninguno tiene

    # --- Todos iguales en lo que se ve: sin aviso de lo que no sale; la duración, sumada
    same = VideoStats(count=2, read=2, duration_s=100.0, with_duration=2,
                      fields={"container": fv("mp4"), "hdr": fv()})  # fmt: skip
    rows = technical_rows(same)
    assert rows["container"] == RowText("MP4") and rows["duration"].tooltip == "Suma de los 2 vídeos"
    assert rows["color"] == RowText("SDR", "Profundidad de color y rango dinámico (HDR o SDR)")

    # --- Sin ffprobe: «No disponible»; el tamaño sí (es de ExifTool); no se dice SDR
    unread = VideoStats(count=1, read=0, fields={"dimensions": fv(1280, 720), "hdr": fv()})
    rows = technical_rows(unread)
    assert rows["container"] == RowText(NOT_AVAILABLE_TEXT, secondary=True)
    assert rows["resolution"] == RowText("1280 × 720") and rows["color"].text == NOT_AVAILABLE_TEXT
    assert rows["video"] == RowText(NOT_AVAILABLE_TEXT, secondary=True)
    assert track_rows(unread) == [
        ("Audio", RowText(NOT_AVAILABLE_TEXT, secondary=True)),
        ("Subtítulos", RowText(NOT_AVAILABLE_TEXT, secondary=True)),
    ]
    # Unos leídos y otros no, sin pistas: no se sabe
    half = VideoStats(count=2, read=1)
    assert track_rows(half)[1] == ("Subtítulos", RowText(MIXED_TEXT, secondary=True))
    assert technical_rows(half)["color"] == RowText(
        NOT_AVAILABLE_TEXT, "Profundidad de color y rango dinámico (HDR o SDR)", secondary=True
    )

    # --- Sin vídeos: nada
    assert track_rows(VideoStats()) == [] and technical_rows(VideoStats())["video"] == RowText("")
    assert technical_rows(VideoStats())["resolution"] == RowText("")
    assert resolution_badge(VideoStats()) is None

    # === «Ficha» (VID 3.1b) ===================================================
    from core.catalog.video_stats import WORK_FIELD_KEYS

    # Una etiqueta por campo, en el orden de los campos
    assert list(WORK_LABELS) == list(WORK_FIELD_KEYS), list(WORK_LABELS)
    assert set(TRACK_KIND_LABELS) == set(TRACK_KINDS)

    def ficha(**fields: FieldValue) -> dict[str, str]:
        """Los textos de las filas (con un "*" delante si van en gris)."""
        rows = work_rows(WorkStats(1, 1, fields))
        assert set(rows) == set(WORK_FIELD_KEYS)
        return {key: ("*" if row.secondary else "") + row.text for key, row in rows.items()}

    # Una película con versión
    movie = ficha(title=fv("Skyfall"), kind=fv("movie"), year=fv(2012), edition=fv("4K HDR"))
    assert movie == {
        "title": "Skyfall", "kind": "Película", "year": "2012", "episode": "", "part": "",
        "edition": "4K HDR",
    }, movie  # fmt: skip
    # Un episodio con título; uno doble, sin él; un especial; una parte
    assert ficha(kind=fv("series"), episode=fv(1, 1, None, "Pilot"))["episode"] == "S01E01 · Pilot"
    assert ficha(kind=fv("series"))["kind"] == "Serie"
    assert ficha(episode=fv(1, 2, 3, None))["episode"] == "S01E02-E03"
    assert ficha(episode=fv(0, 1, 1, None))["episode"] == "S00E01"
    assert ficha(part=fv(2))["part"] == "2"
    # Un tipo que no está en la lista (de una versión más nueva), tal cual
    assert ficha(kind=fv("anime"))["kind"] == "anime"
    # Varios: «Varios» en gris; sin datos, en blanco
    assert ficha(title=varios, episode=varios)["title"] == "*Varios"
    assert set(ficha().values()) == {""} and set(work_rows(WorkStats()).values()) == {RowText("")}

    # === Los textos de la ficha de la vista individual (VID 8.1a2) ============
    def in_work(**fields: FieldValue) -> str:
        return in_work_text(work_rows(WorkStats(1, 1, fields)))

    assert in_work(title=fv("Skyfall"), edition=fv("4K HDR")) == "4K HDR"
    assert in_work(episode=fv(1, 1, None, "Pilot")) == "S01E01 · Pilot"
    assert in_work(part=fv(2), edition=fv("Montaje del director")) == (
        "Parte 2 · Montaje del director"
    )
    assert in_work(title=fv("El Faro")) == "" and in_work() == ""
    assert in_work(episode=varios, edition=fv("4K")) == "4K"  # «Varios», no (es de un archivo)

    assert long_duration_text(2 * 3600 + 57 * 60 + 8) == "2 h 57 min"
    assert long_duration_text(3600 + 29) == "1 h" and long_duration_text(3600 - 20) == "1 h"
    assert long_duration_text(58 * 60 + 29) == "58 min" and long_duration_text(59.6) == "1 min"
    assert long_duration_text(45.2) == "45 s" and long_duration_text(0) == "0 s"
    assert long_duration_text(None) == "" and long_duration_text(-1) == ""
    assert list(FILE_LABELS.values()) == ["Nombre", "Tamaño", "Carpeta"]
    print("Autoprueba finalizada correctamente.")
