"""Los datos de la ficha de Vídeo (VID 8.1): el contexto que recibe la plantilla.

Este módulo NO depende de la base de datos ni necesita una ventana: recibe lo que lee
'core/catalog/video_record.fetch_record_data' (en segundo plano) y devuelve un diccionario
con los TEXTOS ya escritos, los mismos del inspector ('ui_helpers/inspector/video_values.py'):
la plantilla ('record_templates.py') solo los coloca.

    context = build_context(data, head=record_head(font_url), frame_url="arca-record://...")

Los nombres son un contrato con las fichas del usuario (V37): se pueden añadir campos, pero
no cambiar de nombre ni quitar los que hay. Todos los campos están siempre (vacíos si no hay
dato: '', [] o None), porque en una plantilla un campo que no existe es un error. Lo que no
tiene dato no está en las listas: ni las filas «No disponible», ni «Ninguno».

    work                la obra
      title             «El padrino» (sin obra, el nombre del archivo sin la extensión)
      kind              «Película»
      year              «1972»
      original_title    «The Godfather»                                       (VID 6 y 7)
      overview          la sinopsis                                           (VID 6 y 7)
      genres            ["Crimen", "Drama"]                                   (VID 6 y 7)
      directors         las personas de la dirección                          (VID 6 y 7)
      writers           las del guion                                         (VID 6 y 7)
      cast              las del reparto, por orden de importancia             (VID 6 y 7)
      ratings           las puntuaciones de la web: [{label: «TMDB», value: «8,7»,
                        tooltip: «21.345 votos»}]; una lista, aunque de momento
                        tendrá una como mucho: la de la web de la que sale la
                        ficha (V39)                                           (VID 7)
      poster            el cartel: None o {url}                               (VID 4.2)
    una persona         {name: «Marlon Brando», character: «Don Vito Corleone» (en el
                        reparto; si no, ''), photo: None o {url}}             (VID 7.5)
    file                el archivo
      in_work           lo que es en la obra: «S01E01 · Pilot», «Parte 1», «4K HDR»
      episode           «S01E01 · Pilot»
      part              «1»
      edition           «4K HDR»
      duration          «2 h 57 min»
      frame             el fotograma (su miniatura): None o {url}
      rating            la valoración: de 0 (sin estrellas) a 5
      color             la etiqueta de color: None o {key: «red», name: «Roja»}
      rows              el apartado «Archivo»: [{label, value, tooltip}]: Nombre, Tamaño
                        (en el emergente, el exacto) y Carpeta
    video               los datos técnicos
      rows              las filas de «Vídeo» del inspector, sin la duración (está arriba):
                        [{label: «Contenedor», value: «Matroska (MKV)», tooltip}]
      badge             la insignia de la resolución: None o {text: «4K», tooltip}
    audio               las pistas de audio: [{label: «Audio 1», value: «Español · AC-3
                        5.1 · 640 kbps · 48 kHz», tooltip}]
    subtitles           las pistas de subtítulos, igual
    arca                lo del programa
      head              lo que pone en la cabecera de la página (la letra y las variables
                        del tema; 'record_theme.record_head')

Lo marcado con un paso aún no lo rellena nadie: llega vacío hasta ese paso, y la ficha
básica ya sabe dónde ponerlo.

1.0.0 Primera versión (12/12/2026; docs/MOD_VIDEO.md, paso VID 8.1a2).

Prueba rápida (sin ventana):
    python -m ui_helpers.record.record_context
"""

__version__ = "1.0.0"
__all__ = ["build_context"]

# Librerías estándar
from pathlib import PurePath
from typing import Any

# Librerías de terceros
from markupsafe import Markup

# Módulos del proyecto
from core.catalog.video_record import RecordData
from core.catalog.video_stats import VideoStats
from ui_helpers.helpers.ui_color_labels import LABEL_TEXTS
from ui_helpers.inspector.formatting import format_bytes_exact, format_size
from ui_helpers.inspector.video_values import (
    FILE_LABELS,
    TECHNICAL_LABELS,
    TRACK_KIND_LABELS,
    in_work_text,
    long_duration_text,
    resolution_badge,
    technical_rows,
    track_rows,
    work_rows,
)

# Las estrellas de la valoración
_MAX_RATING = 5


