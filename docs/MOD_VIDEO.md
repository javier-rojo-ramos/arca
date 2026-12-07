# Arca Media — Módulo Vídeo: arquitectura y plan

> Documento del módulo Vídeo (`VideoModule`, biblioteca `video`: películas, series, documentales, eventos deportivos...). Tiene dos partes: **I, arquitectura** y **II, planificación** (fases y pasos, con los códigos `VID` de [PENDIENTE.md](PENDIENTE.md)).
> **Estado (16/11/2026): diseño acordado con el autor (propuesta del asistente, aprobada); sin implementar.** El 06/12/2026 se empezó a perfilar con el autor la interfaz (§9: dónde se lee la ficha y dónde se edita) y las funciones (§12); el 07/12/2026, qué es del archivo y qué de la obra (§2 y §4, V15); **en curso**: lo que queda abierto, en §9.1. Todo lo de la parte I que no esté en «Punto de partida» es lo PREVISTO: cuando un paso se entregue, su parte se corrige aquí y pasa a los demás documentos. Las decisiones, al final. Si el código y este documento no coinciden, manda el código.
> Índice: [INDEX.md](INDEX.md). Decisiones: [DECISIONES.md](DECISIONES.md) (16/11/2026).

## Resumen

**Objetivo** (el autor, 16/11/2026): catalogar películas, series, documentales, eventos deportivos...; verlos como las fotos o la música (por carpetas, género, director, visto / no visto, puntuación, y con la valoración, la marca y el color de siempre); y mostrar de cada uno una **ficha**, que se descarga de la web (sobre todo en películas y series) y se completa a mano. Al estilo de VisualDivX o EMDB.

**Las ideas del diseño**:

1. **La ficha es de la obra, no del archivo.** Una película suele ser un archivo, pero una serie son muchos, y una película puede venir en dos partes o en dos versiones. La ficha (título, sinopsis, reparto, cartel) vive en una tabla de **obras**; cada archivo apunta a la suya y, si es un episodio, dice su temporada y su número.
2. **Una tarjeta por obra, sobre la cuadrícula de siempre.** Las obras salen solas de los archivos (por el nombre y la carpeta). En los listados de títulos se ve una tarjeta por obra (un archivo que la representa); al entrar en una serie, sus episodios. Todo lo que ya funciona (valoración, marca, color, palabras clave, selección, filtros, colecciones) sigue siendo por archivo (§10).
3. **Géneros y personas, en tablas propias desde el principio**: navegar por director, por actor o por género es el centro del módulo (a diferencia de Música, donde las listas empiezan como texto).
4. **Lo descargado entra como una edición más** (decisión del 14/11/2026): un proveedor de fichas intercambiable entrega los mismos campos que se editan a mano; no hay un segundo mecanismo.
5. **El archivo de vídeo no se escribe.** La ficha y lo personal (visto, lo editado a mano) se guardan en el catálogo y, para sobrevivir a recrearlo, en el `.arca.json` de la carpeta. Escribir dentro de un MKV o un MP4 es lento y casi ningún programa lo lee (V3).
6. **Primero útil sin internet**: datos técnicos, título y año sacados del nombre, ficha a mano y visto / no visto; la descarga llega después y rellena lo mismo.
7. **La ficha se lee en el centro y se edita en el inspector** (06/12/2026): la vista individual de Vídeo es la ficha completa, como un documento; el inspector, una fila por campo, como «Audio» (§9).
8. **El archivo y la obra, cada uno con sus datos** (07/12/2026): el título y la fecha del archivo son los suyos; la obra tiene su propio título y su año, que se sacan del nombre y se cambian a mano o desde internet. Vídeo muestra, ordena y filtra por los de la obra (§2).

---

# Parte I — Arquitectura

## 1. Punto de partida (lo que ya existe)

