# Arca Media — Herramientas y pruebas

> Autopruebas de cada módulo, ventanas que se pueden abrir solas y herramientas de diagnóstico (ExifTool, miniaturas, GPX).
> Índice: [INDEX.md](INDEX.md).

**Entorno** (Windows, desde la raíz del proyecto): todo se ejecuta con el Python de `.venv` (`.venv\Scripts\python.exe`; en macOS y Linux, `.venv/bin/python`); en este documento, `python` es ese. Ruff se instala aparte (no está en `.venv`).

```
python -m venv .venv                                                            # crear el entorno (una vez)
.venv\Scripts\python.exe -m pip install -r requirements.txt                     # instalar las dependencias
.venv\Scripts\python.exe main.py                                                # arrancar la aplicación
.venv\Scripts\python.exe -m pip freeze | Out-File -Encoding ascii requirements.txt  # regenerar requirements.txt (PowerShell)
```

Al regenerar `requirements.txt` desde PowerShell no se usa `>`: en Windows PowerShell 5.1 lo escribe en UTF-16 y Git lo trata como binario. Tampoco `-Encoding utf8`, que en la 5.1 pone una marca invisible (BOM) al principio: pip la entiende, pero Git ve cambiada la primera línea. Los nombres de los paquetes no llevan acentos, así que `ascii` deja el archivo en UTF-8 sin marca, como está.

**Todas las autopruebas de una vez** (16/11/2026; `scripts/run_selftests.py`): busca los módulos con autoprueba, lanza cada una en su proceso (varias a la vez; unos 20 segundos en total) y dice cuáles fallan, con el final de su salida. No ejecuta las que abren una ventana (su lista `WINDOWED`: **una autoprueba nueva que abra una ventana se añade ahí**); las demás entran solas, sin lista que mantener. Termina con código 0 si todas pasan.

**Prueba de humo de la ventana principal** (18/11/2026; `scripts/smoke_main_window.py`, unos 5 segundos): `main_window_controller.py` no tiene autoprueba (abre ventanas). Este guion crea la ventana de verdad con la plataforma `offscreen` de Qt (no se ve nada), con `settings.json` en una carpeta temporal (comprueba que es así antes de empezar: nunca toca lo del autor) y un catálogo de prueba con 30 fotos inventadas, y recorre lo que conecta el controlador: abrir el catálogo, añadir la carpeta (lectura y miniaturas), valorar una foto (escrita en su XMP: necesita ExifTool), regenerar miniaturas, eliminar del catálogo, sincronizar tras borrar una foto fuera (el resumen ofrece quitarla), quitar del catálogo una subcarpeta vacía en el disco (se elimina también del disco; lo que sobra va a una papelera simulada, nunca a la del sistema), «Eliminar del disco» la única foto de otra subcarpeta (la foto, a la papelera simulada; la carpeta se queda, en el disco y en el árbol: `CAT 5`), «Cambiar nombre...» de una foto (la ventana responde sola; el disco, el catálogo y el registro de operaciones vacío), «Cambiar nombre...» de una carpeta con su subcarpeta elegida en la barra (la carpeta en el disco, las rutas en el catálogo, y lo elegido y la cuadrícula con la ruta nueva), soltar esa foto sobre la raíz de la ubicación (movida; sus carpetas, vacías, se quedan), «Crear nueva carpeta...» en la raíz con la foto elegida en la cuadrícula (la carpeta, creada, con la foto), «Crear nueva carpeta...» sin incluir lo elegido (vacía, en el disco y en el árbol), que en cada módulo y cada una de sus vistas las barras de arriba y de abajo del centro caben en su ancho mínimo (el del `.ui`, 860 px) y las barras laterales no se mueven (desde el 09/12/2026; si falla, dice qué barra pide cuánto: hay que subir el mínimo del `.ui`, [DECISIONES.md](DECISIONES.md)) y cerrar. Si falla por algo que no es de la prueba (p. ej. al crear la ventana), enseña el error entero. Falla si algo no llega a tiempo, si sale un aviso de error o si una excepción llega a `sys.excepthook`. Se lanza antes y después de tocar el controlador (las refactorizaciones de `GEN 15`). `--conservar` deja la carpeta temporal para mirarla. Termina con código 0 si todo va bien. Escribe en UTF-8 también con la salida redirigida (a un archivo o a otra orden; desde el 10/12/2026: antes fallaba en el paso 9 al escribir «→», [TRAMPAS.md](TRAMPAS.md)). Desde el 09/12/2026, a los 2 s crea también el mapa, escondido, como la aplicación: Chromium escribe unas líneas «Failed to create GLES3 context» (la plataforma `offscreen` no tiene GPU), que no son un fallo.

```
python scripts/run_selftests.py                 # todas
python scripts/run_selftests.py core.tracks     # solo las que contienen ese texto
python scripts/run_selftests.py --list          # qué ejecutaría, sin ejecutar nada
```

**Autopruebas** (desde la raíz del proyecto; cada una termina con "Autoprueba finalizada correctamente"). Las que dicen «una ventana» (`organize_bar`, `theme_style`, `map_layer_dialog`) y las de `--ventana` se quedan abiertas hasta que alguien las cierra:

```
# config
python -m config.app_config_manager                            (settings.json en una carpeta temporal: BOM, UTF-16, dañados, la copia .bak, el fsync, lo que no se puede leer ni guardar y el registro de 'set'; sin Qt)
python -m config.app_modules                                   (la ficha de cada módulo: claves, orden, bibliotecas de 'core', iconos e iniciales; sin Qt)

# core.jobs
python -m core.jobs.progress

# core.database
python -m core.database.db_manager

# core.catalog
python -m core.catalog.availability
python -m core.catalog.catalog_backup
python -m core.catalog.catalog_builder
python -m core.catalog.catalog_lock                            (lanza un segundo proceso que coge el candado y lo mata: se suelta solo)
python -m core.catalog.catalog_opener
python -m core.catalog.catalog_schema
python -m core.catalog.catalog_folders
python -m core.catalog.catalog_summary                         (el resumen para Opciones > Catálogo: vacío, por biblioteca y tipo con los ausentes, la fecha en UTC, la carpeta por partes, un enlace que no se sigue, una carpeta que no se puede leer)
python -m core.catalog.catalog_writer
python -m core.catalog.color_labels
python -m core.catalog.empty_folders
python -m core.catalog.filter_presets
python -m core.catalog.folder_importer
python -m core.catalog.folder_removal
python -m core.catalog.folder_scanner
python -m core.catalog.folder_tree
python -m core.catalog.grid_filter
python -m core.catalog.grid_orders
python -m core.catalog.grid_source
python -m core.catalog.keywords                                (árbol, asignar y quitar, caja de texto, gestionar el árbol, recuentos)
python -m core.catalog.libraries
python -m core.catalog.media_detector
python -m core.catalog.geotagging                              (ubicar, mover y quitar recordando lo de antes; deshacer)
python -m core.catalog.map_queries                             (el mapa ve lo mismo que la cuadrícula; 20 000 puntos)
python -m core.catalog.cover_changes                          (un catálogo en memoria con MP3 mínimos: cambiar la carátula de unas canciones; las que se saltan, con su motivo; una de solo lectura; el catálogo al día; otra vez, borrar, cancelar y los mensajes)
python -m core.catalog.audio_stats                             (datos de las canciones seleccionadas: una, un álbum, de dos álbumes, sin leer, una foto)
python -m core.catalog.cover_stats                             (la carátula de las canciones seleccionadas: una, un álbum, distintas, con y sin, ninguna, otro tipo, lo que no son canciones, en trozos)
python -m core.catalog.cover_export                            (la carátula de una canción, tal cual, para copiarla o extraerla: JPEG y PNG, «folder.jpg», el porqué si no se puede, guardarla sin dejar el temporal)
python -m core.catalog.track_stats                             (datos de los tracks seleccionados: uno, varios, ruta planificada, lo que no es un track)
python -m core.catalog.track_detail                            (el recorrido completo de un track y su perfil, o por qué no: no está, sin conexión, ausente en el catálogo o en el disco, no es un GPX, sin puntos; sin Qt)
python -m core.catalog.media_queries
python -m core.catalog.media_removal                           (papelera simulada: nunca toca la del sistema)
python -m core.catalog.metadata_values                         (cada fila filtra lo que cuenta)
python -m core.catalog.missing_items
python -m core.catalog.relocation                             («Localizar...» una ubicación: carpetas de verdad, la muestra, los solapes, la del catálogo, el disco que vuelve entre medias)
python -m core.catalog.scan_filter
python -m core.catalog.selection_metadata
python -m core.catalog.selection_summary
python -m core.catalog.smart_fields
python -m core.catalog.smart_rules
python -m core.catalog.storage_locations
python -m core.catalog.system_collections
python -m core.catalog.album_rows                             (vista de álbumes: agrupar, orden, disco y pista, carátula, valores comunes, el origen de cada álbum cuenta lo mismo, filtro)
python -m core.catalog.work_rows                              (vista «Títulos»: agrupar por obra, orden dentro, miniatura, episodios, duración, el origen de cada obra cuenta lo mismo, filtro)
python -m core.catalog.music_browse                            (Artistas y Años: agrupar, ordenar, recopilatorios; cada fila muestra lo que cuenta)
python -m core.catalog.timeline                                (cada fila muestra lo que cuenta)
python -m core.catalog.user_collections
python -m core.catalog.video_works                             (las obras de Vídeo: las reglas, sin BD, y en un catálogo en memoria: enlazar, un episodio nuevo a su serie, salir de Vídeos, las obras sin archivos, cambiar la biblioteca a mano, el tipo a mano, la obra de cada archivo para la cuadrícula)
python -m core.catalog.video_works carpeta_o_catalogo.db       (diagnóstico, solo lee: cómo se agruparían en obras los vídeos de una carpeta, o las obras de un catálogo)
python -m core.catalog.video_browse                            (la barra de Vídeo, VID 5.1: «Tipos» en el orden del menú y sin los vacíos, títulos y archivos, cada fila igual a lo que cuenta la cuadrícula, «Sin ficha» sin contar el tipo, qué orígenes son de «Tipos»; «Años», décadas ▸ años y «Sin año», y sus orígenes; catálogo en memoria)
python -m core.catalog.video_record                            (los datos de la ficha de un vídeo, VID 8.1a2: lo del archivo, con su carpeta completa, y lo mismo que el inspector; en la raíz de su ubicación, sin obra; uno que ya no está; catálogo en memoria)
python -m core.catalog.video_stats                             (datos técnicos de los vídeos seleccionados: uno, dos con lo común y «Varios», las pistas en su orden, sin ffprobe, lo que no es un vídeo; la ficha: una película, episodios, uno doble, varios, sin obra)

# core.file_ops
python -m core.file_ops.moves
python -m core.file_ops.naming

# core.metadata
python -m core.metadata.exiftool_extractor
python -m core.metadata.exiftool_runner
python -m core.metadata.field_spec
python -m core.metadata.camera_makers
python -m core.metadata.image.extractor
python -m core.metadata.image.fields
python -m core.metadata.image.pillow_extractor
python -m core.metadata.inspect_cli --autoprueba
python -m core.metadata.keyword_tags                           (palabras clave de las etiquetas de ExifTool: rutas y sueltas)
python -m core.metadata.processor
python -m core.metadata.track.extractor
python -m core.metadata.track.gpx_reader
python -m core.metadata.track.inspect_cli ruta.gpx    (diagnóstico de GPX: resumen y desnivel con varios umbrales)
python -m core.metadata.audio.extractor                       (con mutagen: las fechas, de lo leído a las columnas y, de punta a punta, un catálogo con un MP3 y un FLAC mínimos)
python -m core.metadata.audio.inspect_cli canción_o_carpeta [--resumen] [--bruto] [--json salida.json]   (diagnóstico de canciones, para comparar con Mp3tag; sin autoprueba)
python -m core.metadata.video.extractor                       (con ExifTool y ffprobe simulados: los datos técnicos y las pistas, la cancelación entre vídeos, sin ffprobe y un archivo que no entiende; con ffmpeg, un MKV creado con él, de punta a punta)
python -m core.metadata.video.fields
python -m core.metadata.video.rules
python -m core.metadata.video.technical                       (salidas de ffprobe de la muestra del autor: MKV 4K HDR, Dolby Vision con HDR10+, AVI, MP4 de F1, MKV sin tasa, forzados sin ese nombre; MOV del iPhone con carátula, Dolby Vision perfil 5, WebM y salidas vacías o rotas)

# core.thumbnails
python -m core.thumbnails.cache
python -m core.thumbnails.full_image                          (el original entero, derecho y en sRGB; RAW con ExifTool simulado)
python -m core.thumbnails.generator
python -m core.thumbnails.imaging
python -m core.thumbnails.job
python -m core.thumbnails.sizes
python -m core.thumbnails.sources.audio_cover_source          (con mutagen: la portada, sin portada la primera imagen, sin carátula, dañadas, ausente y la escalera de punta a punta)
python -m core.thumbnails.sources.video_frame_source          (el fotograma: el de `FRAME_POSITION`, hoy el 25 %; sin duración o sin fotograma ahí, el primero; HDR con ajuste de tono y, si falla, sin él; sin ffmpeg; con ffmpeg, vídeos de prueba creados con él: los cuatro tamaños, el HDR y uno dañado)

# core.video
python -m core.video.codecs                                   (los nombres de los contenedores y de los códecs de vídeo y de audio, con su variante: «TrueHD Atmos», «DTS-HD MA»; los que no están en la lista)
python -m core.video.ffmpeg_runner                            (la salida de ffprobe, los filtros, dónde se buscan; con ffmpeg, vídeos de prueba creados con él: tamaño, HDR, píxeles de la tele, girado, más allá del final, dañado y plazo, y las pistas de un MKV con audio y subtítulos forzados; sin él, solo lo demás)
python -m core.video.kinds                                    (los tipos de obra: la lista, el tipo de una obra nueva y los textos)
python -m core.video.languages                                (los códigos de idioma: dos y tres letras, IETF, sin idioma y desconocidos; el nombre en español de todos)
python -m core.video.name_parser                              (nombres de la colección del autor y de las convenciones habituales: películas, versiones, partes, descargas y episodios)
python -m core.video.name_parser carpeta                      (diagnóstico: lo que se lee del nombre de cada vídeo de la carpeta; solo los nombres, no abre los archivos)
python -m core.video.resolution                               (las clases de resolución: los tamaños de la muestra, los límites de cada clase, un 4:3 y un recorte ancho, un 8K, sin tamaño)

# core.maps
python -m core.maps.tile_layers                                (capas del mapa: claves, direcciones, teselas válidas; sin red)
python -m core.maps.tile_store                                 (caché de teselas: rutas, caducidad, tope de tamaño; sin red)
python -m core.maps.geocoding                                  (buscar lugares: las peticiones y las respuestas de Nominatim y de CartoCiudad, el reparto de la dirección, ¿lleva número de portal?, los nombres en mayúsculas, ¿es lo escrito? (calle, pueblo, erratas), la zona del mapa y el historial; sin red)
python -m core.maps.geocoding_client                           (con un transporte de mentira: cabeceras, errores, una por segundo desde varios hilos, cancelar; qué se pregunta y en qué orden con los dos servicios (los casos del autor: Castelar, Torla, «Slaazar»...), también si uno falla; los certificados; sin red, menos de 1 s)

# ui_helpers.map
python -m ui_helpers.map.map_types                             (marcadores, tracks y rectángulos del mapa; sin Qt)
python -m ui_helpers.map.map_view                              (MapView con un fondo simulado, y la función de la página que busca el punto del track bajo el ratón, ejecutada con el motor de JavaScript de Qt; sin ventana)
python -m ui_helpers.map.map_view --ventana                    (una ventana: el mapa de verdad, con marcadores, tracks y tarjetas de prueba para soltar; descarga teselas)

# ui_helpers.record (la ficha de Vídeo, VID 8.1)
python -m ui_helpers.record.record_context                     (los datos de la ficha: una película con los textos del inspector, uno sin obra ni datos técnicos, un episodio; todos los campos, aunque vacíos; la básica se dibuja con los tres; sin ventana)
python -m ui_helpers.record.record_templates                   (las fichas: la básica con los datos de hoy y con todo (cartel, créditos, puntuaciones, los 3 primeros géneros, «Todo el reparto»), los datos escapados y sin «safe», una ficha que hereda, un campo que no existe (también en un «if» y en una que hereda), sintaxis, sin plantilla, sin fin, prohibido y de Python: la básica, con el aviso y su archivo y línea; si falla la básica, la página del error; una ficha cambiada se vuelve a leer; sin Qt)
python -m ui_helpers.record.record_theme                       (las variables del tema en CSS, la cabecera con la letra y las cifras, y que la ficha básica solo usa variables que existen y no lleva colores sueltos; sin ventana)

# core.tracks
python -m core.tracks.geodesy                                  (distancias sobre la Tierra)
python -m core.tracks.simplify                                 (contorno de un track: simplificación, tope de puntos, polilínea)
python -m core.tracks.gpx_document                             (lector completo del GPX: recorrido y documento, GPX 1.0 y 1.1, extensiones, waypoints, rutas, errores; el mismo recorrido que el extractor)
python -m core.tracks.profile                                  (perfil de elevación: los totales, idénticos a los del extractor con GPX inventados; suavizado, pendiente, tramos, cursor y trozos que dibujar; 50 000 puntos en menos de un segundo)
python -m core.tracks.activities                               (lista de actividades: claves, variantes, textos en español, lo que no se reconoce; sin Qt)

# core.audio
python -m core.audio.codecs                                   (nombres de los formatos: los de la lista y uno que no está)
python -m core.audio.picture_types                            (tipos de imagen: los 21 de ID3 y FLAC, los que se ofrecen; con mutagen, sus números)
python -m core.audio.tag_map                                  (tabla campo ↔ etiqueta: completa y sin repetidos; varios valores escritos a mano; la pista con dos cifras)
python -m core.audio.tag_reader                               (con mutagen: crea un MP3 y un FLAC mínimos; ID3 v2.3, v2.4 y v1, APEv2, sin etiquetas, Vorbis, MP4 e imágenes en memoria; lo que no se lee)
python -m core.audio.cover_image                              (sin archivos: la imagen de una carátula; JPEG y PNG pequeños, tal cual; grandes, otros formatos, CMYK, girados y de 16 bits, a JPEG de 1 200 px como mucho; la transparencia sobre blanco; el primer fotograma de una animada; lo que no es una imagen; su tamaño y profundidad; ¿es una imagen?; su tamaño, de la cabecera, y si es cuadrada, con un 10 % de margen; una copiada de una canción, tal cual)
python -m core.audio.id3v1                                    (sin archivos: componer y leer el ID3v1, ida y vuelta; adaptar lo editado a sus límites; solo cambia lo editado)
python -m core.audio.genres                                   (con mutagen, sin archivos: la lista de géneros y los que se quedan fuera, entre los dos los 192 de ID3v1; los nombres ingleses, los de mutagen; los españoles, únicos, sin «/» ni «;» y leídos por mutagen como texto; el orden alfabético; el número de ID3v1 de cada nombre, en inglés y en español, sin que ninguno pise a otro; las dos partes del desplegable, sin los iguales)
python -m core.audio.write_base                               (sin archivos: lo editado, comprobado y limpio; la interfaz de una familia)
python -m core.audio.tag_writer                               (con mutagen: crea MP3, FLAC, Ogg, Opus y M4A mínimos y escribe en ellos: ID3v2.3 con de todo, ID3v1 y APEv2; ID3v2.4; sin etiquetas; solo ID3v1; ID3v2.2; lo que no vale, solo lectura, marcos repetidos, el original que cambia y la comprobación que falla, sin tocar el original; Vorbis: un FLAC con otros nombres de los campos, «3/12» y sin comentarios, un Ogg Vorbis con la carátula en varias páginas y un Opus, mínimos; MP4: un M4A sin relleno, con «gnre», la carátula de tipo «implícito» y capítulos (el audio se desplaza), otro con relleno (no se mueve) y otro sin etiquetas; uno fragmentado y uno con un «meta» sin etiquetas, que no se escriben; y que la comprobación nota si mutagen vuelve a escribir lo no editado o cambia el audio; la pista y el disco con dos cifras, también en un ID3v2 nuevo, y «Rock;Pop;» escrito a mano; el comentario de dos líneas, con «\r\n» en MP3, FLAC y M4A; la carátula de un MP3: sustituida, borrada, sin portada, sin imágenes, con lo editado a la vez, solo ID3v1 y varias portadas; la de FLAC, en su bloque, con otro de contraportada; la de Ogg, con un valor ilegible; la de Opus, con lo editado; la de M4A, con la «implícita»: poner, otra vez, PNG, borrar)
python -m core.audio.tag_set                                  (sin mutagen: el texto del tipo de etiqueta, ida y vuelta, la tabla de en qué etiquetas se escribe al editar y la preferida de las Opciones)

# core.userdata
python -m core.userdata.editable_fields                        (las etiquetas que se escriben son las mismas que se leen; el año de las canciones, con su precisión y su origen)
python -m core.userdata.folder_file
python -m core.userdata.policy
python -m core.userdata.sync                                   (ExifTool; ida y vuelta completa; los escritores de 'writers.py', un archivo repartido entre dos destinos y un MP3: sus etiquetas al archivo y lo demás al .arca.json, también el año, que al releer no se pisa; y el año de un WAV, en el .arca.json como número)
python -m core.userdata.audio_fields                           (sin archivos: qué columnas van a las etiquetas de una canción; lo pendiente, para el motor; las parejas)
python -m core.userdata.xmp_writer                             (ExifTool)

# controllers
python -m controllers.app_modules.center_views                 (vistas del centro y MapOptions; sin Qt)
python -m controllers.app_modules.library_module               (base de los módulos de una biblioteca: lo leído para la barra, la vuelta a «Todos», una sección de más con su filtro; catálogo en memoria, sin ventana)
python -m controllers.app_modules.module_view_state            (orden, vista y filtro por módulo, guardar y recuperar; sin Qt)
python -m controllers.center_view_controller                   (página, botones, deslizador y navegación con teclas y con la rueda, también M, G y Esc con el mapa e Intro y G en su tira de fotos, y los botones laterales del ratón, también en una tira de verdad, que no selecciona con ellos; sin vista individual pero con mapa (Tracks), el aviso de llevar el archivo al mapa; con un host de mentira; sin ventana)
python -m controllers.filter_controller                        (barra <-> filtro con un host de mentira, Ctrl+L, Ctrl+F, fila de Texto, vista individual; sin ventana)
python -m controllers.filter_preset_controller                 (ajustes del módulo, el que coincide, elegir, restaurar, guardar y reemplazar, con host y configuración de mentira y las preguntas cambiadas; sin ventana)
python -m controllers.folder_actions                           (solo el texto del aviso)
python -m controllers.locate_actions                           («Localizar...»: algo en marcha, cancelar, ninguno, no existe, localizar, el disco que vuelve; selector y mensajes de mentira, base de datos y carpetas de verdad; sin ventana)
python -m controllers.sidebar_visibility                       (barras laterales: lo guardado, el menú y F7/F8, Tab también en un campo de texto, el teclado al ocultar, «Ocultar barra»; sin ventana)
python -m controllers.undo_history                             (el historial de deshacer: orden, tope, vaciar, Ctrl+Z en la ventana; sin ventana)
python -m controllers.track_profile_controller                 (la banda del perfil: ninguno, varios, uno, el que llega, el mismo otra vez, el que falla y por qué, de la memoria, el botón, no disponible, el alto y lo guardado; la sincronización con un mapa de mentira: punto ámbar en los dos sentidos, no con el contorno, el tramo, Esc; con la página de verdad y un lector de mentira; sin ventana)
python -m controllers.track_detail_controller                  (recorrido completo del track activo: lo que se da al mapa, memoria, respuestas tardías, catálogo cerrado; con un gestor de mentira; sin ventana; la lectura, en core.catalog.track_detail)
python -m controllers.map_search_controller                    (la caja de búsqueda del mapa con un módulo, un mapa y unos ajustes de mentira, sin red: visible solo con el mapa, encuadrar, recientes sin pedir, no encontrado, errores, lo que llega tarde)
python -m controllers.map_framing                              (el encuadre del mapa de cada módulo: recordar, otro origen, JSON; sin Qt)
python -m controllers.folder_import                            (añadir: elegir, «¿Qué contiene?», añadir, leer, recargar y resumen; cancelar al elegir; sincronizar con ausentes y quitarlos o mantenerlos; una importación a la vez; errores; recorrido cancelado; quitar ausentes desde el menú; con base de datos, mensajes y diálogos de mentira; sin ventana)
python -m controllers.cover_actions                            (cambiar o borrar la carátula: los textos, una canción sin preguntar, varias con su aviso, borrar siempre, lo que no es una imagen, algo en marcha, una imagen no cuadrada, los avisos al terminar; copiar y extraer: tal cual, en «folder.jpg», sin extensión, lo que no se puede leer o guardar; sin ventana)
python -m controllers.video_work_actions                       (el menú «Tipo de vídeo»: el mensaje, en singular y plural, el aviso al inspector, nada que cambiar, un error y el catálogo cerrado; base de datos de verdad, menú y modelo de mentira; sin ventana)
python -m controllers.file_actions                             (cambiar nombre: la ventana, el plan y el trabajo; una carpeta (se mira, ventana, plan, trabajo y, al terminar, los módulos antes que la cuadrícula); mover a una carpeta (textos, confirmación, trabajo; otro catálogo, no); mover una carpeta (las variantes de la confirmación, el motivo, el trabajo, la de destino desplegada, cancelar y algo en marcha); nueva carpeta (la ventana con lo elegido, el motivo y otra vez, el trabajo y la de encima desplegada; sin nada elegido, el aviso y sin ventana); nombre ocupado, el motivo y la ventana otra vez; varios, algo en marcha o ausente; al terminar o fallar; con coordinador, base de datos, mensajes y ventana de mentira; sin ventana)
python -m controllers.remove_actions                           (el aviso de la papelera; eliminar del catálogo y del disco; cancelar; con algo en marcha; quitar una carpeta; al terminar o fallar; con coordinador, base de datos y mensajes de mentira; sin ventana)
python -m controllers.job_coordinator                          (las reglas del encadenado de los trabajos: lectura → miniaturas → escritura, lectura y escritura por turnos, cancelada, archivos cambiados fuera, otra pasada de miniaturas, eliminar espera lo demás y lo relanza tras la ventana, cambiar la carátula (y la relectura de las cambiadas), fallos, barras, la pregunta de los pendientes y la opción, regenerar, cerrar; con gestor, base de datos y mensajes de mentira; sin ventana)
python -m controllers.metadata_progress                        (ventana «Leyendo metadatos»: lectura corta sin ventana, larga tras el tiempo y tras otra modal, avance, cancelar, fallo, cambio de gestor y gestor destruido; con gestor y ventana de mentira; sin ventana)
python -m controllers.metadata_filter_controller               (columnas de partida, qué se recuenta, respuestas tardías, alto guardado, con host, modelo y BD de mentira; sin ventana)

# ui_helpers
python -m ui_helpers.dialogs.filter_presets_dialog             (subir, bajar, arrastrar, cambiar el nombre con vacío y repetido, eliminar, restaurar los de fábrica; sin ventana. Con --ventana, la ventana con los de fábrica y uno más)
python -m ui_helpers.dialogs.new_folder_dialog                 (el aviso con lo elegido; la caja y la línea del motivo fija; otra vez con lo escrito; sin ventana)
python -m ui_helpers.dialogs.map_layer_dialog                  (una ventana: «Añadir capa», con lo que no vale dicho debajo)
python -m ui_helpers.dialogs.rename_dialog                     (el aviso con o sin el .xmp; la caja: el nombre seleccionado, el motivo si no vale, el botón; una carpeta: el nombre entero y sus archivos; sin ventana)
python -m ui_helpers.dialogs.smart_collection_dialog           (crear y editar, añadir y quitar reglas y grupos, recuento y recuentos tardíos, errores en rojo, lo elegido; sin ventana. Con --ventana, la ventana con un contador simulado y un aviso de ejemplo)
python -m ui_helpers.helpers.header_buttons                    (el aspecto del «+» de las cabeceras; sin ventana)
python -m ui_helpers.helpers.image_sources                     (de lo que se suelta o se pega: un archivo de imagen, una imagen en PNG o nada; «Copiar carátula»: pegada, tal cual; sin ventana)
python -m ui_helpers.helpers.gpu_composition                   (ventanas que NO se muestran en pantalla: con la plataforma real, la preparada nace con la GPU y no se rehace)
python -m ui_helpers.helpers.app_icon                          (los archivos del icono de cada sistema, sin carpeta de iconos y los tamaños que trae el icono; sin ventana)
python -m ui_helpers.helpers.card_glyphs                       (dibuja marcadores e indicadores en una imagen; sin ventana)
python -m ui_helpers.helpers.track_appearance                  (colores de los tracks y pendiente del perfil guardados: validación y lo que se guarda)
python -m ui_helpers.helpers.profile_style                     (estilo del perfil: franjas de la pendiente por inclinación, con y sin histéresis; estilos que no se pueden dibujar)
python -m ui_helpers.helpers.profile_format                    (marcas redondas de los ejes, números en español, textos de los totales, del tramo y del cursor)
python -m ui_helpers.helpers.track_outline                     (el recorrido de un track en su tarjeta: encaje con su proporción y dibujo sobre una imagen; sin ventana)
python -m ui_helpers.helpers.card_marks                        (dibuja las marcas en una imagen; las estrellas, en el cuadrado del carácter de antes, al 100 % y al 150 %; sin ventana)
python -m ui_helpers.helpers.grid_selection                    (las filas elegidas, por tramos, como las de 'selectedIndexes'; la fila que se muestra; sin ventana)
python -m ui_helpers.helpers.keyword_menu                      (lógica del menú de los árboles de palabras clave; sin ventana)
python -m ui_helpers.helpers.theme_colors                      (contraste y formato de los colores del tema; marcas legibles sobre la banda)
python -m ui_helpers.helpers.theme_fonts                       (Inter registrada, en px, la SemiBold como negrita, los símbolos de la interfaz y que no hay ninguna fuente suelta en su código, en la página del mapa ni en la ficha básica de Vídeo; sin ventana)
python -m ui_helpers.helpers.theme_qss                         (la hoja general, solo con colores del tema)
python -m ui_helpers.helpers.theme_style                       (colores de los indicadores y una ventana con todos sus estados)
python -m ui_helpers.helpers.ui_stall_watchdog                 (el argumento '--vigilante'; el sitio y el texto de un bloqueo; dos bloqueos de verdad, con time.sleep y con un bucle de Python, con su pila y el resumen; sin ventana)
python -m ui_helpers.helpers.zoom_geometry                     (cuentas del zoom 1:1 de la vista individual; sin Qt)
python -m ui_helpers.layout.section_registry                   (registro de secciones de las barras: lo de hoy, altas y rechazos; sin Qt)
python -m ui_helpers.layout.section_layout                     (colocación de las secciones: mover, ocultar, plegar, restaurar, guardar y fusionar con el registro; sin Qt)
python -m ui_helpers.layout.section_layout_model               (el modelo: guarda y avisa en cada cambio, con una configuración de mentira; sin ventana)
python -m ui_helpers.inspector.editable_row                    (cajas editables; con una lista de sugerencias abierta, sus teclas; sin ventana)
python -m ui_helpers.inspector.unapplied_edit                  (salir de una caja con un cambio sin aplicar: aplicar, preguntar o nada según por qué y a dónde va el foco; la pregunta con su opción, «Varios» y «No volver a mostrar»; sin ventana ni settings.json)
python -m ui_helpers.inspector.cover_section                   (la sección «Carátula»: el «+» y su menú, lo que sale en gris y por qué, pegar, borrar y soltar una imagen; copiar y extraer, de la que se enseña; sin ventana)
python -m ui_helpers.inspector.work_section                    (la sección «Ficha» con un catálogo en memoria: una película, episodios, dos, «Varios» en gris y de vuelta, sin datos; sin ventana)
python -m ui_helpers.inspector.video_values                    (los textos de «Vídeo» y de «Ficha»: los nombres, una película, HDR, varios vídeos, sin ffprobe, la insignia de la resolución; los de la ficha: la línea del archivo en la obra y la duración larga; sin Qt)
python -m ui_helpers.inspector.video_section                   (la sección «Vídeo» con un catálogo en memoria: una película, dos (con la insignia de la resolución), las filas de pista que sobran, sin datos, el emergente de una línea recortada; sin ventana)
python -m ui_helpers.inspector.choice_value                    (la caja con lista: las sugerencias sin mayúsculas ni acentos, con «;» las del valor que se escribe, Intro, Tab, Esc, lo escrito tal cual, la lista entera con su raya y el actual, el clic en una fila, F4, la flecha que cierra, «Varios»; sin ventana)
python -m ui_helpers.inspector.formatting
python -m ui_helpers.inspector.keyword_editor_section         (las sugerencias; salir con un cambio sin aplicar: preguntar, «Cancelar», Tab, otro programa, solo la forma; sin ventana)
python -m ui_helpers.inspector.metadata_fields                 (todas las vistas sobre una foto y un vídeo de ejemplo)
python -m ui_helpers.inspector.metadata_section                (su aviso «Edición múltiple»; sin ventana)
python -m ui_helpers.inspector.value_parsing                   (lo escrito en las cajas del GPS, la altitud y la dirección; sin Qt)
python -m ui_helpers.inspector.audio_values                    (las cajas de «Audio»: lo que enseñan y lo escrito, con sus avisos; sin Qt)
python -m ui_helpers.inspector.audio_section                   (las cajas de «Audio»: aplicar, «Varios» con su aviso, lo que no vale, otra selección; sin ventana)
python -m ui_helpers.sidebars.sections.music_sections          (textos de los álbumes, filas, orígenes, textos emergentes y lo desplegado; sin ventana)
python -m ui_helpers.sidebars.sections.video_sections          (las secciones «Tipos» y «Años»: nombres, números, textos emergentes, orígenes; lo desplegado de «Años»; lo que lee «Sin ficha»; sin ventana)
python -m ui_helpers.sidebars.sections.date_section            (textos de las fechas, árbol, orígenes y lo desplegado; sin ventana)
python -m ui_helpers.sidebars.folder_drag                      (arrastrar una carpeta: qué filas se pueden arrastrar, desplegar al pararse encima, desplazar la barra cerca del borde; con la plataforma offscreen, sin ventana)
python -m ui_helpers.models.album_cards                       (los textos de la tarjeta de un álbum)
python -m ui_helpers.models.work_cards                        (los textos de la tarjeta de una obra en «Títulos»: películas, versiones, partes, series, sin duración; el número de la segunda insignia)
python -m ui_helpers.models.video_cards                       (los textos de la tarjeta de un vídeo con obra: películas, versiones, partes, episodios, dentro de una obra, sin obra; el código del episodio)
python -m ui_helpers.models.full_image_loader                  (caché temporal: la mayor miniatura, sin miniatura, memoria, otro tamaño ('wanted'); sin ventana)
python -m ui_helpers.models.original_image_loader              (el original entero y derecho en RGB32, solo el último pedido, cancelar, archivo que no existe; sin ventana)
python -m ui_helpers.widgets.attribute_filter_row              (clics en marcas, estrellas, colores, selección rápida y tipos; operador; dibujo; sin ventana)
python -m ui_helpers.widgets.filter_bar                        (pestañas, «Ninguno», candado, paneles y controles a la derecha; sin ventana)
python -m ui_helpers.widgets.map_search_box                    (la caja de búsqueda del mapa: Intro una sola vez, recientes, «Borrar...», Esc, flechas, la lupa, la lista tan ancha como «Borrar...»; sin ventana)
python -m ui_helpers.widgets.filter_preset_button              (texto del botón, menú, ✓, qué se puede pulsar; sin ventana)
python -m ui_helpers.dialogs.settings_page                     (la base de las páginas de Opciones: los apartados, las casillas de 'add_checkbox' (cargar, guardar solo lo cambiado, valores raros), las ayudas con y sin sangrado y 'run_in_background' y 'safe_callback' (el resultado y el OSError, en el hilo principal; con la página cerrada antes, nada y sin errores); no abre ninguna ventana)
python -m ui_helpers.dialogs.catalog_settings_page             (página «Catálogo»: los textos de las ubicaciones y los ausentes, las bibliotecas que salen, sin catálogo, el resumen al verse la página y una sola vez, «Mostrar en el Explorador», la consulta que falla, Opciones cerrada antes de las respuestas; con un catálogo de prueba y un gestor de prueba con la firma de 'execute_async'; no abre ninguna ventana)
python -m ui_helpers.dialogs.tracks_settings_page              (página «Tracks»: cargar, guardar solo lo cambiado, restaurar los colores, valores raros; no abre ninguna ventana)
python -m ui_helpers.dialogs.music_settings_page               (página «Música»: la de partida, guardar solo lo cambiado, abrir de nuevo, valores raros; no abre ninguna ventana)
python -m ui_helpers.dialogs.section_layout_page               (página «Paneles» de Opciones: casillas, orden, restaurar, aceptar y cancelar, con una configuración de mentira; sin ventana)
python -m ui_helpers.widgets.keyword_checklist
python -m ui_helpers.widgets.section_stack                     (secciones colocadas por el modelo: orden, visible y disponible, plegar, cambio de modo, restaurar; el menú y el clic derecho en la cabecera; arrastrar las cabeceras con eventos de ratón; sin ventana)
python -m ui_helpers.widgets.metadata_column                   (textos, selección, fechas, menú de campos y engranaje; sin ventana. Con --ventana, tres columnas de ejemplo en una ventana)
python -m ui_helpers.widgets.metadata_filter_panel             (columnas, añadir y quitar, qué recontar, alto y arrastre; sin ventana. Con --ventana, el panel sobre un catálogo de ejemplo en memoria, con la cascada)
python -m ui_helpers.widgets.organize_bar                      (lógica de la barra y la barra sola en una ventana)
python -m ui_helpers.widgets.recent_keywords
python -m ui_helpers.widgets.cover_image                       (el recuadro de la carátula: cuadrado, ajustada, apaisada, pequeña ampliada, el marcador, la raya; sin ventana)
python -m ui_helpers.widgets.single_media_view                 (dibuja en una imagen con un modelo de mentira; sin ventana)
python -m ui_helpers.widgets.single_view_zoom                  (lupa, caché pequeña, clic, arrastre, Z, Ctrl + rueda y rueda a 1:1, original de otro tamaño, ventana, vuelta a la ajustada; eventos a mano, sin ventana)
python -m ui_helpers.widgets.smart_rule_group                  (grupo nuevo, ida y vuelta, añadir y quitar reglas, la última no se quita, señales, errores; sin ventana)
python -m ui_helpers.widgets.smart_rule_row                    (cada tipo de valor de ida y vuelta, cambios de campo y de operador, sugerencias de palabras clave, [−]; sin ventana)
python -m ui_helpers.widgets.elevation_profile                 (el perfil dibujado en memoria: colores de cada franja, cursor, tramo, clic, señales y sin señales desde fuera, los tres modos de la pendiente, sin altitud, tamaños raros; sin ventana)
python -m ui_helpers.widgets.elevation_profile --ventana [archivo.gpx]   (una ventana: el perfil de un GPX, o de un track inventado con una pausa y un hueco sin altitud; modo de la pendiente, «mapa simulado» que mueve el cursor desde fuera, «Sin track» y las señales)
python -m ui_helpers.widgets.sort_control                      (lógica del control del orden; sin ventana)
python -m ui_helpers.widgets.text_filter_row                   (opciones, pausa al escribir, la «×», set_filter; sin ventana, tarda ~1 s)
python -m ui_helpers.widgets.view_buttons                      (lógica de los botones de vista; sin ventana)
```

