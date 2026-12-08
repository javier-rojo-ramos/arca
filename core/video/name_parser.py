"""Lo que dice el nombre de un vídeo: título, año, episodio, parte y versión.

Este módulo NO depende de Qt ni de la base de datos: recibe la ruta de un vídeo dentro de su
ubicación ('Series/Lucky T1/Lucky 1x01.mkv') y devuelve lo que se lee de su nombre y del de sus
carpetas ('VideoName'). Lo usará el paso que crea y enlaza las obras (VID 2.2), tras leer los
metadatos. La biblioteca de un vídeo no se decide aquí: la decide, con sus propias reglas,
'core/catalog/libraries.guess_video_library' (decidido el 08/12/2026: unificarlas cambiaría qué
vídeos van a Vídeo).

Reglas acordadas con el autor el 07/12/2026 y el 08/12/2026 (docs/MOD_VIDEO.md §10.1, V17), con
los nombres de su colección y las convenciones habituales (Plex, Kodi, Jellyfin y las descargas),
por este orden:

    1. Limpieza: los guiones bajos, como espacios; en un nombre con puntos y sin espacios (el de
       una descarga: 'Dune.2021.1080p.BluRay'), los puntos también. Fuera las marcas de Plex
       entre llaves ('{tmdb-…}').
    2. Versión: « - » y una palabra de la lista ('EDITION_WORDS'): todo lo de detrás es la
       versión («El Padrino 1 - 4K HDR (REMAST.)» -> «4K HDR (REMAST.)»); o la de Plex,
       '{edition-…}'. « - » solo no basta: está en muchos títulos («Fito & Fitipaldis - 20 Años
       Y Una Noche»).
    3. Parte ('PART_RULES'): la palabra y el número ('CD1', 'Parte 2', 'pt1', 'Disco 1'); nunca un
       número suelto («Crepúsculo 4 Amanecer 1» es una película).
    4. Episodio ('EPISODE_RULES'): 'S01E01' o '1x01', también varios en un archivo ('S01E01E02';
       con guion, del primero al último: 'S01E01-E03', '1x01-03'). Lo de delante es la serie; lo
       de detrás, el título del episodio.
    5. Año: entre paréntesis o corchetes; en los nombres con puntos, también el último año suelto
       antes de las etiquetas ('Blade.Runner.2049.2017.1080p' -> 2017; un año que aún no ha
       llegado, como 2049, no cuenta). Un número al principio o suelto es parte del título
       («1917», «2001 Odisea En El Espacio», «F1 2003 03 Brasil»).
    6. Corte ('CUT_RULES'): en el año, en la primera etiqueta de ripeo, en el primer corchete o en
       una web; lo de detrás se descarta.
    7. La serie de un episodio, de sus carpetas:
         - una carpeta con marca de temporada ('SEASON_MARK_RULES': 'Lucky T1', 'Alonso T1 T2',
           'Breaking Bad - Temporada 1 Completa [...]'): su nombre sin la marca ni lo que la sigue;
         - una carpeta solo de temporada ('SEASON_FOLDER_RULES': 'Temporada 1', 'Season 01', 'S01',
           'Especiales'): la de encima;
         - una carpeta sin marca: ella, si el nombre del archivo empieza como ella (sin contar
           mayúsculas, acentos ni el año: 'Breaking Bad (2008)/Breaking Bad S01E01.mkv') o si el
           archivo no dice la serie ('Lucky/S01E02.mkv'); si no ('Series/Lucky 1x01.mkv'), lo que
           va antes de la marca del episodio.
       La temporada la manda el archivo; la de la carpeta es solo una pista ('Vikingos T6/Vikingos
       5x20.mkv' es de la temporada 5) y no se usa.

Los textos se devuelven como están escritos, sin cambiar las mayúsculas: para comparar, sin
mayúsculas ni acentos, 'fold_text' (core/catalog/catalog_schema.py), en VID 2.2.

Fácil de ampliar (lo pidió el autor): cada regla es una línea con su patrón y un ejemplo
('NameRule'; las palabras de versión, con su ejemplo), y la autoprueba comprueba que cada regla
reconoce su ejemplo. Un caso nuevo: una línea en su lista y un caso más en la autoprueba.

Fuera por ahora (no hay ninguno en la colección del autor; se añadirán como una regla más): el
episodio con solo su número en una carpeta de temporada ('Temporada 1/01 - Piloto.mkv'), los
episodios por fecha y la numeración continua del anime.

Uso:
    name = parse_video_path("Series/Lucky T1/Lucky 1x01.mkv")
    name.title, name.season, name.episodes, name.is_episode     # ('Lucky', 1, (1,), True)
    parse_video_path("El Faro (2020) [BluRay RIP].avi").year      # 2020

Diagnóstico (solo lee los nombres de los archivos; no los abre):
    python -m core.video.name_parser "D:\\VIDEOS"

1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 1.2).

Prueba rápida (desde la raíz del proyecto; con nombres de la colección del autor y de las
convenciones habituales):
    python -m core.video.name_parser
"""