- **Bibliotecas**: los vídeos personales (móvil, cámara) son de la biblioteca Imágenes; las películas y series, de `video`. La clasificación está hecha (`core/catalog/libraries.py`): por la declaración de la carpeta, por el nombre (`S01E02`, año entre paréntesis, etiquetas de ripeo; un nombre de cámara gana a las etiquetas de ripeo desde el 06/12/2026), por los metadatos (cámara, una fecha que solo escribe una cámara o GPS → Imagen; más de 40 minutos sin cámara → Vídeo) y a mano (menú «Biblioteca»). En una carpeta declarada de vídeo solo se cataloga vídeo: los carteles sueltos no entran.
- **Extractor**: `core/metadata/video/` (ExifTool, `VIDEO_FIELDS_VERSION` 6), pensado para los clips: fecha, duración, tamaño girado, GPS, cámara, objetivo, `video_codec` y `frame_rate` (`video_details`). Comprobado con vídeos de iPhone, de una Nikon D3100 y AVI de compactas; con una película MKV, el 21/11/2026, solo la lectura básica (su códec, en `VID 1.1`).
- **Módulo**: `controllers/app_modules/video_module.py` (`VideoModule`, sobre `LibraryModule`), con la barra común (biblioteca, carpetas y fechas), cuadrícula y vista individual; orden `VIDEO_AUDIO_SORT_FIELDS`.
- **Tarjeta**: en la biblioteca Vídeos, proporción de cartel (2:3), con el marcador dibujado y la duración. Sin miniatura real.
- **Carpeta del catálogo**: `media_assets/posters` y `media_assets/backdrops` ya se crean (vacías). Decidido antes: los carteles viven en el catálogo, descargados.
- **Datos del usuario**: valoración, marca, color y palabras clave, en el `.arca.json` de la carpeta. El grupo «Vídeo» de las colecciones inteligentes existe vacío.
- **En el catálogo de prueba del autor** (06/12/2026, «Catálogo 5 PRUEBA»): 10 vídeos en la biblioteca Vídeos: 5 películas MKV (cuatro en una carpeta declarada de vídeo y Goldeneye, por durar más de 40 minutos) y 5 clips del móvil recomprimidos (`IMG_0389_HEVC.mp4`...), que la marca `HEVC` del nombre llevaba a Vídeos; desde `libraries` 1.6.0 van a Imagen al sincronizar sus carpetas.

## 2. Conceptos

| Concepto | Qué es | Dónde |
|---|---|---|
| **Archivo** | Un vídeo del disco. Lo que se selecciona, se valora y se marca | `media_items` + `video_details` |
| **Obra** | Lo que describe una ficha: una película, una serie (entera), un documental, un evento deportivo u «otro», en tantos archivos como sea | Tabla nueva (`video_works`) |
| **Tipo de obra** | `movie`, `series`, `documentary`, `sports`, `other`: clave en inglés, texto en español (como la actividad de los tracks) | `video_works.kind` |
| **Episodio** | Un archivo de una obra de tipo serie, con su temporada, su número y su título (datos de la ficha: V15) y, más adelante, su sinopsis | Columnas nuevas de `video_details` |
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
| Lo personal: valoración, marca, color, palabras clave, visto | |

- **Quién escribe**: el extractor, lo del archivo (como hoy); la obra, primero lo que se saca del nombre (un título y un año de partida, `VID 1.2`) y después el usuario o la descarga. Así, al releer los vídeos (al subir `VIDEO_FIELDS_VERSION`), el extractor no pisa nada de la ficha.
- **Qué se ve en Vídeo**: el título y el año **de la obra**, en todas partes (la tarjeta, el orden, la barra de filtros, las colecciones inteligentes y «Años»), también con una carpeta elegida en «Carpetas»; un archivo sin obra, con los suyos. El título del archivo se ve y se edita en el inspector («Metadatos»).
- **Los episodios**: la temporada, el número y el título del episodio se editan en «Ficha» y se descargan (`VID 9`); el título del episodio no es el del archivo. La tarjeta de un episodio: «S01E02 · El título del episodio».

## 3. Dónde vive cada cosa

