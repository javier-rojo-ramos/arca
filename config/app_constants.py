"""Módulo de constantes globales de la aplicación.

Este módulo centraliza todas las configuraciones estáticas, valores por defecto,
y constantes de negocio utilizadas a lo largo de la aplicación. Su propósito es
evitar "números mágicos" o cadenas de texto hardcodeadas en la lógica principal.

Incluye:
    - Rutas de iconos de la interfaz (vinculados a recursos.qrc).
    - Constantes de negocio (IVA, tarifas por defecto de módulos).
    - Listas de referencia estáticas (tipos de vía, tipologías, meses).
    - Parámetros de comportamiento y métricas de la interfaz de usuario (UI).
"""

# ruff: noqa: RUF022
__all__ = [
    "AppIcons",
    "SETTING_CONFIRM_MULTI_EDIT",
    "SETTING_CONFIRM_UNAPPLIED_EDIT",
    "SETTING_INSPECTOR_METADATA_PRESET",
    "SETTING_INSPECTOR_SECTIONS",
    "SETTING_FILTER_METADATA_HEIGHT",
    "SETTING_FILTER_PRESETS",
    "SETTING_GPU_RENDERING",
    "SETTING_GEOCODING_URL",
    "SETTING_ACTIVE_MODULE",
    "SETTING_LAST_ADD_FOLDER_PARENT",
    "SETTING_MAP_CACHE_MB",
    "SETTING_MAP_FILMSTRIP",
    "SETTING_MAP_GPU_RENDERING",
    "SETTING_MAP_LAYER",
    "SETTING_MAP_PROFILE",
    "SETTING_MAP_SEARCH_HISTORY",
    "SETTING_MAP_TRACK_COLORS",
    "SETTING_PROFILE_SLOPE_MODE",
    "SETTING_PROFILE_WAYPOINT_TIPS",
    "SETTING_MAP_USER_LAYERS",
    "SETTING_MAIN_SPLITTER_STATE",
    "SETTING_SHOW_SUBFOLDER_ITEMS",
    "SETTING_SIDEBAR_STATE",
    "SETTING_SIDEBARS_VISIBLE",
    "SETTING_WRITE_USER_DATA_TO_FILES",
    "SIDEBAR_CATALOG_DEFAULT_WIDTH",
    "SIDEBAR_METADATA_DEFAULT_WIDTH",
    "SNAP_GAP",
    "SNAP_THRESHOLD",
    "STATUSBAR_DURATION",
    "THUMBNAIL_SIZE_DEFAULT",
    "THUMBNAIL_SIZE_MAX",
    "THUMBNAIL_SIZE_MIN",
]


