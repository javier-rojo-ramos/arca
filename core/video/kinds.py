"""Tipos de obra del módulo Vídeo: la lista, sus textos en español y el tipo de una obra nueva.

Este módulo NO depende de Qt ni de la base de datos: es una lista declarativa, como la de las
actividades de los tracks ('core/tracks/activities.py').

El tipo dice QUÉ ES una obra (película, serie, documental, evento deportivo u otro), no si tiene
episodios: cualquiera puede tenerlos (una docuserie es un documental con episodios; V16,
docs/MOD_VIDEO.md §10.1). Se GUARDA como una CLAVE en inglés ('video_works.kind', sin CHECK:
se valida aquí) y se MUESTRA en español, en singular (el menú «Tipo de vídeo», la ficha) o en
plural (la barra lateral por tipos, VID 5.1). Textos acordados con el autor el 08/12/2026 (V10).

Al crear una obra, su tipo se deduce: con episodios, serie; sin ellos, película
('default_kind'). Después se cambia a mano ('core/catalog/video_works.set_work_kind').

Uso:
    default_kind(has_episodes=True)   # 'series'
    kind_label("documentary")         # 'Documental'
    kind_plural("sports")             # 'Eventos deportivos'
    is_known_kind("movie")            # True
    KINDS                             # la lista, en el orden del menú

Añadir un tipo: una línea en 'KINDS' (V5; la clave no se cambia nunca después: está en los
catálogos y, desde VID 6.6, en los '.arca.json'). Una clave que no está en la lista (de un
catálogo de una versión más nueva, o de un tipo personalizado, si llega) se muestra tal cual.

1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 2.3).

Prueba rápida (desde la raíz del proyecto):
    python -m core.video.kinds
"""

__version__ = "1.0.0"
__all__ = [
    "DOCUMENTARY",
    "KINDS",
    "MOVIE",
    "OTHER",
    "SERIES",
    "SPORTS",
    "WorkKind",
    "default_kind",
    "is_known_kind",
    "kind_label",
    "kind_plural",
]

# Librerías estándar
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class WorkKind:
    """Un tipo de obra de la lista.

    Attributes:
        key: Clave estable, en inglés (lo que se guarda).
        label: Texto para el usuario, en singular («Documental»).
        plural: Texto en plural («Documentales»): la barra lateral por tipos (VID 5.1).
    """

    key: str
    label: str
    plural: str


MOVIE = "movie"
SERIES = "series"
DOCUMENTARY = "documentary"
SPORTS = "sports"
OTHER = "other"

# La lista, en el orden del menú (V5 y V10)
KINDS: tuple[WorkKind, ...] = (
    WorkKind(MOVIE, "Película", "Películas"),
    WorkKind(SERIES, "Serie", "Series"),
    WorkKind(DOCUMENTARY, "Documental", "Documentales"),
    WorkKind(SPORTS, "Evento deportivo", "Eventos deportivos"),
    WorkKind(OTHER, "Otro", "Otros"),
)

_BY_KEY: dict[str, WorkKind] = {kind.key: kind for kind in KINDS}


def default_kind(has_episodes: bool) -> str:
    """El tipo de una obra nueva (V16): con episodios, serie; sin ellos, película."""
    return SERIES if has_episodes else MOVIE


def is_known_kind(value: object) -> bool:
    """True si es la clave de un tipo de la lista."""
    return isinstance(value, str) and value in _BY_KEY


def kind_label(value: object) -> str:
    """El texto de un tipo, en singular: el de la lista; una clave que no está en ella, tal
    cual; vacío si no hay tipo."""
    if not isinstance(value, str):
        return ""
    kind = _BY_KEY.get(value)
    return kind.label if kind is not None else value


def kind_plural(value: object) -> str:
    """El texto de un tipo, en plural (como 'kind_label')."""
    if not isinstance(value, str):
        return ""
    kind = _BY_KEY.get(value)
    return kind.plural if kind is not None else value


if __name__ == "__main__":
    # Autoprueba (sin Qt). Desde la raíz del proyecto:  python -m core.video.kinds

    keys = [kind.key for kind in KINDS]
    # Claves únicas, en minúsculas y sin espacios (lo que se guarda); textos únicos
    assert len(set(keys)) == len(keys) and all(key == key.strip().lower() for key in keys)
    assert all(" " not in key for key in keys)
    assert len({kind.label for kind in KINDS}) == len({kind.plural for kind in KINDS}) == len(KINDS)
    # El orden del menú: película primero y «Otro» al final; las cinco de V5
    assert keys == [MOVIE, SERIES, DOCUMENTARY, SPORTS, OTHER], keys

    # El tipo de una obra nueva (V16)
    assert default_kind(True) == SERIES and default_kind(False) == MOVIE
    assert is_known_kind(default_kind(True)) and is_known_kind(default_kind(False))

    # Los textos
    assert kind_label(MOVIE) == "Película" and kind_plural(MOVIE) == "Películas"
    assert kind_label(DOCUMENTARY) == "Documental" and kind_plural(DOCUMENTARY) == "Documentales"
    assert kind_label(SPORTS) == "Evento deportivo"
    assert kind_plural(SPORTS) == "Eventos deportivos"
    assert kind_label(OTHER) == "Otro" and kind_plural(OTHER) == "Otros"
    # Una clave que no está en la lista, tal cual; sin tipo, vacío
    assert kind_label("concert") == "concert" and kind_plural("concert") == "concert"
    assert kind_label(None) == "" and kind_plural(7) == ""
    assert is_known_kind("documentary") and not is_known_kind("Documental")
    assert not is_known_kind("concert") and not is_known_kind(None)

    print("Autoprueba finalizada correctamente.")