__version__ = "1.0.0"
__all__ = [
    "CUT_RULES",
    "EDITION_WORDS",
    "EPISODE_RULES",
    "PART_RULES",
    "SEASON_FOLDER_RULES",
    "SEASON_MARK_RULES",
    "NameRule",
    "VideoName",
    "parse_video_path",
]

# Librerías estándar
import re
from dataclasses import dataclass
from datetime import date
from pathlib import PurePath

# Módulos del proyecto
from core.catalog.catalog_schema import fold_text


@dataclass(frozen=True, slots=True)
class VideoName:
    """Lo que dice el nombre de un vídeo (ver la cabecera del módulo).

    Attributes:
        title: El título: el de la película o, en un episodio, el de la serie.
        year: El año (de la película o de la serie), si el nombre lo dice.
        season: La temporada de un episodio (0, los especiales); None si no es un episodio.
        episodes: Los episodios que contiene el archivo (casi siempre uno); vacío si no es un
            episodio.
        episode_title: El título del episodio, si viene detrás de su marca.
        part: La parte (CD1 -> 1), si la dice.
        edition: La versión («4K HDR», «Montaje del director»), si la dice.
    """

    title: str
    year: int | None = None
    season: int | None = None
    episodes: tuple[int, ...] = ()
    episode_title: str | None = None
    part: int | None = None
    edition: str | None = None

    @property
    def is_episode(self) -> bool:
        """True si el nombre lleva marca de episodio."""
        return bool(self.episodes)


@dataclass(frozen=True, slots=True)
class NameRule:
    """Una regla del nombre: su patrón y un texto que reconoce (lo comprueba la autoprueba)."""

    pattern: re.Pattern[str]
    example: str


def _rule(regex: str, example: str) -> NameRule:
    """Una regla que no distingue mayúsculas."""
    return NameRule(re.compile(regex, re.IGNORECASE), example)


# --- Las reglas (datos: un caso nuevo es una línea más, con su ejemplo) ----------------------
# '(?<!\w)' y '(?!\w)': lo de antes y lo de después no es una letra ni una cifra (los guiones
# bajos ya son espacios cuando se miran)

# Marcas de episodio. Grupos: la temporada, el primer episodio y, en 'more', los demás
EPISODE_RULES: tuple[NameRule, ...] = (
    # S01E01 (y s1.e2); varios: S01E01E02, S01E01-E02, S01E01-02
    _rule(
        r"(?<!\w)s(?P<season>\d{1,2})[ .-]?e(?P<episode>\d{1,3})"
        r"(?P<more>(?:-?e\d{1,3}|-\d{1,3})*)(?!\w)",
        "Serie - S01E01E02 - Título",
    ),
    # 1x01 (el esquema del autor); varios: 1x01-02, 1x01x02
    _rule(
        r"(?<!\w)(?P<season>\d{1,2})x(?P<episode>\d{2,3})(?P<more>(?:[-x]\d{2,3})*)(?!\w)",
        "Lucky 1x01",
    ),
)

# Una carpeta que es SOLO de temporada (su nombre entero, ya cortado): la serie es la de encima
SEASON_FOLDER_RULES: tuple[NameRule, ...] = (
    _rule(r"^(?:temporada|season|temp\.?)\s*\d{1,2}$", "Temporada 1"),
    _rule(r"^[st]\d{1,2}$", "S01"),
    _rule(r"^(?:especiales|specials?)$", "Especiales"),  # la temporada 0
)