# Esta clase se debe actualizar con el contenido del archivo 'recursos.qrc'
# (el icono de la aplicación no está aquí: ver 'ui_helpers/helpers/app_icon.py')
class AppIcons:
    LOGO = ":/img/logo.png"
    CHECK_CIRCLE = ":/img/check_circle.svg"
    CHECK_CIRCLE__GREEN = ":/img/check_circle__green.svg"
    CLOSE = ":/img/close.svg"
    ERROR = ":/img/error.svg"
    ERROR__RED = ":/img/error__red.svg"
    FOLDER = ":/img/folder.svg"
    FOLDER_OPEN = ":/img/folder_open.svg"
    # Barra lateral del catálogo (Material Symbols; si falta alguno en el .qrc, la barra
    # usa el icono estándar del sistema)
    ADD = ":/img/add.svg"  # botón "+" de las cabeceras (Carpetas, Colecciones)
    DRIVE = ":/img/storage.svg"  # ubicación (disco o carpeta raíz)
    COLLECTION_SET = ":/img/folder.svg"  # conjunto de colecciones
    COLLECTION = ":/img/folder_special.svg"  # colección
    COLLECTION_SMART = ":/img/folder_managed.svg"  # colección inteligente
    INFO = ":/img/info.svg"
    WARNING = ":/img/warning.svg"
    NEW = ":/img/note_add.svg"
    OPEN = ":/img/file_open.svg"
    TASK_NEW = ":/img/create_new_folder.svg"
    TASK_EDIT = ":/img/bookmark_manager.svg"
    TASK_DELETE = ":/img/folder_delete.svg"
    SELECT_ALL = ":/img/check_box_all.svg"
    SELECT_NONE = ":/img/check_box_none.svg"
    UP = ":/img/arrow_circle_up.svg"
    DOWN = ":/img/arrow_circle_down.svg"
    ARROW_UP = ":/img/arrow_upward.svg"  # subir una fila de una lista
    ARROW_DOWN = ":/img/arrow_downward.svg"  # bajarla
    EQUAL = ":/img/equal.svg"
    SETTINGS = ":/img/settings.svg"
    SETTINGS_APP = ":/img/settings_applications.svg"
    BACK = ":/img/arrow_back_ios.svg"
    FORWARD = ":/img/arrow_forward_ios.svg"
    LIB_IMAGE = ":/img/library_image.svg"
    LIB_ALL = ":/img/library_all.svg"
    LIB_VIDEO = ":/img/library_video.svg"
    LIB_AUDIO = ":/img/library_music.svg"
    # Propio (no es de Material): el marco de los 'library' con el recorrido de las tarjetas
    LIB_TRACKS = ":/img/library_tracks.svg"
    VIEW_GRID = ":/img/view_grid.svg"
    VIEW_FULL = ":/img/view_full.svg"
    VIEW_MAP = ":/img/view_map.svg"
    # Propio (no es de Material): un disco, la vista de álbumes de Música (MUS 5.3)
    VIEW_ALBUMS = ":/img/view_albums.svg"
    FILMSTRIP_SHOW = ":/img/filmstrip_show.svg"
    FILMSTRIP_HIDE = ":/img/filmstrip_hide.svg"
    # Propios (el marco de los de la tira con la línea de un perfil): la banda del perfil
    PROFILE_SHOW = ":/img/profile_show.svg"
    PROFILE_HIDE = ":/img/profile_hide.svg"
    LOCK_CLOSED = ":/img/lock_closed.svg"
    LOCK_OPEN = ":/img/lock_open.svg"
    SEARCH = ":/img/search.svg"  # la lupa de la caja de búsqueda del mapa


# Constantes de UI
SNAP_THRESHOLD = 15
SNAP_GAP = 8
STATUSBAR_DURATION = 5000

# Tamaño (en píxeles) de las miniaturas del mosaico: rango permitido del slider
# (slider_thumbnails) y valor por defecto la primera vez que se abre el programa
THUMBNAIL_SIZE_MIN = 120
THUMBNAIL_SIZE_MAX = 300
THUMBNAIL_SIZE_DEFAULT = 160

# Ancho inicial (píxeles) de las barras laterales la primera vez que se abre el programa
# (o si el valor guardado no sirve). Después se usa el que deje el usuario al arrastrar
# los separadores, guardado en settings.json (SETTING_MAIN_SPLITTER_STATE)
SIDEBAR_CATALOG_DEFAULT_WIDTH = 250  # izquierda: Catálogo, Carpetas, Colecciones
SIDEBAR_METADATA_DEFAULT_WIDTH = 280  # derecha: metadatos

