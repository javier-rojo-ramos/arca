"""La lista de géneros musicales: los que se ofrecen al escribir el género de una canción.

Este módulo NO depende de Qt, de la base de datos ni de los archivos: es una tabla. La usan
la caja «Género» de la sección «Audio» del inspector (sus sugerencias y su desplegable,
MUS 7.4b) y el ID3v1 ('id3v1.py'), que guarda el género como un número.

Uso:
    GENRE_NAMES                    # los nombres, por orden alfabético: ('A capela', 'Acid', ...)
    GENRE_LIST[1]                  # Genre(name='Rock clásico', number=1, english='Classic Rock')
    id3v1_number("Rock clásico")   # 1 (también «Classic Rock» o «rock clasico»)
    id3v1_number("Opera Pop")      # None: no está en la lista
    genre_choices(["Rock", "Opera Pop"])
        # (('Opera Pop', 'Rock'), ('A capela', 'Acid', ...)): las dos partes del desplegable

CÓMO SE USA EL GÉNERO (decidido con el autor el 29/11/2026; docs/DECISIONES.md):
    - En el archivo se escribe el TEXTO, tal cual se ve («Rock clásico»), nunca el número de
      ID3v1 («(1)»): esa forma solo existe en ID3v2.3 (FLAC, Ogg y M4A guardan siempre un
      texto), cada programa la enseña con su nombre en inglés («Classic Rock») y algunos
      reproductores sencillos, tal cual, «(1)».
    - La lista es una ayuda para escribir siempre igual (no «Pop Folk» y «Pop-Folk»): se
      puede escribir cualquier otro género, que se guarda tal cual.
    - Los nombres, en español. Es una selección de la lista de ID3v1 (la de Winamp, 192, la
      misma de mutagen, con sus correcciones de las erratas originales: «Psychedelic»,
      «Bebop», «A Cappella»...): fuera, los que no son géneros, los que repiten otro, los
      malsonantes y los muy minoritarios ('_LEFT_OUT'). Ningún nombre lleva «/» (algunos
      programas lo toman como separador de varios géneros) ni «;» (el de la aplicación).

El número de ID3v1 de un nombre ('id3v1_number') reconoce el nombre en español de la lista y
el inglés de los 192 de ID3v1 (también los que no están en la lista), sin distinguir
mayúsculas ni acentos.

El DESPLEGABLE de la caja «Género» ('genre_choices'): primero los géneros que ya tiene el
catálogo y, tras una raya, los de la lista que no están entre ellos; las dos partes, por
orden alfabético (acordado con el autor el 29/11/2026).

AÑADIR UN GÉNERO: una línea en '_TABLE', con su número y su nombre de ID3v1 si los tiene
(si no, None y None: en un ID3v1 quedará sin género); si es uno de los que se quedaron
fuera, se quita su número de '_LEFT_OUT'. La autoprueba comprueba que no se repite ni
choca con otro.

1.1.0 'genre_choices': las dos partes del desplegable de la caja «Género» (MUS 7.4b).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 7.4a).

Prueba rápida (desde la raíz del proyecto):
    python -m core.audio.genres
"""

__version__ = "1.1.0"
__all__ = ["GENRE_LIST", "GENRE_NAMES", "Genre", "genre_choices", "id3v1_number"]

# Librerías estándar
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

# Librerías de terceros
from mutagen._constants import GENRES as ID3V1_GENRES


@dataclass(frozen=True, slots=True)
class Genre:
    """Un género de la lista.

    Attributes:
        name: Su nombre en español: el que se ofrece y el que se escribe en los archivos.
        number: Su número en la lista de ID3v1 (0 a 191); None si no está en ella.
        english: Su nombre en la lista de ID3v1 (el de mutagen); None si no está en ella.
    """

    name: str
    number: int | None
    english: str | None