| Qué | Dónde | Notas |
|---|---|---|
| Sacar título, año, temporada y episodio del nombre | `core/video/name_parser.py` (nuevo; sin Qt ni BD) | Amplía lo que `guess_video_library` ya reconoce |
| Tipos de obra y su traducción | `core/video/kinds.py` (nuevo) | Como `core/tracks/activities.py` |
| Proveedores de fichas | `core/video/providers/` (nuevo; sin Qt): una interfaz (`search`, `fetch`) y un módulo por servicio | Red solo aquí; intercambiable y configurable, como el enrutado de Tracks |
| Datos técnicos de película | `core/metadata/video/` (ampliar) | Audio, subtítulos, contenedor (§5) |
| Esquema | `core/catalog/catalog_schema.py`, una migración | §4 |
| Obras, géneros, personas: consultas y cambios | `core/catalog/video_works.py` (nuevo) | Reciben `conn`, sin `commit` |
| Descarga (trabajo largo) | Un trabajo de `JobManager` | Por lotes, con `cancel_event` |
| Imágenes de la ficha | `media_assets/posters`, `media_assets/backdrops` | Un archivo por obra |
| Miniaturas | `core/thumbnails/sources/`: `video_poster_source.py`, `video_frame_source.py` (nuevos) | El cartel primero; si no hay, un fotograma |
| Lo que sobrevive fuera del catálogo | `core/userdata/` (`folder_file.py`, `sync.py`) | §7 |
| Módulo y barra | `video_module.py`, `ui_helpers/sidebars/sections/` | Secciones en `section_registry.py` |
| Inspector | `ui_helpers/inspector/` (nuevos) | Secciones «Ficha», «Técnico» y «Cartel» (§9) |
| La ficha (vista individual de Vídeo) | `ui_helpers/widgets/` (nuevo) | HTML generado desde el tema en un `QTextBrowser`, con una barra de botones encima (§9) |
| Fotos del director y de los actores | `media_assets/people` (nuevo) | Una por persona, descargadas (`VID 7.5`) |
| Ventana «Identificar…» | `ui_helpers/dialogs/` + un controlador propio | Ventana, por ser por lotes |

## 4. Datos (propuesta, a cerrar en `VID 2.1`)

**`video_works`** (una fila por obra):

| Columna | Qué es |
|---|---|
| `id` | |
| `kind` | Tipo de obra |
| `title`, `original_title`, `sort_title` | Título, título original y título para ordenar («Padrino, El») |
| `year`, `release_date` | Año (del nombre, a mano o descargado) y fecha de estreno (descargada) |
| `overview`, `tagline` | Sinopsis y frase |
| `runtime_min` | Duración oficial |
| `countries`, `original_language`, `studio`, `certification` | País, idioma original, productora, clasificación por edades |
| `web_score`, `web_votes` | Puntuación de la web (0–10) y número de votos |
| `collection_name` | Saga («El Señor de los Anillos») |
| `provider`, `provider_id`, `imdb_id` | De dónde salió la ficha y sus identificadores |
| `poster_file`, `backdrop_file` | Archivos en `media_assets/` |
| `fetched_at`, `edited_mask` | Cuándo se descargó; qué campos ha cambiado el usuario (no se pisan al volver a descargar) |

**Géneros y personas** (como las palabras clave):

- `video_genres` (`id`, `name`) y `video_work_genres` (`work_id`, `genre_id`).
- `video_people` (`id`, `name`, identificador del proveedor, `photo_file`: su foto en `media_assets/people`, `VID 7.5`) y `video_credits` (`work_id`, `person_id`, `role`: `director` / `cast` / `writer`; `character`; `position`).

**`video_details`** (columnas nuevas, por archivo):

| Columna | Qué es |
|---|---|
| `work_id` | La obra del archivo |
| `season_number`, `episode_number`, `episode_title` | Si es un episodio. Datos de la ficha (V15): se editan en «Ficha» y se descargan; `episode_title` no es el título del archivo |
| `part_number`, `edition` | Parte (CD1, CD2) o versión («Montaje del director») |
| `watched`, `watched_at` | Visto / no visto y cuándo (dato del usuario, por archivo) |
| `container`, `audio_codec`, `audio_channels`, `audio_languages`, `subtitle_languages`, `bitrate`, `hdr` | Datos técnicos (§5) |

`media_items` no cambia y guarda **lo del archivo** (V15, §2.1): `title` (el título del archivo), `content_created_at` (la fecha del archivo), `duration`, `width` y `height`, escritos por el extractor como hoy. El título y el año de la obra **no se copian** en `media_items` (así se pensó el 16/11/2026, y el extractor los habría pisado al releer): Vídeo los lee de `video_works` para la tarjeta, el orden, los filtros y «Años».

**Puntuación**: dos cosas distintas. La **de la web** (0–10, de solo lectura) y la **personal**, que es la valoración de estrellas de siempre.

## 5. Lectura (datos técnicos)