# Claves de settings.json que se usan en varios módulos (así no se escriben a mano)
# Escribir la valoración, la marca y el color en los archivos (XMP o archivo de carpeta)
SETTING_WRITE_USER_DATA_TO_FILES = "write_user_data_to_files"
# Anchos de las barras laterales y de la zona central (estado de 'splitter_main', en hexadecimal)
SETTING_MAIN_SPLITTER_STATE = "main_splitter_state"
# Al elegir una carpeta en la barra lateral, mostrar también lo de sus subcarpetas
# (Opciones > Catálogo; como "Mostrar fotos en subcarpetas" de Lightroom)
SETTING_SHOW_SUBFOLDER_ITEMS = "show_subfolder_items"
# Lo desplegado y lo elegido en las barras laterales de cada módulo, POR CATÁLOGO:
# {"<carpeta del catálogo>": {"modules": {"catalog": {...}, ...}}}
# (ver controllers/app_modules/module_host.py; el formato anterior, sin "modules", se
# sigue leyendo como el estado del módulo Catálogo)
SETTING_SIDEBAR_STATE = "sidebar_state"
# Si se ven las dos barras laterales (menú «Ver», F7, F8 y Tab; para toda la aplicación):
# {"left": bool, "right": bool} (ver controllers/sidebar_visibility.py)
SETTING_SIDEBARS_VISIBLE = "sidebars_visible"
# Vista elegida en la sección «Metadatos» del inspector ("default", "location", "exif"...;
# ver ui_helpers/inspector/metadata_fields.py)
SETTING_INSPECTOR_METADATA_PRESET = "inspector_metadata_preset"
# Preguntar antes de poner el mismo metadato (título, pie...) a varios archivos que tienen
# valores distintos (aviso «Edición múltiple»; False = «No volver a mostrar»). True si no consta
SETTING_CONFIRM_MULTI_EDIT = "confirm_multi_edit"
# Preguntar antes de guardar un metadato modificado en el inspector al salir de él sin
# pulsar Intro ni Tab (aviso «Metadatos modificados»; GEN 22; False = «No volver a
# mostrar»). True si no consta
SETTING_CONFIRM_UNAPPLIED_EDIT = "confirm_unapplied_edit"

# Lo plegado dentro de las secciones del inspector: hoy, solo «Últimas palabras clave»
# ('keyword_editor.recent'). Antes guardaba también las secciones plegadas ({clave: bool}):
# eso lo lleva ahora SETTING_SECTION_LAYOUT (que lo importa la primera vez)
SETTING_INSPECTOR_SECTIONS = "inspector_sections"

# Alto del panel «Metadatos» de la barra de filtros (px lógicos; se cambia arrastrando su
# borde inferior). Uno para todos los módulos y catálogos. None = el de partida
SETTING_FILTER_METADATA_HEIGHT = "filter_metadata_height"

# Ajustes personalizados de la barra de filtros: lista de {"name", "filter"} en el orden
# del desplegable (ver 'core/catalog/filter_presets.py'). Una para todos los módulos y
# catálogos. None = los de fábrica (aún sin cambiar)
SETTING_FILTER_PRESETS = "filter_presets"

# Dibujar la ventana con la GPU (Opciones > General: «Usar aceleración por GPU si está
# disponible»; ver 'ui_helpers/helpers/gpu_composition.py'). Se aplica al volver a abrir
# la aplicación. None = según el sistema (sí en Windows y macOS, no en Linux)
SETTING_GPU_RENDERING = "gpu_rendering"

# Dibujar los mapas (el motor web) con la GPU (Opciones > General: «Usar aceleración por
# GPU en los mapas si está disponible»; ver 'gpu_composition.apply_map_gpu_setting'). Se
# aplica al volver a abrir la aplicación. None = activada (sin elegir)
SETTING_MAP_GPU_RENDERING = "map_gpu_rendering"

# Módulo activo al cerrar la aplicación ('catalog', 'image', 'video', 'audio'): se
# vuelve a él al arrancar. Es común a todos los catálogos
SETTING_ACTIVE_MODULE = "active_module"

# Carpeta en la que se abre «Añadir carpeta»: la que contiene la última carpeta añadida
# (así, para añadir varias de un mismo sitio, no hay que volver a navegar hasta allí).
# Común a todos los catálogos. "" = la carpeta personal; si ya no existe, también
SETTING_LAST_ADD_FOLDER_PARENT = "last_add_folder_parent"