# La lista: (número de ID3v1, nombre de ID3v1, nombre en español), por el número. El nombre
# en español, el del autor (29/11/2026), sin «/» ni paréntesis
_TABLE: tuple[tuple[int | None, str | None, str], ...] = (
    (0, "Blues", "Blues"),
    (1, "Classic Rock", "Rock clásico"),
    (2, "Country", "Country"),
    (3, "Dance", "Dance"),
    (4, "Disco", "Disco"),
    (5, "Funk", "Funk"),
    (6, "Grunge", "Grunge"),
    (7, "Hip-Hop", "Hip-Hop"),
    (8, "Jazz", "Jazz"),
    (9, "Metal", "Metal"),
    (10, "New Age", "New Age"),
    (11, "Oldies", "Clásicos antiguos"),
    (13, "Pop", "Pop"),
    (14, "R&B", "R&B"),
    (15, "Rap", "Rap"),
    (16, "Reggae", "Reggae"),
    (17, "Rock", "Rock"),
    (18, "Techno", "Techno"),
    (19, "Industrial", "Industrial"),
    (20, "Alternative", "Alternativo"),
    (21, "Ska", "Ska"),
    (22, "Death Metal", "Death Metal"),
    (24, "Soundtrack", "BSO"),
    (25, "Euro-Techno", "Euro-Techno"),
    (26, "Ambient", "Ambiental"),
    (27, "Trip-Hop", "Trip-Hop"),
    (28, "Vocal", "Vocal"),
    (29, "Jazz+Funk", "Jazz-Funk"),
    (30, "Fusion", "Fusión"),
    (31, "Trance", "Trance"),
    (32, "Classical", "Clásica"),
    (33, "Instrumental", "Instrumental"),
    (34, "Acid", "Acid"),
    (35, "House", "House"),
    (36, "Game", "Videojuegos"),
    (38, "Gospel", "Góspel"),
    (39, "Noise", "Noise"),
    (40, "Alt. Rock", "Rock alternativo"),
    (42, "Soul", "Soul"),
    (43, "Punk", "Punk"),
    (45, "Meditative", "Meditativa"),
    (46, "Instrumental Pop", "Pop instrumental"),
    (47, "Instrumental Rock", "Rock instrumental"),
    (48, "Ethnic", "Étnica"),
    (49, "Gothic", "Gótico"),
    (50, "Darkwave", "Darkwave"),
    (51, "Techno-Industrial", "Techno industrial"),
    (52, "Electronic", "Electrónica"),
    (53, "Pop-Folk", "Pop-Folk"),
    (54, "Eurodance", "Eurodance"),
    (56, "Southern Rock", "Rock sureño"),
    (59, "Gangsta Rap", "Gangsta Rap"),
    (60, "Top 40", "Top 40"),
    (62, "Pop/Funk", "Pop-Funk"),
    (63, "Jungle", "Jungle"),
    (64, "Native American", "Nativa americana"),
    (65, "Cabaret", "Cabaret"),
    (66, "New Wave", "New Wave"),
    (67, "Psychedelic", "Psicodélica"),
    (68, "Rave", "Rave"),
    (71, "Lo-Fi", "Lo-Fi"),
    (72, "Tribal", "Tribal"),
    (73, "Acid Punk", "Acid Punk"),
    (74, "Acid Jazz", "Acid Jazz"),
    (75, "Polka", "Polca"),
    (76, "Retro", "Retro"),
    (77, "Musical", "Musical"),
    (78, "Rock & Roll", "Rock & Roll"),
    (79, "Hard Rock", "Hard Rock"),
    (80, "Folk", "Folk"),
    (81, "Folk-Rock", "Folk-Rock"),
    (83, "Swing", "Swing"),
    (85, "Bebop", "Bebop"),
    (86, "Latin", "Latina"),
    (88, "Celtic", "Celta"),
    (89, "Bluegrass", "Bluegrass"),
    (90, "Avantgarde", "Vanguardia"),
    (91, "Gothic Rock", "Rock gótico"),
    (92, "Progressive Rock", "Rock progresivo"),
    (93, "Psychedelic Rock", "Rock psicodélico"),
    (94, "Symphonic Rock", "Rock sinfónico"),
    (95, "Slow Rock", "Rock lento"),
    (96, "Big Band", "Big Band"),
    (97, "Chorus", "Coro"),
    (98, "Easy Listening", "Música ligera"),
    (99, "Acoustic", "Acústica"),
    (100, "Humour", "Humor"),
    (101, "Speech", "Hablado"),
    (102, "Chanson", "Chanson"),
    (103, "Opera", "Ópera"),
    (104, "Chamber Music", "Música de cámara"),
    (105, "Sonata", "Sonata"),
    (106, "Symphony", "Sinfonía"),
    (111, "Slow Jam", "Slow Jam"),
    (112, "Club", "Club"),
    (113, "Tango", "Tango"),
    (114, "Samba", "Samba"),
    (115, "Folklore", "Folclore"),
    (116, "Ballad", "Balada"),
    (117, "Power Ballad", "Power Ballad"),
    (118, "Rhythmic Soul", "Soul rítmico"),
    (119, "Freestyle", "Freestyle"),
    (121, "Punk Rock", "Punk Rock"),
    (123, "A Cappella", "A capela"),
    (124, "Euro-House", "Euro-House"),
    (125, "Dance Hall", "Dancehall"),
    (126, "Goa", "Goa"),
    (127, "Drum & Bass", "Drum & Bass"),
    (128, "Club-House", "Club-House"),
    (129, "Hardcore", "Hardcore"),
    (131, "Indie", "Indie"),
    (132, "BritPop", "Britpop"),
    (135, "Beat", "Beat"),
    (137, "Heavy Metal", "Heavy Metal"),
    (138, "Black Metal", "Black Metal"),
    (139, "Crossover", "Crossover"),
    (142, "Merengue", "Merengue"),
    (143, "Salsa", "Salsa"),
    (144, "Thrash Metal", "Thrash Metal"),
    (145, "Anime", "Anime"),
    (146, "JPop", "J-Pop"),
    (147, "Synthpop", "Synthpop"),
    (149, "Art Rock", "Art Rock"),
    (150, "Baroque", "Barroco"),
    (151, "Bhangra", "Bhangra"),
    (152, "Big Beat", "Big Beat"),
    (153, "Breakbeat", "Breakbeat"),
    (154, "Chillout", "Chillout"),
    (155, "Downtempo", "Downtempo"),
    (156, "Dub", "Dub"),
    (157, "EBM", "EBM"),
    (159, "Electro", "Electro"),
    (160, "Electroclash", "Electroclash"),
    (161, "Emo", "Emo"),
    (162, "Experimental", "Experimental"),
    (163, "Garage", "Garage"),
    (165, "IDM", "IDM"),
    (167, "Industro-Goth", "Gótico industrial"),
    (168, "Jam Band", "Jam Band"),
    (169, "Krautrock", "Krautrock"),
    (171, "Lounge", "Lounge"),
    (172, "Math Rock", "Math Rock"),
    (173, "New Romantic", "New Romantic"),
    (175, "Post-Punk", "Post-Punk"),
    (176, "Post-Rock", "Post-Rock"),
    (177, "Psytrance", "Psytrance"),
    (178, "Shoegaze", "Shoegaze"),
    (179, "Space Rock", "Rock espacial"),
    (181, "World Music", "Músicas del mundo"),
    (182, "Neoclassical", "Neoclásica"),
    (183, "Audiobook", "Audiolibro"),
    (184, "Audio Theatre", "Radioteatro"),
    (185, "Neue Deutsche Welle", "Neue Deutsche Welle"),
    (186, "Podcast", "Podcast"),
    (187, "Indie Rock", "Indie Rock"),
    (188, "G-Funk", "G-Funk"),
    (189, "Dubstep", "Dubstep"),
    (190, "Garage Rock", "Garage Rock"),
)

