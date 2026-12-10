# Arca Media — Módulo Vídeo: arquitectura y plan

> Documento del módulo Vídeo (`VideoModule`, biblioteca `video`: películas, series, documentales, eventos deportivos...). Tiene dos partes: **I, arquitectura** y **II, planificación** (fases y pasos, con los códigos `VID` de [PENDIENTE.md](PENDIENTE.md)).
> **Estado (10/12/2026): plan cerrado; en desarrollo, el hito 1 (hechos y verificados `VID 4.1`, el fotograma, `VID 1.1`, los datos técnicos, `VID 1.2`, leer el nombre, `VID 2.1`, el esquema de las obras, `VID 2.2`, crear las obras y enlazar los archivos (también al momento), `VID 2.3`, el tipo de obra, `VID 3.4`, la tarjeta con el título de la obra, y `VID 3.5`, la vista «Títulos» (una tarjeta por obra); hecho y verificado `VID 3.1`, las secciones «Ficha» y «Vídeo» del inspector (la obra y los datos técnicos); hecho y verificado `VID 3.2`, el orden; hecho y verificado `VID 3.6`, la resolución por clases (idea del autor); hecho y verificado `VID 3.3`, los filtros y las colecciones inteligentes; hecho y verificado `VID 5.1`, la barra («Sin ficha», «Tipos» y «Años», sin «Fechas»); siguiente, `VID 8.1`).** Diseño acordado con el autor el 16/11/2026 (propuesta del asistente, aprobada) y perfilado el 06, el 07 y el 08/12/2026: la interfaz (§9), las funciones (§12), qué es del archivo y qué de la obra (§2.1), las reglas para leer el nombre (§10.1), dónde se guarda la ficha (§7), las miniaturas (§8), el orden de los pasos (parte II) y cómo se ven las obras (§10.2: la vista de obras). Lo que queda por decidir está en su paso (la columna «Antes de empezar» del orden) y, lo de la interfaz que va más allá del hito 1, en §9.1. Todo lo de la parte I que no esté en «Punto de partida» (§1) es lo PREVISTO: cuando un paso se entregue, su parte se corrige aquí (pasa a §1) y a los demás documentos. Las decisiones, al final. Si el código y este documento no coinciden, manda el código.
> Índice: [INDEX.md](INDEX.md). Decisiones: [DECISIONES.md](DECISIONES.md) (16/11/2026).

## Resumen

**Objetivo** (el autor, 16/11/2026): catalogar películas, series, documentales, eventos deportivos...; verlos como las fotos o la música (por carpetas, género, director, visto / no visto, puntuación, y con la valoración, la marca y el color de siempre); y mostrar de cada uno una **ficha**, que se descarga de la web (sobre todo en películas y series) y se completa a mano. Al estilo de VisualDivX o EMDB.

**Las ideas del diseño**:

1. **La ficha es de la obra, no del archivo.** Una película suele ser un archivo, pero una serie son muchos, y una película puede venir en dos partes o en dos versiones. La ficha (título, sinopsis, reparto, cartel) vive en una tabla de **obras**; cada archivo apunta a la suya y, si es un episodio, dice su temporada y su número.
2. **Una tarjeta por obra, sobre la cuadrícula de siempre.** Las obras salen solas de los archivos (por el nombre y la carpeta). En la vista de obras («Títulos»), como en la de álbumes de Música, se ve una tarjeta por obra (un archivo que la representa); al entrar en una (doble clic), sus archivos; en la cuadrícula, una por archivo, con el título de su obra. Todo lo que ya funciona (valoración, marca, color, palabras clave, selección, filtros, colecciones) sigue siendo por archivo (§10).
3. **Géneros y personas, en tablas propias desde el principio**: navegar por director, por actor o por género es el centro del módulo (a diferencia de Música, donde las listas empiezan como texto).
4. **Lo descargado entra como una edición más** (decisión del 14/11/2026): un proveedor de fichas intercambiable entrega los mismos campos que se editan a mano; no hay un segundo mecanismo.
5. **El archivo de vídeo no se escribe.** La ficha vive en el catálogo. Para sobrevivir a recrearlo, la identificación, lo personal (visto, comentarios) y lo editado a mano van al `.arca.json` de la carpeta (V3), y la ficha completa, con su cartel y su fondo, a un `.nfo` junto a cada vídeo cuando se exporta (V22; §7). Escribir dentro de un MKV o un MP4 es lento y casi ningún programa lo lee.
6. **Primero útil sin internet**: datos técnicos, título y año sacados del nombre, ficha a mano y visto / no visto; la descarga llega después y rellena lo mismo.
7. **La ficha se lee en el centro y se edita en el inspector** (06/12/2026): la vista individual de Vídeo es la ficha completa, como un documento; el inspector, una fila por campo, como «Audio» (§9).
8. **El archivo y la obra, cada uno con sus datos** (07/12/2026): el título y la fecha del archivo son los suyos; la obra tiene su propio título y su año, que se sacan del nombre y se cambian a mano o desde internet. Vídeo muestra, ordena y filtra por los de la obra (§2).
9. **El cartel y el fondo, una vez por obra; sus miniaturas, como las de una foto** (07/12/2026): el original, en la carpeta del catálogo; los cuatro tamaños, en la caché de miniaturas (§8).

---

# Parte I — Arquitectura

## 1. Punto de partida (lo que ya existe)

- **Bibliotecas**: los vídeos personales (móvil, cámara) son de la biblioteca Imágenes; las películas y series, de `video`. La clasificación está hecha (`core/catalog/libraries.py`): por la declaración de la carpeta, por el nombre (`S01E02`, año entre paréntesis, etiquetas de ripeo; un nombre de cámara gana a las etiquetas de ripeo desde el 06/12/2026), por los metadatos (cámara, una fecha que solo escribe una cámara o GPS → Imagen; más de 40 minutos sin cámara → Vídeo) y a mano (menú «Biblioteca»). En una carpeta declarada de vídeo solo se cataloga vídeo: los carteles sueltos no entran.
- **Extractor**: `core/metadata/video/` (`VIDEO_FIELDS_VERSION` 7). ExifTool, pensado para los clips: fecha, duración, tamaño girado, GPS, cámara y objetivo; comprobado con vídeos de iPhone, de una Nikon D3100 y AVI de compactas. Y desde `VID 1.1` (08/12/2026), los **datos técnicos**, solo de `ffprobe` (`technical.py`, §5): en `video_details`, el contenedor, el códec, los fotogramas, la profundidad de color, el HDR y las tasas del vídeo y del archivo; en `video_tracks`, una fila por pista de audio y de subtítulos (§4). En todos los vídeos, también los de Imagen. En la interfaz: los de Vídeos, en la sección «Vídeo» del inspector (`VID 3.1a`, abajo); los de Imagen, solo el códec y los fotogramas (inspector, «Metadatos», vista «EXIF»: la sección es solo de Imagen). Todos, con `inspect_cli --campos`.
- **Nombres** (`VID 1.2`, 08/12/2026): `core/video/name_parser.py` lee el nombre de un vídeo y el de sus carpetas (§10.1): título, año, temporada, episodios, título del episodio, parte y versión. Aún no lo usa nadie: lo usará `VID 2.2` para crear las obras. Con la colección del autor (`D:\VIDEOS`, 608 vídeos), las 527 películas dan su nombre tal cual y los 81 episodios, sus 7 series.
- **Esquema de las obras** (`VID 2.1`, 08/12/2026, migración 9): las tablas de §4 (`video_works`, los géneros, las personas y los créditos) y, en `video_details`, la obra de cada archivo y, si es un episodio, una parte o una versión, cuál. Las obras y la columna de cada archivo, las rellena `VID 2.2a` (lo siguiente); los géneros, las personas y los créditos, vacíos hasta `VID 6` y `VID 7`.
- **Obras** (`VID 2.2`, 08/12/2026): `core/catalog/video_works.py` crea las obras a partir de los nombres y enlaza con ellas los vídeos de Vídeos (§10.1, V25), al abrir el catálogo y tras leer los metadatos; y al momento (`VID 2.2b`): al cambiar la biblioteca a mano, el vídeo se suelta o se enlaza, y la obra que se queda sin archivos se borra al quitarlos del catálogo (§10.5). Aún no se ven (la tarjeta, `VID 3.4`; la ficha, `VID 3.1`): con el diagnóstico, `python -m core.catalog.video_works <catalogo.db>`. En una copia del catálogo de prueba, los 80 vídeos de Vídeos, en 22 obras; los 608 nombres de `D:\VIDEOS`, en 534.
- **El tipo de obra** (`VID 2.3`, 08/12/2026, V26): `core/video/kinds.py`, la lista (película, serie, documental, evento deportivo y otro) con sus textos; al crear la obra, con episodios, serie; si no, película. Se cambia en el menú «Tipo de vídeo» de la cuadrícula, también en muchas obras a la vez (`set_work_kind`, que lo deja fijado en `edited_mask`; lo atiende `controllers/video_work_actions.py`). Solo en el catálogo hasta `VID 6.6`. Aún no se ve en otro sitio (la barra por tipos, `VID 5.1`).
- **La obra en las filas de la cuadrícula** (`VID 3.4a`, 08/12/2026): cada vídeo con obra trae la suya en la clave `work` (`FileWork`: el número, el tipo, el título y el año de la obra y, del archivo, la temporada, el episodio, el último episodio, el título del episodio, la parte y la versión), leída por `video_works.fetch_file_works` en una segunda consulta, solo de los vídeos con obra (en el catálogo del autor, medio milisegundo más). Al cambiar la biblioteca o el tipo, las tarjetas cargadas la reciben sin recargar.
- **La tarjeta con el título de la obra** (`VID 3.4b`, 08/12/2026, V27): en todos los módulos, la tarjeta de un vídeo con obra dice el título de su obra y, detrás, lo que distingue al archivo («El Padrino 1 · 4K HDR», «Ben-Hur · Parte 1», «Lucky · S01E01», «Breaking Bad · S01E01 · Pilot»), sin extensión y recortado por el final, sin cortar nunca el episodio (`VID 3.4c`); al pasar el ratón, el título con el año y el nombre del archivo. Los textos, en `ui_helpers/models/video_cards.py` (sin Qt); el delegado lo sabe por `ROLE_IS_TITLE`. Al cambiar la biblioteca, cambia al momento. El orden «Nombre» y la búsqueda de «Texto» siguen con el nombre del archivo (`VID 3.2` y `3.3`).
- **La vista «Títulos»** (`VID 3.5`, 08/12/2026, V28 y V29): en Vídeo, la de partida, una tarjeta por obra, como «Álbumes» en Música (§10.2): `core/catalog/work_rows.py` agrupa lo que se ve por obra (sin Qt) y `ui_helpers/models/work_cards.py` da los textos (el título; «18 episodios» o la duración y, con varias versiones o partes, a su derecha, cuántas son, «2»; el texto emergente con el año, el tipo, lo que son sus archivos y la duración). Doble clic entra en la obra (el origen `WORK`, `grid_source.work_source`, sin fila en la barra), con los episodios sin la serie; con un archivo, la vista individual. Entrar y volver, como en los álbumes (`CenterViewController`, reorganizado en `VID 3.5a`).
- **La sección «Ficha» del inspector** (`VID 3.1b`, 09/12/2026, V30): la obra de los vídeos de Vídeos, de solo lectura, delante de «Vídeo» y también en el Catálogo: «Título», «Tipo» y «Año» (los de la obra) y, bajo una raya, «Episodio» («S01E01 · Pilot», «S01E02-E03»), «Parte» y «Versión» (los del archivo en ella); siempre las seis filas. Con varios vídeos, el valor común o «Varios»; sin el dato, en blanco. Al cambiar el tipo con el menú de la cuadrícula, se pone al día. Los datos, de `video_stats.fetch_work_stats` (con `video_works.fetch_file_works`); los textos, de `video_values.work_rows`; la sección, `work_section.py`.
- **El orden** (`VID 3.2`, 09/12/2026, V31): el desplegable de Vídeo, «Título» (el de partida), «Año», «Duración», «Resolución», «Nombre», «Extensión», «Tamaño», «Fecha de modificación» y «Fecha de importación», sin «Hora de captura». «Título», el de ordenar de la obra o su título (sin obra, el del archivo), sin mayúsculas ni acentos; «Año», el de la obra; «Resolución», los píxeles. Detrás, el sitio de cada archivo en su obra: los de una obra van juntos y en orden (los episodios por temporada y número, los especiales detrás; las partes; de las versiones, primero la que no tiene marca), también dentro de una obra en «Títulos». La flecha invierte solo el primer criterio; lo que no tiene el dato, al final. Los artículos cuentan y los números se comparan como texto. En `core/catalog/grid_orders.py`.
- **La sección «Vídeo» del inspector** (`VID 3.1a`, 09/12/2026, V30): los datos técnicos de los vídeos de Vídeos, de solo lectura, detrás de las secciones comunes y también en el Catálogo: «Contenedor», «Vídeo» (códec y fotogramas), «Resolución» (el tamaño y, desde `VID 3.6`, su clase: abajo), «Color» (bits y HDR o SDR), «Tasa de bits» (la del vídeo y la total) y «Duración» y, bajo una raya, una fila por pista («Audio 1 · Español · AC-3 5.1 · 640 kbps · 48 kHz», «Subtítulos 1 · Español · Forzados · SRT»), con su nombre y si es la predeterminada en el emergente. Con varios vídeos, lo que tienen igual todos y «Varios»; la duración, sumada. Los datos, de `core/catalog/video_stats.py`; los textos, de `ui_helpers/inspector/video_values.py`; la sección, `video_section.py`.
- **La resolución por clases** (`VID 3.6`, 09/12/2026, V32; idea del autor): `core/video/resolution.py` (sin Qt) da la clase de un tamaño, por el ancho o el alto, el que dé más, para que una película recortada (1920 × 800) sea FHD: 4K (desde 3200 de ancho o 1800 de alto), FHD (1600 o 900), HD (1100 o 620) y SD (el resto); sin 8K (cuenta como 4K). En la sección «Vídeo», la fila «Resolución», con el tamaño y, pegada a la derecha, una insignia con la clase, con el aspecto de la extensión de «Selección», y su descripción en el emergente («Full HD (1080p)», «SD (definición estándar)»). Con varios vídeos: el mismo tamaño, el tamaño y la insignia; tamaños distintos de una clase, «Varios» y la insignia («Los 9 vídeos son HD (720p)»); de clases distintas, «Varios» sin insignia. La clase no se guarda: se calcula (`video_stats.fetch_video_stats` la cuenta; `video_values.resolution_badge`, los textos). La usará el filtro (`VID 3.3`). En la muestra, 2 vídeos en 4K, 24 en FHD, 48 en HD y 6 en SD.
- **Los nombres de los formatos** (`VID 3.3a`, 09/12/2026): `core/video/codecs.py` (sin Qt), los de los contenedores, los códecs del vídeo y los de las pistas de audio (con su variante: «TrueHD Atmos», «DTS-HD MA»), por su clave de ffprobe; los usan el inspector (`formatting.format_codec` y `video_values`) y los filtros (`VID 3.3b`; las pistas, `3.3c`). Los formatos de los subtítulos y los canales, que no se filtran, siguen en `video_values`.
- **Los filtros** (`VID 3.3`, 09/12/2026, V33): el grupo «Vídeo» de `core/catalog/smart_fields.py`, en las colecciones inteligentes y en las columnas de «Metadatos» de la barra de filtros, con «Ficha» («Título», el de la obra o, sin obra, el del archivo; «Tipo de vídeo», «Año» y «Versión») y «Formato» («Resolución», por las clases de `VID 3.6`; «Códec», «Contenedor», «Profundidad de color», «HDR» sí o no, «Tasa de bits» y «Duración», en minutos); columnas, todos menos el título, la tasa y la duración. El título de la obra, también en «Texto» > «Todos los campos disponibles». Y «Pistas» (`VID 3.3c`), de `video_tracks`: «Códec del audio» (por su nombre, sin la variante), «Idioma del audio» e «Idioma de los subtítulos», columnas también; son los primeros campos de VARIOS valores por archivo (`SmartField.multi`): un vídeo cuenta en cada uno de los suyos, como con las palabras clave, «es X» es que alguno es X y «no es X», que ninguno; una pista sin idioma, «Sin idioma definido»; sin pistas de esa clase, «Ninguno». En Vídeo, «Metadatos» se abre con «Tipo de vídeo», «Resolución» e «Idioma del audio». El grupo sale donde hay vídeos (también en Imagen, por los del móvil: su formato y sus pistas).
- **La barra** (`VID 5.1a`, 10/12/2026, V34): en «Biblioteca - Vídeos», debajo de «Selección rápida», «Sin ficha» (una `LibraryRow` del módulo; cuenta archivos y dice los títulos en su texto emergente), y la sección «Tipos» detrás de «Carpetas» (`ui_helpers/sidebars/sections/video_sections.py`, `KindSection`), un tipo por fila, en el orden del menú y solo los que tienen vídeos, contando títulos (las tarjetas de «Títulos»; «10 títulos · 12 archivos» en el texto emergente). Las cifras y el origen de cada fila, en `core/catalog/video_browse.py` (sin Qt): colecciones fijas, como las de Música, con «Tipo de vídeo» y el campo nuevo «Tiene ficha» (`video_has_record`: identificada en internet o con algún campo de la ficha editado a mano, sin contar el tipo; también en los filtros y las colecciones). Al cambiar el tipo con el menú, la barra se pone al día (`video_work_actions.py`). Desde `VID 5.1b` (10/12/2026), sin «Fechas» y, al final y plegada, «Años» (`VideoYearSection`): el año de la obra por décadas («2020 – 2029») ▸ años, del más reciente al más antiguo, con «Sin año» al final; cuenta títulos, como «Tipos», con el campo «Año» (`video_year`) en sus colecciones fijas.
- **Módulo**: `controllers/app_modules/video_module.py` (`VideoModule`, sobre `LibraryModule`), con la barra común (biblioteca y carpetas; sin «Fechas» desde `VID 5.1b`) y la suya, «Sin ficha», «Tipos» y «Años» (`VID 5.1`), cuadrícula, «Títulos» (la de partida, `VID 3.5`) y vista individual; orden `VIDEO_SORT_FIELDS` (`VID 3.2`).
- **Clasificación**: `classify_pending_videos` (`core/catalog/libraries.py`) se lanza al abrir el catálogo y tras leer los metadatos; desde `VID 2.2a`, dentro de `classify_and_link_videos` (`core/catalog/video_works.py`), que después pone al día las obras (en `main_window_controller.py`, solo la conexión).
- **Tarjeta**: en la biblioteca Vídeos, el marcador, en proporción de cartel (2:3), mientras no tiene miniatura; con ella, su proporción (el fotograma, 16:9). Con la duración y sin icono encima (no hace falta, el autor, 07/12/2026); su texto, el título de su obra (`VID 3.4`; sin obra, el nombre del archivo).
- **Miniaturas** (`VID 4.1`, 07/12/2026): todos los vídeos, de las dos bibliotecas, llevan su fotograma (`core/thumbnails/sources/video_frame_source.py`, §8): el del 25 % de la duración; los HDR, pasados a SDR. En la vista individual, el fotograma, sin 1:1.
- **`ffmpeg` y `ffprobe`**: en `tools/ffmpeg/` desde el 07/12/2026, copiados por el autor (la compilación «full» de gyan.dev del 15/02/2026, con AV1 y el ajuste de tono para HDR: §8; `tools/` no va al repositorio). Los busca y los lanza `core/video/ffmpeg_runner.py` (`VID 4.1`), como ExifTool: con su ruta completa, sin consola y con un plazo.
- **Carpeta del catálogo**: `media_assets/posters` y `media_assets/backdrops` ya se crean (vacías; `core/catalog/catalog_builder.py`). Decidido antes: los carteles viven en el catálogo, descargados.
- **Datos del usuario**: valoración, marca, color y palabras clave, en el `.arca.json` de la carpeta. En `media_items` existen, sin usar, `play_count`, `last_played_at` y `user_notes` (bloque C), que serán visto y los comentarios (V19 y V18). Los campos editables se declaran en `core/userdata/editable_fields.py`, por archivo (en `media_items` o en una tabla de detalles). El grupo «Vídeo» de las colecciones inteligentes existe vacío.
- **En el catálogo de prueba del autor** («Catálogo 5 PRUEBA», 07/12/2026): 136 vídeos. 80 en la biblioteca Vídeos, todos de la muestra; 51 en Imagen (también los clips del móvil recomprimidos, `IMG_0389_HEVC.mp4`..., desde `libraries` 1.6.0); y 5 vídeos personales sin biblioteca («2021_02_21 Holi.mp4», «Rodrigo 40.mp4»...: ni su nombre ni sus metadatos lo deciden; se ponen a mano, menú «Biblioteca»). **La muestra para el módulo** (07/12/2026), con la que se acepta cada paso: la carpeta «9 Vídeos» del catálogo de prueba (99 GB), copiada por el autor de su colección (los originales no se tocan): películas recodificadas por él (MKV con el audio en AC3 o AAC y los subtítulos dentro), cuatro con el nombre de la descarga y dos en 4K HDR (AV1, en «Películas 4K») con su versión de 1080p en «Películas», documentales, carreras de F1 (MP4) y su docuserie de Alonso, y series con su esquema (una de una temporada, otra de dos, otra solo con la segunda y una carpeta de temporada con un episodio de la anterior) y una con el nombre de la descarga («Breaking Bad - Temporada 1 Completa [BluRay Rip 1080p]…», con `Breaking_Bad_1x01_Pilot.mkv`...). En total, 12 películas, 3 documentales, 3 carreras de F1, los 9 episodios de la docuserie y 53 de series.