# Marca de temporada en la carpeta de una serie: su nombre es lo de delante
SEASON_MARK_RULES: tuple[NameRule, ...] = (
    # El esquema del autor, al final: «Lucky T1», «Alonso T1 T2»
    _rule(r"(?<!\w)t\d{1,2}(?:\s+t\d{1,2})*$", "Alonso T1 T2"),
    # «Temporada 1», «Season 2», «Temporadas 1-3», en cualquier sitio (lo de detrás se descarta)
    _rule(
        r"(?<!\w)(?:temporadas?|seasons?)\s*\d{1,2}(?!\d)", "Breaking Bad - Temporada 1 Completa"
    ),
    # «S01» al final (las descargas: 'Serie.S01.1080p', ya sin las etiquetas)
    _rule(r"(?<!\w)s\d{1,2}$", "Dark S01"),
)

# Parte: la palabra y el número (con « - » delante o sin él); nunca un número suelto
PART_RULES: tuple[NameRule, ...] = (
    _rule(
        r"(?:\s-\s+)?(?<!\w)(?:cd|dis[ck]o?|parte?|pt\.?)\s*(?P<part>\d{1,2})(?!\w)",
        "Ben-Hur - Parte 2",
    ),
)

# Palabras de versión: (patrón, ejemplo). Solo cuentan detrás de « - » ('_EDITION'), y todo lo
# que va detrás es la versión
EDITION_WORDS: tuple[tuple[str, str], ...] = (
    (r"4k|uhd", "4K HDR"),
    (r"hdr10\+?|hdr|dolby vision|dv", "HDR10+"),
    (r"remaster(?:izada|izado|ed)?|remast\.?", "Remasterizada"),
    (r"extended|extendida|versi[oó]n extendida", "Versión extendida"),
    (r"montaje del director|director'?s cut", "Montaje del director"),
    (r"unrated|sin censura|imax|3d", "IMAX"),
)

# Dónde se corta el título: lo de detrás (etiquetas de ripeo, corchetes, webs) se descarta
CUT_RULES: tuple[NameRule, ...] = (
    # Resolución
    _rule(r"(?<!\w)(?:\d{3,4}p|4k|uhd)(?!\w)", "Dune 1080p"),
    # Origen
    _rule(
        r"(?<!\w)(?:blu-?ray|bd(?:rip|remux)|bdr\d{0,4}|brrip|dvd(?:rip|scr|r)|web-?(?:dl|rip)"
        r"|hdtv|hdrip|remux|microhd)(?!\w)",
        "Dune BDR1080",
    ),
    # Códec (en un nombre con puntos, 'h.264' ya es 'h 264')
    _rule(r"(?<!\w)(?:[xh][. ]?26[45]|hevc|xvid|divx)(?!\w)", "Dune x265"),
    # Audio
    _rule(r"(?<!\w)(?:e-?ac3|ac3|dts|aac)(?!\w)", "Dune AC3"),
    # Corchetes: las etiquetas de las descargas
    _rule(r"\[", "El Faro [BluRay RIP]"),
    # Webs
    _rule(
        r"(?<!\w)(?:www\.)?[a-z0-9-]+\.(?:com|net|org|one|to|tv|me|io|es|cc|info|xyz|link|nu|ws)"
        r"(?!\w)",
        "Dune atomixhq.one",
    ),
)

# --- Lo fijo ---------------------------------------------------------------------------------
_EDITION = re.compile(
    r"\s-\s+(?P<edition>(?:" + "|".join(word for word, _ in EDITION_WORDS) + r")(?!\w).*)$",
    re.IGNORECASE,
)
_PLEX_EDITION = re.compile(r"\{edition-(?P<edition>[^}]*)\}", re.IGNORECASE)
_BRACES = re.compile(r"\{[^}]*\}")
_YEAR_IN_BRACKETS = re.compile(r"[(\[]\s*(?P<year>(?:19|20)\d{2})\s*[)\]]")
_LOOSE_YEAR = re.compile(r"(?<!\w)(?:19|20)\d{2}(?!\w)")
_SPACES = re.compile(r"\s+")
# Un episodio con guion ('1x01-03') se toma como del primero al último, con este tope: más que
# eso no es una serie de episodios, y se guardan solo los dos números
_MAX_EPISODE_RANGE = 30
# Lo que sobra al principio y al final de un trozo de nombre tras cortarlo
_TRAILING = " -–_,;:([{"
_LEADING = " -–_.,;:"