# Los números de ID3v1 que se quedan fuera de la lista (decidido con el autor el 29/11/2026;
# la autoprueba comprueba que, entre los de la lista y estos, están los 192)
_LEFT_OUT: frozenset[int] = frozenset({
    12, 23, 37, 58, 70, 87, 120, 122,  # no son géneros: Other, Pranks, Sound Clip, Cult...
    44, 57, 69, 82, 110, 164,  # repiten otro: Space, Comedy, Showtunes, National Folk...
    108, 109,  # un grupo y uno malsonante: Primus, Porn Groove
    41, 55, 84, 107, 130, 133, 134, 148, 158, 166, 170, 174, 180, 191,  # muy minoritarios
    61, 136, 140, 141,  # los cristianos (Gospel sí está)
})  # fmt: skip


def _fold(text: str) -> str:
    """Un nombre para compararlo: sin mayúsculas, sin acentos y sin espacios a los lados."""
    decomposed = unicodedata.normalize("NFD", text.strip())
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def _alphabetical(name: str) -> tuple[str, str]:
    """Clave del orden alfabético, sin mayúsculas ni acentos («Ópera», con la «o»)."""
    # (el nombre, de segundo: dos que solo cambian en eso salen siempre en el mismo orden)
    return _fold(name), name


# La lista, por el número de ID3v1 (los que no lo tienen, al final)
GENRE_LIST: tuple[Genre, ...] = tuple(
    Genre(name, number, english) for number, english, name in _TABLE
)

# Los nombres, por orden alfabético (sin distinguir mayúsculas ni acentos): los del
# desplegable de la caja «Género»
GENRE_NAMES: tuple[str, ...] = tuple(
    sorted((genre.name for genre in GENRE_LIST), key=_alphabetical)
)

# El número de ID3v1 de cada nombre, ya comparable: los 192 en inglés y los de la lista en
# español (la autoprueba comprueba que ninguno pisa a otro)
_NUMBERS: dict[str, int] = {_fold(name): number for number, name in enumerate(ID3V1_GENRES)}
_NUMBERS.update(
    (_fold(genre.name), genre.number) for genre in GENRE_LIST if genre.number is not None
)


def id3v1_number(name: object) -> int | None:
    """El número de ID3v1 de un género (un solo nombre), por su nombre en español de la
    lista o el de ID3v1 en inglés, sin distinguir mayúsculas ni acentos; None si no es
    ninguno de los dos (o no es un texto)."""
    if not isinstance(name, str):
        return None
    return _NUMBERS.get(_fold(name))


