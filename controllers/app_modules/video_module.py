"""Módulo Vídeo: las películas y series (biblioteca Vídeos).

Es el tercer módulo (botón 'btn_video'), con la barra común de los módulos de una
biblioteca ('LibraryModule': «Biblioteca - Vídeos», «Carpetas» y «Fechas») y, desde VID
5.1a, la suya: «Sin ficha» en «Biblioteca» y la sección «Tipos»
('ui_helpers/sidebars/sections/video_sections.py'). El resto de su navegación (años,
series, géneros, directores y reparto), con VID 5 (docs/MOD_VIDEO.md). Los vídeos del móvil
no están aquí: son de la biblioteca Imágenes y se ven en el módulo Imagen.

Decidido por el autor el 15/11/2026:
    - Vistas: cuadrícula y vista individual (sin mapa: las películas no tienen ubicación).
      Desde el 08/12/2026, también «Títulos», una tarjeta por obra, la de partida
      (VID 3.5).
    - Orden: los campos de siempre más «Duración»; de partida, por nombre. Desde el
      09/12/2026 (VID 3.2), los suyos: «Título», «Año», «Duración» y «Resolución»
      delante de los de siempre, sin «Hora de captura»; de partida, «Título».
    - Filtros: el tipo «vídeo» en «Atributos»; en «Metadatos», de partida, fecha y palabras
      clave, y desde el 09/12/2026 (VID 3.3b y 3.3c), «Tipo de vídeo», «Resolución» e
      «Idioma del audio».
    - Textos de la barra, provisionales hasta que se decidan los nombres ('_TEXTS').
    - Desde el 10/12/2026 (VID 5.1a), en «Biblioteca», debajo de «Selección rápida», «Sin
      ficha» (cuenta archivos, como las demás filas de «Biblioteca»), y la sección «Tipos»
      (cuenta títulos, las tarjetas de «Títulos»).

1.5.0 La barra: «Sin ficha» en «Biblioteca» y la sección «Tipos» (VID 5.1a).
1.4.0 También «Idioma del audio» entre las columnas de partida de «Metadatos» (VID 3.3c).
1.3.0 Las columnas de partida de «Metadatos»: «Tipo de vídeo» y «Resolución» (VID 3.3b).
1.2.0 Su orden: «Título» (el de partida), «Año», «Duración» y «Resolución», y los de
      siempre sin «Hora de captura» (VID 3.2).
1.1.0 La vista «Títulos» (una tarjeta por obra), entre la cuadrícula y la individual, y
      la de partida (VID 3.5b). La cabecera, con VID 5 en lugar del «paso A.6».
1.0.1 Su clave, título, icono y biblioteca, de 'config/app_modules.py' (docs/PENDIENTE.md,
      GEN 12).
1.0.0 Primera versión (15/11/2026): sustituye al módulo provisional.
"""

__version__ = "1.5.0"
__all__ = ["VideoModule"]

# Módulos del proyecto
from config.app_modules import module_spec
from controllers.app_modules.center_views import CenterView
from controllers.app_modules.library_module import LibraryModule
from core.catalog.grid_orders import VIDEO_SORT_FIELDS, VIDEO_TITLE_ORDER, GridOrder
from core.catalog.media_types import MediaType
from core.catalog.video_browse import fetch_kind_rows, no_record_source
from ui_helpers.helpers.mode_toolbar import MODE_VIDEO
from ui_helpers.sidebars.library_sidebar import ExtraSection, LibraryRow, LibraryTexts
from ui_helpers.sidebars.sections.video_sections import (
    NO_RECORD_TEXT,
    NO_RECORD_TOOLTIP,
    KindSection,
    fetch_no_record_row,
)

# Su ficha: clave, título, icono, biblioteca y título de su sección
_SPEC = module_spec(MODE_VIDEO)

# Textos de la barra (provisionales)
_TEXTS = LibraryTexts(
    library_title=_SPEC.library_title,
    all_title="Todos los vídeos",
    all_tooltip="Todas las películas y series del catálogo (biblioteca Vídeos)",
    quick_tooltip=(
        "Selección rápida\n\nLos vídeos marcados con el círculo de su tarjeta (esquina\n"
        "superior derecha). Es la misma del Catálogo: aquí solo se ven los de esta biblioteca."
    ),
)


# «Sin ficha», en «Biblioteca», debajo de «Selección rápida» (VID 5.1a)
_NO_RECORD = LibraryRow(
    title=NO_RECORD_TEXT,
    tooltip=NO_RECORD_TOOLTIP,
    source=no_record_source(_SPEC.library),
    fetch=fetch_no_record_row,
)

# Las secciones propias de su barra (su sitio, en el registro de secciones: «Tipos», detrás
# de «Carpetas»)
_KINDS = ExtraSection(
    key="video_kinds",
    title="Tipos",
    create=lambda library, parent: KindSection(library, parent),
    fetch=fetch_kind_rows,
)


class VideoModule(LibraryModule):
    """Módulo Vídeo (ver el docstring del archivo)."""

    key, title, icon, library = _SPEC.key, _SPEC.title, _SPEC.icon, _SPEC.library
    texts = _TEXTS
    extra_sections = (_KINDS,)
    library_rows = (_NO_RECORD,)

    def views(self) -> tuple[CenterView, ...]:
        """Cuadrícula, «Títulos» (una tarjeta por obra, VID 3.5) y vista individual."""
        return (CenterView.GRID, CenterView.WORKS, CenterView.SINGLE)

    def default_view(self) -> CenterView:
        """«Títulos» (el autor, 08/12/2026)."""
        return CenterView.WORKS

    def filter_media_types(self) -> tuple[str, ...]:
        """Solo hay vídeos."""
        return (MediaType.VIDEO,)

    def filter_metadata_fields(self) -> tuple[str, ...]:
        """Columnas de partida de «Metadatos»: el tipo de vídeo, la resolución y el idioma
        del audio (VID 3.3b y 3.3c; acordado con el autor, docs/MOD_VIDEO.md V33)."""
        return ("video_kind", "video_resolution", "video_audio_language")

    def sort_fields(self) -> tuple[str, ...]:
        """Los de la obra y del vídeo y, detrás, los de siempre (sin «Hora de captura»)."""
        return VIDEO_SORT_FIELDS

    def default_order(self) -> GridOrder:
        """Por título: los archivos de cada obra, juntos y en orden (VID 3.2)."""
        return VIDEO_TITLE_ORDER