## 2. Conceptos

| Concepto | Qué es | Dónde |
|---|---|---|
| **Archivo** | Un vídeo del disco. Lo que se selecciona, se valora y se marca | `media_items` + `video_details` |
| **Obra** | Lo que describe una ficha: una película, una serie (entera), un documental, un evento deportivo u «otro», en tantos archivos como sea | Tabla nueva (`video_works`) |
| **Tipo de obra** | `movie`, `series`, `documentary`, `sports`, `other`: clave en inglés, texto en español (como la actividad de los tracks). Dice qué es la obra, no si tiene episodios (V16) | `video_works.kind` |
| **Episodio** | Un archivo de una obra con episodios (de cualquier tipo: una serie, una docuserie...; V16), con su temporada, su número y su título (datos de la ficha: V15) y, más adelante, su sinopsis | Columnas nuevas de `video_details` |
| **Ficha** | Los datos de la obra, su cartel y su fondo | `video_works`, tablas de géneros y de personas, `media_assets/` |
| **Proveedor** | El servicio web del que se descarga una ficha | `core/video/providers/` |

Una película con un solo archivo tiene su obra, creada sola a partir del nombre: el usuario no tiene que saber que existe. Varios archivos pueden compartir obra (episodios; partes; versiones). «Obra» es un nombre interno: no aparece en la interfaz (allí, «Ficha», «Película», «Serie»...).

| Caso | Obras | Archivos |
|---|---|---|
| Una película normal | 1 | 1 |
| Una película en dos partes (CD1, CD2) | 1 | 2 (partes) |
| Una película en 1080p y en 4K | 1 | 2 (versiones) |
| Una serie | 1 (la serie) | Uno por episodio |

### 2.1 Qué es del archivo y qué de la obra (V15, 07/12/2026)

Cada uno guarda lo suyo, y nadie escribe en lo del otro:

| Del archivo (`media_items`, `video_details`) | De la obra, la ficha (`video_works` y sus tablas) |
|---|---|
| El nombre del archivo | El título y el título original |
| El título del archivo (el campo «Título» de siempre: el del contenedor o, sin él, el nombre del archivo) | El **año** (y la fecha de estreno, si se descarga) |
| La fecha del archivo (la que da el extractor) | La sinopsis, el director, el reparto y los géneros |
| Los datos técnicos (códecs, pistas, idiomas) | El cartel, el fondo y la puntuación de la web |
| Qué parte de la obra es: la temporada, el número y el título del episodio (datos de la ficha, aunque sean de cada archivo), la parte y la versión | |
| Lo personal: valoración, marca, color, palabras clave, visto y comentarios (V18) | |

- **Quién escribe**: el extractor, lo del archivo (como hoy); la obra, primero lo que se saca del nombre (un título y un año de partida, `VID 1.2`) y después el usuario o la descarga. Así, al releer los vídeos (al subir `VIDEO_FIELDS_VERSION`), el extractor no pisa nada de la ficha.
- **Qué se ve en Vídeo**: el título y el año **de la obra**, en todas partes (la tarjeta, el orden, la barra de filtros, las colecciones inteligentes y «Años»), también con una carpeta elegida en «Carpetas»; un archivo sin obra, con los suyos. El título del archivo se ve y se edita en el inspector («Metadatos»).
- **Los episodios**: la temporada, el número y el título del episodio se editan en «Ficha» y se descargan (`VID 9`); el título del episodio no es el del archivo. La tarjeta de un episodio: «S01E02 · El título del episodio».

## 3. Dónde vive cada cosa

| Qué | Dónde | Notas |
|---|---|---|
| Sacar título, año, temporada y episodio del nombre | `core/video/name_parser.py` (hecho, `VID 1.2`; sin Qt ni BD) | Las reglas, como datos (§10.1). La biblioteca la sigue decidiendo `guess_video_library`, con las suyas |
| Tipos de obra y su traducción | `core/video/kinds.py` (hecho, `VID 2.3`; sin Qt ni BD) | Como `core/tracks/activities.py`: la clave en inglés, el texto en singular y en plural |
| Proveedores de fichas | `core/video/providers/` (nuevo; sin Qt): una interfaz (`search`, `fetch`) y un módulo por servicio | Red solo aquí; intercambiable y configurable, como el enrutado de Tracks |
| Datos técnicos de película | `core/metadata/video/technical.py` (hecho, `VID 1.1`; sin Qt ni BD) y `core/video/languages.py` (el idioma, con dos letras) | De la salida de `ffprobe` a las columnas de `video_details` y las filas de `video_tracks` (§4 y §5) |
| Buscar y lanzar `ffmpeg` y `ffprobe` | `core/video/ffmpeg_runner.py` (hecho, `VID 4.1`; sin Qt) | Como `find_exiftool`: `FFMPEG_DIR`, `tools/ffmpeg` y, fuera de Windows, el PATH. Con su ruta completa, sin consola y con un plazo (30 s `ffprobe`, 60 s `ffmpeg`; lecciones de [AUDITORIA.md](AUDITORIA.md), «8. Cierre»); el trabajo de miniaturas se cancela entre un vídeo y otro. Su `probe` lee la pista de vídeo, para el fotograma; `probe_streams` y `first_frame_side_data`, todas las pistas y el HDR10+, para los datos técnicos (`VID 1.1`, §5) |
| Esquema | `core/catalog/catalog_schema.py`, una migración al final de `MIGRATIONS` (la 8, hecha en `VID 1.1`, y la 9, en `VID 2.1`) | §4 |
| Obras, géneros, personas: consultas y cambios | `core/catalog/video_works.py` (hecho, `VID 2.2`: `plan_links`, las reglas, sin BD; `refresh_video_works`, `delete_orphan_works`, `classify_and_link_videos`, `set_library_and_link`, desde `VID 2.3`, `set_work_kind` y, desde `VID 3.4a`, `fetch_file_works`, la obra de cada archivo para la cuadrícula) | Reciben `conn`, sin `commit`. Crear y enlazar las obras se lanza justo después de `classify_pending_videos`, en la misma tarea, y al cambiar la biblioteca a mano (`set_library_and_link`); `delete_orphan_works`, también con cada lote que quita archivos (`media_removal.py`, `missing_items.py`); en el controlador principal, solo la conexión (CLAUDE.md) |
| Lo que se pide sobre las obras desde la cuadrícula | `controllers/video_work_actions.py` (hecho, `VID 2.3`: el tipo) | Después, «Visto», «Agrupar en una obra» y «Separar»; en el controlador principal, solo crearlo |
| Los textos de la tarjeta | `ui_helpers/models/video_cards.py` (hecho, `VID 3.4b`) y, los de la tarjeta de una obra en «Títulos», `work_cards.py` (hecho, `VID 3.5b`); sin Qt | Como `album_cards.py` en Música. Dentro de una obra, un episodio sin la serie (`with_series=False`) |
| Una fila por obra (la vista «Títulos») | `core/catalog/work_rows.py` (hecho, `VID 3.5b`; sin Qt) | Como `album_rows.py`; para entrar, el origen `WORK` (`grid_source.work_source`) |
| Descarga (trabajo largo) | Un trabajo de `JobManager` | Por lotes, con `cancel_event` |
| Cartel y fondo de cada obra (los originales) | `media_assets/posters`, `media_assets/backdrops` | Uno de cada por obra; su nombre, en `poster_file` y `backdrop_file` (§8) |
| Miniaturas | `core/thumbnails/sources/`: `video_frame_source.py` (hecho, `VID 4.1`) y `video_poster_source.py` (`VID 4.2`), registrados en `registry.default_registry()` | El cartel primero; si no hay, un fotograma (§8) |
| Lo que sobrevive fuera del catálogo | `core/userdata/` (`folder_file.py`, `sync.py`) | §7 |
| Módulo y barra | `video_module.py`, `ui_helpers/sidebars/sections/` | Secciones en `section_registry.py` |
| Inspector | `ui_helpers/inspector/`: «Ficha», `work_section.py`, y «Vídeo», `video_section.py`, con sus textos, `video_values.py` (hechos, `VID 3.1`; los datos, de `core/catalog/video_stats.py`); «Cartel», nueva | Secciones «Ficha», «Vídeo» (los datos técnicos; antes «Técnico», V30) y «Cartel» (§9) |
| La ficha (vista individual de Vídeo) | `ui_helpers/widgets/` (nuevo) | HTML generado desde el tema en un `QTextBrowser`, con una barra de botones encima (§9) |
| Fotos del director y de los actores | `media_assets/people` (nuevo) | Una por persona, descargadas (`VID 7.5`) |
| Ventana «Identificar…» | `ui_helpers/dialogs/` + un controlador propio | Ventana, por ser por lotes |
| Exportar e importar las fichas (`.nfo` e imágenes junto a cada vídeo) | `core/video/nfo.py` (nuevo; sin Qt ni BD: leer y escribir el `.nfo`), un trabajo de `JobManager`, las operaciones con archivos (que los llevan con el vídeo) y el escáner (que no cataloga las imágenes exportadas) | `VID 7.6`, V22 |