@dataclass(frozen=True, slots=True)
class _Folder:
    """Lo que dice el nombre de una carpeta, para la serie de un episodio."""

    name: str  # sin la marca de temporada, el año ni lo cortado ('' si no queda nada)
    year: int | None
    marked: bool  # tenía marca de temporada
    season_only: bool  # es solo de temporada ('Temporada 1')


def parse_video_path(path: str | PurePath) -> VideoName:
    """Lo que dice el nombre de un vídeo y, si es un episodio, el de sus carpetas.

    Args:
        path: La ruta del vídeo dentro de su ubicación ('Series/Lucky T1/Lucky 1x01.mkv'; con
            '/' o '\\'). Solo se mira el texto: el archivo no se abre.

    Returns:
        Lo leído ('VideoName'). Nunca falla: si no se entiende nada, el título es el nombre.
    """
    parts = [part for part in str(path).replace("\\", "/").split("/") if part]
    if not parts:
        return VideoName("")
    stem = _stem(parts[-1])
    folders = parts[:-1]
    text, dotted = _normalize(stem)
    edition, text = _take_edition(text)
    part, text = _take_part(text)
    for rule in EPISODE_RULES:
        match = rule.pattern.search(text)
        if match is not None:
            return _episode(text, match, dotted, folders, part, edition)
    title, year = _title_and_year(text, dotted)
    return VideoName(title or stem, year, part=part, edition=edition)


def _episode(
    text: str,
    match: re.Match[str],
    dotted: bool,
    folders: list[str],
    part: int | None,
    edition: str | None,
) -> VideoName:
    """Un episodio: la serie (de la carpeta o de lo de delante de la marca) y lo de detrás."""
    own_title, own_year = _title_and_year(text[: match.start()], dotted)
    episode_title = _title_and_year(text[match.end() :].lstrip(_LEADING), dotted)[0]
    folder = _series_folder(folders, text, own_title)
    if folder is not None:
        title, year = folder.name, folder.year or own_year
    else:
        title, year = own_title, own_year
    return VideoName(
        title=title or text,
        year=year,
        season=int(match["season"]),
        episodes=_episodes(match),
        episode_title=episode_title or None,
        part=part,
        edition=edition,
    )


def _episodes(match: re.Match[str]) -> tuple[int, ...]:
    """Los episodios de una marca: 'E01E02' -> (1, 2); con guion, 'E01-E03' -> (1, 2, 3)."""
    episodes = [int(match["episode"])]
    for separator, number in re.findall(r"([-x]?)e?(\d+)", match["more"], re.IGNORECASE):
        value, last = int(number), episodes[-1]
        if separator == "-" and last < value <= last + _MAX_EPISODE_RANGE:
            episodes.extend(range(last + 1, value + 1))
        elif value not in episodes:
            episodes.append(value)
    return tuple(episodes)


def _series_folder(folders: list[str], file_text: str, own_title: str) -> _Folder | None:
    """La carpeta que da el nombre de la serie, o None si lo da el archivo (ver la cabecera)."""
    if not folders:
        return None
    folder = _read_folder(folders[-1])
    if folder.season_only:
        above = _read_folder(folders[-2]) if len(folders) > 1 else None
        return above if above is not None and above.name else None
    if not folder.name:
        return None
    if folder.marked or not own_title or _starts_like(file_text, folder.name):
        return folder
    return None


