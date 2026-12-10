"""Catálogo de CAMPOS que se pueden usar en las reglas de las colecciones inteligentes.

Este módulo NO depende de Qt ni de la base de datos: es una lista declarativa. El motor
('smart_rules.py') la usa para validar las reglas y traducirlas a SQL, y el editor
('ui_helpers/dialogs/smart_collection_dialog.py') para construir sus menús y sus campos de
valor. Ninguno de los dos tiene campos escritos a mano: AÑADIR UN CAMPO ES AÑADIR UNA
LÍNEA AQUÍ.

Organización (lo que ve el usuario en el menú "campo" del editor):

    Estándar ▸        común a todos los archivos
        Archivo         Nombre de archivo, Extensión, Tipo de archivo, Carpeta...
        Fechas          Fecha de captura, Fecha de importación
        Clasificación   Valoración, Marca, Etiqueta de color, Selección rápida
        Descripción     Título, Descripción, Autor, Copyright
        Ubicación       Ciudad, Región, País, Lugar, Coordenadas GPS
        Palabras clave  Palabra clave (cualquier tipo de archivo)
    Imagen ▸          solo fotos (cámara, objetivo, ISO...)
    Vídeo ▸           solo vídeos (de las dos bibliotecas; los apartados del inspector)
        Ficha           Título, Tipo de vídeo, Año, Versión (los de la obra; VID 3.3b),
                        Tiene ficha (VID 5.1a)
        Formato         Resolución, Códec, Contenedor, Profundidad de color, HDR...
        Pistas          Códec del audio, Idioma del audio, Idioma de los subtítulos
    Audio ▸           solo canciones
        Etiquetas       Artista, Álbum, Año, Pista, Disco, Género, Artista del álbum...
        Formato         Formato, Tasa de bits, Frecuencia de muestreo, Canales...
        Carátula        Tiene carátula, Lado menor de la carátula
    Libros ▸          (previsto)
    Tracks GPS ▸      distancia, desnivel, actividad...

Los grupos sin campos no se muestran. Un grupo de un tipo de medio ('media_types') hace
que sus reglas solo coincidan con archivos de ese tipo: p. ej. "ISO no es 100" no
incluye los vídeos (que no tienen ISO).

Cómo añadir un campo:
    1. Una línea 'SmartField(...)' en '_FIELD_LIST' con:
         key      clave ESTABLE (se guarda en la base de datos; no cambiarla nunca)
         label    texto para el usuario
         group / section   dónde aparece en el menú
         kind     tipo de valor (KIND_*): decide los operadores y el editor del valor
         column   expresión SQL sobre 'media_items' (alias 'm'). Para las tablas de
                  detalles, '_detail("photo_details", "iso")' (subconsulta por media_id)
       y, según el tipo: 'choices' (KIND_ENUM), 'unit' / 'scale' / 'decimals'
       (KIND_NUMBER), 'clock' (KIND_DATE). Con 'browse=True' se ofrece además como
       columna en «Metadatos» de la barra de filtros (solo campos con pocos valores y
       muy repetidos: no el nombre de archivo ni un tamaño). Los años, con
       'group_digits=False' («2016» y no «2.016» en el editor) y 'browse_descending=True'
       (en la columna, del más reciente al más antiguo). Un campo con VARIOS valores por
       archivo (las pistas de un vídeo), con 'multi=True' y, en 'column', la consulta que
       da sus valores (ver 'SmartField').
    2. Nada más: el motor, el editor y la descripción de la regla lo toman de aquí.
Cómo añadir un grupo (p. ej. libros, cuando exista su tabla de detalles): una línea en
'GROUPS' con sus 'media_types'; sus campos, con 'group=' su clave.

1.11.0 «Tiene ficha» ('video_has_record', en «Vídeo» > «Ficha»; VID 5.1a): la obra se ha
       identificado en internet o se ha editado a mano algún campo de su ficha, sin
       contar el tipo (acordado con el autor el 10/12/2026). También columna de
       «Metadatos»; la usa la fila «Sin ficha» de la barra de Vídeo.
1.10.0 Los campos de VARIOS valores por archivo ('SmartField.multi'; VID 3.3c): «Pistas»
       de «Vídeo», «Códec del audio» (el primero, lo pidió el autor), «Idioma del audio»
       e «Idioma de los subtítulos», también columnas de «Metadatos». Un vídeo cuenta en
       cada uno de sus valores, como con las palabras clave; una pista sin idioma, «Sin
       idioma definido» ('und').
1.9.0 Grupo «Vídeo» (VID 3.3b; acordado con el autor el 09/12/2026, docs/MOD_VIDEO.md V33):
      «Ficha», los de la obra («Título», el de la tarjeta; «Tipo de vídeo», «Año» y
      «Versión»), y «Formato», los del archivo («Resolución», por las clases de
      'core/video/resolution.py'; «Códec», «Contenedor», «Profundidad de color», «HDR»,
      «Tasa de bits» y «Duración»). Todos menos el título, la tasa y la duración, también
      columnas de «Metadatos».
1.8.0 Grupo «Audio» completo (MUS 2.3; acordado con el autor el 26/11/2026): «Artista»,
      «Año» (un número, no la fecha: en las canciones solo hay año), «Pista», «Disco»,
      «Género», «Compositor», «Formato», «Tasa de bits», «Frecuencia de muestreo»,
      «Canales», «Tipo de etiqueta», «Tiene carátula» y «Lado menor de la carátula»; los
      de pocos valores y «Álbum» y «Artista del álbum», también columnas de «Metadatos».
      'SmartField.group_digits' y 'browse_descending' (los años). «Título» y «Comentario»
      no se repiten: son «Título» y «Descripción» de Estándar.
1.7.0 Grupo «Audio»: «Álbum» y «Artista del álbum» (este, con el artista de respaldo si la
      canción no lo tiene, como foobar2000; decidido por el autor el 26/11/2026). Los usan
      las secciones «Artistas» y «Años» de la barra de Música (MUS 4.1).
1.6.0 «Actividad» ('track_activity') pasa a ser una lista ('KIND_ENUM') con las actividades
      de 'core/tracks/activities.py' (antes, un texto).
1.5.1 «Lugar» (antes «Ubicación secundaria»): el mismo nombre que en el inspector
      (decidido por el autor el 09/11/2026; la clave 'sublocation' no cambia).
1.5.0 'SmartField.browse' y 'browse_fields()': los 29 campos que se ofrecen como columnas
      en «Metadatos» de la barra de filtros (paso A.3, «Metadatos»).
1.4.0 Campo «Selección rápida» (sí / no; 'media_items.in_quick_selection'): lo usa la
      fila «Atributos» de la barra de filtros y también el editor (paso A.3).
1.3.0 «empieza con» y «termina con» (antes «empieza por» y «termina en»; mismos textos que
      la barra de filtros) y «termina con» también en «Palabra clave» (paso A.3).
1.2.0 Campo «Palabra clave» (KIND_KEYWORD): «es» con o sin sus hijas, «contiene»...
1.1.1 Las opciones del campo «Biblioteca» usan los nombres de 'LIBRARY_NAMES'.
1.1.0 Campo «Biblioteca» ('media_items.library'; «está vacío» = sin clasificar).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.smart_fields
"""