El extractor de vídeo se amplía para lo que importa en una película: contenedor, códec y canales de audio, idiomas de audio y de subtítulos, tasa de bits, HDR. Sube `VIDEO_FIELDS_VERSION` (los vídeos se releen solos). A decidir en `VID 1.1` con películas reales (`inspect_cli`): si ExifTool lo da bien en MKV y MP4, o hace falta `ffprobe` (que llegará de todos modos con `ffmpeg` para los fotogramas, V6) o **MediaInfo** (`pymediainfo` y su biblioteca nativa; propuesta del autor el 25/11/2026, que ya la usa en otro programa para los datos técnicos de los vídeos). Si se elige MediaInfo, Música podría usarla de respaldo ([MOD_MUSICA.md](MOD_MUSICA.md) §4). Primera prueba, el 21/11/2026, con una MKV de `mkvmerge`: ExifTool da, por pista, el códec de vídeo (`Track1:VideoCodecID`, «V_MPEGH/ISO/HEVC»), los fotogramas por segundo, la tasa de bits (`BPS`), el audio (códec «A_AC3», canales e idioma) y los subtítulos (formato e idioma); de la MKV, hoy solo se leen los fotogramas por segundo. Los subtítulos sueltos (`.srt` junto al vídeo) se pueden contar sin catalogarlos.

**Un extractor nunca escribe datos del usuario** ni la biblioteca; tampoco la obra: la crea y la enlaza un paso aparte, tras la lectura (como `classify_pending_videos`).

## 6. La ficha: de dónde sale

1. **Del nombre** (`VID 2`): `name_parser` saca título, año, temporada y episodio de «El padrino (1972) 1080p.mkv» o de «Serie/Temporada 1/Serie S01E02.mkv» (también de las carpetas). Con eso se crea la obra, con un título y un año de partida, y se enlazan sus archivos (las reglas, en §10.1). Sin internet.
2. **A mano** (`VID 6`): cualquier campo de la ficha se edita en el inspector (§9); lo editado queda marcado y una descarga posterior no lo pisa.
3. **De la web** (`VID 7`): «Identificar…» busca la obra en el proveedor con el título y el año, enseña los candidatos (cartel, año, sinopsis) y, al elegir, descarga la ficha, el reparto, el cartel y el fondo. Por lotes: lo que coincide con claridad se propone solo; lo dudoso se revisa. Nada se descarga sin que el usuario lo pida.

**Proveedor**: una interfaz y un módulo por servicio; la clave de acceso, en Opciones (nunca en el repositorio). Los textos, en español. El servicio se decide en V2.

## 7. Qué se guarda fuera del catálogo

El catálogo se puede recrear volviendo a añadir las carpetas; lo que el usuario ha puesto no debe perderse. Propuesta (V3): en el `.arca.json` de la carpeta, por archivo, además de lo de hoy: **la identificación** (proveedor e identificador de la obra, tipo, temporada y episodio), **visto / no visto** y **los campos de la ficha editados a mano**. Lo descargado no se guarda fuera: con el identificador se vuelve a descargar.

Visto / no visto y los campos de texto de la ficha pasan por el mecanismo de edición que ya existe (`editable_fields.py`: campo de una tabla de detalles, sin XMP, solo de vídeo → `.arca.json`), como la actividad de un track.

## 8. Miniaturas

- **Cartel** (`VideoPosterSource`): si la obra tiene cartel, es la miniatura de sus archivos (la tarjeta 2:3 ya existe).
- **Fotograma** (`VideoFrameSource`, con `ffmpeg` en `tools/ffmpeg`, hacia el 10 % de la duración): cuando no hay cartel. Sirve también a los vídeos personales de Imagen (16:9).
- Al descargar o cambiar un cartel se rehacen las miniaturas de sus archivos. A decidir en su paso si hace falta subir `THUMBNAIL_VERSION`.

## 9. Interfaz

