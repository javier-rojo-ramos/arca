"""Vistas del centro de la ventana: cuadrícula, lista, individual y mapa.

Este módulo NO depende de Qt: solo define las vistas posibles. Cada módulo dice cuáles
ofrece y cuál es la inicial ('AppModule.views' y 'AppModule.default_view'); la elegida se
recuerda por módulo y por catálogo ('ModuleViewState'); la pone en pantalla el
'CenterViewController' (página de 'stacked_widget_main', botones de vista y deslizador).

    GRID    cuadrícula de tarjetas            (todos los módulos, de momento)
    SINGLE  vista individual: un archivo      (todos los módulos, de momento)
    LIST    lista con columnas                (llegará con el módulo Audio)
    MAP     mapa                              (el Catálogo, desde el 13/11/2026; docs/MOD_TRACKS.md)
    ALBUMS  álbumes: la cuadrícula, una       (Música, desde MUS 5.3; docs/MOD_MUSICA.md §7.5)
            tarjeta por álbum
    WORKS   «Títulos»: la cuadrícula, una     (Vídeo, desde VID 3.5; docs/MOD_VIDEO.md §10.2)
            tarjeta por obra

Cada vista dice cómo se agrupan las filas de la cuadrícula ('grouping'): la de álbumes, una
por álbum ('core/catalog/album_rows.py'); «Títulos», una por obra
('core/catalog/work_rows.py'); las demás, una por archivo (None).

Y cómo es, para que el controlador no tenga que nombrar cada una (AUD 5.4,
docs/AUDITORIA.md): una vista nueva se declara aquí y el controlador la trata como a las de
su clase.
    - 'role': para qué sirve ('ViewRole'). Para recorrer (BROWSE: la cuadrícula, las que
      agrupan y la lista): se elige y se abre con doble clic, Intro o «adelante». Un archivo
      (SINGLE: la vista individual): las flechas y la rueda pasan al siguiente, y Esc y
      «atrás» vuelven a la vista de la que se vino. El mapa (MAP). Cada clase tiene su pieza,
      que recibe el teclado: la cuadrícula, la vista individual y la página del mapa.
    - 'page': la vista cuya página de 'stacked_widget_main' usa: las que agrupan, la de la
      cuadrícula.
    - 'shows_slider': si lleva el deslizador del tamaño de las tarjetas (las que usan la
      página de la cuadrícula).
Lo que no es de una vista sino de una tecla (G, la cuadrícula; M, el mapa; Intro, la vista
individual) sigue nombrando su vista en el controlador.

Decidido por el autor el 08/11/2026 (ver docs/DECISIONES.md, «Vistas del centro»).

1.6.0 Cada vista dice cómo es: 'ViewRole' y 'CenterView.role', 'page' y 'shows_slider'
      (AUD 5.4): el controlador lo pregunta en lugar de nombrar las vistas. Nada cambia.
1.5.0 'WORKS', la vista «Títulos» de Vídeo: una tarjeta por obra (VID 3.5b; acordado con
      el autor el 08/12/2026: «Títulos», con una claqueta por icono y sin atajo).
1.4.0 'ALBUMS', la vista de álbumes de Música, y 'CenterView.grouping' (MUS 5.3; acordado
      con el autor el 26/11/2026: «Álbumes», con un disco por icono y sin atajo).
1.3.0 'MapOptions.show_profile' (la banda del perfil, en Tracks) y
      'MapOptions.filmstrip_starts_visible' (la tira, recordada por módulo; en Tracks empieza
      oculta). Docs/MOD_TRACKS.md, paso 5.3a.
1.2.0 'MapOptions': qué permite el mapa de cada módulo (de momento, ubicar fotos).
1.1.0 El mapa: icono y atajo «Mapa (M)» (decidido por el autor el 13/11/2026).
1.0.0 Primera versión (paso A.1, subpaso 3).

Prueba rápida (desde la raíz del proyecto):
    python -m controllers.app_modules.center_views
"""

__version__ = "1.6.0"
__all__ = ["CenterView", "MapOptions", "ViewRole"]

# Librerías estándar
from dataclasses import dataclass
from enum import Enum

# Módulos del proyecto
from core.catalog.album_rows import ALBUM_GROUPING
from core.catalog.work_rows import WORK_GROUPING


class ViewRole(Enum):
    """Para qué sirve una vista del centro (ver el docstring del archivo): decide cómo se
    entra y se sale de ella y quién recibe el teclado ('CenterViewController')."""

    BROWSE = "browse"  # para recorrer: la cuadrícula, las que agrupan y la lista
    SINGLE = "single"  # un archivo: la vista individual
    MAP = "map"  # el mapa


class CenterView(Enum):
    """Una vista del centro. El valor es la clave que se guarda en settings.json.

    Attributes:
        tooltip: Texto emergente de su botón en la barra inferior (con su atajo).
        icon_name: Nombre de su icono en 'config.app_constants.AppIcons' ("" = sin icono:
            el botón muestra la inicial del texto emergente).
    """

    GRID = "grid"
    SINGLE = "single"
    LIST = "list"
    MAP = "map"
    ALBUMS = "albums"
    WORKS = "works"

    @property
    def tooltip(self) -> str:
        return _TOOLTIPS[self]

    @property
    def icon_name(self) -> str:
        return _ICON_NAMES[self]

    @property
    def grouping(self) -> str | None:
        """Cómo agrupa las filas de la cuadrícula (None: una por archivo)."""
        return _GROUPINGS.get(self)

    @property
    def role(self) -> "ViewRole":
        """Para qué sirve: recorrer, un archivo o el mapa."""
        return _ROLES[self]

    @property
    def page(self) -> "CenterView":
        """La vista cuya página usa: las que agrupan, la de la cuadrícula (con sus tarjetas);
        las demás, la suya."""
        return CenterView.GRID if self.grouping is not None else self

    @property
    def shows_slider(self) -> bool:
        """Si lleva el deslizador del tamaño de las tarjetas: las que usan la página de la
        cuadrícula."""
        return self.page is CenterView.GRID

    @classmethod
    def from_key(cls, key: object) -> "CenterView | None":
        """La vista de una clave guardada, o None si no se entiende (otra versión...)."""
        try:
            return cls(key)
        except ValueError:
            return None