def genre_choices(used: Iterable[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Las dos partes del desplegable de la caja «Género».

    Args:
        used: Los géneros del catálogo (uno por nombre, no «Rock; Pop»).

    Returns:
        (los del catálogo, los de la lista que no están entre ellos), cada parte por orden
        alfabético (sin distinguir mayúsculas ni acentos) y sin repetidos. Solo se quitan
        los IGUALES: «Opera» del catálogo y «Ópera» de la lista salen los dos, para que se
        pueda elegir la forma de la lista (y dos formas en el catálogo se ven).
    """
    in_use = {name.strip() for name in used if isinstance(name, str) and name.strip()}
    others = (name for name in GENRE_NAMES if name not in in_use)
    return tuple(sorted(in_use, key=_alphabetical)), tuple(others)


if __name__ == "__main__":
    # Autoprueba (sin Qt ni archivos). Desde la raíz del proyecto:
    #     python -m core.audio.genres
    from mutagen.id3 import TCON

    # --- La selección: entre los de la lista y los de fuera, los 192 de ID3v1, sin repetir
    # (sin contar cuántos: añadir un género no obliga a tocar la autoprueba)
    numbers = [genre.number for genre in GENRE_LIST if genre.number is not None]
    assert numbers == sorted(set(numbers)), "números repetidos o fuera de orden"
    assert not set(numbers) & _LEFT_OUT
    assert set(numbers) | _LEFT_OUT == set(range(len(ID3V1_GENRES))) == set(range(192))
    # El nombre inglés, el de mutagen (con sus correcciones: «Psychedelic», no «Psychadelic»)
    for genre in GENRE_LIST:
        if genre.number is None:
            assert genre.english is None, genre
        else:
            assert genre.english == ID3V1_GENRES[genre.number], genre
    assert GENRE_LIST[1] == Genre("Rock clásico", 1, "Classic Rock")

    # --- Los nombres en español: únicos, sin separadores, y que mutagen lee tal cual
    folded = [_fold(genre.name) for genre in GENRE_LIST]
    assert len(set(folded)) == len(folded), "dos nombres que solo cambian en mayúsculas o acentos"
    for genre in GENRE_LIST:
        name = genre.name
        assert name == name.strip() and name and not name.isdigit(), name
        assert "/" not in name and ";" not in name and not name.startswith("("), name
        # «(17)» o «17» serían un número de ID3v1: el nombre se lee como el texto que es
        assert TCON(encoding=3, text=[name]).genres == [name], name

    # --- El orden alfabético del desplegable
    assert set(GENRE_NAMES) == {genre.name for genre in GENRE_LIST}
    assert len(GENRE_NAMES) == len(GENRE_LIST) and GENRE_NAMES[0] == "A capela"
    assert GENRE_NAMES.index("Electrónica") < GENRE_NAMES.index("Emo")  # la «ó», como «o»
    assert GENRE_NAMES.index("Ópera") < GENRE_NAMES.index("Pop") < GENRE_NAMES.index("Rock")
    assert GENRE_NAMES.index("Étnica") < GENRE_NAMES.index("Euro-House")

    # --- El número de ID3v1: ningún nombre pisa a otro, en inglés ni en español
    assert all(id3v1_number(name) == number for number, name in enumerate(ID3V1_GENRES))
    assert all(id3v1_number(g.name) == g.number for g in GENRE_LIST if g.number is not None)
    assert id3v1_number("Rock clásico") == id3v1_number("rock clasico") == 1
    assert id3v1_number("Classic Rock") == id3v1_number(" CLASSIC ROCK ") == 1
    assert id3v1_number("BSO") == id3v1_number("Soundtrack") == 24
    assert id3v1_number("ópera") == id3v1_number("Opera") == 103
    assert id3v1_number("Primus") == 108  # fuera de la lista, pero en inglés sí se reconoce
    assert id3v1_number("Psychadelic") is None  # la errata original: mutagen no la tiene
    assert id3v1_number("Opera Pop") is None and id3v1_number("Pop Folk") is None
    assert id3v1_number("") is None and id3v1_number(None) is None and id3v1_number(17) is None

    # --- El desplegable: los del catálogo (por orden alfabético) y después los de la lista
    # que no están entre ellos; solo se quitan los iguales
    used_part, list_part = genre_choices(["Rock", "Pop", "Opera", "Rock", " ", "rock "])
    assert used_part == ("Opera", "Pop", "Rock", "rock"), used_part
    assert "Rock" not in list_part and "Pop" not in list_part
    assert "Ópera" in list_part  # no es igual que «Opera»: se puede elegir
    assert list_part[0] == "A capela" and "Rock clásico" in list_part
    assert len(list_part) == len(GENRE_NAMES) - 2  # «Rock» y «Pop», ya arriba
    assert list(list_part) == sorted(list_part, key=_alphabetical)
    assert genre_choices([]) == ((), GENRE_NAMES)

    print("Autoprueba finalizada correctamente.")
