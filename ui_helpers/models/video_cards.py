"""Los textos de la tarjeta de un vídeo con obra (módulo Vídeo; VID 3.4).

Este módulo NO depende de Qt: recibe una fila de la cuadrícula ('fetch_grid_rows', con la
obra del vídeo en 'work', un 'FileWork' de 'core/catalog/video_works.py') y devuelve sus
textos. Lo usa el modelo de la cuadrícula ('MediaGridModel'), en todos los módulos:

    card_name(row)      el texto de la tarjeta, en lugar del nombre del archivo:
                        «El Faro», «El Padrino 1 · 4K HDR», «Ben-Hur · Parte 1»,
                        «Lucky · S01E01», «Breaking Bad · S01E01 · Pilot»,
                        «Alonso · S01E04-E05»
    card_tooltip(row)   el texto emergente, en dos líneas: el título completo, con el año si
                        lo tiene, y el nombre del archivo:
                        «El Faro (2020)» / «El Faro (2020) [BluRay RIP].avi»

Sin obra (una foto, una canción, un vídeo de Imagen o uno de Vídeos sin obra), los dos
devuelven None: la tarjeta sigue con el nombre del archivo y sin texto emergente.

Decidido por el autor el 08/12/2026 (docs/MOD_VIDEO.md §10.2, V27): sin el año en la
tarjeta (está en el texto emergente); la versión sin nombre (el archivo sin marca de una obra
que tiene varios), solo con el título; un episodio, con el nombre de su serie delante, porque
suelto no se sabe de qué es. Dentro de su serie, sin él: llegará con la vista de obras
(VID 3.5). El delegado lo recorta por el final y sin la extensión ('ROLE_IS_TITLE').

1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 3.4b).

Prueba rápida (desde la raíz del proyecto):
    python -m ui_helpers.models.video_cards
"""

__version__ = "1.0.0"
__all__ = ["card_name", "card_tooltip"]

# Librerías estándar
from collections.abc import Mapping
from typing import Any

# Módulos del proyecto
from core.catalog.video_works import FileWork

_SEPARATOR = " · "
# La parte de una película partida («Ben-Hur · Parte 1»; acordado el 07/12/2026)
_PART_TEXT = "Parte {}"


def card_name(row: Mapping[str, Any]) -> str | None:
    """El texto de la tarjeta: el título de la obra y, detrás, lo que distingue al archivo
    (el episodio, la parte, la versión); None si el vídeo no tiene obra."""
    work = _work_of(row)
    return _compose(work, work.title) if work is not None else None


def card_tooltip(row: Mapping[str, Any]) -> str | None:
    """El texto emergente: el título completo, con el año de la obra si lo tiene, y en la
    segunda línea el nombre del archivo (así se distinguen dos copias con el mismo título);
    None si el vídeo no tiene obra."""
    work = _work_of(row)
    if work is None:
        return None
    title = work.title if work.year is None else f"{work.title} ({work.year})"
    file_name = row.get("file_name")
    full = _compose(work, title)
    return f"{full}\n{file_name}" if file_name else full


def _work_of(row: Mapping[str, Any]) -> FileWork | None:
    """La obra de la fila, si tiene y con título (sin título, mejor el nombre del archivo)."""
    work = row.get("work")
    return work if work is not None and work.title else None


def _compose(work: FileWork, title: str) -> str:
    """El título y, detrás, el episodio (con su título), la parte y la versión."""
    parts = [title]
    if work.season is not None and work.episode is not None:
        parts.append(_episode_code(work))
        if work.episode_title:
            parts.append(work.episode_title)
    if work.part is not None:
        parts.append(_PART_TEXT.format(work.part))
    if work.edition:
        parts.append(work.edition)
    return _SEPARATOR.join(parts)


def _episode_code(work: FileWork) -> str:
    """«S01E01»; con varios episodios en el archivo, «S01E02-E03» (0, los especiales)."""
    code = f"S{work.season:02d}E{work.episode:02d}"
    if work.episode_end is not None and work.episode_end != work.episode:
        code += f"-E{work.episode_end:02d}"
    return code