El modelo, el delegado, `GridActions`, la barra lateral, `MediaGridView` y los módulos (`controllers/app_modules/`) (UI) no tienen autoprueba: se prueban a mano en la aplicación (qué falta por ver, en [ESTADO.md](ESTADO.md)). La ventana de opciones se puede abrir sola, sin el resto de la aplicación ni tocar `settings.json`: `python -m ui_helpers.dialogs.settings_dialog`. Lo mismo «¿Qué contiene esta carpeta?»: `python -m ui_helpers.dialogs.folder_content_dialog`. Y la ventana «Eliminar» (con una selección mixta inventada): `python -m ui_helpers.dialogs.remove_dialog`. La de «Leyendo metadatos», con un avance simulado (se cierra sola al llegar al final, o con «Cancelar»): `python -m ui_helpers.dialogs.metadata_progress_dialog --ventana` (sin `--ventana`, su autoprueba, sin ventana).

**Diagnóstico de metadatos** (solo lectura):

```
python -m core.metadata.inspect_cli foto.jpg                 # etiquetas clave por grupo
python -m core.metadata.inspect_cli foto.dng --todo          # todas las etiquetas
python -m core.metadata.inspect_cli foto.heic --campos       # lo que se guardaría en la BD, columna por columna
python -m core.metadata.inspect_cli foto.nef --json salida.json
python -m core.metadata.inspect_cli video.mov --todo         # todas las etiquetas de un vídeo
python -m core.metadata.inspect_cli video.mp4 --campos       # lo que se guardaría (media_items y video_details)
```