__version__ = "1.11.0"
# ruff: noqa: RUF022
__all__ = [
    "KIND_BOOL",
    "KIND_DATE",
    "KIND_ENUM",
    "KIND_KEYWORD",
    "KIND_NUMBER",
    "KIND_RATING",
    "KIND_TEXT",
    "UNDEFINED_LANGUAGE",
    "FIELDS",
    "GROUPS",
    "OPERATORS",
    "OPERATORS_BY_KIND",
    "FieldGroup",
    "Operator",
    "SmartField",
    "browse_fields",
    "fields_in_group",
    "visible_groups",
]

# Librerías estándar
from dataclasses import dataclass
from typing import Any

# Módulos del proyecto
from core.audio.codecs import CODEC_NAMES
from core.catalog.libraries import LIBRARY_NAMES, Library
from core.catalog.media_types import MediaType
from core.catalog.video_works import EDITED_KIND
from core.tracks.activities import ACTIVITIES
from core.video.codecs import AUDIO_CODEC_NAMES, CONTAINER_NAMES, VIDEO_CODEC_NAMES
from core.video.kinds import KINDS
from core.video.languages import LANGUAGE_NAMES
from core.video.resolution import RESOLUTION_CLASSES

# -----------------------------------------------------------------------------
# Tipos de valor (cada uno tiene sus operadores y su editor en la interfaz)
# -----------------------------------------------------------------------------

KIND_TEXT = "text"  # texto: contiene, empieza con... (sin distinguir mayúsculas ni acentos)
KIND_NUMBER = "number"  # número (entero o decimal), con unidad opcional
KIND_DATE = "date"  # fecha (las columnas guardan 'YYYY-MM-DD HH:MM:SS')
KIND_ENUM = "enum"  # uno de una lista cerrada de valores ('choices')
KIND_RATING = "rating"  # valoración de 0 a 5 estrellas
KIND_BOOL = "bool"  # sí / no
# Palabra clave: el valor es un NOMBRE de palabra; se busca en las tablas 'keywords' y
# 'media_keywords' (no en una columna). Su SQL está en 'smart_rules._keyword_condition'
KIND_KEYWORD = "keyword"


@dataclass(frozen=True, slots=True)
class Operator:
    """Un operador de las reglas.

    Attributes:
        key: Clave estable (se guarda en la base de datos).
        label: Texto para el usuario ("contiene", "es mayor que"...).
        arity: Valores que necesita: 0 (p. ej. "está vacío"), 1 o 2 ("está entre").
    """

    key: str
    label: str
    arity: int = 1


# Todos los operadores. El SQL de cada uno está en 'smart_rules.py'
OPERATORS: dict[str, Operator] = {
    op.key: op
    for op in (
        Operator("eq", "es"),
        Operator("ne", "no es"),
        Operator("contains", "contiene"),
        Operator("not_contains", "no contiene"),
        Operator("starts_with", "empieza con"),
        Operator("ends_with", "termina con"),
        Operator("gt", "es mayor que"),
        Operator("gte", "es mayor o igual que"),
        Operator("lt", "es menor que"),
        Operator("lte", "es menor o igual que"),
        Operator("between", "está entre", 2),
        Operator("on", "es el día"),
        Operator("before", "es anterior a"),
        Operator("after", "es posterior a"),
        Operator("in_last", "en los últimos (días)"),
        Operator("is_true", "sí", 0),
        Operator("is_false", "no", 0),
        Operator("is_set", "tiene valor", 0),
        Operator("is_not_set", "está vacío", 0),
        # Palabras clave: «Coche» con sus hijas = las fotos de cualquier modelo de coche,
        # aunque no lleven «Coche» asignada (decidido el 03/11/2026)
        Operator("kw_is", "es (con sus hijas)"),
        Operator("kw_is_only", "es (sin sus hijas)"),
        Operator("kw_is_not", "no es (ni sus hijas)"),
    )
}

