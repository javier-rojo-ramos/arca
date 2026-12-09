"""Los textos de la tarjeta de un vídeo con obra (módulo Vídeo; VID 3.4).

Este módulo NO depende de Qt: recibe una fila de la cuadrícula ('fetch_grid_rows', con la
obra del vídeo en 'work', un 'FileWork' de 'core/catalog/video_works.py') y devuelve sus
textos. Lo usa el modelo de la cuadrícula ('MediaGridModel'), en todos los módulos:

    card_name(row)      el texto de la tarjeta, en lugar del nombre del archivo:
                        «El Faro», «El Padrino 1 · 4K HDR», «Ben-Hur · Parte 1»,
                        «Lucky · S01E01», «Breaking Bad · S01E01 · Pilot»,
                        «Alonso · S01E04-E05»
    episode_span(row)   dónde está el episodio en ese texto («Lucky · S01E01»: (5, 14),
                        « · S01E01»): lo que el delegado no recorta nunca
    card_name(row, with_series=False), episode_span(row, with_series=False)
                        lo mismo dentro de su obra (al entrar en ella desde la vista
                        «Títulos»): el episodio, sin el nombre de la serie
                        («S01E01 · Pilot»); lo demás, igual («Ben-Hur · Parte 1»)
    card_tooltip(row)   el texto emergente, en dos líneas: el título completo, con el año si
                        lo tiene, y el nombre del archivo:
                        «El Faro (2020)» / «El Faro (2020) [BluRay RIP].avi»
    episode_code(1, 2, 3)
                        el código de un episodio, «S01E02-E03» (también la fila
                        «Episodio» de la ficha del inspector, VID 3.1b)

Sin obra (una foto, una canción, un vídeo de Imagen o uno de Vídeos sin obra), los dos
devuelven None: la tarjeta sigue con el nombre del archivo y sin texto emergente.

Decidido por el autor el 08/12/2026 (docs/MOD_VIDEO.md §10.2, V27): sin el año en la
tarjeta (está en el texto emergente); la versión sin nombre (el archivo sin marca de una obra
que tiene varios), solo con el título; un episodio, con el nombre de su serie delante, porque
suelto no se sabe de qué es. Dentro de su serie, sin él ('with_series=False'; VID 3.5).
El delegado lo recorta por el final y sin la extensión ('ROLE_IS_TITLE'), sin
cortar nunca el episodio ('ROLE_TITLE_KEEP'): con la serie delante, cortar por el final
lo tapaba («Fernando Alonso - Alonso · …»; visto por el autor el 08/12/2026).

1.3.0 'episode_code', público: el mismo código en la ficha del inspector (VID 3.1b).
1.2.0 'with_series=False': el texto de un episodio dentro de su obra, sin el nombre de
      la serie («S01E01 · Pilot»; la vista «Títulos», VID 3.5b).
1.1.0 'episode_span': dónde está el episodio en el texto de la tarjeta, para no
      recortarlo (VID 3.4c).
1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 3.4b).

Prueba rápida (desde la raíz del proyecto):
    python -m ui_helpers.models.video_cards
"""

__version__ = "1.3.0"
__all__ = ["card_name", "card_tooltip", "episode_code", "episode_span"]

# Librerías estándar
from collections.abc import Mapping
from typing import Any

# Módulos del proyecto
from core.catalog.video_works import FileWork

_SEPARATOR = " · "
# La parte de una película partida («Ben-Hur · Parte 1»; acordado el 07/12/2026)
_PART_TEXT = "Parte {}"


def card_name(row: Mapping[str, Any], *, with_series: bool = True) -> str | None:
    """El texto de la tarjeta: el título de la obra y, detrás, lo que distingue al archivo
    (el episodio, la parte, la versión); None si el vídeo no tiene obra. Con
    'with_series=False' (dentro de su obra), un episodio sin el nombre de la serie."""
    work = _work_of(row)
    return "".join(_parts(work, work.title, with_series)) if work is not None else None


def episode_span(row: Mapping[str, Any], *, with_series: bool = True) -> tuple[int, int] | None:
    """Dónde está el episodio en el texto de la tarjeta ('card_name'): del separador de
    delante al final del código («Lucky · S01E01»: (5, 14), « · S01E01»). El delegado
    no lo recorta nunca: primero recorta lo de detrás (el título del episodio) y, si no
    basta, lo de delante (el nombre de la serie). None si no es un episodio o no tiene
    obra. Con 'with_series=False', el del texto sin la serie («S01E01 · Pilot»: (0, 6))."""
    work = _work_of(row)
    if work is None:
        return None
    title, code, _rest = _parts(work, work.title, with_series)
    return (len(title), len(title) + len(code)) if code else None