- **Barra izquierda**: «Biblioteca - Vídeos» (todos, por tipo —películas, series, documentales, eventos deportivos—, «No vistos», «Sin ficha» y «Selección rápida»), «Carpetas», «Series» (serie ▸ temporada), «Géneros», «Directores», «Reparto» y «Años» (el de la obra; si «Fechas» sigue en la barra, es la fecha del archivo: V15). Dadas de alta en `section_registry.py`. Las listas largas (reparto) llevan filtro, como la «Lista de palabras clave».
- **Centro, para recorrer**: la cuadrícula de carteles y la vista de lista (`GEN 18`).
- **Centro, para leer: la ficha es la vista individual de Vídeo** (`VID 8`; acordado el 06/12/2026, V12). La ficha completa de la película, el episodio o la obra, al estilo de VisualDivX: el cartel en grande, el título, el año, la duración, las puntuaciones, la sinopsis, el director y el reparto (con sus fotos, `VID 7.5`), los datos técnicos y, en una serie, sus episodios. De solo lectura. Se entra y se sale como en las fotos: doble clic, Intro o el botón «adelante» del ratón; Esc o «atrás» vuelve; las flechas y la rueda pasan a la siguiente.
  - **Cómo se dibuja**: como un documento, no como filas de etiqueta y valor. HTML generado desde el tema (colores y fuentes por su nombre, como el resto de la interfaz) en un `QTextBrowser`, con una barra de botones de Qt encima: «Reproducir» (abre el archivo en el reproductor del sistema, V7), «Visto» e «Identificar…». Así el texto se ajusta al ancho y se puede seleccionar y copiar; los enlaces llevan a las obras de un director, un actor o un género (`VID 8.3`), y el mismo HTML puede servir para exportar o imprimir (`VID 12`). No `QWebEngine`: es pesado, asíncrono y va en otro proceso (se queda para el mapa). El HTML de Qt es un subconjunto (tablas, sin flexbox): para una ficha basta.
  - Si es la misma vista individual de hoy (`CenterView.SINGLE`) con otra página o una vista propia, se decide en `VID 8.1`.
- **Inspector, para editar** (V13): una fila por campo, como «Audio» y «Metadatos», con una película o con varias a la vez. Aprovecha lo que ya funciona: las filas editables, «Varios» y el aviso «Edición múltiple», el de los cambios sin aplicar, el tabulador y las listas con sugerencias, como la de «Género». Secciones: «Ficha» (los campos de la obra y, en un episodio, los suyos), «Técnico» (de solo lectura) y «Cartel» (como la «Carátula» de Música). Hay dos títulos (V15): el de la obra, en «Ficha», y el del archivo, en «Metadatos»; los nombres de sus filas, en V10. En la ficha del centro no se edita: un solo sitio para editar, como en el resto de la aplicación. Visto / no visto: el botón de la ficha, una orden del menú y un atajo; se filtra en «Atributos».
- **Por qué así**, en pocas palabras: la barra izquierda es la navegación, que en Vídeo es lo principal, y todo cuelga de la cuadrícula común; una película se lee mucho más de lo que se edita. El detalle, en [DECISIONES.md](DECISIONES.md) (06/12/2026).
- **Orden, filtros y colecciones inteligentes** (grupo «Vídeo»): título y año (los de la obra; sin obra, los del archivo), duración, tipo, género, director, actor, visto, puntuación de la web, resolución, códec, idioma.
- **Ventanas**: «Identificar…» y la descarga por lotes.

### 9.1 Por perfilar (06/12/2026)

- **Qué campos se editan en el inspector**: en principio, todos (el autor); falta ver cuáles y cómo (los de la obra y los de cada archivo, los géneros y las personas). Antes de `VID 6`.
- **Una lista de títulos junto a la ficha**, como en EMDB: como la tira de fotos del mapa, pero vertical y en forma de lista, dentro del centro y con la misma selección que la cuadrícula. Más adelante (el autor).
- **La ficha, personalizable** (idea del autor): qué se ve y en qué orden, quizá con plantillas. Por decidir.
- **Estadísticas y exportar** (`VID 11` y `VID 12`): qué incluyen, dónde se ven y si son solo de Vídeo o comunes a todos los módulos.
## 10. Obras: cómo se forman y cómo se ven

Acordado con el autor el 16/11/2026. Añadir contenido no cambia: se leen carpetas y entran archivos. **Las obras no las crea el usuario: salen de los archivos.** Con películas de un solo archivo no se nota nada: cada archivo tiene su obra y su ficha, y la palabra «obra» no aparece en la interfaz.

### 10.1 Cómo se asigna cada archivo a su obra

Tras leer los metadatos, un paso automático (como `classify_pending_videos`) agrupa los vídeos de la biblioteca Vídeos por su nombre y su carpeta:

| Caso | Regla | Resultado |
|---|---|---|
| `El padrino (1972) 1080p.mkv` | Sin marca de episodio ni de parte | Una obra de tipo película, con ese título y ese año: un archivo, una obra |
| `Serie/Temporada 1/Serie S01E02.mkv` | Marca de episodio (`S01E02`, `1x02`) | Obra de tipo serie; su nombre, el texto anterior a la marca o el de la carpeta; los episodios con el mismo nombre comparten obra |
| `Ben-Hur (1959) CD1.avi` y `… CD2.avi` | Marca de parte, con el mismo título y año, en la misma carpeta | Una obra con dos partes |
| Dos archivos con el mismo título y año (1080p y 4K) | Mismo título **y** año | Una obra con dos versiones; sin año, no se juntan |

Cuando la regla se equivoca, se corrige a mano sobre la selección: **«Agrupar en una obra»**, **«Separar»** y cambiar la temporada y el número de un episodio. Lo corregido se guarda en el `.arca.json` (§7) y el paso automático no lo vuelve a tocar.

### 10.2 Qué muestra la cuadrícula

- **La tarjeta muestra siempre el título de la obra** (V15): el de la película o la serie; en un episodio, «S01E02 · El título del episodio»; en una parte o una versión, detrás, cuál es («Ben-Hur · Parte 1», «… · Montaje del director»; acordado el 07/12/2026), para distinguirlas cuando se ven por separado, con una carpeta elegida. Qué pone una versión sin nombre, en su paso.
- **En los listados de títulos** («Todos», «Películas», «Series», un género, un director...): **una tarjeta por obra**. Una película es su tarjeta de siempre; una película en dos partes, una tarjeta; una serie, una tarjeta con su cartel y un número («24 episodios»). «Películas» es así la lista de películas, en la cuadrícula o en la vista de lista (`GEN 18`), con una fila por película.
- **Al entrar en una serie** (doble clic, Intro, o serie ▸ temporada en la barra): sus episodios, una tarjeta por archivo.
- **Con una carpeta elegida en «Carpetas»** (la sección de la barra, que solo muestra carpetas): sus archivos, una tarjeta por archivo, sin agrupar, como ahora; cada una con el título de su obra (V15).

No hace falta una cuadrícula nueva: la consulta devuelve **un archivo representante por obra** (el primer episodio, la primera parte) y el recuento. La tarjeta sigue siendo un archivo: la selección, los filtros y las colecciones funcionan igual.

### 10.3 Acciones sobre una tarjeta que agrupa varios archivos

Estrellas, marca, color, visto / no visto y palabras clave **se aplican a todos los archivos de la obra**: en una película en dos partes es lo natural; en una serie equivale a valorar o marcar como vista la serie entera, y dentro cada episodio se puede cambiar por separado. La tarjeta agrupada muestra el valor común, o ninguno si sus archivos difieren (como «Varios» en el inspector).

### 10.4 En el plan

Primero, solo películas: un archivo, una obra, la cuadrícula como está (el esquema ya lleva la tabla de obras). La tarjeta agrupada, «Agrupar» y «Separar» llegan con las series (`VID 5.3`), sobre la tarjeta agrupada común (`GEN 17`, que usará también Ebooks).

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
| Datos técnicos: contenedor, códecs, pistas de audio y de subtítulos con su idioma, HDR | `VID 1.1` |
| Ficha descargada: sinopsis, director, reparto, géneros, cartel, fondo, puntuación | `VID 7` |
| Editar a mano, también varias obras a la vez | `VID 6` (en el inspector, §9) |
| Navegar y agrupar por género, director, actor, año o saga | `VID 5`, la barra de filtros y las colecciones; las sagas, `VID 10` |
| Series: temporadas, episodios, progreso | `VID 5.3` y `VID 9` |
| Visto / no visto y valoración personal | `VID 6.1`; las estrellas, hecho |
| Una película en varias partes o versiones | La obra (§10) |
| Reproducir; el tráiler | V7; el tráiler, `VID 10` |
| Catalogar discos que no están conectados | Hecho (ubicaciones desconectadas) |
| Lista de deseos (obras sin archivo) | `VID 10` |
| Estadísticas | `VID 11` (añadida el 06/12/2026) |
| Exportar o imprimir (PDF o similar) | `VID 12` (añadida el 06/12/2026) |
| Fotos del director y de los actores | `VID 7.5` (añadida el 06/12/2026) |

**No elegidas por ahora** (06/12/2026): notas personales de la obra, varios fotogramas en la ficha y los soportes físicos (DVD, estantería, préstamos).

---

# Parte II — Planificación

Cada paso deja la aplicación funcionando. Hasta `VID 6` no hace falta internet.