def build_context(data: RecordData, *, head: Markup, frame_url: str | None = None) -> dict[str, Any]:
    """Los datos de la ficha de un archivo, como los recibe la plantilla (ver la cabecera).

    Args:
        data: Lo leído del catálogo ('fetch_record_data').
        head: Lo que el programa pone en la cabecera de la página ('record_head').
        frame_url: La dirección de su fotograma, o None si no lo tiene.
    """
    work = work_rows(data.work)
    badge = resolution_badge(data.video)
    return {
        "work": {
            # Sin obra, el nombre del archivo (como su tarjeta), sin la extensión
            "title": work["title"].text or PurePath(data.file_name).stem,
            "kind": work["kind"].text,
            "year": work["year"].text,
            # Lo que aún no rellena ningún paso (VID 4.2, 6 y 7): vacío
            "original_title": "",
            "overview": "",
            "genres": [],
            "directors": [],
            "writers": [],
            "cast": [],
            "ratings": [],
            "poster": None,
        },
        "file": {
            "in_work": in_work_text(work),
            "episode": work["episode"].text,
            "part": work["part"].text,
            "edition": work["edition"].text,
            "duration": long_duration_text(data.video.duration_s),
            "frame": {"url": frame_url} if frame_url else None,
            "rating": max(0, min(_MAX_RATING, data.rating)),
            "color": (
                {"key": data.color_label, "name": LABEL_TEXTS[data.color_label]}
                if data.color_label in LABEL_TEXTS
                else None
            ),
            "rows": _file_rows(data),
        },
        "video": {
            "rows": [
                _entry(TECHNICAL_LABELS[key], row.text, row.tooltip)
                for key, row in technical_rows(data.video).items()
                if key != "duration" and row.text and not row.secondary
            ],
            "badge": {"text": badge.text, "tooltip": badge.tooltip} if badge else None,
        },
        "audio": _tracks(data.video, "audio"),
        "subtitles": _tracks(data.video, "subtitle"),
        "arca": {"head": head},
    }


def _entry(label: str, value: str, tooltip: str = "") -> dict[str, str]:
    """Una fila: su etiqueta, su texto y su texto emergente."""
    return {"label": label, "value": value, "tooltip": tooltip}


def _file_rows(data: RecordData) -> list[dict[str, str]]:
    """El apartado «Archivo»: el nombre, el tamaño (el exacto, en el emergente) y la
    carpeta completa, como en la sección «Selección» del inspector."""
    values = {
        "name": (data.file_name, ""),
        "size": (format_size(data.file_size), format_bytes_exact(data.file_size)),
        "folder": (str(data.folder), ""),
    }
    return [_entry(label, *values[key]) for key, label in FILE_LABELS.items()]


def _tracks(stats: VideoStats, kind: str) -> list[dict[str, str]]:
    """Las pistas de un tipo, con su número. Sin pistas, ninguna: la fila sin número del
    inspector («Subtítulos · Ninguno», «No disponible») no va a la ficha."""
    return [
        _entry(label, row.text, row.tooltip)
        for label, row in track_rows(stats, (kind,))
        if label != TRACK_KIND_LABELS[kind] and row.text and not row.secondary
    ]