@dataclass(frozen=True, slots=True)
class MapOptions:
    """Qué permite el mapa de un módulo ('AppModule.map_options'; docs/MOD_TRACKS.md, §2.6).

    Attributes:
        allow_geotag: Ubicar fotos soltándolas en el mapa y mover las ya ubicadas (Imagen,
            sí; el Catálogo, que mezcla tipos de archivo, solo mira).
        show_profile: La banda del perfil de elevación del track activo bajo el mapa
            (Tracks).
        filmstrip_starts_visible: Si la tira de fotos se ve mientras el usuario no la
            muestre u oculte en este módulo (después, cada módulo recuerda la suya). En
            Tracks empieza oculta: el perfil es lo que interesa ahí.
    """

    allow_geotag: bool = False
    show_profile: bool = False
    filmstrip_starts_visible: bool = True


# Textos de la interfaz (decididos por el autor el 08/11/2026: «Cuadrícula (G)» y
# «Vista individual (Intro)»)
_TOOLTIPS: dict[CenterView, str] = {
    CenterView.GRID: "Cuadrícula (G)",
    CenterView.SINGLE: "Vista individual (Intro)",
    CenterView.LIST: "Lista",
    CenterView.MAP: "Mapa (M)",
    CenterView.ALBUMS: "Álbumes",
    CenterView.WORKS: "Títulos",
}

# Iconos (constantes de AppIcons); la lista aún no tiene
_ICON_NAMES: dict[CenterView, str] = {
    CenterView.GRID: "VIEW_GRID",
    CenterView.SINGLE: "VIEW_FULL",
    CenterView.LIST: "",
    CenterView.MAP: "VIEW_MAP",
    CenterView.ALBUMS: "VIEW_ALBUMS",
    CenterView.WORKS: "VIEW_WORKS",
}

# Las vistas que agrupan las filas de la cuadrícula (las demás, una por archivo)
_GROUPINGS: dict[CenterView, str] = {
    CenterView.ALBUMS: ALBUM_GROUPING,
    CenterView.WORKS: WORK_GROUPING,
}

# Para qué sirve cada una (todas tienen que estar: lo comprueba la autoprueba)
_ROLES: dict[CenterView, ViewRole] = {
    CenterView.GRID: ViewRole.BROWSE,
    CenterView.SINGLE: ViewRole.SINGLE,
    CenterView.LIST: ViewRole.BROWSE,
    CenterView.MAP: ViewRole.MAP,
    CenterView.ALBUMS: ViewRole.BROWSE,
    CenterView.WORKS: ViewRole.BROWSE,
}


if __name__ == "__main__":
    # Autoprueba (sin Qt).
    # Ejecutar desde la raíz del proyecto:  python -m controllers.app_modules.center_views
    values = {view.value for view in CenterView}
    assert values == {"grid", "single", "list", "map", "albums", "works"}, values
    assert CenterView.ALBUMS.grouping == ALBUM_GROUPING and CenterView.GRID.grouping is None
    assert CenterView.WORKS.grouping == WORK_GROUPING and CenterView.WORKS.tooltip == "Títulos"
    assert all(view.tooltip for view in CenterView)
    assert CenterView.GRID.tooltip == "Cuadrícula (G)"
    assert CenterView.from_key("single") is CenterView.SINGLE
    for bad in ("otra", None, 3, ["grid"]):
        assert CenterView.from_key(bad) is None, bad

    # Cómo es cada vista: su papel, su página y el deslizador (AUD 5.4)
    assert set(_ROLES) == set(CenterView)  # todas tienen papel
    browse = [view for view in CenterView if view.role is ViewRole.BROWSE]
    assert browse == [CenterView.GRID, CenterView.LIST, CenterView.ALBUMS, CenterView.WORKS]
    assert CenterView.SINGLE.role is ViewRole.SINGLE and CenterView.MAP.role is ViewRole.MAP
    assert CenterView.ALBUMS.page is CenterView.WORKS.page is CenterView.GRID
    for view in (CenterView.GRID, CenterView.SINGLE, CenterView.LIST, CenterView.MAP):
        assert view.page is view, view
    slider = {view for view in CenterView if view.shows_slider}
    assert slider == {CenterView.GRID, CenterView.ALBUMS, CenterView.WORKS}, slider

    # El mapa, por defecto, solo para mirar, sin perfil y con la tira a la vista
    assert MapOptions() == MapOptions(allow_geotag=False) and MapOptions(True).allow_geotag
    assert not MapOptions().show_profile and MapOptions().filmstrip_starts_visible

    # Los iconos que se nombran existen en AppIcons
    from config.app_constants import AppIcons

    for view in CenterView:
        if view.icon_name:
            assert getattr(AppIcons, view.icon_name, ""), view
    print("Autoprueba finalizada correctamente.")