### Fase VID 1 — Datos técnicos y nombre

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 1.1** Datos técnicos de película | Ampliar el extractor (contenedor, audio, subtítulos, tasa de bits, HDR); la siguiente `VIDEO_FIELDS_VERSION`; migración con las columnas | `inspect_cli` con películas reales (MKV, MP4, AVI); los clips de Imagen, igual |
| **VID 1.2** Leer el nombre | `core/video/name_parser.py`: título, año, temporada, episodio, parte | Autoprueba con una lista de nombres reales del autor |

### Fase VID 2 — Obras

| Paso | Objetivo | Aceptación |
|---|---|---|
| **VID 2.1** El esquema | `video_works`, géneros, personas, créditos y las columnas de `video_details` (una migración) | Un catálogo existente pasa solo al esquema nuevo |
| **VID 2.2** Crear y enlazar | Tras leer los metadatos, cada vídeo de la biblioteca Vídeos tiene su obra, con las reglas de §10.1 (episodios, partes y versiones comparten la suya) | Autoprueba; en el catálogo real, cada película con su título y su año |
| **VID 2.3** Tipo de obra | `core/video/kinds.py`; se deduce (episodio → serie; si no, película) y se cambia a mano | — |

### Fase VID 3 — Verlas

| Paso | Objetivo |
|---|---|
| **VID 3.1** Secciones «Ficha» y «Técnico» del inspector, de solo lectura: lo de la obra y los datos técnicos del archivo (con `VID 6`, «Ficha» se edita) |
| **VID 3.2** Orden propio: título (el de ordenar) y año de la obra, duración, resolución |
| **VID 3.3** Campos del grupo «Vídeo» en filtros y colecciones inteligentes |

### Fase VID 4 — Miniaturas

| Paso | Objetivo |
|---|---|
| **VID 4.1** Fotograma con `ffmpeg` (también para los vídeos de Imagen) |
| **VID 4.2** El cartel como miniatura, cuando la obra lo tiene (se ve con `VID 6.4` o `VID 7`) |

### Fase VID 5 — Navegar

| Paso | Objetivo |
|---|---|
| **VID 5.1** «Biblioteca - Vídeos» por tipo, «Sin ficha» |
| **VID 5.2** «Géneros», «Directores», «Reparto» y «Años» |
| **VID 5.3** Series: la sección «Series» (serie ▸ temporada), **la tarjeta agrupada** (una por obra en los listados, con su recuento; entrar muestra los episodios; las acciones, a todos sus archivos) y «Agrupar en una obra» / «Separar» (§10) |
| **VID 5.4** Listas que se recorren con las flechas (lo de `MUS 4.3`) |

### Fase VID 6 — Visto / no visto y ficha a mano

| Paso | Objetivo |
|---|---|
| **VID 6.1** Visto / no visto: botón, menú, atajo, filtro en «Atributos», «No vistos» en la barra; guardado en el `.arca.json` |
| **VID 6.2** Editar los campos de texto de la ficha en el inspector (en principio, todos; cuáles y cómo, en §9.1) |
| **VID 6.3** Editar géneros, director y reparto (cajas con sugerencias, como las palabras clave) |
| **VID 6.4** Poner el cartel a mano (arrastrar, «Elegir…», pegar) |
| **VID 6.5** Cambiar la temporada y el número de un episodio, la parte y la versión |
| **VID 6.6** Lo identificado y lo editado, en el `.arca.json`; se recupera al recrear el catálogo |

### Fase VID 7 — Descargar de la web

Antes: la base común de los servicios web (`GEN 19`) y los trabajos fuera del controlador principal (`GEN 15`).

| Paso | Objetivo |
|---|---|
| **VID 7.1** El proveedor (`core/video/providers/`): buscar y traer una ficha; Opciones > Vídeo (clave, idioma) |
| **VID 7.2** «Identificar…» para una obra: candidatos, elegir, descargar ficha, reparto, cartel y fondo |
| **VID 7.3** Por lotes: proponer las coincidencias claras, revisar las dudosas; en segundo plano y cancelable |
| **VID 7.4** «Actualizar la ficha» sin pisar lo editado a mano |
| **VID 7.5** Las fotos del director y de los actores (`media_assets/people`), para la ficha (añadido el 06/12/2026) |

### Fase VID 8 — La ficha (vista individual)