if __name__ == "__main__":
    # Autoprueba (sin Qt). Ejecutar desde la raíz:  python -m ui_helpers.models.video_cards
    from core.video.kinds import MOVIE, SERIES

    def row(file_name: str, work: FileWork | None) -> dict[str, Any]:
        """Una fila de la cuadrícula con lo que miran estos textos."""
        return {"file_name": file_name, "work": work}

    # Una película con año: sin él en la tarjeta; con él, en el texto emergente
    faro = row("El Faro (2020) [BluRay RIP].avi", FileWork(1, MOVIE, "El Faro", 2020))
    assert card_name(faro) == "El Faro", card_name(faro)
    assert card_tooltip(faro) == "El Faro (2020)\nEl Faro (2020) [BluRay RIP].avi"

    # Una obra con dos archivos: la versión, detrás; el que no tiene marca, solo el título
    padrino = FileWork(2, MOVIE, "El Padrino 1")
    uhd = row("El Padrino 1 - 4K HDR.mkv", FileWork(2, MOVIE, "El Padrino 1", edition="4K HDR"))
    assert card_name(uhd) == "El Padrino 1 · 4K HDR", card_name(uhd)
    assert card_name(row("El Padrino 1.mkv", padrino)) == "El Padrino 1"
    assert card_tooltip(row("El Padrino 1.mkv", padrino)) == "El Padrino 1\nEl Padrino 1.mkv"

    # Una parte (y una parte con versión)
    ben_hur = row("Ben-Hur CD1.avi", FileWork(3, MOVIE, "Ben-Hur", 1959, part=1))
    assert card_name(ben_hur) == "Ben-Hur · Parte 1", card_name(ben_hur)
    assert card_tooltip(ben_hur) == "Ben-Hur (1959) · Parte 1\nBen-Hur CD1.avi"
    both = row("x.mkv", FileWork(3, MOVIE, "Ben-Hur", part=2, edition="Montaje del director"))
    assert card_name(both) == "Ben-Hur · Parte 2 · Montaje del director", card_name(both)

    # Episodios, con el nombre de la serie: sin título, con título, dobles y especiales
    lucky = row("Lucky 1x01.mkv", FileWork(4, SERIES, "Lucky", season=1, episode=1))
    assert card_name(lucky) == "Lucky · S01E01", card_name(lucky)
    pilot = FileWork(5, SERIES, "Breaking Bad", 2008, 1, 1, episode_title="Pilot")
    assert card_name(row("Breaking_Bad_1x01_Pilot.mkv", pilot)) == "Breaking Bad · S01E01 · Pilot"
    assert card_tooltip(row("Breaking_Bad_1x01_Pilot.mkv", pilot)) == (
        "Breaking Bad (2008) · S01E01 · Pilot\nBreaking_Bad_1x01_Pilot.mkv"
    )
    double = row("Alonso 1x04-05.mkv", FileWork(6, SERIES, "Alonso", None, 1, 4, 5))
    assert card_name(double) == "Alonso · S01E04-E05", card_name(double)
    same = row("a.mkv", FileWork(6, SERIES, "Alonso", None, 1, 4, 4))
    assert card_name(same) == "Alonso · S01E04", card_name(same)
    special = row("a.mkv", FileWork(6, SERIES, "Alonso", None, 0, 1))
    assert card_name(special) == "Alonso · S00E01", card_name(special)
    big = row("a.mkv", FileWork(7, SERIES, "One Piece", None, 21, 1071))
    assert card_name(big) == "One Piece · S21E1071", card_name(big)

    # Sin obra (o sin título, o sin la clave: una fila de álbum): None, el nombre del archivo
    assert card_name(row("IMG_0001.mp4", None)) is None
    assert card_tooltip(row("IMG_0001.mp4", None)) is None
    assert card_name(row("Sin título.mkv", FileWork(8, MOVIE, ""))) is None
    assert card_name({"file_name": "foto.jpg"}) is None
    # Sin nombre de archivo (no debería pasar), solo el título
    assert card_tooltip({"work": padrino}) == "El Padrino 1"
    print("Autoprueba finalizada correctamente.")