# Operadores de cada tipo, en el orden en que aparecen en el editor
OPERATORS_BY_KIND: dict[str, tuple[str, ...]] = {
    KIND_TEXT: ("contains", "not_contains", "eq", "ne", "starts_with", "ends_with", "is_set", "is_not_set"),
    KIND_NUMBER: ("eq", "ne", "gt", "gte", "lt", "lte", "between", "is_set", "is_not_set"),
    KIND_DATE: ("on", "before", "after", "between", "in_last", "is_set", "is_not_set"),
    KIND_ENUM: ("eq", "ne"),
    KIND_RATING: ("eq", "ne", "gt", "gte", "lt", "lte"),
    KIND_BOOL: ("is_true", "is_false"),
    # "contiene", "no contiene", "empieza con" y "termina con" también miran las hijas:
    # «contiene coche» incluye las fotos con solo «Toyota Corolla» (dentro de «Coche»)
    KIND_KEYWORD: (
        "kw_is", "kw_is_only", "kw_is_not", "contains", "not_contains", "starts_with",
        "ends_with", "is_set", "is_not_set",
    ),
}


# -----------------------------------------------------------------------------
# Grupos y campos
# -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class FieldGroup:
    """Un grupo de campos (un submenú del editor).

    Attributes:
        key: Clave del grupo.
        label: Texto del submenú.
        media_types: Tipos de medio a los que se aplican sus campos (vacío = a todos).
    """

    key: str
    label: str
    media_types: tuple[str, ...] = ()


# Grupos, en el orden del menú. Los que no tienen campos (aún) no se muestran
GROUPS: tuple[FieldGroup, ...] = (
    FieldGroup("standard", "Estándar"),
    FieldGroup("image", "Imagen", (MediaType.PHOTO.value,)),
    FieldGroup("video", "Vídeo", (MediaType.VIDEO.value,)),
    FieldGroup("audio", "Audio", (MediaType.AUDIO.value,)),
    FieldGroup("ebook", "Libros electrónicos", (MediaType.EBOOK.value,)),
    FieldGroup("track", "Tracks GPS", (MediaType.TRACK.value,)),
)
_GROUPS_BY_KEY = {group.key: group for group in GROUPS}


@dataclass(frozen=True, slots=True)
class SmartField:
    """Un campo que se puede usar en una regla.

    Attributes:
        key: Clave estable (se guarda en 'collections.rules_json'; no cambiarla nunca).
        label: Texto para el usuario.
        group: Clave del grupo (ver 'GROUPS').
        section: Subtítulo dentro del grupo ("Archivo", "Fechas"...).
        kind: Tipo de valor (KIND_*).
        column: Expresión SQL sobre 'media_items' (alias 'm'). Sale SIEMPRE de esta lista
            cerrada: nunca de un texto que venga de fuera. Con 'multi', una consulta que
            da una fila por valor, con las columnas 'media_id' y 'value' (sin NULL).
        choices: KIND_ENUM: (valor, texto) de cada opción, en orden.
        unit: KIND_NUMBER: unidad que ve el usuario ("km", "MB", "mm"...).
        scale: KIND_NUMBER: cuántas unidades de la BD hay en una unidad del usuario (p. ej.
            1000 si la BD guarda metros y el usuario escribe kilómetros). Las reglas
            guardan el valor en unidades de la BD.
        decimals: KIND_NUMBER: decimales que se muestran en el editor.
        clock: KIND_DATE: 'local' (hora local, como 'content_created_at') o 'utc' (como
            'added_at'); decide qué es "hoy" en "en los últimos N días".
        operators: Operadores admitidos (vacío = los de su tipo, 'OPERATORS_BY_KIND').
        browse: Se ofrece como columna en «Metadatos» de la barra de filtros (lista de
            sus valores con recuentos; ver 'grid_filter.metadata_rule').
        group_digits: KIND_NUMBER: el editor separa los miles («1.024 px»); no en los años.
        browse_descending: KIND_NUMBER: en la columna de «Metadatos», de mayor a menor (los
            años, del más reciente, como «Fecha de captura»).
        multi: El archivo puede tener VARIOS valores (las pistas de un vídeo; después, sus
            géneros y sus personas): solo KIND_ENUM, con «es», «no es», «tiene valor» y
            «está vacío». «es X» = alguno de sus valores es X; «no es X», ninguno; «está
            vacío», sin ninguno. Las reglas ('smart_rules') y los recuentos de «Metadatos»
            ('metadata_values', un archivo en cada uno de sus valores) van por 'column',
            como con las palabras clave.
    """

    key: str
    label: str
    group: str
    section: str
    kind: str
    column: str
    choices: tuple[tuple[Any, str], ...] = ()
    unit: str = ""
    scale: float = 1.0
    decimals: int = 0
    clock: str = "local"
    operators: tuple[str, ...] = ()
    browse: bool = False
    group_digits: bool = True
    browse_descending: bool = False
    multi: bool = False

    @property
    def allowed_operators(self) -> tuple[str, ...]:
        """Operadores que admite el campo, en el orden del editor."""
        return self.operators or OPERATORS_BY_KIND[self.kind]

    @property
    def media_types(self) -> tuple[str, ...]:
        """Tipos de medio a los que se aplica (los de su grupo; vacío = todos)."""
        return _GROUPS_BY_KEY[self.group].media_types

    def choice_label(self, value: Any) -> str:
        """Texto de una opción de KIND_ENUM (o el propio valor si no está en la lista)."""
        for choice_value, text in self.choices:
            if choice_value == value:
                return text
        return str(value)


def _detail(table: str, column: str) -> str:
    """Columna de una tabla de detalles (1:1 con 'media_items' por 'media_id').

    Se usa una subconsulta para que las reglas no necesiten JOIN: así la condición vale
    tal cual en la cuadrícula y en los contadores. Va por la clave primaria: es rápida.
    """
    return f"(SELECT d.{column} FROM {table} AS d WHERE d.media_id = m.id)"