| Paso | Objetivo |
|---|---|
| **VID 8.1** La ficha completa en la vista individual de Vídeo, de solo lectura (HTML en un `QTextBrowser`, §9), con «Reproducir» |
| **VID 8.3** Pulsar un director, un actor o un género lleva a sus obras |

`VID 8.2` (edición en la propia ficha), descartado el 06/12/2026: se edita solo en el inspector (V13).

### Fase VID 9 — Series a fondo

| Paso | Objetivo |
|---|---|
| **VID 9.1** Los episodios en la ficha de la serie; título y sinopsis de cada episodio, descargados |
| **VID 9.2** Progreso: episodios vistos de cada temporada; «siguiente episodio» |

### Fase VID 10 — Extras (sin orden)

Sagas en la barra; tráiler; importar y exportar `.nfo` (para Kodi, Jellyfin y similares); un proveedor para eventos deportivos; obras sin archivo («lo que quiero ver» o lo que está en un disco guardado).

### Fase VID 11 — Estadísticas

Pedida por el autor el 06/12/2026. Pasos, por definir (§9.1): por ejemplo, cuántas obras y cuántas horas, por año, por género o por director, vistas y sin ver.

### Fase VID 12 — Exportar e imprimir

Pedida por el autor el 06/12/2026: la ficha o una lista de obras, en PDF o similar. Pasos, por definir (§9.1). El HTML de la ficha (§9) puede ser la base.

### Decisiones

Tomadas con el autor el 16/11/2026 (V1 a V11), el 06/12/2026 (V12 a V14) y el 07/12/2026 (V15); el porqué, en [DECISIONES.md](DECISIONES.md). Lo que queda abierto se cierra en su paso.

| | Qué | Decidido |
|---|---|---|
| **V1** | La ficha, por obra o por archivo | **Por obra** (tabla propia). Los archivos se asignan solos y la cuadrícula muestra una tarjeta por obra (§10) |
| **V2** | El servicio web | TMDb, como proveedor intercambiable. **Antes de `VID 7.1`, comprobar sus condiciones para el uso interno de la empresa**; si no valen, otro proveedor |
| **V3** | Qué se guarda fuera del catálogo | En el `.arca.json`: identificación, visto y lo editado a mano. El archivo de vídeo no se escribe. `.nfo`, solo importar y exportar (`VID 10`) |
| **V4** | Visto / no visto | Por archivo (cada episodio); desde una tarjeta agrupada, a todos sus archivos |
| **V5** | Tipos de obra | Película, serie, documental, evento deportivo y otro. Añadir uno es una línea en `kinds.py` |
| **V6** | `ffmpeg` / `ffprobe` en `tools/` | Sí para los fotogramas; para los datos técnicos, solo si ExifTool no basta (se ve en `VID 1.1`, junto con MediaInfo) |
| **V7** | Reproducir | Con el reproductor del sistema |
| **V8** | Secciones de la barra | Las de §9; el orden, en `VID 5` |
| **V9** | Episodios con ficha propia (título, sinopsis, fecha) | Sí, después de las películas (`VID 9`) |
| **V11** | Acciones sobre una tarjeta agrupada | A todos los archivos de la obra (§10.3) |
| **V12** | Dónde se lee la ficha | En la vista individual de Vídeo, como un documento: HTML generado desde el tema en un `QTextBrowser`, de solo lectura (§9) |
| **V13** | Dónde se edita la ficha | Solo en el inspector, una fila por campo, como «Audio»; `VID 8.2` descartado (§9) |
| **V14** | Funciones añadidas | Estadísticas (`VID 11`), exportar o imprimir (`VID 12`) y las fotos del director y de los actores (`VID 7.5`) (§12) |
| **V15** | Qué es del archivo y qué de la obra | Cada uno, lo suyo (§2.1): el archivo, su título, su fecha, los datos técnicos y lo personal; la obra, su ficha, con su propio título y su año (del nombre, a mano o de internet). Nada de la obra se copia en `media_items`. Vídeo muestra, ordena y filtra por el título y el año de la obra en todas partes, también con una carpeta elegida (una parte o una versión, con cuál es detrás). La temporada, el número y el título del episodio son de la ficha |

**Abierto**: **V10**, los textos del módulo («Ficha», «Identificar…», «Visto», «Agrupar en una obra»...): se proponen en cada paso. Y lo que se está perfilando, en §9.1.