## 4. Datos (hecho: las columnas técnicas, en `VID 1.1`, y las obras, en `VID 2.1`; vacías hasta `VID 2.2`)

**`video_works`** (una fila por obra):

| Columna | Qué es |
|---|---|
| `id` | |
| `kind` | Tipo de obra (clave de `kinds.py`; sin `CHECK`, V5) |
| `title`, `original_title`, `sort_title` | Título, título original y título para ordenar («Padrino, El») |
| `year`, `release_date` | Año (del nombre, a mano o descargado) y fecha de estreno (descargada) |
| `overview`, `tagline` | Sinopsis y frase |
| `runtime_min` | Duración oficial |
| `countries`, `studios`, `original_language`, `certification` | Países y productoras (listas: un texto con «; », como en Música; los países, con sus códigos ISO, `ES; FR`; V24), idioma original (dos letras, como las pistas) y clasificación por edades |
| `web_score`, `web_votes` | Puntuación de la web (0–10) y número de votos |
| `collection_name` | Saga («El Señor de los Anillos») |
| `provider`, `provider_id`, `imdb_id` | De dónde salió la ficha y sus identificadores |
| `poster_file`, `backdrop_file` | Archivos en `media_assets/` |
| `fetched_at`, `edited_mask`, `created_at` | Cuándo se descargó; qué campos ha cambiado el usuario (un bit por campo, como `metadata_edit_pending`: un campo nuevo es un bit más, sin migración; no se pisan al volver a descargar); cuándo se creó la obra |

**Géneros y personas** (como las palabras clave):

- `video_genres` (`id`, `name`, `name_folded`: cada nombre, una vez) y `video_work_genres` (`work_id`, `genre_id`).
- `video_people` (`id`, `name`, `name_folded`, `provider` y `provider_id`, `photo_file`: su foto en `media_assets/people`, `VID 7.5`; el nombre no es único: dos personas pueden llamarse igual) y `video_credits` (`work_id`, `person_id`, `role`: `director` / `cast` / `writer`, sin `CHECK`; `character`; `position`). Una fila por persona y papel: un actor con dos personajes, una sola, con los dos («A / B»), como en TMDb.

**`video_details`** (columnas nuevas, por archivo):

| Columna | Qué es |
|---|---|
| `work_id` | La obra del archivo (si se borra la obra, NULL: el archivo se queda) |
| `season_number`, `episode_number`, `episode_end`, `episode_title` | Si es un episodio (la temporada 0, los especiales; `episode_end`, el último de un archivo con varios, `S01E01E02`). Datos de la ficha (V15): se editan en «Ficha» y se descargan; `episode_title` no es el título del archivo |
| `part_number`, `edition` | Parte (CD1, CD2) o versión («Montaje del director») |
| `container`, `video_codec`, `frame_rate`, `bit_depth`, `hdr`, `video_bitrate`, `overall_bitrate` | Datos técnicos del archivo (hechos, `VID 1.1`, migración 8; §5 y [MODELO_DE_DATOS.md](MODELO_DE_DATOS.md)) |

Las columnas de la obra en `video_details` (de `work_id` a `edition`) las escriben el paso que enlaza las obras (`VID 2.2`) y el usuario; nunca el extractor: el procesador solo actualiza las columnas que devuelve él, así que releer no las pisa.

**`video_tracks`** (hecha, `VID 1.1`, migración 8; V23): una fila por pista de audio y de subtítulos (`kind`, `position`, `language`, `codec`, `profile`, `channels`, `sample_rate`, `bitrate`, `is_forced`, `is_default` y `title`). Cada dato, en un solo sitio (sin JSON ni columnas de resumen): los filtros preguntarán a esta tabla. Nada se edita todavía (`VID 6.2`).

**Visto / no visto** (V19, 07/12/2026): sin columnas nuevas. Se usan `play_count` (> 0 = visto; «Visto» pone 1 y «No visto», 0) y `last_played_at` (cuándo) de `media_items`, del bloque C de los datos del usuario, que ya existían y nadie usaba. La interfaz de Vídeo solo enseña «Visto / No visto» y la fecha. En Música, la misma columna podrá guardar, si se decide, el contador que escriben algunos reproductores en las etiquetas (Arca no reproduce).

`media_items` no cambia y guarda **lo del archivo** (V15, §2.1): `title` (el título del archivo), `content_created_at` (la fecha del archivo), `duration`, `width` y `height`, escritos por el extractor como hoy. El título y el año de la obra **no se copian** en `media_items` (así se pensó el 16/11/2026, y el extractor los habría pisado al releer): Vídeo los lee de `video_works` para la tarjeta, el orden, los filtros y «Años».

**Puntuación**: dos cosas distintas. La **de la web** (0–10, de solo lectura) y la **personal**, que es la valoración de estrellas de siempre.

## 5. Lectura (datos técnicos)

**Hecho en `VID 1.1`** (08/12/2026; V6 y V23): los datos técnicos los lee **`ffprobe`**, no ExifTool ni MediaInfo. Probados con los 80 vídeos de la muestra: `ffprobe` da los mismos nombres en MKV, MP4 y AVI, el HDR (ExifTool no lo dice) y la tasa, la frecuencia y el idioma de cada pista (ExifTool, de los MP4, no), y ya estaba en `tools/ffmpeg/`; MediaInfo habría sido algo más que instalar y empaquetar. Una fuente por dato: también el códec y los fotogramas, que antes leía ExifTool; sin `ffprobe`, vacíos («No disponible»). Cómo: tras ExifTool, `VideoExtractor` llama a `FFmpegRunner.probe_streams` (el contenedor y todas las pistas) y, solo en los vídeos PQ, a `first_frame_side_data` (HDR10+ va en los fotogramas); `technical.py` lo convierte en las columnas y las filas, con los valores normalizados ([METADATOS.md](METADATOS.md), «Vídeo»). Unas centésimas por vídeo: los 136 del catálogo de prueba se releen en unos 10 s. Los subtítulos sueltos (`.srt` junto al vídeo) no se cuentan; en la colección del autor no hace falta: los mete en el MKV con MKVToolNix (los `.srt` son solo una copia, en otra carpeta).

**Qué datos técnicos importan** (07/12/2026): los que el autor ya lleva en su catálogo actual, `Listado.xlsx` (sacados con un guion suyo de MediaInfo; una hoja por carpeta: películas, películas 4K, documentales y F1): el códec, la tasa de bits y el tamaño del vídeo, si es HDR; por pista de audio (hasta dos), el idioma, el códec, la tasa, la frecuencia y los canales («ES AC-3 640.0 kb/s 48.0 kHz 6 ch»); por pista de subtítulos (hasta tres), el idioma, si son forzados y el formato («ES Forzados», «ES PGS»). Fue la referencia de `VID 1.1`: comparados 22 vídeos, iguales salvo cinco diferencias explicadas (la tasa nominal de «Free Solo», un idioma que el listado no pone y tres episodios de Alonso con los datos cambiados de fila en el listado; [HISTORIAL.md](HISTORIAL.md), 08/12/2026). Se añadió la profundidad de color, que el listado no lleva (56 de los 80 vídeos son de 10 bits). Lleva también columnas propias del autor (el año, «Vista», el ajuste de la codificación, el vídeo y el audio de origen y comentarios), que no salen del archivo.

**Un extractor nunca escribe datos del usuario** ni la biblioteca; tampoco la obra: la crea y la enlaza un paso aparte, tras la lectura (como `classify_pending_videos`).

## 6. La ficha: de dónde sale

1. **Del nombre** (`VID 2`): `name_parser` saca título, año, temporada y episodio de «El padrino (1972) 1080p.mkv» o de «Serie/Temporada 1/Serie S01E02.mkv» (también de las carpetas). Con eso se crea la obra, con un título y un año de partida, y se enlazan sus archivos (las reglas, en §10.1). Sin internet.
2. **A mano** (`VID 6`): cualquier campo de la ficha se edita en el inspector (§9); lo editado queda marcado y una descarga posterior no lo pisa.
3. **De la web** (`VID 7`): «Identificar…» busca la obra en el proveedor con el título y el año, enseña los candidatos (cartel, año, sinopsis) y, al elegir, descarga la ficha, el reparto, el cartel y el fondo. Por lotes: lo que coincide con claridad se propone solo; lo dudoso se revisa. Nada se descarga sin que el usuario lo pida.

**Proveedor**: una interfaz y un módulo por servicio; la clave de acceso, en Opciones (nunca en el repositorio). Los textos, en español. El servicio se decide en V2.

## 7. Qué se guarda fuera del catálogo

El catálogo se puede recrear volviendo a añadir las carpetas: lo que el usuario ha puesto no debe perderse, y lo descargado no debería depender de internet. Tres sitios, cada uno con lo suyo (V3 y V22, 07/12/2026):

| Dónde | Qué | Cuándo se escribe | Paso |
|---|---|---|---|
| El catálogo | Todo: la ficha completa, con su cartel y su fondo (`media_assets/`, §8) | Siempre | `VID 2` en adelante |
| El `.arca.json` de la carpeta, por archivo | Además de lo de hoy (valoración, marca, color, palabras clave): **la identificación** (proveedor e identificador de la obra, tipo, temporada, episodio, parte y versión), **visto** (y su fecha), **los comentarios** y **los campos de la ficha editados a mano**. Lo descargado, no | Con cada cambio, como hoy | `VID 6.6`, `6.1` y `6.7` |
| Un `.nfo` (el formato de Kodi) junto a cada vídeo, con sus imágenes: `<vídeo>-poster.jpg` (el cartel) y `<vídeo>-fanart.jpg` (el fondo) | La ficha completa | Cuando se pide: «Vídeo > Exportar a archivos sidecar» (texto provisional) los reescribe todos, así que quedan al día cada vez que se exporta | `VID 7.6` |

- **Al recrear el catálogo** (o al añadir un vídeo con `.nfo`): la ficha sale del `.nfo`, sin internet, si la obra aún no tiene ficha en el catálogo (para no pisar una más reciente), y lo del `.arca.json` va encima (lo editado a mano gana). Sin `.nfo`, con el identificador se vuelve a descargar. Una orden («Importar desde los archivos sidecar», texto provisional) fuerza la importación. Los `.nfo` sirven también a Kodi o Jellyfin.
- **Por qué no todo en el `.arca.json`**: con la ficha completa (unos 3,4 KB por película; una carpeta de 100, unos 350 KB) se reescribiría entero con cada cambio pequeño. **Ni un archivo propio que se escriba solo con cada cambio**: habría que mantenerlo al día en todo momento. El `.nfo` se exporta cuando se quiere.
- **Cómo se guarda cada cosa**: visto y los comentarios, como la valoración (datos del usuario del bloque C: `play_count`, `last_played_at` y `user_notes`; V19 y V18). Los campos de la ficha editados a mano, por el mecanismo de edición que ya existe (`core/userdata/editable_fields.py`: un campo sin XMP, solo de vídeo → `.arca.json`), como la actividad de un track. Ese mecanismo es por archivo (`media_items` o una tabla de detalles) y los campos de la obra están en `video_works`: cómo se amplía, y cómo se guarda lo de una obra con varios archivos (versiones en carpetas distintas, una serie), se decide en `VID 6.6` y `6.2`.

## 8. Miniaturas

**El cartel y el fondo se guardan como las fotos y sus miniaturas** (lo recordó el autor el 07/12/2026):

- **El original**, uno por obra, en la carpeta del catálogo: el cartel en `media_assets/posters` y el fondo en `media_assets/backdrops`, tal como se descarga o se elige (su nombre, en `video_works.poster_file` y `backdrop_file`). Es lo que se exporta junto al vídeo (`VID 7.6`) y lo que se ve en grande.
- **Las miniaturas del cartel**, como las de una foto o la carátula de una canción: el motor de miniaturas genera de él los cuatro tamaños de siempre (160, 480, 1200 y 2560 px de lado largo) en la caché, por cada archivo de la obra ([MINIATURAS.md](MINIATURAS.md)). Así la cuadrícula, el inspector y la ficha usan los tamaños de siempre, sin abrir el original.
- **El fondo** (el *fanart* de Kodi): una imagen ancha, 16:9, de una escena de la película, sin texto, que se usa de fondo de la ficha. No es la miniatura de ningún archivo: se ve en la ficha (`VID 8.1`; si hace falta un tamaño reducido en la caché, se decide allí) y se exporta.

Qué miniatura lleva cada vídeo:

- **El cartel** (`VideoPosterSource`, `VID 4.2`): si la obra tiene cartel, es la miniatura de sus archivos (la tarjeta 2:3 ya existe). La petición de miniatura (`ThumbnailRequest`) solo lleva el archivo: cómo le llega al origen la ruta del cartel de su obra se decide en `VID 4.2`. Al poner, cambiar o quitar un cartel, sus archivos se marcan para regenerar (`invalidate_thumbnails`), sin subir `THUMBNAIL_VERSION`. La tarjeta de una serie en «Títulos» tendrá el cartel de la serie, como una película (la pregunta del autor, 08/12/2026); dentro de ella, si cada episodio lleva el cartel o su fotograma (propuesta: su fotograma, que los distingue), se decide en `VID 4.2`.
- **Un fotograma** (`VideoFrameSource`, `VID 4.1`, hecho y verificado el 07/12/2026), cuando no hay cartel: el del 25 % de la duración (`FRAME_POSITION`), pasados la entradilla y los créditos del principio (al 10 %, el primer intento, salían en 12 de 53 episodios de las series del autor); sin duración, o si ahí no sale ninguno, el primero. Lo saca `ffmpeg` (en `tools/ffmpeg/`) ya girado, con píxeles cuadrados y reducido a 2560 px. Sirve también a los vídeos personales de Imagen. Un vídeo **HDR** (PQ o HLG: lo dice `ffprobe`, porque también hay películas de 1080p) se pasa a SDR con el ajuste de tono (`zscale` y `tonemap`; sin él sale apagado y gris; si falla, sin él). Para decodificar AV1 hace falta `libdav1d`; el `ffmpeg` del autor tiene las dos cosas. Sin `ffmpeg`, cada vídeo queda con el error que dice cómo instalarlo, como un HEIC sin `pillow-heif`. Medido: los 136 vídeos del catálogo de prueba, en 9,3 s.
- **Cómo se ve**: en la biblioteca Vídeos, la tarjeta enseña el fotograma (16:9) hasta que haya cartel (recortarlo a 2:3 cortaría la escena); en la vista individual, el fotograma, sin 1:1; sin icono encima. Las bandas negras grabadas en la imagen se quedan, y el fotograma puede caer en una escena oscura ([DECISIONES.md](DECISIONES.md), «Miniaturas»; [MINIATURAS.md](MINIATURAS.md)).
- **Sin subir `THUMBNAIL_VERSION`**: ni para el fotograma (los vídeos estaban sin miniatura y pasaron solos a pendientes) ni para el cartel (se regeneran solo los de su obra). Si cambia `FRAME_POSITION`, «Regenerar miniaturas» de los vídeos.

## 9. Interfaz

- **Barra izquierda** (V34): «Biblioteca - Vídeos» (todos, «Selección rápida», «Sin ficha» —ni identificada en internet ni editada a mano, sin contar el tipo; hecha en `VID 5.1a`— y, con `VID 6.1`, «No vistos»), «Carpetas», «Tipos» (películas, series, documentales, eventos deportivos y otros; hecha en `VID 5.1a`), «Series» (las obras con episodios, de cualquier tipo: serie ▸ temporada), «Géneros», «Directores», «Reparto» y «Años» (el de la obra, por décadas; hecha en `VID 5.1b`, sin «Fechas»: V34). Dadas de alta en `section_registry.py`. Las listas largas (reparto) llevan filtro, como la «Lista de palabras clave».
- **Centro, para recorrer**: la cuadrícula de carteles, «Títulos» (una tarjeta por obra, `VID 3.5`) y la vista de lista (`GEN 18`). En su menú (clic derecho), «Tipo de vídeo», debajo de «Biblioteca» (`VID 2.3`, V26). Cada tarjeta, con el título de su obra (`VID 3.4`, V27).
- **Centro, para leer: la ficha es la vista individual de Vídeo** (`VID 8`; acordado el 06/12/2026, V12). La ficha completa de la película, el episodio o la obra, al estilo de VisualDivX: el cartel en grande, el título, el año, la duración, las puntuaciones, la sinopsis, el director y el reparto (con sus fotos, `VID 7.5`), los datos técnicos y, en una serie, sus episodios. De solo lectura. Se entra y se sale como en las fotos: doble clic, Intro o el botón «adelante» del ratón; Esc o «atrás» vuelve; las flechas y la rueda pasan a la siguiente.
  - **Cómo se dibuja**: como un documento, no como filas de etiqueta y valor. HTML generado desde el tema (colores y fuentes por su nombre, como el resto de la interfaz) en un `QTextBrowser`, con una barra de botones de Qt encima: «Reproducir» (abre el archivo en el reproductor del sistema, V7), «Visto» e «Identificar…». Así el texto se ajusta al ancho y se puede seleccionar y copiar; los enlaces llevan a las obras de un director, un actor o un género (`VID 8.3`), y el mismo HTML puede servir para exportar o imprimir (`VID 12`). No `QWebEngine`: es pesado, asíncrono y va en otro proceso (se queda para el mapa). El HTML de Qt es un subconjunto (tablas, sin flexbox): para una ficha basta.
  - **Decidido el 10/12/2026** (V35): es la misma «Vista individual» (`CenterView.SINGLE`), con otra página: en Vídeo, al entrar se ve la ficha en lugar de la miniatura en grande, con el mismo botón y las mismas teclas. Qué página enseña cada módulo, en `VID 8.1`.
- **Inspector, para editar** (V13): una fila por campo, como «Audio» y «Metadatos», con una película o con varias a la vez. Aprovecha lo que ya funciona: las filas editables, «Varios» y el aviso «Edición múltiple», el de los cambios sin aplicar, el tabulador y las listas con sugerencias, como la de «Género». Secciones, detrás de las comunes y también en el Catálogo (V30): «Ficha» (los campos de la obra y, en un episodio, los suyos; de solo lectura, hecha en `VID 3.1b`), «Vídeo» (los datos técnicos y las pistas, de solo lectura; hecha en `VID 3.1a`; antes «Técnico») y «Cartel» (como la «Carátula» de Música). Hay dos títulos (V15): el de la obra, en «Ficha», y el del archivo, en «Metadatos»; los nombres de sus filas, en V10. En la ficha del centro no se edita: un solo sitio para editar, como en el resto de la aplicación. Visto / no visto: el botón de la ficha, una orden del menú y un atajo; se filtra en «Atributos».
- **Por qué así**, en pocas palabras: la barra izquierda es la navegación, que en Vídeo es lo principal, y todo cuelga de la cuadrícula común; una película se lee mucho más de lo que se edita. El detalle, en [DECISIONES.md](DECISIONES.md) (06/12/2026).
- **Orden, filtros y colecciones inteligentes** (grupo «Vídeo»): título y año (los de la obra; sin obra, los del archivo), duración, tipo, género, director, actor, visto, puntuación de la web, resolución, códec, idioma. El orden, hecho en `VID 3.2` (título, año, duración y resolución); la resolución, también por clases (4K, FHD, HD, SD; idea del autor) en el filtro y en el inspector (hechos en `VID 3.3` y `VID 3.6`). Los campos de `VID 3.3`, decididos y hechos el 09/12/2026 (V33): «Ficha» (el título, el de la obra o, sin obra, el del archivo, también en «Texto» > «Todos los campos disponibles»; el tipo de vídeo; el año; la versión), «Formato» (la resolución, por sus clases de `VID 3.6`; el códec; el contenedor; la profundidad de color; HDR, sí o no; la tasa de bits y la duración, en minutos) y «Pistas» (el códec del audio, el idioma del audio y el de los subtítulos: un vídeo cuenta en cada uno de los suyos); los demás (género, director, actor, país, productora, puntuación, visto), con el paso que los rellene.
- **Ventanas**: «Identificar…» y la descarga por lotes.

### 9.1 Por perfilar (06/12/2026)

Lo de la interfaz que no hace falta para empezar; lo que sí hace falta en un paso del hito 1 está en su fila del orden (parte II).

- **Qué campos se editan en el inspector**: en principio, todos (el autor); falta ver cuáles y cómo (los de la obra y los de cada archivo, los géneros y las personas). Antes de `VID 6.2`.
- **Qué edición cuenta como ficha** («Sin ficha», `VID 5.1a`, 10/12/2026): hoy, identificada en internet o con algún campo de la ficha editado a mano, sin contar el tipo (V34); ¿basta con cambiar a mano solo el título? Se decide en `VID 6.2`, con casos reales.
- **Una lista de títulos junto a la ficha**, como en EMDB: como la tira de fotos del mapa, pero vertical y en forma de lista, dentro del centro y con la misma selección que la cuadrícula. Más adelante (el autor).
- **La ficha, personalizable** (idea del autor): qué se ve y en qué orden, quizá con plantillas. Por decidir.
- **Estadísticas y exportar** (`VID 11` y `VID 12`): qué incluyen, dónde se ven y si son solo de Vídeo o comunes a todos los módulos.

## 10. Obras: cómo se forman y cómo se ven

Acordado con el autor el 16/11/2026. Añadir contenido no cambia: se leen carpetas y entran archivos. **Las obras no las crea el usuario: salen de los archivos.** Con películas de un solo archivo no se nota nada: cada archivo tiene su obra y su ficha, y la palabra «obra» no aparece en la interfaz (tampoco en el nombre de la vista de obras: «Títulos», `VID 3.5`, V29).

### 10.1 Cómo se asigna cada archivo a su obra

Tras leer los metadatos, un paso automático (como `classify_pending_videos`) lee el nombre de cada vídeo de la biblioteca Vídeos y el de su carpeta (`name_parser`, `VID 1.2`) y lo enlaza con su obra (`VID 2.2a`, `core/catalog/video_works.py`, 08/12/2026: «Cómo se hace», más abajo). Reglas acordadas con el autor el 07/12/2026 (V17), con los nombres de su colección (unas 475 películas, series, documentales y Fórmula 1) y las convenciones habituales (Plex, Kodi y Jellyfin, y los nombres de las descargas).

**Qué se saca del nombre**