def _work(column: str) -> str:
    """Columna de la obra de un vídeo ('video_works', por 'video_details.work_id'); NULL sin
    obra. Como en el orden de Vídeo ('grid_orders._WORK_JOIN')."""
    return (
        f"(SELECT w.{column} FROM video_details AS d JOIN video_works AS w ON w.id = d.work_id "
        "WHERE d.media_id = m.id)"
    )


def _track_values(kind: str, value: str) -> str:
    """Los valores de las pistas de un tipo ('audio' o 'subtitle') de cada vídeo, para un
    campo 'multi': una fila (media_id, value) por pista, sin las que no tienen el dato."""
    return (
        f"SELECT t.media_id AS media_id, {value} AS value FROM video_tracks AS t "
        f"WHERE t.kind = '{kind}' AND ({value}) IS NOT NULL"
    )


def _resolution_sql() -> str:
    """La clase de resolución ('uhd', 'fhd', 'hd' o 'sd'), con los límites de
    'core/video/resolution.py' (la tabla de la insignia del inspector): la primera clase a la
    que llega el ancho o el alto; sin el tamaño entero, NULL ('resolution_class' da None)."""
    *larger, smallest = RESOLUTION_CLASSES
    whens = " ".join(
        f"WHEN m.width >= {item.min_width} OR m.height >= {item.min_height} THEN '{item.key}'"
        for item in larger
    )
    return (
        "(CASE WHEN m.width > 0 AND m.height > 0 THEN "
        f"(CASE {whens} ELSE '{smallest.key}' END) END)"
    )


# Opciones de los campos de tipo lista
_ACTIVITY_CHOICES = tuple((activity.key, activity.label) for activity in ACTIVITIES)
_MEDIA_TYPE_CHOICES = (
    (MediaType.PHOTO.value, "Foto"),
    (MediaType.VIDEO.value, "Vídeo"),
    (MediaType.AUDIO.value, "Audio"),
    (MediaType.EBOOK.value, "Libro electrónico"),
    (MediaType.TRACK.value, "Track GPS"),
)
# Bibliotecas (core/catalog/libraries.py): qué módulo gestiona cada elemento
_LIBRARY_CHOICES = tuple((library.value, LIBRARY_NAMES[library]) for library in Library)
_FLAG_CHOICES = ((1, "Marcada"), (0, "Sin marca"), (-1, "Rechazada"))
# Mismo orden que 'color_labels.COLOR_LABELS' (la BD guarda el nombre en inglés)
_COLOR_CHOICES = (
    ("red", "Rojo"),
    ("yellow", "Amarillo"),
    ("green", "Verde"),
    ("blue", "Azul"),
    ("purple", "Púrpura"),
)
# Formatos de las canciones ('audio_details.codec'), con los nombres del inspector
_CODEC_CHOICES = tuple(CODEC_NAMES.items())
_ORIENTATION_CHOICES = (("h", "Horizontal"), ("v", "Vertical"), ("s", "Cuadrada"))
_ORIENTATION_SQL = (
    "(CASE WHEN m.width > m.height THEN 'h' WHEN m.width < m.height THEN 'v' "
    "WHEN m.width = m.height THEN 's' END)"
)

_MB = 1024 * 1024  # bytes en un MB (como el Explorador de Windows)

# Vídeo: los tipos de obra, las clases de resolución (4K, FHD, HD, SD), los códecs y los
# contenedores, con los nombres del inspector y en su orden
_VIDEO_KIND_CHOICES = tuple((kind.key, kind.label) for kind in KINDS)
_RESOLUTION_CHOICES = tuple((item.key, item.label) for item in RESOLUTION_CLASSES)
_VIDEO_CODEC_CHOICES = tuple(VIDEO_CODEC_NAMES.items())
_CONTAINER_CHOICES = tuple(CONTAINER_NAMES.items())
# HDR: 'video_details.hdr' dice cuál («HDR10», «Dolby Vision; HDR10+; HDR10»); vacío, SDR
_HDR_SQL = f"(COALESCE({_detail('video_details', 'hdr')}, '') <> '')"
# Tiene ficha: su obra se ha identificado en internet ('provider') o tiene algún campo de la
# ficha editado a mano ('edited_mask'), sin contar el tipo: elegirlo con el menú no es hacerle
# la ficha (el autor, 10/12/2026). Sin obra, NULL («no», para la regla). Qué edición cuenta
# como ficha se revisará al poder editarla (VID 6.2)
_HAS_RECORD_SQL = (
    f"(SELECT w.provider IS NOT NULL OR (w.edited_mask & ~{EDITED_KIND}) <> 0 "
    "FROM video_details AS d JOIN video_works AS w ON w.id = d.work_id WHERE d.media_id = m.id)"
)
# Las listas que admiten «está vacío» (sin el dato)
_ENUM_OPERATORS = ("eq", "ne", "is_set", "is_not_set")
# Las pistas (VID 3.3c): los idiomas, con su nombre en español (un código que no esté en la
# lista, p. ej. 'ast', no sale en la columna ni se puede elegir: para eso, añadirlo a
# 'LANGUAGE_NAMES'); una pista que no lo dice, «Sin idioma definido», con el código de ISO
# 639-2 para «indeterminado» ('und'), que el lector nunca guarda (lo guarda como NULL)
UNDEFINED_LANGUAGE = "und"
_LANGUAGE_CHOICES = (*LANGUAGE_NAMES.items(), (UNDEFINED_LANGUAGE, "Sin idioma definido"))
# Los códecs de audio, por su nombre básico (sin la variante: «TrueHD», no «TrueHD Atmos»);
# los PCM, juntos ('pcm_s16le', 'pcm_s24le'...), como en el inspector
_AUDIO_CODEC_CHOICES = (*AUDIO_CODEC_NAMES.items(), ("pcm", "PCM"))
_TRACK_LANGUAGE_SQL = f"COALESCE(t.language, '{UNDEFINED_LANGUAGE}')"
_TRACK_CODEC_SQL = "CASE WHEN substr(t.codec, 1, 4) = 'pcm_' THEN 'pcm' ELSE t.codec END"