def _read_folder(folder: str) -> _Folder:
    """Lo que dice el nombre de una carpeta: cortado como un título y sin la marca de temporada."""
    text, dotted = _normalize(folder)
    name, year = _title_and_year(text, dotted)
    if any(rule.pattern.search(name) for rule in SEASON_FOLDER_RULES):
        return _Folder("", None, marked=True, season_only=True)
    for rule in SEASON_MARK_RULES:
        match = rule.pattern.search(name)
        if match is not None:
            return _Folder(_tidy(name[: match.start()]), year, marked=True, season_only=False)
    return _Folder(name, year, marked=False, season_only=False)


def _starts_like(text: str, start: str) -> bool:
    """True si 'text' empieza por la palabra o las palabras de 'start', sin contar mayúsculas,
    acentos ni signos ('Breaking Bad (2008) S01E01' empieza como 'Breaking Bad')."""
    folded_text, folded_start = _fold_words(text), _fold_words(start)
    if not folded_start or not folded_text.startswith(folded_start):
        return False
    return len(folded_text) == len(folded_start) or folded_text[len(folded_start)] == " "


def _fold_words(text: str) -> str:
    """Solo las letras y las cifras, sin mayúsculas ni acentos, separadas por un espacio."""
    folded = fold_text(text) or ""
    return " ".join("".join(ch if ch.isalnum() else " " for ch in folded).split())


def _stem(file_name: str) -> str:
    """El nombre sin la extensión ('Dune BDR1080.atomixhq.one.mkv' -> '…atomixhq.one')."""
    stem, dot, extension = file_name.rpartition(".")
    if dot and stem and extension.isalnum() and len(extension) <= 5:
        return stem
    return file_name


def _normalize(text: str) -> tuple[str, bool]:
    """El texto limpio (paso 1 de la cabecera) y si era un nombre con puntos."""
    text = text.replace("_", " ")
    dotted = " " not in text.strip() and "." in text
    if dotted:
        text = text.replace(".", " ")
    return _SPACES.sub(" ", text).strip(), dotted


def _take_edition(text: str) -> tuple[str | None, str]:
    """La versión (la de Plex o « - » y una palabra de la lista) y el texto sin ella."""
    edition = None
    plex = _PLEX_EDITION.search(text)
    if plex is not None:
        edition = plex["edition"].strip() or None
    text = _SPACES.sub(" ", _BRACES.sub(" ", text)).strip()
    match = _EDITION.search(text)
    if match is not None:
        edition = edition or match["edition"].strip()
        text = text[: match.start()]
    return edition, text.strip()


def _take_part(text: str) -> tuple[int | None, str]:
    """La parte (paso 3 de la cabecera) y el texto sin ella."""
    for rule in PART_RULES:
        match = rule.pattern.search(text)
        if match is not None:
            rest = f"{text[: match.start()]} {text[match.end() :]}"
            return int(match["part"]), _SPACES.sub(" ", rest).strip()
    return None, text


def _title_and_year(text: str, dotted: bool) -> tuple[str, int | None]:
    """El título (cortado: paso 6 de la cabecera) y el año (paso 5) de un trozo de nombre."""
    year = None
    cut = len(text)
    bracketed = _YEAR_IN_BRACKETS.search(text)
    if bracketed is not None:
        year, cut = int(bracketed["year"]), bracketed.start()
    for rule in CUT_RULES:
        match = rule.pattern.search(text)
        if match is not None and match.start() < cut:
            cut = match.start()
    if dotted and year is None:
        # El último año suelto antes del corte que no sea lo primero del nombre ('1917') ni un
        # año que aún no ha llegado (el 2049 de 'Blade Runner 2049')
        latest = date.today().year + 1
        loose = [
            m for m in _LOOSE_YEAR.finditer(text, 0, cut) if m.start() > 0 and int(m[0]) <= latest
        ]
        if loose:
            year, cut = int(loose[-1][0]), loose[-1].start()
    return _tidy(text[:cut]), year


def _tidy(text: str) -> str:
    """Sin los espacios ni los signos que sobran al principio y al final, ni espacios dobles."""
    return _SPACES.sub(" ", text).rstrip(_TRAILING).lstrip(_LEADING).strip()