| Caso | Ejemplo | Qué se saca |
|---|---|---|
| Película, solo el título (el esquema del autor) | `El Reino.mkv` | «El Reino», sin año |
| Un número al principio | `1917.mkv`, `2001 Odisea En El Espacio.mkv` | Es parte del título. Un año solo cuenta entre paréntesis o corchetes, o en los nombres con puntos de las descargas (`Dune.2021.1080p`) |
| Saga con número | `Crepúsculo 4 Amanecer 1.mkv`, `007 17 Goldeneye.mkv` | El título tal cual; el número del final no es una parte («Amanecer 1» es una película). El título oficial y la saga llegan al descargar |
| Nombre de descarga | `El Faro (2020) [BluRay RIP][AC3 5.1 Castellano][www.PCTRELOAD.COM].avi`, `Dune BDR1080.atomixhq.one.mkv` | «El Faro», 2020; «Dune». Se corta en el año o en la primera etiqueta de ripeo; fuera los corchetes y las webs |
| Parte | `… CD1`, `… - Parte 2`, `pt1`, `Disco 1` | Solo con la palabra delante; nunca un número suelto |
| Versión | `… - 4K HDR`, `… - 4K HDR (REMAST.)` (el esquema del autor), `… {edition-Montaje del director}` (Plex), `… - Extended` | La versión. Solo con las palabras de una lista (`EDITION_WORDS`, acordada el 08/12/2026: 4K, UHD, HDR, HDR10, HDR10+, Dolby Vision, DV, Remaster, Remasterizada, REMAST., Extended, Extendida, Versión extendida, Montaje del director, Director's Cut, Unrated, Sin censura, IMAX y 3D): « - » solo no basta, porque está en muchos títulos («Fito & Fitipaldis - 20 Años Y Una Noche») |
| Episodio, el esquema del autor | `Lucky T1/Lucky 1x01.mkv` | Serie «Lucky», temporada 1, episodio 1 |
| Episodio, el estándar | `Serie (2005)/Temporada 1/Serie - S01E01 - Título.mkv` (también `Season 01` o `S01`) | La serie (con su año), la temporada, el episodio y, si viene detrás, el título del episodio |
| Varios episodios en un archivo | `S01E01E02`, `S01E01-E02`, `1x01-02` | Los episodios 1 y 2 |
| Especiales | `S00E01`, carpeta «Especiales» o «Specials» | Temporada 0 |
| Marca de temporada en la carpeta | `Lucky T1`, `Alonso T1 T2`, `Temporada 1` | Solo una pista: manda la marca del archivo (`Vikingos T6` tiene el `5x20`; `Materia Oscura T2`, el `1x09`) |
| Nombre de la serie | `Carlos Sainz - Vivir Para Competir T1/Sainz Vivir Para Competir 1x01.mkv` | El de la carpeta, sin la marca de temporada («Carlos Sainz - Vivir Para Competir»); si la carpeta es solo de temporada («Temporada 1»), el de la de encima; una carpeta sin marca es la de la serie si el nombre del archivo empieza como ella, sin contar mayúsculas, acentos ni el año (`Breaking Bad (2008)/Breaking Bad S01E01.mkv`), o si el archivo no dice la serie (`Lucky/S01E02.mkv`); si no (todos los episodios sueltos en «Series»), el texto anterior a la marca del episodio (las carpetas sin marca, decidido el 08/12/2026). Así, `Manhunt Unabomber T1` y `T2` son la misma serie |
| Serie con el nombre de la descarga | `Breaking Bad - Temporada 1 Completa [BluRay Rip 1080p]…/Breaking_Bad_1x01_Pilot.mkv` | Los guiones bajos, como espacios; la serie, la carpeta cortada en la marca de temporada («Breaking Bad»); detrás de `1x01`, el título del episodio («Pilot»). Decidido el 08/12/2026 |

**Cómo se forman las obras**

| Caso | Resultado |
|---|---|
| Sin marca de episodio | Una obra por archivo (una película, un documental, una carrera de F1) |
| Con marca de episodio | Una obra por serie, con el nombre de la serie: sus episodios la comparten |
| Partes con el mismo título (y el mismo año, si lo tienen), en la misma carpeta | Una obra con varias partes |
| Versiones: el mismo título y el mismo año | Una obra con varias versiones. Sin año, solo si el nombre lleva la marca de versión (V20): `El Padrino 1 - 4K HDR.mkv` se junta con `El Padrino 1.mkv`, aunque estén en otra carpeta u otro disco, si hay una sola obra con ese título (si hay más, no se junta: se hace a mano). Lo que va detrás de la marca forma parte de la versión («4K HDR OK», con la marca de pruebas del autor) |
| Eventos deportivos (las carreras de F1, `F1 2003 03 Brasil.mp4`) | Cada archivo, su obra (decidido con el autor: nada de temporadas de F1). Sin año del nombre (no va entre paréntesis): a mano o, si se quiere, con una regla propia más adelante |

**El tipo y los episodios, por separado** (V16): el tipo dice **qué es** la obra (película, serie, documental, evento deportivo u otro), y cualquier obra puede tener episodios: una docuserie (las de Alonso y Sainz) es un documental con episodios. De entrada, con episodios, serie; sin ellos, película; se cambia a mano, también en muchas obras a la vez (todas las de «Documentales» de una vez): en el menú «Tipo de vídeo» de la cuadrícula (`VID 2.3`, V26) y, con «Ficha», en el inspector (`VID 6.2`). Lo corregido no se pisa.

**Fácil de ampliar** (lo pidió el autor): las reglas son datos, listas de patrones, cada uno con su ejemplo (como las de `core/catalog/libraries.py`); un caso nuevo es una línea más y un caso más en la autoprueba. Hecho así en `core/video/name_parser.py` (`VID 1.2`). **Fuera por ahora** (no hay ninguno en la colección del autor; decidido el 08/12/2026): el episodio con solo su número en una carpeta de temporada («Temporada 1/01 - Piloto.mkv», «Capítulo 1»), los episodios por fecha y la numeración continua del anime; si aparecen, una regla más.

**Cómo se hace** (`VID 2.2a`, 08/12/2026, V25): al abrir el catálogo y al terminar de leer los metadatos, justo después de clasificar los vídeos sin biblioteca (`classify_and_link_videos`). Solo se enlazan los vídeos de Vídeos sin obra: el nombre se lee una vez, al entrar en Vídeos; renombrado o movido, un archivo sigue en su obra (y lo corregido a mano no se pisa nunca). Un archivo que sale de Vídeos se suelta de su obra; si vuelve, se enlaza otra vez; con el menú «Biblioteca», en el momento (`set_library_and_link`, `VID 2.2b`). Una obra se reconoce por los nombres de sus archivos, no por su título (cambiará al editarlo o al descargar la ficha): un episodio nuevo copiado en la carpeta de su serie, o en una de temporada nueva, entra en ella al sincronizar la carpeta (la pregunta del autor, 08/12/2026). Se mira la ruta completa: la serie puede ser la carpeta añadida al catálogo. Precisiones de la tabla: con año, el mismo título y el mismo año juntan también las copias; sin año, una versión se junta con la única obra con su título, y al revés, un archivo sin marca, con la única obra con su título que solo tenga versiones; si hay varias, cada uno la suya (las películas del autor no llevan año: dos con el mismo nombre en dos carpetas son dos obras). Del nombre, la obra nueva toma el título, el año y el tipo (con episodios, serie; si no, película: V16); cada archivo, la temporada, el primer y el último episodio, el título del episodio, la parte y la versión.

Cuando la regla se equivoca, se corrige a mano sobre la selección: **«Agrupar en una obra»**, **«Separar»** y cambiar la temporada y el número de un episodio. Lo corregido se guarda en el `.arca.json` (§7) y el paso automático no lo vuelve a tocar.

### 10.2 Qué muestra la cuadrícula

- **Dos vistas, a elegir con el botón de la vista**, como «Cuadrícula» y «Álbumes» en Música (idea del autor, 08/12/2026, V28; `VID 3.5`):
  - **«Títulos», la vista de obras** (hecha en `VID 3.5b`; V29): una tarjeta por obra. Una película en dos partes o con su versión 4K («El Padrino 1»), una tarjeta; una serie («Manhunt Unabomber»), una tarjeta con su recuento donde va la duración («18 episodios», como «13 canciones» en un álbum). Doble clic o Intro en una tarjeta pasa a la cuadrícula con solo sus archivos (con el filtro); Esc, «atrás» o el botón «Títulos» vuelven, como al salir de un álbum.
  - **La cuadrícula**: una tarjeta por archivo, como hasta ahora.
  - Vale con cualquier fila de la barra, también con una carpeta elegida en «Carpetas»: en la vista de obras se agrupan los archivos de lo que se está viendo (la regla de los álbumes, que cuentan solo las canciones de lo que se ve). Así «Películas», en la vista de obras o en la vista de lista (`GEN 18`), es la lista de películas, con una fila por película. La sección «Series» (serie ▸ temporada, `VID 5.3`) lleva a los episodios de una serie o de una temporada.
  - **Decidido en `VID 3.5`** (el autor, 08/12/2026, V29): se llama «Títulos» (la palabra «obra» sigue fuera de la interfaz), con una claqueta (Material «movie») y sin atajo, y es la de partida del módulo. **Todas sus tarjetas son iguales**, tenga la obra uno o varios archivos (el autor): en la banda, el título, sin la versión ni el año, recortado por el final; en la insignia, cuántos episodios tiene una serie («18 episodios»; un archivo con dos cuenta dos, y dos copias del mismo, uno) y, si no tiene, lo que dura (la suma de sus partes; de sus versiones, una) y, si tiene varias versiones, partes o archivos, a su derecha, otra insignia con cuántos son, solo el número («2»; lo pidió el autor el 09/12/2026; las series, solo sus episodios: su duración total dice poco); el texto emergente, igual para todas: «El Faro (2020) · Película · 1:39:50», «El Padrino 1 · Película · 2 versiones · 2:55:10», «Ben-Hur (1959) · Película · 2 partes · 3:42:20», «Manhunt Unabomber · Serie · 18 episodios · 7:45:12» («N archivos» si son copias o mezclan partes y versiones). Doble clic: con varios archivos, entra en la obra, con la primera tarjeta seleccionada (lo vio el autor: quedaba elegida la versión sin marca, segunda por nombre); con uno, la vista individual (no hay nada que elegir dentro). Representa a la obra (su miniatura) el primer episodio o, sin episodios, el archivo sin marca de versión o la primera parte (los especiales, la temporada 0, al final), el primero que tiene miniatura: su fotograma, hasta que haya cartel (`VID 4.2`). Lo que se haga sobre la tarjeta, a todos sus archivos (V11, §10.3). Dentro de una obra, sus archivos van en el orden del desplegable, y la barra sigue marcando la fila de antes (no hay fila para una obra).
- **La tarjeta de un archivo muestra el título de su obra** (V15 y V27; `VID 3.4`), en todos los módulos, también en Catálogo; los vídeos de Imagen y los de Vídeos sin obra, el nombre del archivo, como hasta ahora (decidido el 08/12/2026; hecho en `VID 3.4b` y, el episodio dentro de su serie, en `VID 3.5b`):
  - una película, su título, sin el año («El Faro»);
  - una parte o una versión, detrás, cuál es («Ben-Hur · Parte 1», «El Padrino 1 · 4K HDR»), para distinguirlas cuando se ven por separado; el archivo sin marca de una obra que tiene varios, solo el título (dos copias se distinguen por el texto emergente);
  - un episodio fuera de su serie (en la cuadrícula), con el nombre de la serie: «Lucky · S01E01»; con su título, «Breaking Bad · S01E01 · Pilot»; con varios episodios en un archivo, «… · S01E02-E03». Dentro de su serie (al entrar desde la vista de obras), sin él: «S01E01» o «S01E01 · Pilot»;
  - el texto emergente, dos líneas: el título completo, con el año si lo tiene («El Faro (2020)»), y el nombre del archivo;
  - un título largo se recorta por el final («Breaking Bad · S01E03 · And The Bag…»), no por el medio como los nombres de archivo, y sin la extensión a la derecha; el episodio, nunca: primero se recorta su título y, si no basta, el nombre de la serie («Fernando Alonso -… · S01E01»; `VID 3.4c`, tras verlo el autor).

No hace falta una cuadrícula nueva: la vista de obras es la de los álbumes (las filas agrupadas de `GEN 17`; `core/catalog/work_rows.py`, `VID 3.5b`): una fila por obra, con un archivo que la representa y el recuento, que da todos sus archivos al preguntarle por la selección. La tarjeta sigue siendo un archivo: la selección, los filtros y las colecciones funcionan igual.

### 10.3 Acciones sobre una tarjeta que agrupa varios archivos

Estrellas, marca, color, visto / no visto y palabras clave **se aplican a todos los archivos de la obra**: en una película en dos partes es lo natural; en una serie equivale a valorar o marcar como vista la serie entera, y dentro cada episodio se puede cambiar por separado. La tarjeta agrupada muestra el valor común, o ninguno si sus archivos difieren (como «Varios» en el inspector).

### 10.4 En el plan

Primero, películas: un archivo, una obra (el esquema ya lleva la tabla de obras). En el hito 1, la tarjeta con el título de la obra (`VID 3.4`) y, justo después, la vista de obras («Títulos», `VID 3.5`, hecha el 08/12/2026; adelantada desde las series, V28), sobre la tarjeta agrupada común (`GEN 17`, hecha en `MUS 5.3` con los álbumes; la usará también Ebooks). Con las series (`VID 5.3`), la sección «Series» y «Agrupar en una obra» / «Separar».

### 10.5 Una obra que se queda sin archivos (V21, 07/12/2026)

**Se borra** en cuanto ya no le queda ningún archivo en el catálogo, con su cartel, su fondo y sus créditos. Se hace al terminar cada operación que quita archivos (eliminar, quitar los ausentes, quitar una carpeta) y al «Separar». No se pierde nada que no se pueda recuperar:

| Cómo se queda sin archivos | Qué queda |
|---|---|
| «Quitar del catálogo» (el archivo sigue en el disco) | Su entrada del `.arca.json`, con la identificación y lo editado: al sincronizar la carpeta, la obra se rehace; lo descargado, se vuelve a descargar |
| «Eliminar», a la papelera | Nada: hoy ya se borra su entrada del `.arca.json` (`media_removal.py`) |
| Un archivo ausente o en un disco desconectado | No es este caso: sigue en el catálogo, y su obra también |

- **Las obras sin archivo creadas a propósito** (`VID 10`: lo que se quiere ver, lo que está en un disco guardado) llevarán una marca y no se borran. La marca no entró en `VID 2.1` (08/12/2026, V24): añadir una columna después es instantáneo, y lo que es está por decidir (una marca o dos estados; el disco guardado, ¿un DVD o un BluRay sin copiar, o un archivo en un disco desconectado, que ya sigue en el catálogo?). **Por pensar con el autor** (08/12/2026): qué hacer con las obras sin archivos y si se permite añadirlas, como en los catalogadores tipo Ant Movie Catalog (una película en un DVD o un BluRay), cuando Arca se basa en archivos digitales que existen. Borrar las obras sin archivos es una sola función, `delete_orphan_works` (`VID 2.2a`), para que `VID 10` solo tenga que añadir una condición. Se llama al poner al día las obras (al abrir, tras leer los metadatos y al cambiar la biblioteca a mano) y, desde `VID 2.2b`, con cada lote de archivos que se quita del catálogo, en su misma transacción (`media_removal.py`, que usa también quitar una carpeta, y `missing_items.py`).
- **Las personas** sin ninguna obra, también fuera, con su foto (vuelven con la ficha). **Los géneros** se conservan, como las palabras clave: son una lista corta y sirven de sugerencias.

## 11. Riesgos

1. **Emparejar archivo y obra**: los nombres de archivo son irregulares. Por eso la identificación siempre se puede corregir a mano y nada se descarga sin confirmar cuando hay duda.
2. **El servicio web**: condiciones de uso (uso interno de una empresa), clave, límites, cambios de su API. Por eso es un proveedor intercambiable y la aplicación funciona sin él.
3. **Series**: es lo que más complica el modelo (obra ▸ temporada ▸ episodio). Se deja para después de las películas, pero el esquema lo prevé desde el principio para no migrar dos veces.
4. **Tamaño**: carteles y fondos en `media_assets` (unos cientos de KB por obra).
5. **Eventos deportivos**: no hay un servicio comparable; ficha a mano.

## 12. Funciones (punto de partida, 06/12/2026)

Lo básico de un catalogador de películas al estilo de EMDB, Ant Movie Catalog o VisualDivX, y dónde está en Arca. El autor lo da por bueno como punto de partida.

| Función | En Arca |
|---|---|
| Añadir carpetas y sacar del nombre el título, el año, la temporada y el episodio | Añadir, hecho; el nombre, `VID 1.2` |
| Datos técnicos: contenedor, códecs, pistas de audio y de subtítulos con su idioma, HDR | Leídos, `VID 1.1` (hecho); a la vista, la sección «Vídeo» del inspector (`VID 3.1a`, hecho) |
| Ficha descargada: sinopsis, director, reparto, géneros, cartel, fondo, puntuación | `VID 7` |
| Editar a mano, también varias obras a la vez | `VID 6` (en el inspector, §9) |
| Navegar y agrupar por género, director, actor, año o saga | `VID 5`, la barra de filtros y las colecciones; las sagas, `VID 10` |
| Series: temporadas, episodios, progreso | `VID 5.3` y `VID 9` |
| Visto / no visto y valoración personal | `VID 6.1`; las estrellas, hecho |
| Una película en varias partes o versiones | La obra (§10) |
| Reproducir; el tráiler | V7; el tráiler, `VID 10` |
| Exportar e importar las fichas, un archivo por obra (para reconstruir sin internet; también para Kodi o Jellyfin) | `VID 7.6` (añadida el 07/12/2026) |
| Catalogar discos que no están conectados | Hecho (ubicaciones desconectadas) |
| Lista de deseos (obras sin archivo) | `VID 10` |
| Estadísticas | `VID 11` (añadida el 06/12/2026) |
| Exportar o imprimir (PDF o similar; la lista, también en CSV) | `VID 12` (añadida el 06/12/2026; el CSV, el 07/12/2026) |
| Fotos del director y de los actores | `VID 7.5` (añadida el 06/12/2026) |
| Comentarios de cada archivo (como los de su `Listado.xlsx`) | `VID 6.7` (añadida el 07/12/2026) |

**No elegidas por ahora** (06/12/2026): notas personales de la obra (las de cada archivo, sí desde el 07/12/2026: `VID 6.7`), varios fotogramas en la ficha y los soportes físicos (DVD, estantería, préstamos).

---

# Parte II — Planificación

Cada paso deja la aplicación funcionando. El hito 1 no necesita internet.

**Cómo se trabaja cada paso** (además de lo de siempre, en [CLAUDE.md](../CLAUDE.md)):

1. **Antes**: su fila en el orden (lo que hay que decidir con el autor antes de empezarlo), su fila en su fase (el objetivo y la aceptación) y la sección de la parte I que cita.
2. **Se acepta** con las autopruebas sin ventana y con la muestra, la carpeta «9 Vídeos» del catálogo de prueba (§1). Los nombres de la colección del autor van a las autopruebas sin sus rutas.
3. **Al entregarlo**: lo hecho pasa a «Punto de partida» (§1), lo previsto que haya cambiado se corrige aquí, y lo demás va a los documentos de siempre (la tabla final de CLAUDE.md).

## Orden de implementación (acordado el 07/12/2026)

Los números de las fases no fijan el orden (como en [PENDIENTE.md](PENDIENTE.md)). Cuatro hitos; en cada paso, lo que hay que decidir antes de empezarlo («propuesta», si el asistente ya tiene una).

**Hito 1 — Películas, sin internet**

| # | Paso | Antes de empezar |
|---|---|---|
| 1 | ~~`VID 4.1` Fotograma como miniatura~~ (**hecho** y verificado el 07/12/2026) | — |
| 2 | ~~`VID 1.1` Datos técnicos~~ (**hecho** y verificado el 08/12/2026: con `ffprobe`, las pistas en su tabla y nada editable hasta `VID 6.2`; V23) | — |
| 3 | ~~`VID 1.2` Leer el nombre~~ (**hecho** y verificado el 08/12/2026: con las reglas de §10.1, las dos que faltaban y la lista de versiones) | — |
| 4 | ~~`VID 2.1` El esquema~~ (**hecho** y verificado el 08/12/2026: migración 9; los países y las productoras, como texto con «; »; `edited_mask`, un bit por campo; la marca de las obras sin archivo, en `VID 10`; V24) | — |
| 5 | ~~`VID 2.2` Crear las obras y enlazar~~ (**hecho** el 08/12/2026 y verificado el 09/12/2026: el archivo renombrado o movido sigue en su obra; el que sale de Vídeos se suelta; V25. Al momento, `VID 2.2b`: la obra sin archivos se borra al quitarlos, y cambiar la biblioteca a mano suelta o enlaza) | — |
| 6 | ~~`VID 2.3` Tipo de obra~~ (**hecho** y verificado el 08/12/2026: los textos, el menú «Tipo de vídeo» de la cuadrícula y, al elegirlo, fijado; V26) | — |
| 7 | ~~`VID 3.4` La tarjeta con el título de la obra~~ (nuevo; **hecho** y verificado el 08/12/2026: `3.4a`, las filas de la cuadrícula traen su obra, verificado; `3.4b`, los textos, y `3.4c`, el episodio sin recortar) | Decidido el 08/12/2026 (V27, §10.2): «Lucky · S01E01» y, con su título, «Breaking Bad · S01E01 · Pilot»; la versión sin nombre, solo el título; sin el año; el texto emergente, el título completo y el archivo; recortado por el final; en todos los módulos |
| 8 | ~~`VID 3.5` La vista de obras~~ (nuevo, 08/12/2026: idea del autor, V28; **hecha** y verificada el 08/12/2026: `3.5a`, la reorganización del controlador de las vistas, y `3.5b`, la vista «Títulos») | Decidido el 08/12/2026 (V29, §10.2): «Títulos», con una claqueta, la de partida; todas las tarjetas iguales (el título; «18 episodios» o la duración; el texto emergente con el año, el tipo, sus archivos y la duración); con un archivo, doble clic abre la vista individual; la representa el primer episodio o el archivo sin versión o la primera parte, con miniatura |
| 9 | ~~`VID 3.1` «Ficha» y «Vídeo» en el inspector, de solo lectura~~ (**hecho** y verificado el 09/12/2026: `3.1a`, «Vídeo», y `3.1b`, «Ficha») | Decidido el 09/12/2026 (V30): las filas, sus nombres, los dos títulos y dónde van |
| 10 | ~~`VID 3.2` Orden~~ (**hecho** y verificado el 09/12/2026: «Título», el de partida, «Año», «Duración» y «Resolución», sin «Hora de captura»; V31) | — |
| 11 | ~~`VID 3.6` La resolución por clases~~ (idea del autor; **hecho** y verificado el 09/12/2026: la fila «Resolución» de «Vídeo», con su insignia; V32) y ~~`VID 3.3` Filtros y colecciones inteligentes~~ (**hecho** y verificado el 09/12/2026, en tres partes, `3.3a`, `3.3b` y `3.3c`; primero `3.6`: elegido por el autor el 09/12/2026) | Decidido el 09/12/2026 (V32): las clases, sus límites y qué enseña la fila «Resolución» con varios vídeos (`VID 3.6`); y (V33) los campos de `VID 3.3`, sin los fotogramas por segundo |
| 12 | ~~`VID 5.1` La barra de Vídeo~~ (**hecha** y verificada el 10/12/2026, en dos partes: `5.1a`, «Sin ficha» y «Tipos», y `5.1b`, «Años» y sin «Fechas») | Decidido el 10/12/2026 (V34): sin «Fechas»; «Sin ficha», en «Biblioteca», sin contar el tipo; los tipos, en su sección, «Tipos», contando títulos; «Años», por décadas |
| 13 | `VID 8.1` La ficha en la vista individual (adelantado: sin internet ya enseña el título, el año, los datos técnicos y lo editado) | Hecho y verificado antes, el 10/12/2026, `AUD 5.4` ([AUDITORIA.md](AUDITORIA.md)). Decidido (V35): la vista individual de hoy, con otra página (§9). El plan, en borrador (10/12/2026; cinco decisiones y tres variantes del aspecto): fase `VID 8`, «Plan de `VID 8.1`» |
| 14 | `VID 6.6` El `.arca.json` (adelantado: antes que la edición, como el escritor en Música y Ebooks; si no, lo editado mientras tanto se perdería al recrear el catálogo) | Las claves nuevas del `.arca.json` (después no se cambian: están en los archivos del usuario) y cómo se guarda lo de una obra con varios archivos (§7) |
| 15 | `VID 6.1` Visto / no visto | El atajo ([ATAJOS.md](ATAJOS.md)) y los textos (V10) |
| 16 | `VID 6.2` a `6.5` y `6.7` La ficha a mano (`6.5`, adelantado desde las series: el nombre se leerá mal a veces) y los comentarios | Qué campos se editan y cómo (§9.1); cómo se amplía `editable_fields` a los campos de la obra (§7); si en `6.4` va también el fondo |
| 17 | `VID 4.2` El cartel como miniatura | Cómo le llega al origen la ruta del cartel (§8) |
| 18 | `VID 5.2` «Géneros», «Directores» y «Reparto» (después de `6.3`: antes estarían vacías) | El orden de las secciones de la barra (V8) |

**Hito 2 — Internet**: `GEN 19` (la base común de los servicios web), `GEN 15.4` (si las medidas lo piden; en todo caso, antes de `VID 7`), `VID 7.1` a `7.4` (antes, V2: las condiciones de TMDb), `VID 7.5`, `VID 7.6` (exportar e importar las fichas: con las descargas, porque es lo que permite reconstruir sin internet) y `VID 8.3`.

**Hito 3 — Series**: `VID 5.3` (la sección «Series» y «Agrupar en una obra» / «Separar»), `VID 9.1` y `9.2`, y `VID 5.4`. Las series tienen su obra desde `VID 2.2` y su tarjeta en «Títulos» desde `VID 3.5`; en la cuadrícula, cada episodio es una tarjeta («Lucky · S01E01»).

**Hito 4 — Extras**: `VID 5.5` (las columnas de la lista, con `GEN 18`), `VID 10`, `VID 11` y `VID 12`.

### Fase VID 1 — Datos técnicos y nombre

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 1.1** Datos técnicos de película | Ampliar el extractor (contenedor, audio, subtítulos, tasa de bits, HDR); la siguiente `VIDEO_FIELDS_VERSION`; migración con las columnas | `inspect_cli` con las películas de la muestra (MKV, MP4, AVI), comparado con el `Listado.xlsx` del autor (sacado con MediaInfo); los clips de Imagen, igual. **Hecho** el 08/12/2026: los 22 vídeos del listado, iguales salvo cinco diferencias explicadas; los 136 del catálogo de prueba, releídos en unos 10 s y sin errores; verificado por el autor el 08/12/2026 («todo parece correcto») |
| **VID 1.2** Leer el nombre | `core/video/name_parser.py`: título, año, temporada, episodio, parte y versión, con las reglas de §10.1 (V17), escritas como datos para ampliarlas con facilidad | Autoprueba con los nombres de la colección del autor (sin sus rutas). **Hecho** el 08/12/2026: además, sin abrir los archivos, los 608 vídeos de `D:\VIDEOS` (las 527 películas, con su nombre tal cual; los 81 episodios, en sus 7 series), los 80 de la muestra y los 565 nombres del `Listado.xlsx`, sin ningún caso raro |

### Fase VID 2 — Obras

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 2.1** El esquema | `video_works`, géneros, personas, créditos y las columnas de `video_details` (una migración) | Un catálogo existente pasa solo al esquema nuevo. **Hecho** el 08/12/2026 (migración 9): una copia del catálogo de prueba (15 386 archivos, 136 vídeos), en la v9 en 23 ms, sin referencias rotas y con todo lo que tenía |
| **VID 2.2** Crear y enlazar | Tras leer los metadatos, cada vídeo de la biblioteca Vídeos tiene su obra, con las reglas de §10.1 (episodios, partes y versiones comparten la suya) | Autoprueba; en el catálogo real, cada película con su título y su año. **Hecho `VID 2.2a`** el 08/12/2026: en una copia del catálogo de prueba, los 80 vídeos de Vídeos en 22 obras (16 sin episodios, «El Padrino 1» y «Joker» con su versión 4K, y 6 series), en 10 ms; los 608 nombres de `D:\VIDEOS`, en 534 (527 películas y 7 series). **Hecho `VID 2.2b`** el 08/12/2026 (verificado el 09/12/2026): en otra copia, quitar del catálogo los dos archivos de «El Padrino 1», uno a uno (la obra sigue con uno y se borra con el último), y pasar una película a Imagen y volver (se suelta y su obra se borra; se enlaza otra vez) |
| **VID 2.3** Tipo de obra | `core/video/kinds.py`; se deduce (con episodios → serie; si no, película) y se cambia a mano, también en muchas obras a la vez; el tipo no dice si hay episodios (V16) | Todo «Documentales» de la muestra, documental de una vez. **Hecho** el 08/12/2026: en una copia del catálogo de prueba, los 3 de «Documentales», documental de una vez; un episodio de Alonso, documental (sus 9); las 3 carreras de F1, evento deportivo |

### Fase VID 3 — Verlas

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 3.1** | Secciones «Ficha» y «Vídeo» (antes «Técnico», V30) del inspector, de solo lectura: lo de la obra y los datos técnicos del archivo (con `VID 6`, «Ficha» se edita). En dos pasos: **`3.1a`**, «Vídeo», y **`3.1b`**, «Ficha» (hechos y verificados el 09/12/2026) | Con una película de la muestra, «Ficha» enseña el título y el año de su obra, y «Vídeo», sus pistas; con varias, «Varios». **`3.1a`**: los 80 vídeos de la muestra, uno a uno y todos a la vez (1,8 ms), y el inspector dibujado a 354 px. **`3.1b`**: los 80, uno a uno y todos a la vez (0,4 ms), y el inspector dibujado a 354 px con un episodio, «El Padrino 1» y los 9 de Alonso |
| **VID 3.2** | Orden propio: título (el de ordenar) y año de la obra, duración, resolución (hecho y verificado el 09/12/2026, V31) | «El Padrino 1» y su versión 4K, juntas al ordenar por título. Hecho: los 80 vídeos de la muestra en los cuatro órdenes (0,6 ms; por nombre, 0,3) y las 22 obras de «Títulos» |
| **VID 3.3** | Campos del grupo «Vídeo» en filtros y colecciones inteligentes (V33): «Ficha» (el título, el de la obra o, sin obra, el del archivo, también en «Texto» > «Todos los campos disponibles»; el tipo de vídeo; el año; la versión), «Formato» (la resolución, por sus clases de `VID 3.6`; el códec; el contenedor; la profundidad de color; HDR, sí o no; la tasa de bits y la duración, en minutos) y «Pistas» (el códec del audio, el idioma del audio y el de los subtítulos: un vídeo cuenta en cada uno de los suyos). La separación por «; » (V24), aplazada al paso que rellene los países o las productoras (`VID 6.2` o `7.2`). En tres partes: **`3.3a`**, los nombres de los formatos, a `core/video/codecs.py` (hecho y verificado el 09/12/2026); **`3.3b`**, los campos de un solo valor, el título en «Texto» y las columnas de partida de Vídeo (hecho y verificado el 09/12/2026); **`3.3c`**, los de las pistas (un vídeo cuenta en varios valores; hecho y verificado el 09/12/2026) | El tipo, el año de la obra y el códec, en la barra de filtros y en una colección inteligente; un vídeo con audio en español y en inglés, en los dos idiomas. Hecho `3.3a`: los nombres de antes y de ahora, iguales con todos los valores de la muestra. Hecho `3.3b`: las ocho columnas con los 80 vídeos de la muestra y los 51 de Imagen (menos de 4 ms), cada fila filtra lo que cuenta. Hecho `3.3c`: las tres de las pistas, igual (menos de 7 ms); un vídeo con audio en español y en inglés, en los dos |
| **VID 3.4** | La tarjeta con el título de la obra (V15 y V27, §10.2): en un episodio fuera de su serie, «Lucky · S01E01»; en una parte o una versión, cuál es. Hoy la tarjeta muestra el nombre del archivo (`media_grid_model.py`); lo mínimo para Vídeo, como el nombre del álbum en Música, sin esperar al perfil de tarjeta (`GEN 16`) (añadido el 07/12/2026). En dos pasos, hechos y verificados el 08/12/2026: **`3.4a`**, las filas de la cuadrícula traen su obra (`FileWork`, en la clave `work`), sin cambiar nada a la vista; **`3.4b`**, los textos (`ui_helpers/models/video_cards.py`, sin Qt, como `album_cards.py`), recortados por el final, sin la extensión y con su texto emergente; **`3.4c`**, el episodio no se recorta nunca (lo vio el autor) | Las tarjetas de «9 Vídeos», con el título de su obra (las 4K, con su versión detrás); los vídeos de Imagen, como antes; un vídeo corto pasado a «Vídeos» cambia de texto al momento, y vuelve a su nombre de archivo al devolverlo a «Imágenes» |
| **VID 3.6** | La resolución por clases (idea del autor, 09/12/2026): en «Vídeo», una fila «Resolución» entre «Vídeo» y «Color», con el tamaño y una insignia con su clase (4K, FHD, HD o SD), como la de «Varios» en «Selección»; las mismas clases, en el filtro (`VID 3.3`) (hecho y verificado el 09/12/2026, V32: `core/video/resolution.py`) | Con la muestra, cada vídeo en su clase (1920 × 800, FHD; 1440 × 720, HD; 1024 × 576, SD); con varios, la clase común aunque los tamaños difieran. Hecho: los 80 vídeos de la muestra (2 en 4K, 24 en FHD, 48 en HD y 6 en SD) y el inspector dibujado a 354 px con «Dune», los 9 de Alonso, los 11 de «Materia Oscura» y «El Faro» |
| **VID 3.5** | La vista de obras (V28, §10.2): una tarjeta por obra, como «Álbumes» en Música; doble clic, sus archivos; Esc, de vuelta. Sobre lo que ya hay (`GEN 17`): su agrupación (como `album_rows.fetch_album_rows`, por obra), una vista en `CenterView` con su `grouping` y los textos de su tarjeta ([COMO_AMPLIAR.md](COMO_AMPLIAR.md), «Una tarjeta agrupada nueva») (añadido el 08/12/2026). En dos pasos, hechos y verificados el 08/12/2026: **`3.5a`**, el controlador de las vistas, para cualquier vista que agrupa (nada cambia); **`3.5b`**, la vista «Títulos» (`work_rows.py`, `work_cards.py`, el origen `WORK`, `CenterView.WORKS`) | En «9 Vídeos», «El Padrino 1» y su versión 4K, una tarjeta, y «Manhunt Unabomber», otra con sus episodios; con una carpeta, solo los de esa carpeta; dentro de una serie, «S01E01 · …» |

### Fase VID 4 — Miniaturas

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 4.1** | Fotograma con `ffmpeg` (también para los vídeos de Imagen; §8) | Las películas de la muestra (también las 4K HDR en AV1, con su color, no grises) y los vídeos de Imagen, con fotograma; un vídeo dañado da su error sin colgar el trabajo; el tiempo por vídeo, medido. **Hecho** el 07/12/2026: los 136 vídeos del catálogo de prueba, en 9,3 s y sin errores; verificado por el autor el mismo día, también después, al 25 % |
| **VID 4.2** | El cartel como miniatura, cuando la obra lo tiene (se ve con `VID 6.4` o `VID 7`) | Al poner un cartel, la tarjeta pasa a él; al quitarlo, vuelve al fotograma |

### Fase VID 5 — Navegar

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 5.1** | La barra (V34): «Sin ficha» en «Biblioteca» (ni identificada en internet ni editada a mano, sin contar el tipo), la sección «Tipos» y «Años» (el de la obra, por décadas; antes, en `5.2`), sin «Fechas». En dos partes: `5.1a` («Sin ficha» y «Tipos») y `5.1b` («Años»), hechas y verificadas el 10/12/2026 | En «9 Vídeos», cada tipo con lo suyo (con los documentales ya cambiados en `2.3`); «Años», con el año de la obra |
| **VID 5.2** | «Géneros», «Directores» y «Reparto» (después de `VID 6.3`: antes estarían vacías) | Tras poner el director a dos películas, «Directores» lo lista y lleva a ellas |
| **VID 5.3** | Series: la sección «Series» (serie ▸ temporada) y «Agrupar en una obra» / «Separar» (§10). La tarjeta agrupada (una por obra, con su recuento; entrar muestra sus archivos; las acciones, a todos) llega antes, con la vista de obras (`VID 3.5`) | En su paso |
| **VID 5.4** | Listas que se recorren con las flechas (lo de `MUS 4.3`) | En su paso |
| **VID 5.5** | Las columnas de Vídeo en la vista de lista (`GEN 18`), como `MUS 5.1` y `EBK 5.3` (añadido el 07/12/2026) | En su paso |

### Fase VID 6 — Visto / no visto y ficha a mano

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 6.1** | Visto / no visto (`play_count` y `last_played_at`, V19): botón, menú, atajo, filtro en «Atributos», «No vistos» en la barra; guardado en el `.arca.json` | Visto se ve en la ficha, en el filtro y en «No vistos», y se conserva al recrear el catálogo |
| **VID 6.2** | Editar los campos de texto de la ficha en el inspector (en principio, todos; cuáles y cómo, en §9.1) | Cambiar el título y el año de «El Padrino 1» cambia sus dos tarjetas (1080p y 4K); se conserva al recrear el catálogo |
| **VID 6.3** | Editar géneros, director y reparto (cajas con sugerencias, como las palabras clave) | Con una película y con varias a la vez |
| **VID 6.4** | Poner el cartel a mano (arrastrar, «Elegir…», pegar) | El cartel, en `media_assets/posters`; con `4.2`, la tarjeta pasa a él |
| **VID 6.5** | Cambiar la temporada y el número de un episodio, la parte y la versión (en el hito 1: el nombre se leerá mal a veces) | Corregir un episodio y una versión de la muestra |
| **VID 6.6** | Lo identificado y lo editado, en el `.arca.json`; se recupera al recrear el catálogo. Va antes que `6.1` (antes que la edición) | Quitar «9 Vídeos» del catálogo y volver a añadirla: lo identificado y lo editado vuelven |
| **VID 6.7** | «Comentarios» de cada archivo (V18): un texto libre, en el inspector, guardado en `media_items.user_notes` (ya existe y nadie la usa) y en el `.arca.json`; también en el CSV (`VID 12`) (añadido el 07/12/2026) | Un comentario se edita, se ve y vuelve al recrear el catálogo |

### Fase VID 7 — Descargar de la web

Antes: la base común de los servicios web (`GEN 19`) y los trabajos fuera del controlador principal (`GEN 15`).

| Paso | Objetivo |
|---|---|
| **VID 7.1** | El proveedor (`core/video/providers/`): buscar y traer una ficha; Opciones > Vídeo (clave, idioma) |
| **VID 7.2** | «Identificar…» para una obra: candidatos, elegir, descargar ficha, reparto, cartel y fondo |
| **VID 7.3** | Por lotes: proponer las coincidencias claras, revisar las dudosas; en segundo plano y cancelable |
| **VID 7.4** | «Actualizar la ficha» sin pisar lo editado a mano |
| **VID 7.5** | Las fotos del director y de los actores (`media_assets/people`), para la ficha (añadido el 06/12/2026) |
| **VID 7.6** | Exportar e importar la ficha completa (V22, §7; añadido el 07/12/2026): «Vídeo > Exportar a archivos sidecar» (texto provisional) reescribe, junto a cada vídeo, su `.nfo` y sus imágenes; al añadir un archivo o una carpeta, la ficha de un vídeo con `.nfo` se importa de él. Trabajo largo, cancelable. **Confirmado con el autor** (07/12/2026): (1) se exportan el cartel y el fondo, con los nombres de Kodi (`<vídeo>-poster.jpg` y `<vídeo>-fanart.jpg`); (2) se importa solo si la obra aún no tiene ficha en el catálogo (para no pisar una más reciente), con lo del `.arca.json` encima, y una orden («Importar desde los archivos sidecar», texto provisional) lo fuerza; (3) de un `.nfo` escrito por otro programa se conserva lo que Arca no conoce, y se escribe como los demás archivos del usuario (un temporal que sustituye al original una vez comprobado); (4) el `.nfo` y sus imágenes van con el vídeo al renombrar, mover y eliminar, como el `.xmp` de un RAW; (5) el escáner no cataloga `…-poster.jpg` ni `…-fanart.jpg` cuando junto a ellas hay un vídeo con ese nombre (si no, en una carpeta automática entrarían en Imagen); (6) el `.nfo` de una serie (`tvshow.nfo`), en cada carpeta de temporada; se concreta en su paso |

### Fase VID 8 — La ficha (vista individual)

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 8.1** | La ficha completa en la vista individual de Vídeo, de solo lectura (HTML en un `QTextBrowser`, §9), con «Reproducir» | La ficha de una película de la muestra, con lo que haya; Esc vuelve, las flechas pasan a la siguiente y «Reproducir» la abre en el reproductor del sistema |
| **VID 8.3** | Pulsar un director, un actor o un género lleva a sus obras | En su paso |

`VID 8.2` (edición en la propia ficha), descartado el 06/12/2026: se edita solo en el inspector (V13).

**Plan de `VID 8.1`** (borrador del 10/12/2026, por afinar con el autor: lo retoma con un modelo que tiene en la cabeza y las variantes de abajo):

- **Qué enseña, sin internet**: lo que ya hay. De la obra, el título, el tipo y el año; lo del archivo en ella (el episodio, destacado, «S01E01 · Pilot»; la parte; la versión); la duración del archivo («2 h 57 min»); los datos técnicos y las pistas, con los textos del inspector (`video_values`); y el archivo (nombre, tamaño y carpeta). La imagen, el fotograma de la caché (el cartel, con `VID 4.2`). Los campos vacíos no salen (es un documento, no filas fijas como el inspector) y no hay textos de lo que aún no existe. La sinopsis, el director y el reparto, cuando haya datos (`VID 6` y `7`); la lista de episodios de una serie, en `VID 9`.
- **Cómo se monta** (propuesta): una pieza nueva en `ui_helpers/widgets/`, con la barra de botones encima y el documento (`QTextBrowser`), que muestra el archivo actual de la cuadrícula, como `SingleMediaView`. El HTML, en un módulo sin Qt, con su autoprueba (los tamaños de letra que falten, con su nombre en `theme_fonts`). Los datos, con `fetch_video_stats` y `fetch_work_stats` (ya existen: los usa el inspector), en segundo plano. Cada módulo dice qué página enseña su vista individual (Vídeo, la ficha); el controlador de las vistas atiende las teclas de la ficha como las de la vista individual; en `main_window_controller.py`, solo crearla.
- **Por decidir** (con la recomendación del asistente):
  1. **El aspecto.** Tres variantes de partida, dibujadas con la ventana fuera de pantalla y los datos del catálogo del autor (solo lectura), a 983 × 875 px (su zona central), con «El Padrino 1 - 4K HDR», «Breaking Bad» 1x01 y «El Faro»: **A**, «Cartel a la izquierda» (como VisualDivX: el fotograma a la izquierda y, a la derecha, el título, la línea de la obra y los apartados Vídeo, Audio, Subtítulos y Archivo; «Reproducir», en una barra encima); **B**, «Fotograma arriba» (como Kodi o Jellyfin: el fotograma ancho y recortado arriba; el título con «Reproducir» en la propia ficha, y los datos en dos columnas); **C**, «Como el inspector» (una columna centrada: el fotograma pequeño y el título arriba y una fila por dato, con las etiquetas del inspector; «Reproducir», en una barra encima). Las capturas (una hoja con todas y cada una suelta) y el guion que las hace, fuera del proyecto: `C:\Users\javie\Desktop\TEMPORAL\0 PYTHON - ARCA MEDIA\Variantes VID 8.1`.
  2. **En qué módulos**: solo en Vídeo (en el Catálogo, la vista individual sigue con el fotograma en grande; la ficha se ve en el inspector).
  3. **La rueda con una ficha que no cabe**: las flechas pasan siempre de archivo; la rueda pasa de archivo si la ficha cabe y la desplaza si no (como la foto a 1:1); Re Pág y Av Pág la desplazan. Con los datos de hoy caben las tres variantes (de 508 a 737 px de alto); importará con la sinopsis y el reparto.
  4. **«Reproducir»**: en una barra encima (A y C) o en la propia ficha (B); desactivado si el archivo no está disponible, con el motivo en el texto emergente. El atajo: Intro (un Intro abre la ficha y otro la reproduce, como en Kodi o Jellyfin; hoy no hace nada en la vista individual), Espacio (libre) o ninguno por ahora.
  5. **«Títulos»**: al entrar, nada cambia (una película de un archivo, su ficha; una serie, sus episodios, y en cada uno, la suya); con las flechas, de obra en obra; en una serie, la ficha del episodio que representa la tarjeta, con cuántos tiene.
- **Partes**: `8.1a`, la ficha (la página, el HTML con los datos de hoy, el módulo que la elige, las teclas y el foco); `8.1b`, «Reproducir» (el botón, el reproductor del sistema y el atajo).

### Fase VID 9 — Series a fondo

| Paso | Objetivo |
|---|---|
| **VID 9.1** | Los episodios en la ficha de la serie; título y sinopsis de cada episodio, descargados |
| **VID 9.2** | Progreso: episodios vistos de cada temporada; «siguiente episodio» |

### Fase VID 10 — Extras (sin orden)

Sagas en la barra; tráiler (el `.nfo`, en `VID 7.6`); un proveedor para eventos deportivos; obras sin archivo («lo que quiero ver» o lo que está en un disco guardado; por pensar con el autor si se permiten, §10.5). Importar el catálogo actual del autor (`Listado.xlsx`, o en CSV: el año, «Vista» y los comentarios; los datos técnicos ya se leen de los archivos), opcional («no me preocupa mucho», el autor, 07/12/2026): sus películas no llevan año en el nombre y el listado sí, así que, si se hace antes de `VID 7.3`, identificarlas en internet sería más certero.

### Fase VID 11 — Estadísticas

Pedida por el autor el 06/12/2026. Pasos, por definir (§9.1): por ejemplo, cuántas obras y cuántas horas, por año, por género o por director, vistas y sin ver.

### Fase VID 12 — Exportar e imprimir

Pedida por el autor el 06/12/2026: la ficha o una lista de obras, en PDF o similar. Pasos, por definir (§9.1). El HTML de la ficha (§9) puede ser la base. Y **la lista en CSV** (el autor, 07/12/2026), como su `Listado.xlsx` (§5): una fila por archivo, con el título, el año, visto y los datos técnicos, para guardar o llevar los datos fuera. Qué columnas (si las de la vista de lista, `GEN 18.2`), en su paso.

### Decisiones

Tomadas con el autor el 16/11/2026 (V1 a V11), el 06/12/2026 (V12 a V14) el 07/12/2026 (V15 a V22), el 08/12/2026 (V23 a V29), el 09/12/2026 (V30 a V33) y el 10/12/2026 (V34 y V35); el porqué, en [DECISIONES.md](DECISIONES.md). Lo que queda abierto se cierra en su paso.

| | Qué | Decidido |
|---|---|---|
| **V1** | La ficha, por obra o por archivo | **Por obra** (tabla propia). Los archivos se asignan solos; una tarjeta por obra, en la vista de obras (§10.2, V28) |
| **V2** | El servicio web | TMDb, como proveedor intercambiable. **Antes de `VID 7.1`, comprobar sus condiciones para el uso interno de la empresa**; si no valen, otro proveedor |
| **V3** | Qué se guarda fuera del catálogo | En el `.arca.json`: identificación, visto y lo editado a mano. El archivo de vídeo no se escribe. La ficha completa, en los `.nfo` exportados (V22, `VID 7.6`) |
| **V4** | Visto / no visto | Por archivo (cada episodio); desde una tarjeta agrupada, a todos sus archivos |
| **V5** | Tipos de obra | Película, serie, documental, evento deportivo y otro. Añadir uno es una línea en `kinds.py`. Con episodios o sin ellos, cualquiera (V16) |
| **V6** | `ffmpeg` / `ffprobe` en `tools/` | Sí: `ffmpeg` para los fotogramas (`VID 4.1`) y `ffprobe` para los datos técnicos (`VID 1.1`, 08/12/2026: mejor que ExifTool y sin instalar MediaInfo; §5). En `tools/ffmpeg/`, el `ffmpeg.exe` y el `ffprobe.exe` del autor (gyan.dev «full»: AV1 y HDR, §8), copiados el 07/12/2026 |
| **V7** | Reproducir | Con el reproductor del sistema |
| **V8** | Secciones de la barra | Las de §9; el orden, en `VID 5` |
| **V9** | Episodios con ficha propia (título, sinopsis, fecha) | Sí, después de las películas (`VID 9`) |
| **V11** | Acciones sobre una tarjeta agrupada | A todos los archivos de la obra (§10.3) |
| **V12** | Dónde se lee la ficha | En la vista individual de Vídeo, como un documento: HTML generado desde el tema en un `QTextBrowser`, de solo lectura (§9) |
| **V13** | Dónde se edita la ficha | Solo en el inspector, una fila por campo, como «Audio»; `VID 8.2` descartado (§9) |
| **V14** | Funciones añadidas | Estadísticas (`VID 11`), exportar o imprimir (`VID 12`) y las fotos del director y de los actores (`VID 7.5`) (§12) |
| **V15** | Qué es del archivo y qué de la obra | Cada uno, lo suyo (§2.1): el archivo, su título, su fecha, los datos técnicos y lo personal; la obra, su ficha, con su propio título y su año (del nombre, a mano o de internet). Nada de la obra se copia en `media_items`. Vídeo muestra, ordena y filtra por el título y el año de la obra en todas partes, también con una carpeta elegida (una parte o una versión, con cuál es detrás). La temporada, el número y el título del episodio son de la ficha |
| **V16** | El tipo y los episodios | Por separado (§10.1): el tipo dice qué es la obra y cualquiera puede tener episodios (una docuserie es un documental con episodios; «Series» muestra todas las que tienen). De entrada, con episodios, serie; si no, película; se cambia a mano, también en muchas a la vez |
| **V17** | Leer el nombre | Las reglas de §10.1, con el esquema del autor (película sin año, «Serie T1/Serie 1x01», « - 4K HDR») y los estándares (`S01E01`, «Temporada 1», Plex). El nombre de la serie, de la carpeta. Cada carrera de F1, su obra. Las reglas, como datos, fáciles de ampliar. Completadas el 08/12/2026 (`VID 1.2`): la serie con el nombre de la descarga, las carpetas sin marca de temporada y la lista de versiones |
| **V18** | Comentarios | Sí, de cada archivo (no de la obra: cada versión tiene su codificación), en `media_items.user_notes` y en el `.arca.json` (`VID 6.7`) |
| **V19** | Dónde se guarda visto / no visto | En `media_items.play_count` (> 0 = visto) y `last_played_at` (cuándo), sin columnas nuevas (§4); la interfaz solo dice «Visto» o «No visto» |
| **V20** | Versiones sin año | Se juntan por el título cuando el nombre lleva la marca de versión («El Padrino 1 - 4K HDR»), aunque estén en otra carpeta u otro disco, si hay una sola obra con ese título (§10.1): una ficha; cada archivo, con lo suyo |
| **V21** | Una obra sin archivos | Se borra, con su cartel, su fondo y sus créditos (§10.5); salvo las obras sin archivo creadas a propósito (`VID 10`). Las personas sin obras, también; los géneros se conservan |
| **V22** | Dónde se guarda la ficha completa | En el catálogo, y fuera, en los `.nfo` (con sus imágenes) que se exportan junto a cada vídeo cuando se quiere; al añadir un vídeo con `.nfo`, se importa (§7, `VID 7.6`, con sus ajustes, confirmados: el cartel y el fondo, cuándo se importa, lo que no se conoce, con el vídeo al renombrar, mover y eliminar, y el escáner). El `.arca.json` sigue con lo de V3. Ni toda la ficha en el `.arca.json` (crecería y se reescribiría con cada cambio) ni un archivo propio que se escriba solo (más que mantener) |
| **V23** | Los datos técnicos: de dónde y cómo se guardan | Solo de `ffprobe`, una fuente por dato (sin él, «No disponible»); lo del vídeo, en `video_details`, y cada pista, en `video_tracks`, sin JSON ni resúmenes; normalizados al leer (los códecs de `ffprobe` con la variante aparte, el idioma con dos letras, números, los forzados por la marca de la pista, el HDR con todas sus marcas); nada editable hasta `VID 6.2` (§4 y §5) |
| **V24** | El esquema de las obras (`VID 2.1`) | Los países y las productoras, un texto con «; », como el género y el artista de Música (los países, con sus códigos ISO); la barra de filtros separará esos campos, también en Música (aplazado en `VID 3.3` al paso que los rellene: V33). Los géneros y las personas, en sus tablas. `edited_mask`, un bit por campo. El tipo y el papel, sin `CHECK`. Un archivo con varios episodios, el primero y el último. La marca de las obras sin archivo, en `VID 10` (§10.5) |
| **V25** | Crear y enlazar las obras (`VID 2.2`) | Solo se enlazan los archivos sin obra: renombrado o movido, un archivo sigue en su obra. El que sale de Vídeos se suelta (y su obra, si se queda sin archivos, se borra). Una obra se reconoce por los nombres de sus archivos, no por su título. Borrar las obras sin archivos, una función (`delete_orphan_works`), no un disparador de SQLite (desde `VID 8` borrará también el cartel y el fondo) |
| **V26** | El tipo de obra, a mano (`VID 2.3`) | Los textos: Película, Serie, Documental, Evento deportivo y Otro (en plural, para la barra: Películas, Series, Documentales, Eventos deportivos y Otros). Se cambia en el menú «Tipo de vídeo» de la cuadrícula, debajo de «Biblioteca» y como él (el actual, marcado), solo si todo lo elegido es un vídeo con obra; en el inspector, con «Ficha» (`VID 3.1` y `6.2`). Es de la obra: un episodio cambia su serie entera, y el mensaje cuenta todos sus vídeos. Lo elegido queda fijado (su bit en `edited_mask`), aunque sea el deducido; sin «Detectar automáticamente». En el `.arca.json`, con la identificación (`VID 6.6`). «Concierto», más adelante (una línea en `kinds.py`) |
| **V27** | La tarjeta con el título de la obra (`VID 3.4`) | En todos los módulos; sin obra, el nombre del archivo. Un episodio fuera de su serie, con el nombre de la serie («Lucky · S01E01», «Breaking Bad · S01E01 · Pilot», «… · S01E02-E03»); dentro de ella, sin él. La versión sin nombre, solo el título. Sin el año. Texto emergente de dos líneas: el título completo, con el año, y el nombre del archivo. Recortado por el final, sin la extensión; el episodio, nunca (primero su título; si no basta, la serie) (§10.2) |
| **V28** | Cómo se ven las obras (`VID 3.5`) | Lo elige el usuario con el botón de la vista, como en Música: la vista de obras (una tarjeta por obra; doble clic, sus archivos; Esc, de vuelta) o la cuadrícula (una por archivo), con cualquier fila de la barra, también una carpeta. Sustituye a agrupar según lo elegido en la barra. Adelantada al hito 1, desde las series (`VID 5.3`). El nombre de la vista y lo demás, V29 |
| **V29** | La vista «Títulos» (`VID 3.5`) | Se llama «Títulos», con una claqueta y sin atajo; es la de partida de Vídeo. Todas sus tarjetas iguales, tenga la obra uno o varios archivos: el título, sin versión ni año; en la insignia, «18 episodios» o la duración (la suma de las partes; de las versiones, una) y, con varios archivos que no son episodios, a su derecha, su número («2», desde el 09/12/2026); el texto emergente, «El Padrino 1 · Película · 2 versiones · 2:55:10». Doble clic: con varios archivos, entra en la obra (dentro, los episodios sin la serie: «S01E01 · Pilot»); con uno, la vista individual. La representa el primer episodio o, sin episodios, el archivo sin versión o la primera parte, con miniatura. Las acciones sobre la tarjeta, a todos sus archivos (V11). El cartel de una serie, en su tarjeta, con `VID 4.2`, que decide también el de sus episodios (§10.2 y §8) |
| **V30** | Las secciones del inspector (`VID 3.1`) | «Ficha» (la obra) y **«Vídeo»** (los datos técnicos del archivo; no «Técnico»: como «Audio» en Música), detrás de las comunes, como toda sección de una biblioteca; solo con la biblioteca Vídeos (los vídeos de Imagen, en «Metadatos») y también en el Catálogo (el inspector es el mismo en todos los módulos; lo que no se quiera ver allí, se oculta con el menú de las secciones). En «Ficha», el título de la obra (el del archivo, con `VID 6.2`), las filas siempre las mismas y el episodio en una sola («S01E01 · Pilot»). En «Vídeo», una fila por pista, todas a la vista, con su nombre y si es la predeterminada en el emergente; sin pistas, «Ninguno»; sin el dato, «No disponible»; las tasas, en kbps; con varios vídeos, lo común y «Varios», y la duración sumada |
| **V31** | El orden (`VID 3.2`) | «Título» (el de partida), «Año», «Duración», «Resolución» y los del archivo, sin «Hora de captura» (en una película es la fecha del archivo), como en Música. El título y el año, los de la obra (el título de ordenar, si lo tiene); la resolución, por los píxeles. Cada obra, junta y en su orden; la flecha invierte solo el primer criterio. Los artículos cuentan («El Padrino», en la E: para otra cosa, el título de ordenar) y los números, como texto, como en «Nombre» |
| **V32** | La resolución por clases (`VID 3.6`; idea del autor) | 4K (desde 3200 de ancho o 1800 de alto), FHD (1600 o 900), HD (1100 o 620) y SD (el resto), por el ancho o el alto, el que dé más; sin 8K. En «Vídeo», la fila «Resolución» (entre «Vídeo» y «Color»), con el tamaño y una insignia con la clase, con su descripción en el emergente («SD (definición estándar)», texto del autor); con varios, la insignia solo si todos son de la misma clase. Sin la proporción, de momento. La clase se calcula, no se guarda; la misma tabla, para el filtro (`VID 3.3`) |
| **V33** | Los filtros de Vídeo (`VID 3.3`) | El grupo «Vídeo», con tres apartados, como el inspector: «Ficha» (el título, el de la obra o, sin obra, el del archivo, también en «Texto» > «Todos los campos disponibles»; el tipo de vídeo; el año; la versión), «Formato» (la resolución, por sus clases de `VID 3.6`; el códec; el contenedor; la profundidad de color; HDR, sí o no; la tasa de bits y la duración, en minutos) y «Pistas» (el códec del audio, el idioma del audio y el de los subtítulos: un vídeo cuenta en cada uno de los suyos). Una pista sin idioma, «Sin idioma definido» (el texto, del autor); sin pistas de esa clase, «Ninguno»; el códec del audio, por su nombre, sin la variante (Atmos, DTS-HD MA), y el primero del apartado (el autor, al verificarlo). Sin los fotogramas por segundo (el autor: no aporta). Columnas de «Metadatos», todos menos el título, la tasa de bits y la duración; las de partida en Vídeo, «Tipo de vídeo», «Resolución» e «Idioma del audio». Los campos sin datos (género, director, reparto, país, productora, puntuación, visto) y la separación por «; » (V24), con el paso que los rellene |
| **V34** | La barra de Vídeo (`VID 5.1`) | Sin «Fechas», como en Música: la del archivo es la de la copia (en la muestra, 77 de 80, de 2025 y 2026). «Biblioteca - Vídeos», con sus filas de siempre y, debajo de «Selección rápida», «Sin ficha» (después, «No vistos»). Los tipos, en su propia sección, «Tipos», detrás de «Carpetas», en el orden del menú y solo los que tienen algo. Lo que cuenta cada fila: las secciones comunes («Biblioteca», «Carpetas»), archivos; las propias de Vídeo («Tipos», «Años» y las siguientes), títulos (las tarjetas de «Títulos», la vista de partida); el texto emergente, las dos cifras («10 títulos · 12 archivos»; el autor propuso las dos con un paréntesis: no cabe bien en la barra). «Sin ficha»: ni identificada en internet ni editada a mano, sin contar el tipo (el campo «Tiene ficha» de los filtros y las colecciones); qué edición cuenta, en `VID 6.2` (§9.1); exigir el cartel, descartado (un cartel solo no es una ficha; si importa, un filtro «Cartel: sí / no»). «Años»: por décadas ▸ años, del más reciente al más antiguo, con «Sin año» al final, plegada al principio |
| **V35** | La ficha, en la vista individual (`VID 8.1`) | Es la misma «Vista individual» (`CenterView.SINGLE`), con otra página: en Vídeo, al entrar se ve la ficha en lugar de la miniatura (el fotograma) en grande. El mismo botón, las mismas teclas (Intro, Esc, las flechas, la rueda, los botones laterales del ratón) y la misma vuelta: lo que pide §9 es lo que ya hace la vista individual. Qué página enseña cada módulo, en `VID 8.1`. `AUD 5.4` se hizo antes de todos modos (el autor: «si podemos hacer AUD 5.4 ya, mejor»; hecho y verificado el 10/12/2026) |

**Abierto**: **V10**, los textos del módulo («Ficha», «Identificar…», «Visto», «Agrupar en una obra»...): se proponen en cada paso. Lo que hay que decidir antes de cada paso del hito 1, en su fila del orden; lo de la interfaz que va más allá, en §9.1. **Los tipos propios** (idea del autor, 08/12/2026: «¿podríamos tener la posibilidad de añadir tipos personalizados desde las Opciones?»): se puede; por pensar, dónde se guardan (en el catálogo, con sus obras, o en las Opciones, que son de cada equipo), cómo se forma su clave y qué pasa con las obras de uno que se borra. `kinds.py` ya muestra tal cual una clave que no conoce.
