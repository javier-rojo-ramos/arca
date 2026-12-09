"""Clases de resolución de los vídeos: 4K, FHD, HD y SD (módulo Vídeo; VID 3.6).

Este módulo NO depende de Qt ni de la base de datos: es una tabla declarativa, como los
tipos de obra ('core/video/kinds.py').

Muchas películas tienen tamaños parecidos pero no iguales (1920 × 800, 1918 × 802,
1916 × 820...): la clase las junta. La enseña la sección «Vídeo» del inspector, en una
insignia al lado del tamaño, y la usará el filtro (VID 3.3), siempre con esta misma tabla.

La regla (acordada con el autor el 09/12/2026; docs/MOD_VIDEO.md, V32): cuenta el ancho o
el alto, el que dé más. Así una película recortada (1920 × 800) sigue siendo FHD, y un 4:3
de 1440 × 1080 también.

    Clase   Desde                              Texto emergente
    4K      3200 de ancho o 1800 de alto       4K UHD (2160p)
    FHD     1600 de ancho o 900 de alto        Full HD (1080p)
    HD      1100 de ancho o 620 de alto        HD (720p)
    SD      el resto                           SD (definición estándar)

Sin 8K mientras no haya ninguno: uno saldría como 4K. La CLAVE de cada clase ('uhd', 'fhd',
'hd', 'sd') es estable (la guardarán las colecciones inteligentes, VID 3.3); el texto se
puede cambiar.

Uso:
    resolution_class(1920, 800)    # la clase FHD: .key 'fhd', .label 'FHD',
                                   # .description 'Full HD (1080p)'
    resolution_class(None, 720)    # None: sin el tamaño entero, no se sabe
    RESOLUTION_CLASSES             # la lista, de mayor a menor

1.0.0 Primera versión (09/12/2026; docs/MOD_VIDEO.md, paso VID 3.6).

Prueba rápida (desde la raíz del proyecto):
    python -m core.video.resolution
"""

__version__ = "1.0.0"
__all__ = ["RESOLUTION_CLASSES", "ResolutionClass", "resolution_class"]

# Librerías estándar
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ResolutionClass:
    """Una clase de resolución.

    Attributes:
        key: Clave estable, en minúsculas (lo que se guardará en los filtros).
        label: Texto de la insignia («FHD»).
        description: Su texto emergente («Full HD (1080p)»).
        min_width: Ancho desde el que un vídeo es de esta clase (o más).
        min_height: Alto desde el que lo es (vale cualquiera de los dos).
    """

    key: str
    label: str
    description: str
    min_width: int
    min_height: int


# La tabla, de mayor a menor: la primera que cumple un vídeo es la suya (SD, todas)
RESOLUTION_CLASSES: tuple[ResolutionClass, ...] = (
    ResolutionClass("uhd", "4K", "4K UHD (2160p)", 3200, 1800),
    ResolutionClass("fhd", "FHD", "Full HD (1080p)", 1600, 900),
    ResolutionClass("hd", "HD", "HD (720p)", 1100, 620),
    ResolutionClass("sd", "SD", "SD (definición estándar)", 0, 0),
)


def resolution_class(width: int | None, height: int | None) -> ResolutionClass | None:
    """La clase de un vídeo por su tamaño (ya girado); None si no se sabe el ancho o el alto.

    Cuenta el ancho o el alto, el que dé más (ver el docstring del módulo).
    """
    if not width or not height or width <= 0 or height <= 0:
        return None
    return next(
        item
        for item in RESOLUTION_CLASSES
        if width >= item.min_width or height >= item.min_height
    )


if __name__ == "__main__":
    # Autoprueba (sin Qt). Ejecutar desde la raíz:  python -m core.video.resolution

    def label(width: int | None, height: int | None) -> str | None:
        found = resolution_class(width, height)
        return found.label if found is not None else None

    # Los tamaños de la muestra del autor (09/12/2026)
    sample = {
        "4K": [(3840, 2160), (3840, 2076)],
        "FHD": [(1920, 1080), (1920, 1036), (1920, 960), (1800, 1000), (1920, 818),
                (1920, 816), (1920, 804), (1916, 800)],
        "HD": [(1440, 720), (1280, 720), (1280, 692)],
        "SD": [(1024, 576), (720, 384), (640, 356), (624, 336), (480, 400), (384, 288)],
    }  # fmt: skip
    for expected, sizes in sample.items():
        for width, height in sizes:
            assert label(width, height) == expected, (width, height, label(width, height))

    # El ancho o el alto, el que dé más: un 4:3 (alto) y un recorte ancho (ancho)
    assert label(1440, 1080) == "FHD" and label(2880, 2160) == "4K"
    assert label(3840, 1600) == "4K" and label(1280, 536) == "HD" and label(960, 720) == "HD"
    # Justo en los límites
    assert label(3200, 1) == "4K" and label(3199, 1799) == "FHD" and label(1, 900) == "FHD"
    assert label(1100, 1) == "HD" and label(1099, 619) == "SD"
    # Un 8K, como 4K (no hay clase propia)
    assert label(7680, 4320) == "4K"
    # Sin el tamaño entero, None
    for width, height in ((None, 720), (1280, None), (None, None), (0, 720), (1280, -1)):
        assert resolution_class(width, height) is None, (width, height)

    # La tabla: claves únicas, de mayor a menor, y SD la última (la de todos)
    from itertools import pairwise

    keys = [item.key for item in RESOLUTION_CLASSES]
    assert keys == ["uhd", "fhd", "hd", "sd"] and len(set(keys)) == len(keys)
    assert all(
        a.min_width > b.min_width and a.min_height > b.min_height
        for a, b in pairwise(RESOLUTION_CLASSES)
    )
    assert resolution_class(1920, 800).description == "Full HD (1080p)"
    assert RESOLUTION_CLASSES[-1].description == "SD (definición estándar)"
    print("Autoprueba finalizada correctamente.")