**Diagnóstico de miniaturas** (solo lectura; deja una caché de prueba en la carpeta de salida):

```
python -m core.thumbnails.inspect_cli foto.jpg foto.heic foto.dng --salida C:\Temp\prueba
python -m core.thumbnails.inspect_cli foto.dng --detalle          # qué vistas previas trae un RAW y cuál se usa
python -m core.thumbnails.inspect_cli foto.nef --tamanos 160,480
python -m core.thumbnails.inspect_cli pelicula.mkv movil.mov     # el fotograma de unos vídeos (origen video_frame o video_frame:hdr)
```

**Diagnóstico de la cola de la base de datos** (18/11/2026; `GEN 15.4`): las consultas de la interfaz y los trabajos largos comparten los 4 hilos de `db_manager` (cada trabajo ocupa uno mientras dura). En el registro de la sesión (`arca_<pid>.log`) sale cada tarea que esperó **100 ms o más** en la cola: «BD: «nombre» esperó N ms en la cola (X de 4 hilos ocupados al pedirla); duró M ms» (DEBUG), y al cerrar el catálogo o la aplicación, un resumen: «BD: N tareas; esperaron en la cola 100 ms o más: A; 300 ms o más: B; la que más, «nombre», N ms» (INFO). Para medir: durante una carga grande («Regenerar todas las miniaturas», sincronizar o añadir una carpeta grande), moverse por carpetas, colecciones, filtros y el inspector; al cerrar, mirar el resumen. Pocas o ninguna espera de 300 ms o más = la interfaz no espera por falta de hilos (`GEN 15.4` no hace falta todavía); muchas, sobre todo de consultas de la interfaz (no de los trabajos), = conviene hacerlo.