def _describe(name: VideoName) -> str:
    """Una línea con lo leído, para el diagnóstico."""
    text = f"«{name.title}»"
    if name.year is not None:
        text += f" ({name.year})"
    if name.is_episode:
        episodes = ", ".join(f"E{number:02d}" for number in name.episodes)
        text = f"serie {text} · T{name.season} {episodes}"
        if name.episode_title:
            text += f" «{name.episode_title}»"
    if name.part is not None:
        text += f" · parte {name.part}"
    if name.edition:
        text += f" · versión «{name.edition}»"
    return text


def _diagnose(folder: str) -> None:
    """Lo que se lee del nombre de cada vídeo de una carpeta (solo los nombres; no los abre)."""
    # Librerías estándar
    import mimetypes
    from collections import Counter
    from pathlib import Path

    # Módulos del proyecto
    from core.catalog.media_detector import DEFAULT_EXTENSION_TO_TYPE
    from core.catalog.media_types import MediaType

    def is_video(path: Path) -> bool:
        known = DEFAULT_EXTENSION_TO_TYPE.get(path.suffix.lower())
        if known is not None:
            return known == MediaType.VIDEO
        return (mimetypes.guess_type(path.name)[0] or "").startswith("video/")

    root = Path(folder)
    videos = sorted(path for path in root.rglob("*") if path.is_file() and is_video(path))
    counts: Counter[str] = Counter()
    for path in videos:
        relative = path.relative_to(root).as_posix()
        name = parse_video_path(relative)
        print(f"{relative}\n    {_describe(name)}")
        counts["episodios" if name.is_episode else "películas"] += 1
        counts.update(
            label
            for label, value in (
                ("con año", name.year),
                ("con parte", name.part),
                ("con versión", name.edition),
                ("con título de episodio", name.episode_title),
            )
            if value is not None
        )
    print(f"\n{len(videos)} vídeos: " + ", ".join(f"{n} {label}" for label, n in counts.items()))