def card_tooltip(row: Mapping[str, Any]) -> str | None:
    """El texto emergente: el título completo, con el año de la obra si lo tiene, y en la
    segunda línea el nombre del archivo (así se distinguen dos copias con el mismo título);
    None si el vídeo no tiene obra."""
    work = _work_of(row)
    if work is None:
        return None
    title = work.title if work.year is None else f"{work.title} ({work.year})"
    file_name = row.get("file_name")
    full = "".join(_parts(work, title))
    return f"{full}\n{file_name}" if file_name else full


def _work_of(row: Mapping[str, Any]) -> FileWork | None:
    """La obra de la fila, si tiene y con título (sin título, mejor el nombre del archivo)."""
    work = row.get("work")
    return work if work is not None and work.title else None


def _parts(work: FileWork, title: str, with_series: bool = True) -> tuple[str, str, str]:
    """El texto de la tarjeta, en tres trozos que, juntos, lo forman: el título; el
    episodio con su separador delante (« · S01E01»; vacío si no es un episodio), y lo de
    detrás (el título del episodio, la parte y la versión, cada uno con su separador).
    Sin la serie ('with_series=False'), un episodio va sin el título ni su separador:
    ('', 'S01E01', ' · Pilot')."""
    code = ""
    rest = []
    if work.season is not None and work.episode is not None:
        code = _SEPARATOR + episode_code(work.season, work.episode, work.episode_end)
        if work.episode_title:
            rest.append(work.episode_title)
    if work.part is not None:
        rest.append(_PART_TEXT.format(work.part))
    if work.edition:
        rest.append(work.edition)
    if code and not with_series:
        title, code = "", code.removeprefix(_SEPARATOR)
    return title, code, "".join(_SEPARATOR + part for part in rest)


def episode_code(season: int, episode: int, episode_end: int | None = None) -> str:
    """«S01E01»; con varios episodios en el archivo, «S01E02-E03» (0, los especiales)."""
    code = f"S{season:02d}E{episode:02d}"
    if episode_end is not None and episode_end != episode:
        code += f"-E{episode_end:02d}"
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
    # Dónde está el episodio (lo que no se recorta): del separador al final del código
    assert episode_span(lucky) == (5, 14) and card_name(lucky)[5:14] == " · S01E01"
    titled = row("Breaking_Bad_1x01_Pilot.mkv", pilot)
    assert card_name(titled)[slice(*episode_span(titled))] == " · S01E01"
    assert episode_span(faro) is None and episode_span(uhd) is None
    assert episode_span(row("IMG_0001.mp4", None)) is None
    double = row("Alonso 1x04-05.mkv", FileWork(6, SERIES, "Alonso", None, 1, 4, 5))
    assert card_name(double) == "Alonso · S01E04-E05", card_name(double)
    assert card_name(double)[slice(*episode_span(double))] == " · S01E04-E05"
    same = row("a.mkv", FileWork(6, SERIES, "Alonso", None, 1, 4, 4))
    assert card_name(same) == "Alonso · S01E04", card_name(same)
    special = row("a.mkv", FileWork(6, SERIES, "Alonso", None, 0, 1))
    assert card_name(special) == "Alonso · S00E01", card_name(special)
    big = row("a.mkv", FileWork(7, SERIES, "One Piece", None, 21, 1071))
    assert card_name(big) == "One Piece · S21E1071", card_name(big)
    # El código solo (la ficha del inspector)
    assert episode_code(1, 2, 3) == "S01E02-E03" and episode_code(0, 1) == "S00E01"
    assert episode_code(1, 4, 4) == "S01E04"

    # Dentro de su obra (la vista «Títulos»): un episodio, sin la serie; lo demás, igual
    inside = row("Breaking_Bad_1x01_Pilot.mkv", pilot)
    assert card_name(inside, with_series=False) == "S01E01 · Pilot"
    assert episode_span(inside, with_series=False) == (0, 6)
    assert card_name(double, with_series=False) == "S01E04-E05"
    assert episode_span(double, with_series=False) == (0, 10)
    assert card_name(uhd, with_series=False) == "El Padrino 1 · 4K HDR"
    assert card_name(ben_hur, with_series=False) == "Ben-Hur · Parte 1"
    assert episode_span(faro, with_series=False) is None
    assert card_tooltip(inside) == card_tooltip(titled)  # el texto emergente, completo

    # Sin obra (o sin título, o sin la clave: una fila de álbum): None, el nombre del archivo
    assert card_name(row("IMG_0001.mp4", None)) is None
    assert card_tooltip(row("IMG_0001.mp4", None)) is None
    assert card_name(row("Sin título.mkv", FileWork(8, MOVIE, ""))) is None
    assert card_name({"file_name": "foto.jpg"}) is None
    # Sin nombre de archivo (no debería pasar), solo el título
    assert card_tooltip({"work": padrino}) == "El Padrino 1"
    print("Autoprueba finalizada correctamente.")