**Diagnóstico de la fluidez: el vigilante** (05/12/2026; auditoría, bloque 4; `ui_helpers/helpers/ui_stall_watchdog.py`): `.venv\Scripts\python.exe main.py --vigilante` (o `--vigilante=100`, con otro umbral en ms; como mínimo, 20). Sin el argumento no hace nada. Cada vez que el hilo principal se queda ocupado 50 ms o más (la ventana no responde), el registro de la sesión (`arca_<pid>.log`) apunta «Vigilante: hilo principal bloqueado: N ms (M muestras)», con «dónde» (la función más interna del proyecto de cada muestra de su pila, con cuántas muestras) y la pila más repetida, de fuera adentro (la última línea es lo que se ejecutaba). «Dentro de Qt (el bucle de eventos de main.py)» = el tiempo se fue en Qt (colocar o pintar widgets). La primera entrada es el arranque («arranque (hasta entrar en el bucle de eventos)»), aparte. Al cerrar, un resumen: cuántos bloqueos, por duración (menos de 100 ms, de 100 a 250, de 250 a 1000, 1000 o más), el mayor y dónde se fue el tiempo. No cuentan como bloqueo un diálogo modal ni un menú abiertos. Un bloqueo largo «sin muestras» al volver del reposo del equipo no es de la aplicación. Cómo se usa para medir, en [AUDITORIA.md](AUDITORIA.md), bloque 4.