if __name__ == "__main__":
    # Autoprueba. Ejecutar desde la raíz del proyecto:  python -m core.video.name_parser
    # Con una carpeta, el diagnóstico:                   python -m core.video.name_parser carpeta
    import sys

    sys.stdout.reconfigure(encoding="utf-8")  # los nombres llevan acentos
    if len(sys.argv) > 1:
        _diagnose(sys.argv[1])
        sys.exit(0)

    # 1. Cada regla reconoce su ejemplo, y cada palabra de versión, detrás de « - »
    for rules in (
        EPISODE_RULES, SEASON_FOLDER_RULES, SEASON_MARK_RULES, PART_RULES, CUT_RULES
    ):  # fmt: skip
        for rule in rules:
            assert rule.pattern.search(rule.example), (rule.pattern.pattern, rule.example)
    for _word, word_example in EDITION_WORDS:
        found = parse_video_path(f"Título - {word_example}.mkv")
        assert found == VideoName("Título", edition=word_example), (word_example, found)

    def check(path: str, expected: VideoName) -> None:
        found = parse_video_path(path)
        assert found == expected, f"\n{path}\n  leído:    {found}\n  esperado: {expected}"

    # 2. Películas, documentales y carreras: los nombres de la colección del autor (su esquema:
    #    solo el título; los números del principio o sueltos son del título, no el año)
    for title in (
        "El Reino", "007 17 Goldeneye", "007 23 Skyfall", "127 Horas", "1917",
        "2001 Odisea En El Espacio", "1898 Los Últimos De Filipinas", "300", "28 Días Después",
        "Crepúsculo 4 Amanecer 1", "ESDLA 1 La Comunidad Del Anillo", "A Propósito De Henry",
        "Érase Una Vez En... Hollywood", "Fito & Fitipaldis - 20 Años Y Una Noche",
        "Joaquín Sabina - Concierto Hola Y Adiós Madrid 2025", "F1 2003 03 Brasil",
        "F1 2025 21 Brasil - Sprint", "F1 2026 12 GP Países Bajos - Zandvoort",
    ):  # fmt: skip
        check(f"Películas/{title}.mkv", VideoName(title))
    # Versiones: el esquema del autor (y lo que va detrás de la marca, también)
    check("Películas 4K/El Padrino 1 - 4K HDR.mkv", VideoName("El Padrino 1", edition="4K HDR"))
    check(
        "Películas/El Padrino 1 - 4K HDR (REMAST.).mkv",
        VideoName("El Padrino 1", edition="4K HDR (REMAST.)"),
    )
    check("Películas/Joker - 4K HDR OK.mkv", VideoName("Joker", edition="4K HDR OK"))
    check(
        "Películas/Matrix 2 Reloaded - 4K HDR.mkv",
        VideoName("Matrix 2 Reloaded", edition="4K HDR"),
    )
    check("Películas/F1 La Película - 4K HDR.mkv", VideoName("F1 La Película", edition="4K HDR"))
    check("Películas/Avatar - Extended.mkv", VideoName("Avatar", edition="Extended"))
    check(
        "Películas/Blade Runner (1982) {edition-Montaje del director}.mkv",
        VideoName("Blade Runner", 1982, edition="Montaje del director"),
    )
    check("Películas/Dune (2021) {tmdb-438631}.mkv", VideoName("Dune", 2021))
    # Partes: solo con la palabra delante
    check("Películas/Ben-Hur CD1.avi", VideoName("Ben-Hur", part=1))
    check("Películas/Ben-Hur - Parte 2.mkv", VideoName("Ben-Hur", part=2))
    check("Películas/Kill Bill pt1.mkv", VideoName("Kill Bill", part=1))
    check("Películas/Lawrence De Arabia - Disco 1.mkv", VideoName("Lawrence De Arabia", part=1))
    check(
        "Películas/El Padrino 3 - Parte 2 - 4K HDR.mkv",
        VideoName("El Padrino 3", part=2, edition="4K HDR"),
    )

    # 3. Los nombres de las descargas (la muestra del autor y las convenciones habituales)
    check(
        "Películas originales/El Faro (2020) [BluRay RIP][AC3 5.1 Castellano]"
        "[www.PCTRELOAD.COM].avi",
        VideoName("El Faro", 2020),
    )
    check(
        "Películas originales/Ballistic (2025) [Bluray 720p][Esp].mkv",
        VideoName("Ballistic", 2025),
    )
    check(
        "Películas originales/Black Box Vuelo 298 (2026) [x265 1080p][Esp].mkv",
        VideoName("Black Box Vuelo 298", 2026),
    )
    check("Películas originales/Dune BDR1080.atomixhq.one.mkv", VideoName("Dune"))
    check("Dune.2021.1080p.BluRay.x264-GROUP.mkv", VideoName("Dune", 2021))
    check("Blade.Runner.2049.2017.2160p.UHD.BluRay.x265.mkv", VideoName("Blade Runner 2049", 2017))
    check("Blade.Runner.2049.1080p.WEB-DL.H.264.mkv", VideoName("Blade Runner 2049"))
    check("1917.2019.1080p.mkv", VideoName("1917", 2019))
    check("Origen [2010] [BDRip 1080p].mkv", VideoName("Origen", 2010))
    check("Gladiator (2000) (BluRay 1080p).mkv", VideoName("Gladiator", 2000))

    # 4. Episodios: el esquema del autor (la serie, de la carpeta sin la marca de temporada)
    check("Series/Lucky T1/Lucky 1x01.mkv", VideoName("Lucky", season=1, episodes=(1,)))
    check(
        "Series/Manhunt Unabomber T2/Manhunt Unabomber 2x10.mkv",
        VideoName("Manhunt Unabomber", season=2, episodes=(10,)),
    )
    # La marca del archivo manda sobre la de la carpeta
    check(
        "Series/Materia Oscura T2/Materia Oscura 1x09.mkv",
        VideoName("Materia Oscura", season=1, episodes=(9,)),
    )
    check("Series/Vikingos T6/Vikingos 5x20.mkv", VideoName("Vikingos", season=5, episodes=(20,)))
    check(
        "Fórmula 1/Fernando Alonso - Alonso T1 T2/Alonso 2x03.mkv",
        VideoName("Fernando Alonso - Alonso", season=2, episodes=(3,)),
    )
    check(
        "Fórmula 1/Carlos Sainz - Vivir Para Competir T1/Sainz Vivir Para Competir 1x01.mkv",
        VideoName("Carlos Sainz - Vivir Para Competir", season=1, episodes=(1,)),
    )
    # La serie con el nombre de la descarga (decidido el 08/12/2026): la carpeta, cortada en la
    # marca de temporada; los guiones bajos, espacios; detrás de la marca, el título
    breaking = (
        "Series/Breaking Bad - Temporada 1 Completa [BluRay Rip 1080p][Cap. 101_107]"
        "[AC3 5.1 Español Castellano-English-Subs]"
    )
    check(
        f"{breaking}/Breaking_Bad_1x01_Pilot.mkv",
        VideoName("Breaking Bad", season=1, episodes=(1,), episode_title="Pilot"),
    )
    check(
        f"{breaking}/Breaking_Bad_1x06_Crazy_Handful_Of_Nothin'.mkv",
        VideoName(
            "Breaking Bad", season=1, episodes=(6,), episode_title="Crazy Handful Of Nothin'"
        ),
    )
    check(
        f"{breaking}/Breaking_Bad_1x07_A_No-Rough-Stuff-Type_Deal.mkv",
        VideoName(
            "Breaking Bad", season=1, episodes=(7,), episode_title="A No-Rough-Stuff-Type Deal"
        ),
    )
    # El estándar (Plex, Kodi, Jellyfin): carpeta solo de temporada -> la serie, la de encima
    check(
        "Series/Serie (2005)/Temporada 1/Serie - S01E01 - Título.mkv",
        VideoName("Serie", 2005, season=1, episodes=(1,), episode_title="Título"),
    )
    check(
        "Series/The Office (2005)/Season 02/The Office (2005) - S02E01E02 - The Dundies.mkv",
        VideoName("The Office", 2005, season=2, episodes=(1, 2), episode_title="The Dundies"),
    )
    check("Series/Dark/S01/Dark S01E01-E03.mkv", VideoName("Dark", season=1, episodes=(1, 2, 3)))
    check("Series/Lost/Especiales/Lost S00E01.mkv", VideoName("Lost", season=0, episodes=(1,)))
    check("Series/Lucky T1/Lucky 1x01-02.mkv", VideoName("Lucky", season=1, episodes=(1, 2)))
    # Carpeta sin marca (decidido el 08/12/2026): es la de la serie si el archivo empieza como
    # ella (sin contar mayúsculas, acentos ni el año) o si el archivo no dice la serie
    check(
        "Series/Breaking Bad (2008)/breaking bad S01E02.mkv",
        VideoName("Breaking Bad", 2008, season=1, episodes=(2,)),
    )
    check("Series/Lucky/S01E02.mkv", VideoName("Lucky", season=1, episodes=(2,)))
    # Si no, la serie es lo de delante de la marca (todos los episodios sueltos en «Series»)
    check("Series/Lucky 1x01.mkv", VideoName("Lucky", season=1, episodes=(1,)))
    check(
        "Series/The.Office.S01E01.Pilot.720p.WEB-DL.mkv",
        VideoName("The Office", season=1, episodes=(1,), episode_title="Pilot"),
    )
    check(
        "Descargas/Dark.S02.1080p.WEB/Dark.S02E03.1080p.WEB.mkv",
        VideoName("Dark", season=2, episodes=(3,)),
    )

    # 5. Lo raro no hace fallar: sin nada que entender, el título es el nombre
    check("", VideoName(""))
    check("[2010].mkv", VideoName("[2010]", 2010))
    check("1080p.mkv", VideoName("1080p"))
    check(r"Series\Lucky T1\Lucky 1x03.mkv", VideoName("Lucky", season=1, episodes=(3,)))
    assert parse_video_path(PurePath("Series", "Lucky T1", "Lucky 1x04.mkv")).episodes == (4,)
    assert parse_video_path("Lucky 1x01.mkv").is_episode
    assert not parse_video_path("Lucky.mkv").is_episode

    print(_describe(parse_video_path(f"{breaking}/Breaking_Bad_1x01_Pilot.mkv")))
    print(_describe(parse_video_path("Películas/El Padrino 1 - 4K HDR (REMAST.).mkv")))
    print("Autoprueba finalizada correctamente.")