# Capa del mapa que se ve (su clave en 'core/maps/tile_layers.py'). Una para toda la
# aplicación (decidido por el autor el 13/11/2026). None = la de partida (el callejero)
SETTING_MAP_LAYER = "map_layer"

# Capas propias del mapa (Opciones > Mapa): lista de {key, name, url, attribution,
# max_zoom} (ver 'core/maps/tile_layers.user_layers_from_settings'). Una para toda la
# aplicación
SETTING_MAP_USER_LAYERS = "map_user_layers"

# Tamaño máximo de la caché de teselas de los mapas, en MB (Opciones > Mapa; 2 GB,
# decidido por el autor el 13/11/2026)
SETTING_MAP_CACHE_MB = "map_cache_mb"

# Tira de fotos debajo del mapa (se muestra u oculta con su botón de la barra inferior o
# con F9): {"height": px lógicos, común; "visible_by_module": {módulo: bool}, si se ve en
# cada módulo; "visible": bool, la de partida de los módulos que no tienen la suya (de
# antes del 15/11/2026, cuando era una para todos; los que empiezan con la tira oculta,
# como Tracks, no la usan)}
SETTING_MAP_FILMSTRIP = "map_filmstrip"

# Banda del perfil de elevación bajo el mapa de Tracks (botón de la barra inferior o F10):
# {"visible": bool, "height": px lógicos}
SETTING_MAP_PROFILE = "map_profile"

# Colores de los tracks en el mapa (Opciones > Tracks): {"active": "#rrggbb", el track
# elegido; "track": "#rrggbb", los demás}. Lo que falte (o no valga), el del tema
SETTING_MAP_TRACK_COLORS = "map_track_colors"

# Cómo se ve la pendiente en el perfil de elevación (botón derecho sobre el perfil u
# Opciones > Tracks): "area", "line" u "off" ('profile_style.SlopeMode')
SETTING_PROFILE_SLOPE_MODE = "profile_slope_mode"

# Si, al recorrer el perfil de elevación con el ratón, sale en el mapa el texto del punto
# de interés (waypoint) por el que pasa el punto ámbar (Opciones > Tracks): bool
SETTING_PROFILE_WAYPOINT_TIPS = "profile_waypoint_tips"

# La etiqueta preferida de los MP3 (Opciones > Música; docs/MOD_MUSICA.md §5): la versión de
# su ID3v2 (3 o 4) y si incluye ID3v1 (bool). Se usa al crear una etiqueta donde falta y
# como destino de «Reescribir etiquetas» (MUS 8.4). Lo que no valga, la de partida
# ('core/audio/tag_set.mp3_tags_from_settings')
SETTING_AUDIO_ID3_VERSION = "audio_id3_version"
SETTING_AUDIO_INCLUDE_ID3V1 = "audio_include_id3v1"

# Las últimas búsquedas de la caja del mapa (GEN 8.4), cada una con su lugar: lista de
# {query, name, label, latitude, longitude, bounds} ('core/maps/geocoding.history_to_settings').
# Una para toda la aplicación; como mucho 10, la más reciente primero
SETTING_MAP_SEARCH_HISTORY = "map_search_history"

# Dirección del servicio de búsqueda de lugares (Nominatim o uno compatible, p. ej. propio).
# Sin opción en la interfaz: está aquí para poder cambiar de servicio sin actualizar el
# programa, como piden las condiciones de Nominatim. None (o una que no valga) = Nominatim
SETTING_GEOCODING_URL = "geocoding_url"

# Orden, visibilidad y plegado de las secciones de las dos barras laterales, por modo:
# {"version": 1, "modes": {"image": {"left": [{"id", "visible", "expanded"}...], "right": [...]}}}
# (ver 'ui_helpers/layout/section_layout.py'). Común a todos los catálogos. None = la
# colocación de partida del registro ('ui_helpers/layout/section_registry.py')
SETTING_SECTION_LAYOUT = "section_layout"