**Diagnóstico de un cierre sin aviso** (18/11/2026): el registro de cada sesión está en `%LOCALAPPDATA%\arca\logs\arca_<pid>.log` (se guardan 20). Si la aplicación cayó por un error nativo, a su lado queda `arca_<pid>.crash.log` con el código (p. ej. `Windows fatal exception: code 0xc0000374`) y la pila de Python de cada hilo (en Windows, sin la de C); los vacíos se borran al arrancar. Desde el 20/11/2026 (`app_logging_manager` 1.10), si la sesión termina bien y el volcado solo trae excepciones de COM que Windows recupera (`0x8001010d`: no son un cierre, ver [TRAMPAS.md](TRAMPAS.md)), se vacía al cerrar y el log lo apunta antes de «Aplicación finalizada»: «Volcado: N excepciones de COM recuperadas (0x8001010d; la última, a las hh:mm:ss); no son un cierre de la aplicación». Windows apunta además cada cierre en el Visor de eventos (Registros de Windows > Aplicación, «Application Error», id 1000), con el módulo y el código, y en `C:\ProgramData\Microsoft\Windows\WER\ReportArchive\AppCrash_python.exe_*\Report.wer`, con los módulos cargados (p. ej. las extensiones del Explorador si había un selector de archivos abierto).

**Instalar ExifTool**: Windows, ejecutable de exiftool.org renombrado a `exiftool.exe` junto a su carpeta `exiftool_files` en `tools/exiftool`; macOS, `brew install exiftool`; Linux, `sudo apt install libimage-exiftool-perl`.

**`pillow-heif`** (HEIC en las miniaturas): ya está en `requirements.txt`; vale también la versión ligera `pi-heif`.


**Consejo**: las salidas de `python -m core.metadata.inspect_cli archivo --json salida.json` de los archivos con los que se esté trabajando (cuidado: incluyen coordenadas GPS y rutas) ahorran muchas dudas sobre qué etiquetas trae cada formato.