if __name__ == "__main__":
    # Autoprueba (sin ventana). Ejecutar desde la raíz del proyecto:
    #   python -m ui_helpers.record.record_context
    from core.catalog.selection_metadata import EMPTY, VALUE, FieldValue
    from core.catalog.video_stats import TrackStats, WorkStats
    from ui_helpers.record.record_templates import RecordRenderer

    def fv(*values: Any) -> FieldValue:
        """Un valor (o vacío, sin argumentos)."""
        return FieldValue(VALUE, values) if values else FieldValue(EMPTY)

    head = Markup("<style></style>")
    movie = RecordData(
        media_id=1,
        file_name="El Padrino 1 - 4K HDR.mkv",
        folder=PurePath("D:/Vídeos/Películas 4K"),
        file_size=3_221_225_472,
        rating=4,
        color_label="red",
        video=VideoStats(
            count=1, read=1, duration_s=10628.0,
            fields={"container": fv("matroska"), "video_codec": fv("hevc"),
                    "frame_rate": fv(23.976), "dimensions": fv(3840, 2160), "bit_depth": fv(10),
                    "hdr": fv("HDR10")},
            tracks=(TrackStats("audio", 1, 1, {"language": fv("en"), "codec": fv("ac3"),
                                               "channels": fv(6)}),),
            resolution_class=fv("uhd"),
        ),
        work=WorkStats(1, 1, {"title": fv("El padrino"), "kind": fv("movie"), "year": fv(1972),
                              "edition": fv("4K HDR")}),
    )  # fmt: skip

    # --- 1. Una película: los textos del inspector, en su sitio
    context = build_context(movie, head=head, frame_url="arca-record://frame/1")
    work, file, video = context["work"], context["file"], context["video"]
    assert (work["title"], work["kind"], work["year"]) == ("El padrino", "Película", "1972")
    assert (file["in_work"], file["edition"], file["duration"]) == ("4K HDR", "4K HDR", "2 h 57 min")
    assert file["frame"] == {"url": "arca-record://frame/1"} and context["arca"]["head"] is head
    assert file["rating"] == 4 and file["color"] == {"key": "red", "name": "Roja"}
    assert file["rows"] == [
        {"label": "Nombre", "value": "El Padrino 1 - 4K HDR.mkv", "tooltip": ""},
        {"label": "Tamaño", "value": format_size(3_221_225_472),
         "tooltip": "3.221.225.472 bytes"},
        {"label": "Carpeta", "value": str(PurePath("D:/Vídeos/Películas 4K")), "tooltip": ""},
    ], file["rows"]  # fmt: skip
    labels = [row["label"] for row in video["rows"]]
    assert labels == ["Contenedor", "Vídeo", "Resolución", "Color"], labels  # sin la duración
    assert video["badge"] == {"text": "4K", "tooltip": "4K UHD (2160p)"}, video["badge"]
    assert [track["label"] for track in context["audio"]] == ["Audio 1"]
    assert context["subtitles"] == []  # «Ninguno» no va a la ficha
    # Todos los campos, aunque estén vacíos
    for key in ("original_title", "overview", "genres", "directors", "writers", "cast",
                "ratings", "poster"):  # fmt: skip
        assert key in work and not work[key], key
    print("1. Una película: los textos del inspector, en su sitio; los campos de VID 6 y 7, vacíos")

    # --- 2. Un vídeo sin obra ni datos técnicos: el nombre del archivo y casi nada más
    loose = RecordData(2, "Vacaciones 2019.avi", PurePath("D:/Vídeos"), 1000, 0, None,
                       VideoStats(count=1, read=0), WorkStats(1, 0, {}))
    context = build_context(loose, head=head)
    assert context["work"]["title"] == "Vacaciones 2019" and context["work"]["kind"] == ""
    assert context["file"]["in_work"] == "" and context["file"]["duration"] == ""
    assert context["file"]["frame"] is None and context["file"]["color"] is None
    assert context["video"] == {"rows": [], "badge": None}, context["video"]
    assert context["audio"] == [] and context["subtitles"] == []  # «No disponible», tampoco
    print("2. Sin obra ni datos técnicos: el nombre del archivo y el apartado «Archivo»")

    # --- 3. Un episodio y una parte: su línea en la obra
    episode = RecordData(3, "Breaking_Bad_1x01_Pilot.mkv", PurePath("D:/Series"), 1, 7, "lila",
                         VideoStats(), WorkStats(1, 1, {"title": fv("Breaking Bad"),
                                                        "kind": fv("series"),
                                                        "episode": fv(1, 1, None, "Pilot")}))
    context = build_context(episode, head=head)
    assert context["file"]["in_work"] == "S01E01 · Pilot" and context["work"]["kind"] == "Serie"
    assert context["file"]["rating"] == 5 and context["file"]["color"] is None  # fuera de rango
    print("3. Un episodio: «S01E01 · Pilot»; una valoración o un color raros, sin romper nada")

    # --- 4. La básica se dibuja con los tres, sin errores
    renderer = RecordRenderer()
    for data in (movie, loose, episode):
        result = renderer.render(build_context(data, head=head))
        assert result.notice == "", result.notice
        assert f"<h1>{build_context(data, head=head)['work']['title']}</h1>" in result.html
    print("4. La ficha básica, con los tres, sin errores")
    print("Autoprueba finalizada correctamente.")