# El año de una canción: solo el año de su fecha (casi nunca tiene más; docs/MOD_MUSICA.md §3.1)
_YEAR_SQL = "CAST(substr(m.content_created_at, 1, 4) AS INTEGER)"
# El lado menor de la carátula: «es menor que 500 px» es que no llega a 500 × 500
_COVER_SIDE_SQL = (
    "(SELECT MIN(d.cover_width, d.cover_height) FROM audio_details AS d WHERE d.media_id = m.id)"
)

# Lista de campos, en el orden en que aparecen en el menú (dentro de su grupo y sección)
# fmt: off
_FIELD_LIST: tuple[SmartField, ...] = (
    # --- Estándar ---------------------------------------------------------------------
    SmartField("file_name", "Nombre de archivo", "standard", "Archivo", KIND_TEXT, "m.file_name"),
    SmartField("file_extension", "Extensión", "standard", "Archivo", KIND_TEXT, "m.file_extension",
               browse=True),
    SmartField("media_type", "Tipo de archivo", "standard", "Archivo", KIND_ENUM, "m.media_type",
               choices=_MEDIA_TYPE_CHOICES, browse=True),
    # «está vacío» = sin clasificar (p. ej. vídeos de carpetas automáticas)
    SmartField("library", "Biblioteca", "standard", "Archivo", KIND_ENUM, "m.library",
               choices=_LIBRARY_CHOICES, operators=("eq", "ne", "is_set", "is_not_set"),
               browse=True),
    SmartField("folder", "Carpeta (ruta)", "standard", "Archivo", KIND_TEXT, "m.relative_path",
               operators=("contains", "not_contains", "starts_with")),
    SmartField("file_size", "Tamaño", "standard", "Archivo", KIND_NUMBER, "m.file_size",
               unit="MB", scale=_MB, decimals=1,
               operators=("gt", "gte", "lt", "lte", "between")),
    SmartField("is_missing", "Archivo ausente", "standard", "Archivo", KIND_BOOL, "m.is_missing",
               browse=True),

    SmartField("captured_at", "Fecha de captura", "standard", "Fechas", KIND_DATE,
               "m.content_created_at", clock="local", browse=True),
    SmartField("added_at", "Fecha de importación", "standard", "Fechas", KIND_DATE,
               "m.added_at", clock="utc",
               operators=("on", "before", "after", "between", "in_last"), browse=True),

    SmartField("rating", "Valoración", "standard", "Clasificación", KIND_RATING, "m.rating",
               browse=True),
    SmartField("flag", "Marca", "standard", "Clasificación", KIND_ENUM, "m.flag",
               choices=_FLAG_CHOICES, browse=True),
    SmartField("color_label", "Etiqueta de color", "standard", "Clasificación", KIND_ENUM,
               "m.color_label", choices=_COLOR_CHOICES,
               operators=("eq", "ne", "is_set", "is_not_set"), browse=True),
    # Solo vive en el catálogo (el círculo de la tarjeta): no se escribe en los archivos
    SmartField("in_quick_selection", "Selección rápida", "standard", "Clasificación", KIND_BOOL,
               "m.in_quick_selection", browse=True),

    SmartField("title", "Título", "standard", "Descripción", KIND_TEXT, "m.title"),
    SmartField("description", "Descripción", "standard", "Descripción", KIND_TEXT, "m.description"),
    SmartField("creator", "Autor", "standard", "Descripción", KIND_TEXT, "m.creator",
               browse=True),
    SmartField("copyright", "Copyright", "standard", "Descripción", KIND_TEXT, "m.copyright",
               browse=True),

    SmartField("city", "Ciudad", "standard", "Ubicación", KIND_TEXT, "m.city", browse=True),
    SmartField("region", "Región o provincia", "standard", "Ubicación", KIND_TEXT, "m.region",
               browse=True),
    SmartField("country", "País", "standard", "Ubicación", KIND_TEXT, "m.country", browse=True),
    SmartField("sublocation", "Lugar", "standard", "Ubicación", KIND_TEXT,
               "m.sublocation", browse=True),
    SmartField("has_gps", "Tiene coordenadas GPS", "standard", "Ubicación", KIND_BOOL,
               "(m.latitude IS NOT NULL AND m.longitude IS NOT NULL)", browse=True),
    # Palabras clave (cualquier tipo de archivo): 'column' no se usa (ver KIND_KEYWORD)
    SmartField("keyword", "Palabra clave", "standard", "Palabras clave", KIND_KEYWORD, "m.id",
               browse=True),

    # --- Imagen (solo fotos) ------------------------------------------------------------
    SmartField("camera_make", "Marca de la cámara", "image", "Cámara", KIND_TEXT,
               _detail("photo_details", "camera_make"), browse=True),
    SmartField("camera_model", "Modelo de la cámara", "image", "Cámara", KIND_TEXT,
               _detail("photo_details", "camera_model"), browse=True),
    SmartField("lens_model", "Objetivo", "image", "Cámara", KIND_TEXT,
               _detail("photo_details", "lens_model"), browse=True),
    SmartField("iso", "ISO", "image", "Exposición", KIND_NUMBER, _detail("photo_details", "iso"),
               browse=True),
    SmartField("f_number", "Apertura (f/)", "image", "Exposición", KIND_NUMBER,
               _detail("photo_details", "f_number"), decimals=1, browse=True),
    SmartField("focal_length", "Distancia focal", "image", "Exposición", KIND_NUMBER,
               _detail("photo_details", "focal_length_mm"), unit="mm", browse=True),
    SmartField("exposure_time", "Tiempo de exposición", "image", "Exposición", KIND_NUMBER,
               _detail("photo_details", "exposure_time_s"), unit="s", decimals=4, browse=True),
    SmartField("flash_fired", "Flash disparado", "image", "Exposición", KIND_BOOL,
               _detail("photo_details", "flash_fired"), browse=True),
    SmartField("orientation", "Orientación", "image", "Imagen", KIND_ENUM, _ORIENTATION_SQL,
               choices=_ORIENTATION_CHOICES, browse=True),
    SmartField("width", "Ancho", "image", "Imagen", KIND_NUMBER, "m.width", unit="px"),
    SmartField("height", "Alto", "image", "Imagen", KIND_NUMBER, "m.height", unit="px"),

    # --- Vídeo (VID 3.3), con los apartados del inspector ---------------------------------
    # La ficha: lo de la obra. El título, el de la tarjeta (sin obra, el del archivo; el
    # «Título» de Estándar es siempre el del archivo)
    SmartField("video_title", "Título", "video", "Ficha", KIND_TEXT,
               f"COALESCE({_work('title')}, m.title)"),
    SmartField("video_kind", "Tipo de vídeo", "video", "Ficha", KIND_ENUM, _work("kind"),
               choices=_VIDEO_KIND_CHOICES, operators=_ENUM_OPERATORS, browse=True),
    SmartField("video_year", "Año", "video", "Ficha", KIND_NUMBER, _work("year"),
               browse=True, group_digits=False, browse_descending=True),
    SmartField("video_edition", "Versión", "video", "Ficha", KIND_TEXT,
               _detail("video_details", "edition"), browse=True),
    SmartField("video_has_record", "Tiene ficha", "video", "Ficha", KIND_BOOL, _HAS_RECORD_SQL,
               browse=True),

    # El formato: lo del archivo (los datos de ffprobe; el tamaño, del extractor)
    SmartField("video_resolution", "Resolución", "video", "Formato", KIND_ENUM,
               _resolution_sql(), choices=_RESOLUTION_CHOICES, operators=_ENUM_OPERATORS,
               browse=True),
    SmartField("video_codec", "Códec", "video", "Formato", KIND_ENUM,
               _detail("video_details", "video_codec"), choices=_VIDEO_CODEC_CHOICES,
               operators=_ENUM_OPERATORS, browse=True),
    SmartField("video_container", "Contenedor", "video", "Formato", KIND_ENUM,
               _detail("video_details", "container"), choices=_CONTAINER_CHOICES,
               operators=_ENUM_OPERATORS, browse=True),
    SmartField("video_bit_depth", "Profundidad de color", "video", "Formato", KIND_NUMBER,
               _detail("video_details", "bit_depth"), unit="bits", browse=True),
    SmartField("video_hdr", "HDR", "video", "Formato", KIND_BOOL, _HDR_SQL, browse=True),
    # No son columnas: casi un valor por vídeo. La duración, en minutos y sin «es» (se guarda
    # en segundos, con decimales: «es 120 min» no encontraría casi nada)
    SmartField("video_bitrate", "Tasa de bits", "video", "Formato", KIND_NUMBER,
               _detail("video_details", "video_bitrate"), unit="kbps", scale=1000),
    SmartField("video_duration", "Duración", "video", "Formato", KIND_NUMBER, "m.duration",
               unit="min", scale=60, operators=("gt", "gte", "lt", "lte", "between")),

    # Las pistas (VID 3.3c): un vídeo cuenta en cada uno de sus valores. «Idioma del audio es
    # Inglés» = alguna pista en inglés; «está vacío» = sin pistas de ese tipo («Ninguno»)
    SmartField("video_audio_codec", "Códec del audio", "video", "Pistas", KIND_ENUM,
               _track_values("audio", _TRACK_CODEC_SQL), choices=_AUDIO_CODEC_CHOICES,
               operators=_ENUM_OPERATORS, browse=True, multi=True),
    SmartField("video_audio_language", "Idioma del audio", "video", "Pistas", KIND_ENUM,
               _track_values("audio", _TRACK_LANGUAGE_SQL), choices=_LANGUAGE_CHOICES,
               operators=_ENUM_OPERATORS, browse=True, multi=True),
    SmartField("video_subtitle_language", "Idioma de los subtítulos", "video", "Pistas",
               KIND_ENUM, _track_values("subtitle", _TRACK_LANGUAGE_SQL),
               choices=_LANGUAGE_CHOICES, operators=_ENUM_OPERATORS, browse=True, multi=True),

    # --- Audio (solo canciones), en el orden de la sección «Audio» del inspector ----------
    # «Título» y «Comentario» no se repiten: son «Título» y «Descripción» de Estándar.
    # El artista es el «Autor» de Estándar, con su nombre de música y solo en las canciones
    SmartField("audio_artist", "Artista", "audio", "Etiquetas", KIND_TEXT, "m.creator",
               browse=True),
    SmartField("audio_album", "Álbum", "audio", "Etiquetas", KIND_TEXT,
               _detail("audio_details", "album"), browse=True),
    # Un número y no la fecha: «Año está entre 1980 y 1989»; en la columna, la lista de años
    # (no año ▸ enero ▸ 1, que es como se guarda una canción con solo el año)
    SmartField("audio_year", "Año", "audio", "Etiquetas", KIND_NUMBER, _YEAR_SQL,
               browse=True, group_digits=False, browse_descending=True),
    SmartField("audio_track", "Pista", "audio", "Etiquetas", KIND_NUMBER,
               _detail("audio_details", "track_number")),
    SmartField("audio_disc", "Disco", "audio", "Etiquetas", KIND_NUMBER,
               _detail("audio_details", "disc_number")),
    SmartField("audio_genre", "Género", "audio", "Etiquetas", KIND_TEXT,
               _detail("audio_details", "genre"), browse=True),
    # El artista del álbum o, si la canción no lo tiene, su artista (como el campo del mismo
    # nombre de foobar2000): así agrupa sus álbumes la sección «Artistas» de la barra, y así
    # «Artista del álbum es Estopa» encuentra también los discos sin esa etiqueta
    SmartField("audio_album_artist", "Artista del álbum", "audio", "Etiquetas", KIND_TEXT,
               f"COALESCE(NULLIF({_detail('audio_details', 'album_artist')}, ''), m.creator)",
               browse=True),
    SmartField("audio_composer", "Compositor", "audio", "Etiquetas", KIND_TEXT,
               _detail("audio_details", "composer"), browse=True),

    SmartField("audio_codec", "Formato", "audio", "Formato", KIND_ENUM,
               _detail("audio_details", "codec"), choices=_CODEC_CHOICES,
               operators=("eq", "ne", "is_set", "is_not_set"), browse=True),
    # No es columna: con los VBR hay casi un valor por canción (215 en el catálogo del autor);
    # para ver la mejor o la peor, el orden «Tasa de bits» de Música
    SmartField("audio_bitrate", "Tasa de bits", "audio", "Formato", KIND_NUMBER,
               _detail("audio_details", "bitrate"), unit="kbps", scale=1000),
    SmartField("audio_sample_rate", "Frecuencia de muestreo", "audio", "Formato", KIND_NUMBER,
               _detail("audio_details", "sample_rate"), unit="kHz", scale=1000, decimals=1,
               browse=True),
    SmartField("audio_channels", "Canales", "audio", "Formato", KIND_NUMBER,
               _detail("audio_details", "channels"), browse=True),
    SmartField("audio_tag_type", "Tipo de etiqueta", "audio", "Formato", KIND_TEXT,
               _detail("audio_details", "tag_type"), browse=True),

    SmartField("audio_has_cover", "Tiene carátula", "audio", "Carátula", KIND_BOOL,
               f"({_detail('audio_details', 'picture_count')} > 0)", browse=True),
    SmartField("audio_cover_side", "Lado menor de la carátula", "audio", "Carátula",
               KIND_NUMBER, _COVER_SIDE_SQL, unit="px"),

    # --- Tracks GPS -----------------------------------------------------------------------
    SmartField("track_distance", "Distancia", "track", "Recorrido", KIND_NUMBER,
               _detail("track_details", "distance_m"), unit="km", scale=1000, decimals=1),
    SmartField("track_gain", "Desnivel positivo", "track", "Recorrido", KIND_NUMBER,
               _detail("track_details", "elevation_gain_m"), unit="m"),
    SmartField("track_loss", "Desnivel negativo", "track", "Recorrido", KIND_NUMBER,
               _detail("track_details", "elevation_loss_m"), unit="m"),
    SmartField("track_max_elevation", "Altitud máxima", "track", "Recorrido", KIND_NUMBER,
               _detail("track_details", "elevation_max_m"), unit="m"),
    # Una lista: las de 'core/tracks/activities.py' (el catálogo guarda su clave)
    SmartField("track_activity", "Actividad", "track", "Recorrido", KIND_ENUM,
               _detail("track_details", "activity_type"), choices=_ACTIVITY_CHOICES,
               operators=("eq", "ne", "is_set", "is_not_set"), browse=True),
    SmartField("track_creator_app", "Creado con", "track", "Recorrido", KIND_TEXT,
               _detail("track_details", "creator_app"), browse=True),
)
# fmt: on

# Campos por clave (lo que usa el motor)
FIELDS: dict[str, SmartField] = {field.key: field for field in _FIELD_LIST}


def fields_in_group(group_key: str) -> list[SmartField]:
    """Campos de un grupo, en el orden del menú."""
    return [field for field in _FIELD_LIST if field.group == group_key]


def browse_fields(group_key: str | None = None) -> list[SmartField]:
    """Campos que se ofrecen como columnas en «Metadatos» (de un grupo o de todos), en el
    orden del menú."""
    return [
        field for field in _FIELD_LIST
        if field.browse and (group_key is None or field.group == group_key)
    ]


def visible_groups() -> list[FieldGroup]:
    """Grupos que tienen algún campo (los que muestra el editor)."""
    return [group for group in GROUPS if fields_in_group(group.key)]


if __name__ == "__main__":
    # Autoprueba: la lista es coherente. Ejecutar desde la raíz:  python -m core.catalog.smart_fields
    assert len(FIELDS) == len(_FIELD_LIST), "claves repetidas en _FIELD_LIST"
    for field in _FIELD_LIST:
        assert field.group in _GROUPS_BY_KEY, field
        assert field.kind in OPERATORS_BY_KIND, field
        for op in field.allowed_operators:
            assert op in OPERATORS, (field.key, op)
        if field.operators:
            # Los operadores propios tienen que tener sentido para su tipo ("tiene valor" y
            # "está vacío" valen para cualquiera: p. ej. una etiqueta de color)
            valid = set(OPERATORS_BY_KIND[field.kind]) | {"is_set", "is_not_set"}
            assert set(field.operators) <= valid, field.key
        if field.kind == KIND_ENUM:
            assert field.choices, field.key
        assert field.scale > 0, field.key
        assert field.clock in ("local", "utc"), field.key
        if field.multi:  # varios valores: solo listas, con sus cuatro operadores
            assert field.kind == KIND_ENUM and set(field.allowed_operators) <= set(_ENUM_OPERATORS)
    assert [g.key for g in visible_groups()] == ["standard", "image", "video", "audio", "track"]
    assert FIELDS["audio_album"].media_types == ("audio",)
    assert FIELDS["iso"].media_types == ("photo",)
    assert FIELDS["rating"].media_types == ()
    assert FIELDS["flag"].choice_label(-1) == "Rechazada"
    assert FIELDS["keyword"].media_types == () and FIELDS["keyword"].allowed_operators[0] == "kw_is"
    # Los formatos, con los nombres del inspector
    assert FIELDS["audio_codec"].choice_label("vorbis") == "Ogg Vorbis"
    # Solo los números tienen miles sin separar u orden inverso (los años)
    assert all(f.kind == KIND_NUMBER for f in _FIELD_LIST if not f.group_digits or f.browse_descending)
    # Columnas de «Metadatos»: 52 campos; fuera los de casi un valor por archivo y los continuos
    browse = {field.key for field in browse_fields()}
    assert len(browse) == 52, len(browse)
    assert not browse & {"file_name", "title", "description", "folder", "file_size", "width",
                         "height", "track_distance", "track_gain", "track_loss",
                         "track_max_elevation", "audio_track", "audio_disc", "audio_bitrate",
                         "audio_cover_side", "video_title", "video_bitrate", "video_duration"}
    assert [f.key for f in browse_fields("track")] == ["track_activity", "track_creator_app"]
    assert len(fields_in_group("audio")) == 15 and len(browse_fields("audio")) == 11

    # Vídeo (VID 3.3b): los de la obra y los del formato, solo de los vídeos
    assert len(fields_in_group("video")) == 15 and len(browse_fields("video")) == 12
    assert FIELDS["video_kind"].media_types == ("video",)
    assert FIELDS["video_kind"].choice_label("series") == "Serie"
    assert FIELDS["video_codec"].choice_label("hevc") == "HEVC (H.265)"
    assert FIELDS["video_container"].choice_label("matroska") == "Matroska (MKV)"
    assert [label for _key, label in FIELDS["video_resolution"].choices] == ["4K", "FHD", "HD", "SD"]
    # La clase de resolución en SQL, la misma que la de la insignia ('resolution_class'),
    # también en los límites y sin el tamaño entero
    import sqlite3

    from core.video.resolution import resolution_class

    db = sqlite3.connect(":memory:")
    sizes = [(3840, 2160), (3840, 1600), (3199, 1799), (2880, 2160), (1920, 800), (1600, 1),
             (1, 900), (1440, 1080), (1599, 899), (1280, 536), (1100, 1), (1099, 619),
             (720, 576), (384, 288), (None, 720), (1280, None), (0, 720), (1280, -1)]
    for width, height in sizes:
        (key,) = db.execute(
            f"SELECT {FIELDS['video_resolution'].column} FROM (SELECT ? AS width, ? AS height) AS m",
            (width, height),
        ).fetchone()
        expected = resolution_class(width, height)
        assert key == (expected.key if expected else None), (width, height, key)

    # Las pistas (VID 3.3c): un valor por pista; sin idioma, 'und'; los PCM, juntos; sin
    # códec, nada; los subtítulos, aparte
    db.execute("CREATE TABLE video_tracks(media_id, kind, language, codec)")
    db.executemany("INSERT INTO video_tracks VALUES (?, ?, ?, ?)", [
        (1, "audio", "es", "ac3"), (1, "audio", "en", "truehd"), (2, "audio", None, "pcm_s16le"),
        (2, "audio", "es", None), (1, "subtitle", "es", "subrip"),
    ])  # fmt: skip
    multi_fields = [field.key for field in _FIELD_LIST if field.multi]
    assert multi_fields == ["video_audio_codec", "video_audio_language", "video_subtitle_language"]
    for key, expected in (
        ("video_audio_language", [(1, "en"), (1, "es"), (2, "es"), (2, "und")]),
        ("video_subtitle_language", [(1, "es")]),
        ("video_audio_codec", [(1, "ac3"), (1, "truehd"), (2, "pcm")]),
    ):
        assert sorted(db.execute(FIELDS[key].column).fetchall()) == expected, key
    assert FIELDS["video_audio_language"].choice_label(UNDEFINED_LANGUAGE) == "Sin idioma definido"
    assert FIELDS["video_audio_language"].choice_label("en") == "Inglés"
    assert FIELDS["video_audio_codec"].choice_label("pcm") == "PCM"

    # Tiene ficha (VID 5.1a): identificada en internet o con algún campo editado a mano;
    # el tipo elegido con el menú no cuenta; sin obra, NULL (la regla lo toma como «no»)
    db.execute("CREATE TABLE video_works(id, provider, edited_mask)")
    db.execute("CREATE TABLE video_details(media_id, work_id)")
    db.executemany("INSERT INTO video_works VALUES (?, ?, ?)", [
        (1, None, 0), (2, None, EDITED_KIND), (3, "tmdb", 0), (4, None, 1 << 3),
        (5, None, EDITED_KIND | 1 << 3),
    ])  # fmt: skip
    db.executemany("INSERT INTO video_details VALUES (?, ?)", [(n, n) for n in range(1, 6)])
    for media_id, expected in ((1, 0), (2, 0), (3, 1), (4, 1), (5, 1), (6, None)):
        (value,) = db.execute(
            f"SELECT {FIELDS['video_has_record'].column} FROM (SELECT ? AS id) AS m", (media_id,)
        ).fetchone()
        assert value == expected, (media_id, value)
    assert FIELDS["video_has_record"].kind == KIND_BOOL
    db.close()
    print(f"{len(FIELDS)} campos en {len(visible_groups())} grupos visibles.")
    print("Autoprueba finalizada correctamente.")
