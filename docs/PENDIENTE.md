# Arca Media — Pendiente (hoja de ruta)

> Solo lo que falta. Lo entregado sale de aquí: su detalle está en [HISTORIAL.md](HISTORIAL.md) y lo que falte por comprobar, en [ESTADO.md](ESTADO.md).
> Índice: [INDEX.md](INDEX.md).

**Plan de interfaz** (acordado el 29/10/2026 y revisado el 08/11/2026; ver [FLUJOS.md §11](FLUJOS.md) y [DECISIONES.md](DECISIONES.md)): el mismo esqueleto en todos los módulos (izquierda navegar, centro ver, derecha el inspector), la edición en el inspector y ventanas solo para lo pesado o por lotes, una tarjeta configurable por «perfiles» y un único motor de filtros (`RuleSet`) con estado por módulo.

## Cómo se nombra (desde el 16/11/2026)

- Lo pendiente se agrupa en **categorías**: GENERAL (lo que comparten los módulos o no es de ninguno) y una por módulo: CATÁLOGO, IMAGEN, MÚSICA (el módulo Audio), VÍDEO, EBOOKS (Libros) y TRACKS.
- Cada funcionalidad principal es una **fase**, con el código de su categoría y un número: `GEN 1`, `CAT 1`, `IMG 1`, `MUS 1`, `VID 1`, `EBK 1`, `TRK 6`. Sus **pasos** son `X.1`, `X.2`...: `TRK 6.3` es el paso 3 de la fase 6 de Tracks. Un paso que se parte lleva letra (`6.3a`, `6.3b`).
- Los números no se reutilizan: una fase terminada sale de aquí y su número queda libre para siempre. El número no fija el orden: el orden se decide al planificar (ver «En curso»).
- Las fases de TRACKS conservan el número de [MOD_TRACKS.md](MOD_TRACKS.md) §10 (allí, las fases 0 a 3 fueron el mapa; la 4 y la 5, lo básico de Tracks y el perfil de elevación, hechas el 14 y el 15/11/2026).
- Lo pequeño no es una fase: va en la lista **«Mejoras menores»** de su categoría, sin número.
- Cada módulo tiene su documento `MOD_` ([MOD_CATALOGO.md](MOD_CATALOGO.md), [MOD_IMAGEN.md](MOD_IMAGEN.md), [MOD_TRACKS.md](MOD_TRACKS.md), [MOD_MUSICA.md](MOD_MUSICA.md), [MOD_VIDEO.md](MOD_VIDEO.md), [MOD_EBOOKS.md](MOD_EBOOKS.md)), con su arquitectura y el detalle de sus fases; aquí, solo la lista.
- [HISTORIAL.md](HISTORIAL.md) y las cabeceras del código citan los bloques de antes (A.1 a A.7, B, C.1 a C.12): la tabla del final dice a qué corresponde cada uno.

## En curso

Una línea por categoría: lo último hecho y lo siguiente. El detalle, en cada fase y en su documento `MOD_`; cómo se hizo, en [HISTORIAL.md](HISTORIAL.md).

- **GENERAL**: hechas `GEN 22` (los cambios sin aplicar en el inspector, 29/11/2026) y `GEN 23` (la ventana de Opciones, 30/11/2026), y las cifras de igual ancho en toda la aplicación (01/12/2026). En espera, `GEN 15.4` (en todo caso, antes de `VID 7`) y `GEN 8.5` (la ubicación a partir del GPS).
- **CATÁLOGO**: hechas `CAT 3` a `CAT 5` y casi toda `CAT 6` (19 y 20/11/2026), y el resumen de `CAT 7` (01/12/2026). Quedan `CAT 4.5` (mover entre discos) y `4.6` (renombrado múltiple); en espera, `CAT 6.4`; aparcado, el mantenimiento de `CAT 7` (el autor lo planificará).
- **IMAGEN**: nada en marcha (`IMG 2`, terminada el 21/11/2026); quedan `IMG 1` (con `GEN 16`) e `IMG 3`.
- **MÚSICA**: hechas `MUS 1`, `2`, `6` y `9`, y lo principal de `3`, `4`, `5` y `7` (del 25 al 29/11/2026). Lo siguiente, por decidir con el autor (lo más grande que queda, `MUS 8`, las herramientas por lotes).
- **VÍDEO**: el módulo muestra su biblioteca, con la barra de Tracks (15/11/2026). Plan cerrado con el autor el 07/12/2026: [MOD_VIDEO.md](MOD_VIDEO.md) es la guía para desarrollarlo (el orden y, en cada paso, lo que hay que decidir antes y su aceptación, en su parte II). En curso, el hito 1 (películas, sin internet): hecho y verificado `VID 4.1` (el fotograma de los vídeos, 07/12/2026); hechos y verificados `VID 1.1` (los datos técnicos, con `ffprobe`), `VID 1.2` (leer el nombre), `VID 2.1` (el esquema de las obras, migración 9), `VID 2.2a` (crear las obras y enlazar los archivos), `VID 2.3` (el tipo de obra, a mano), `VID 3.4` (la tarjeta con el título de la obra) y `VID 3.5` (la vista «Títulos», una tarjeta por obra, como la de álbumes de Música: idea del autor), 08/12/2026; hecho y verificado `VID 2.2b` (las obras, al momento), 08/12/2026; hechos y verificados `VID 3.1a` (la sección «Vídeo» del inspector, los datos técnicos) y `VID 3.1b` (la sección «Ficha»), 09/12/2026; hecho y verificado `VID 3.2` (el orden de Vídeo), 09/12/2026; hecho y verificado `VID 3.6` (la resolución por clases, idea del autor: la fila «Resolución» de «Vídeo», con una insignia, 4K, FHD, HD o SD), 09/12/2026; en curso, `VID 3.3` (los filtros de Vídeo, V33): hecho y verificado `3.3a` (los nombres de los formatos, a `core/video/codecs.py`) y hecho `3.3b` (los campos de un solo valor, el título en «Texto» y las columnas de partida), 09/12/2026, falta verificarlo; siguiente, `3.3c` (los de las pistas).
- **EBOOKS**: definido ([MOD_EBOOKS.md](MOD_EBOOKS.md)); el módulo aún no existe. Lo primero, `EBK 1`; antes de `EBK 2`, una carpeta de prueba con libros reales.
- **TRACKS**: terminadas las fases 4 y 5 (verificadas el 22/11/2026) y, en el mapa, `GEN 8.4` (buscar un lugar, 23/11/2026). Lo siguiente, `TRK 6` (edición), empezando por `TRK 6.1`.

---

## GENERAL

### Fase GEN 1 — Deshacer en toda la aplicación

Acordado con el autor el 13/11/2026: un solo historial de cambios en el que cada cambio sabe deshacerse, con Ctrl+Z en toda la ventana. **Empezado**: `controllers/undo_history.py` (`UndoHistory`), que hoy llena el mapa (ubicar, mover y quitar la ubicación). Nunca lo que no tiene vuelta atrás («Eliminar del disco», «Purgar»). Deshacer algo ya escrito en los archivos es otro cambio más, que se vuelve a escribir.

- **GEN 1.1** Rehacer (Ctrl+Y).
- **GEN 1.2** La valoración, la marca y el color. Antes, en su propio paso, `AUD 5.3` de [AUDITORIA.md](AUDITORIA.md) (la parte de la clasificación): sacar del controlador principal el guardado de lo que se cambia en la cuadrícula, a su módulo.
- **GEN 1.3** Los metadatos del inspector.
- **GEN 1.4** Las palabras clave.

### Fase GEN 2 — Más metadatos editables

El mecanismo está hecho (título, pie, creador, copyright y ubicación desde el 10/11/2026; GPS, altitud y dirección desde el 11/11/2026; la actividad de un track, el 14/11/2026; receta en [COMO_AMPLIAR.md](COMO_AMPLIAR.md)). La escritura con un NEF real y su sidecar, probada el 14/11/2026; sin probar con un DNG y con un CR3. La edición de las etiquetas de audio y de las fichas de vídeo, en `MUS 6`, `MUS 7` y `VID 6`.

- **GEN 2.1** La fecha (ventana propia, por biblioteca).
- **GEN 2.2** El estado del copyright, el género y la escena.

### Fase GEN 3 — Datos del usuario, lo que falta

- **GEN 3.1** `xmp:Rating = -1` de Bridge como rechazo.
- **GEN 3.2** Los errores de la fase `userdata`, en la lista de `scan_errors` de la interfaz (`GEN 6.1`; hoy solo se avisa en la barra de estado y en el registro), y no reintentar en cada pasada los que fallan siempre (solo lectura).
- **GEN 3.3** Notas y colecciones en el archivo de carpeta (caben como claves nuevas: se conservan las desconocidas).

### Fase GEN 4 — Miniaturas: extras

Las de vídeo y las carátulas de audio, en `VID 4` y `MUS 3`.

- **GEN 4.2** `rawpy`: RAW sin vista previa o con una pequeña; también para el 1:1 de la vista individual, que hoy en un RAW es su mayor vista previa (en un DNG de Lightroom, a veces de solo 1024 px).
- **GEN 4.3** Limpiar los huérfanos de la caché y comprobar que los archivos existen.
- **GEN 4.4** Insignia «editada en Lightroom» a partir de `XMP-crs:HasCrop` / `HasSettings` (y, opcional, aplicar solo el recorte cuando `CropAngle` sea 0).
- **GEN 4.5** Solo si el espacio llegara a importar (hoy ≈ 38 % de los originales): el tamaño de 2560 solo a demanda y, después, WebP en los dos tamaños grandes; las dos cosas obligan a subir `THUMBNAIL_VERSION`. **Medido** el 04/12/2026 (auditoría, bloque 3): la caché de fotos del autor ocupa 13 GB para 37 GB de originales (35 %); el tamaño de 2560 es el 78 % de ella y dos tercios del tiempo de generar las miniaturas (sin él, 17 ms por foto en lugar de 50, con 4 hilos).

### Fase GEN 5 — Empaquetado

Lo que tiene que llevar el paquete y comprobar en él (pasos, por definir):

- **Lo que se lee del disco al ejecutarse** (`--add-data`):
  - `tools/exiftool`: en Windows, el único ExifTool que se usa (no se busca en el PATH: `AUD 7.4`);
  - `resources/icons/`: el icono de la ventana (`ui_helpers/helpers/app_icon.py`);
  - `resources/fonts/`: la fuente de la aplicación (`theme_fonts.py`, `GEN 21`);
  - `resources/map/`, con `vendor/`: la página del mapa (sin ella, el mapa sale en blanco; `AUD 7.6`);
  - `resources/locales/qtbase_es.qm`: los botones de los cuadros de Qt en español (sin ella, en inglés; `AUD 7.6`);
  - `tools/ffmpeg` (desde `VID 4.1`): `ffmpeg` y `ffprobe`, con AV1 (`libdav1d`) y el ajuste de tono de los HDR (`zscale`, `tonemap`); hoy, la compilación «full» de gyan.dev (unos 220 MB cada uno): para el paquete, mirar una más pequeña que tenga las dos cosas.
- **Rutas**: la de `tools/exiftool` se calcula desde `__file__` (`exiftool_runner.DEFAULT_SEARCH_DIRS`) y no desde `app_paths.APP_DIR`, como las demás: con PyInstaller 6 dan lo mismo, pero hay que comprobarla dentro del paquete o calcularla desde `APP_DIR` (`AUD 7.6`).
- **Librerías**: `--collect-data puremagic`, `defusedxml` y los datos de `pillow-heif`; `truststore` (los certificados del sistema para buscar lugares: sin ella, en macOS no funcionaría ninguna búsqueda; [TRAMPAS.md](TRAMPAS.md)); QtWebEngine (el mapa: unos 220 MB más, el proceso `QtWebEngineProcess.exe` y la carpeta `resources` de Qt; [MOD_TRACKS.md](MOD_TRACKS.md) §9).
- **El ejecutable**: el icono, `--icon resources/icons/windows/arca-media.ico` en Windows y `resources/icons/macos/arca-media.icns` en macOS (en Linux, un `.desktop`; ver `resources/icons/README.md`); en Windows, `longPathAware` en su manifiesto, como el de `python.exe` (sin él, en un equipo sin `LongPathsEnabled`, un archivo de más de 260 caracteres no se podría leer; `AUD 7.6`).
- **Otros sistemas**: probar en macOS y Linux, y entonces resolver el `AUD 1.6` de [AUDITORIA.md](AUDITORIA.md) (nombres con saltos de línea) y que `ScanFilter` no distingue el atributo «oculto» propio de macOS (hoy, solo el punto inicial y los atributos de Windows).

### Fase GEN 6 — Interfaz sin terminar

- **GEN 6.1** La lista de `scan_errors`.
- **GEN 6.2** Las acciones de menú sin conectar (`action_add_files`, `action_save`, `action_save_as`, `action_convert_format`, `action_about`).
- **GEN 6.3** Separar «Abrir catálogo» de «Nuevo catálogo», si se quiere un diálogo propio.

### Fase GEN 7 — «Guardar filtro activo como colección inteligente…»

En el desplegable de ajustes personalizados de la barra de filtros (los grupos de reglas que necesitaba ya están). Por decidir: si se guarda también el origen que se ve (con una casilla; una carpeta solo se puede guardar por su ruta relativa, y una colección estática necesitaría un campo «Colección») y si la cuadrícula pasa a la colección nueva.

### Fase GEN 8 — Mapa: lo que queda fuera de Tracks

De [MOD_TRACKS.md](MOD_TRACKS.md) §10, «Después (sin fecha)»:

- **GEN 8.1** Sección «Ubicación» del inspector con el mapa.
- **GEN 8.2** El rumbo de la foto (`gps_direction`), dibujado y editable en el mapa.
- **GEN 8.3** Descarga de zonas para usarlas sin conexión.
- **GEN 8.5** Rellenar la ubicación a partir del GPS (geocodificación inversa; anotado por el autor el 23/11/2026). Sobre los archivos elegidos y a petición, nunca al importar; las coordenadas cercanas, agrupadas en una sola petición, con caché en disco (las condiciones de Nominatim, en [TRAMPAS.md](TRAMPAS.md)); por la cola de cambios del inspector, como el mapa. Usa el mismo cliente (`geocoding_client.py`) y el mismo reparto de la dirección (`geocoding.address_from_nominatim`, provisional hasta este paso). En España, la inversa de CartoCiudad (`reverseGeocode`) da la dirección oficial del portal más cercano (hasta 350 m; probada el 23/11/2026): conviene usarla allí y Nominatim fuera. **Por decidir**: si rellena solo los campos vacíos o también los que tienen valor; el idioma del país («España» o «Spain»); el código de país (hoy, en mayúsculas); las comunidades de una sola provincia (Nominatim da «Comunidad de Madrid»; en las fotos del autor, «Madrid»). Mejor después de `GEN 15.4`: un trabajo largo ocuparía uno de los hilos de la base de datos.

### Fase GEN 10 — Optimizaciones (cuando se midan)

Pedir a ExifTool solo las etiquetas necesarias, `-stay_open` o varios procesos; un grupo de hilos propio para los trabajos (hoy comparten los 4 del gestor de BD: metadatos o escritura, miniaturas y añadir carpeta pueden ocupar 3 a la vez); más índices (p. ej. por valoración). **Medido** el 04/12/2026 (auditoría, bloque 3, con 200 fotos del autor): `-stay_open` ahorra un 5 % de la lectura de metadatos y pedir solo 12 etiquetas, un 27 % de lo que tarda ExifTool (con la lista real, menos): no compensan por ahora. Lo más lento de la ingesta son las miniaturas ([AUDITORIA.md](AUDITORIA.md), AUD 3.3, y `GEN 4.5`).

### Preparar el crecimiento (`GEN 15` a `GEN 19`)

Acordado con el autor el 16/11/2026, tras analizar el código ([DECISIONES.md](DECISIONES.md)): lo que conviene refactorizar o hacer común **antes** de los módulos nuevos, para que no lo pague cada uno por separado. Son refactorizaciones: no cambian lo que hace la aplicación, y cada una va en su paso, sin mezclarla con una funcionalidad. Hechas `GEN 11` (el guion de las autopruebas), `GEN 12` (una ficha por módulo), `GEN 13` (una sola barra de biblioteca) y `GEN 14` (los escritores, con una interfaz común), el 16/11/2026; cómo se usan, en [COMO_AMPLIAR.md](COMO_AMPLIAR.md).

### Fase GEN 15 — Los trabajos, fuera del controlador principal

La cadena metadatos → miniaturas → escritura, fuera del controlador principal (plan aprobado por el autor el 18/11/2026; refactorización: nada cambia en la aplicación).

- Hechos `15.1` a `15.3` (18/11/2026): `controllers/job_coordinator.py` (el encadenado de los trabajos), `folder_import.py` (añadir y sincronizar carpetas) y `remove_actions.py` (eliminar).
- **GEN 15.4** (opcional, **en espera**: medido el 18/11/2026, no hace falta por ahora) El grupo de hilos propio para los trabajos (de `GEN 10`): sí cambia cuántas cosas corren a la vez. **Medida** (el autor, generando 6 392 miniaturas y navegando, con escrituras mientras tanto; «muy fluido»): 502 tareas, ninguna esperó 100 ms o más en la cola (la que más, `fetch_metadata_values`, 95 ms). No se midió el peor caso (tres trabajos largos a la vez: recorrido, lectura y miniaturas): si alguna vez se nota, el registro lo dirá. Desde el 18/11/2026 se mide la espera en la cola de la base de datos (`db_manager` 1.1.0; cómo leerla, en [PRUEBAS.md](PRUEBAS.md), «Diagnóstico de la cola de la base de datos»): hacerlo si, durante una importación grande, las consultas de la interfaz esperan a menudo 300 ms o más; si no, en todo caso antes de `VID 7` (las descargas ocuparían más hilos).

### Fase GEN 16 — Perfil de tarjeta

La «tarjeta configurable por perfiles» del plan de interfaz: la proporción y las líneas de información de la tarjeta, por biblioteca (hoy, una tabla de proporciones y un caso especial para los carteles en el delegado). Lo necesitan Música (cuadrada), Vídeo (cartel) y Ebooks; lo propio de Imagen, en `IMG 1`. Lo mínimo de Vídeo (el título de la obra en la tarjeta), hecho antes, en `VID 3.4` (08/12/2026).

### Fase GEN 17 — Tarjeta agrupada

**Base hecha en `MUS 5.3`** (26/11/2026, la vista de álbumes de Música): las filas agrupadas del modelo de la cuadrícula (`group_ids`, `group_source`; `media_ids` da todos los archivos), una agrupación por vista (`CenterView.grouping`) y entrar y volver (`show_source_in_view`). Hecha también la de Vídeo (la vista «Títulos», `VID 3.5`, 08/12/2026); falta la de Ebooks (en su paso). Una tarjeta que representa a varios archivos (uno de ellos y el recuento); entrar muestra los archivos; las acciones, a todos. Diseñada una vez para Vídeo (obras: `VID 3.5`; [MOD_VIDEO.md](MOD_VIDEO.md) §10) y Ebooks (un libro en varios formatos: `EBK 9`).

### Fase GEN 18 — Vista de lista

Una vista más del centro, estilo Mp3tag, para todos los módulos.

- **GEN 18.1** La lista, con la selección compartida con la cuadrícula y los atajos de clasificación. Antes, en su propio paso y si no se ha hecho ya con `VID 8.1`, `AUD 5.4` de [AUDITORIA.md](AUDITORIA.md): cada vista del centro dice en `center_views.py` lo que hoy decide el controlador (su página, el deslizador, a dónde vuelve con Esc).
- **GEN 18.2** Columnas a elegir, moverlas, su ancho y el orden por columna; recordado por módulo.

Las columnas de cada módulo, en su fase (`MUS 5`, `VID 5.5`, `EBK 5.3`).

### Fase GEN 19 — Base común de los servicios web

Vídeo, Ebooks y Música descargarán datos, cada uno de su proveedor, y los tres necesitan lo mismo: identificarse, limitar las peticiones, guardar en caché, la clave en Opciones y un trabajo cancelable. Antes del primero (`VID 7`). Toda descarga, con tiempo máximo y tope de tamaño, como las teselas del mapa (`AUD 7.2`; [TRAMPAS.md](TRAMPAS.md)).

### Fase GEN 24 — Los nombres de las secciones y qué se ve en cada sitio

Idea del autor (09/12/2026, al hacer `VID 3.1`): unificar los nombres de las secciones (sobre todo las del inspector: «Metadatos» solo sale con Imagen, mientras que las de las otras bibliotecas se llaman como ella, «Audio», «Track» y «Vídeo»; «Track» pasa a plural con varios y «Audio» no) y elegir bien qué se muestra en cada sitio, para que la aplicación sea lo más predecible posible. Pasos, por definir con el autor; lo que hay, en [FLUJOS.md](FLUJOS.md) (las secciones del inspector). Cambiar el título de una sección no pierde la colocación del usuario (su `id` no cambia).

### Mejoras menores (GENERAL)

- **Cuadrícula**: recordar el desplazamiento exacto de cada módulo (desde el 12/11/2026 cada módulo recuerda su archivo actual, que queda a la vista al volver, pero no la posición; al recargar con el mismo origen, la posición se conserva); refresco por filas al terminar los metadatos (hoy recarga entera); recargar una colección inteligente que se está viendo cuando un elemento deja de cumplir las reglas; un módulo sin cuadrícula oculta el deslizador (y el orden, si no ofrece campos).
- **Vista individual**: mantener el 1:1 y la zona al pasar de foto (como Lightroom, para comparar el enfoque de una ráfaga); más niveles de zoom con Ctrl + rueda (2:1, 4:1, para ver los píxeles).
- **Inspector**: en «Metadatos», una vista «Personalizada» (el usuario elige los campos; en `settings.json`) y vistas IPTC y DNG; miniatura grande arriba cuando la selección es de una sola biblioteca.
- **Palabras clave**: fusionar dos palabras (hoy, renombrar una con el nombre de otra hermana avisa); arrastrar una palabra a otra para moverla; «Mover a…» con un árbol filtrable si la lista se hace larga; «Conjuntos de palabras clave» personalizables (como Lightroom) junto a «Últimas palabras clave»; quitar una palabra de «Últimas» sin borrarla. Opcional: importar el `.txt` de *Metadatos > Exportar palabras clave* de Lightroom (palabras sin usar, categorías entre corchetes → `include_on_export = 0`, sinónimos entre llaves); importador de solo lectura del catálogo de Lightroom (`.lrcat`) para traer palabras, valoraciones y colecciones de los vídeos.
- **Secciones de las barras** (personalizables desde el 14/11/2026; [FLUJOS.md §9](FLUJOS.md)): si se quiere, mover una sección de una barra a la otra (el registro ya lo admite: `SectionSpec.sidebars`; faltaría que la sección sirva en las dos y revisar `reset` de una sola barra); un icono propio para la página «Paneles».
- **Barra de filtros, «Texto»**: los campos de Vídeo y de Ebooks en «Todos los campos disponibles», cuando existan (la regla, los campos propios de cada módulo: hecha el 26/11/2026 en Imagen, Música y Tracks); la cámara y el objetivo de los vídeos de Imagen (hoy, solo de las fotos, también en sus columnas y colecciones).
- **«Abrir en su módulo»**: atajo de navegación («ver esta foto en su línea de tiempo»), con baja prioridad.
- **Mapa**: si se quiere, la distancia a la que el punto ámbar engancha la línea del track activo (`HOVER_PX`, 24 px), como opción en Opciones > Mapa. La ventana «Capa propia» (Opciones > Mapa > «Añadir…»): sus cajas de texto y la del zoom son tan bajas que el texto se corta por abajo (visto el 24/11/2026 al repasar las ventanas con Inter; ya pasaba con Segoe UI).
- **Aspecto**: una opción «Tamaño del texto» en Opciones (desde `GEN 21` la fuente es fija, en px: no sigue el tamaño elegido en el sistema); esquinas redondeadas de los menús; si el autor lo pide, una opción para que la etiqueta de color sea una franja inferior en lugar de teñir la tarjeta.
- **Omitido a propósito de la v1 del esquema**: borrado suave (`deleted_at`), `dominant_color`, milisegundos y zona de las fechas secundarias, normalización de `country_code` (el XMP admite 2 o 3 letras; hoy se guarda tal cual).
- **Reintentar con un archivo en uso, una sola vez** (`AUD 6.4` de [AUDITORIA.md](AUDITORIA.md), descartado como paso propio el 05/12/2026: hacerlo al tocar uno de esos módulos): una función en `core/` para reintentar cuando Windows tiene un archivo en uso un momento (un antivirus, el indexador), con el criterio de sus errores 5, 32 y 33 y los números de cada uno; hoy está escrito en `core/audio/tag_writer.py`, `core/thumbnails/cache.py`, `core/maps/tile_store.py`, `core/userdata/xmp_writer.py` y `core/file_ops/moves.py` (`config/app_config_manager.py` se queda con el suyo: no importa `core/`).
- **Tres utilidades copiadas en `core/`, una sola vez** (`AUD 6.6` de [AUDITORIA.md](AUDITORIA.md), descartado como paso propio el 05/12/2026: hacerlo al tocar uno de esos módulos): la carpeta del catálogo a partir de la conexión (cinco copias), la carpeta relativa con `/` y sin barras en los extremos (seis) y quitar mayúsculas y acentos para comparar (siete, con pequeñas diferencias). Hoy no se contradicen: cada copia compara solo con lo suyo.

---

## CATÁLOGO

Cómo funciona hoy y dónde está cada cosa: [MOD_CATALOGO.md](MOD_CATALOGO.md).

### Fase CAT 1 — Archivos sueltos y ubicaciones solapadas

- **CAT 1.1** Añadir archivos sueltos (hoy solo carpetas completas; `action_add_files` está sin conectar).
- **CAT 1.2** Fusión de ubicaciones solapadas (hoy se rechazan).

### Fase CAT 2 — Hashes

`hash_partial`, `hash_full`, `hash_verified_at`. Pasos, por definir:

- Duplicados.
- Comprobación de integridad.
- Reasociar un archivo renombrado fuera de la aplicación.

### Fase CAT 4 — Operaciones con archivos

Acordado con el autor el 19/11/2026 (cambia la regla de los originales: [DECISIONES.md](DECISIONES.md); `CAT 3`, las carpetas vacías, hecha el mismo día). Renombrar y mover desde la aplicación con el catálogo al día: el `id` no cambia, así que se conservan valoración, palabras clave, colecciones y miniaturas; con el archivo van su `.xmp` y su entrada del `.arca.json`. Con el patrón de «Eliminar» (plan, aviso, trabajo y refresco) y un **registro de operaciones** (una migración) para lo que quede a medias si la aplicación se cierra.

- Hechos `4.1` a `4.4` (19 y 20/11/2026): el núcleo (`core/file_ops/`, con el registro de operaciones), renombrar un archivo y una carpeta, «Nueva carpeta…» y mover, arrastrando, archivos y carpetas en el mismo disco.
- La raíz de una ubicación (cambia la ubicación: `storage_locations`): en un paso aparte, sin número todavía (de `CAT 4.3`).
- Más adelante, si hace falta (de `CAT 4.4`):
  - Mover varias carpetas a la vez (elegir varias en el árbol, con sus archivos juntos en la cuadrícula, como Lightroom) y a otra ubicación del mismo disco: más adelante, si hace falta.
  - «Mover a…» desde el menú de la tarjeta (sin ratón, o con muchas carpetas): más adelante, si hace falta.
- **CAT 4.5** Mover entre discos (copiar, comprobar y borrar el original). Antes, `AUD 6.7` de [AUDITORIA.md](AUDITORIA.md): separar de `core/file_ops/moves.py` las operaciones con carpetas (y la nueva) en su propio módulo, con el registro común (`file_operations`) en otro.
- **CAT 4.6** Renombrado múltiple con plantilla (también para `MUS 8.3`).
- Después: deshacer renombrar y mover con Ctrl+Z (`GEN 1`).

### Fase CAT 6 — Carpetas que faltan y «Localizar…»

Acordado con el autor el 20/11/2026 ([DECISIONES.md](DECISIONES.md)): que el árbol de «Carpetas» diga qué carpeta falta en el disco (borrada, renombrada o movida fuera de la aplicación) y qué ubicación está desconectada, y poder decirle al catálogo dónde están ahora. «Localizar…» solo cambia el catálogo, nunca el disco.

- Hechos y verificados `6.1` a `6.3` (20/11/2026): el árbol, al día al conectar o desconectar un disco; la carpeta que falta (marcada en el árbol, sus archivos ausentes y quitada con «Quitar archivos ausentes…»); y «Localizar…» de una ubicación.
- **CAT 6.4** «Localizar…» de una carpeta que falta: sus rutas en el catálogo (como la parte de catálogo de `CAT 4.3`), conservando los `id`; como en el `6.3`, cuántos de sus archivos están, la pregunta y, al localizarla, se desmarcan los que están (el `6.2b` los marcó ausentes). **En espera** (decidido por el autor el 20/11/2026, tras probar el resto de `CAT 6`): hoy se arregla sincronizando la carpeta de encima y quitando los ausentes (sus datos vuelven de los archivos; se pierde sobre todo en qué colecciones estaban); se hará si en el uso real hace falta. **Por decidir**, con la propuesta del asistente: (1) dónde puede estar la carpeta nueva: en la misma ubicación (propuesta: solo esto por ahora), en otra ubicación del catálogo o fuera de todas (rechazadas con un aviso; el traslado entre discos desde la aplicación es `CAT 4.5`); (2) si la carpeta nueva ya está en el catálogo (se sincronizó la de encima tras renombrarla fuera): rechazarlo con una explicación (propuesta: lo práctico es «Quitar del catálogo…» la antigua; los datos que están en los archivos se conservan, se pierden sobre todo las colecciones) o fusionar (las fichas antiguas con sus colecciones; se perdería lo editado en las nuevas).
- Después, si hace falta: reconocer el disco por su identificador de volumen y proponer «Localizar…» solo cuando aparece con otra letra.

### Fase CAT 7 — El catálogo en Opciones: resumen y mantenimiento

Acordado con el autor el 30/11/2026 ([DECISIONES.md](DECISIONES.md)): en Opciones > Catálogo, de un vistazo, dónde está el catálogo, lo que hay y lo que ocupa; más adelante, su mantenimiento. Después de `GEN 23` (hecha). **El plan detallado** (cómo se verá, lo acordado, lo medido, las funciones, dónde se engancha y lo que queda por decidir), en [MOD_CATALOGO.md](MOD_CATALOGO.md), «Plan de `CAT 7`». Hechos y verificados `CAT 7.1` y `7.2` (01/12/2026): el resumen, en Opciones > Catálogo. Los pasos del mantenimiento, **aparcados** (01/12/2026): el autor los planificará.

- Después, pasos por definir: copia de seguridad del catálogo (`catalogo.db` basta: las miniaturas se regeneran; la función ya existe, `catalog_backup.py`, la de antes de migrar: AUD 2.4), compactar la base de datos, comprobar su integridad, limpiar las miniaturas huérfanas (`GEN 4.3`).

### Mejoras menores (CATÁLOGO)

- **Barra lateral y colecciones**: mover colecciones entre conjuntos arrastrando; «Orden personalizado» en las colecciones estáticas (`collection_items.position`); exportar e importar colecciones, o que sobrevivan a recrear el catálogo (hoy solo están en la BD); «Clasificación» del sistema con «≥» en lugar de «=»; «Duplicar» una colección del sistema como inteligente del usuario; campo «Colección» (pertenencia) en las inteligentes; «Guardar la selección rápida como colección»; «Últimos archivos añadidos» en la sección Catálogo.
- **Carpetas**: «Eliminar carpetas vacías…» (las que siguen vacías en el disco, en lote, del disco y del catálogo, con su aviso; lo propuso el autor el 20/11/2026, sin decidir).
- **Archivos ausentes**: filtro «ocultar ausentes»; en la vista individual, «Localizar…» junto al aviso de archivo no encontrado.
- **Bibliotecas**: 2b-2, **aparcado** (el autor no cree probable cambiar una carpeta de «Música» a «Fotos y vídeos»): cambiar el tipo de contenido de una carpeta ya catalogada desde su menú, ofreciendo quitar lo que ya no encaja. Que la biblioteca puesta a mano sobreviva a recrear el catálogo: no por ahora (sería una clave `library` en el `.arca.json`).
- Un solo componente para el árbol de carpetas del Catálogo y el de los módulos (`AUD 6.5` de [AUDITORIA.md](AUDITORIA.md)): lo común (los iconos, lo desplegado, la carpeta que falta, la ubicación desconectada), en un componente; cada barra, con su menú. Con el próximo cambio que haya que hacer en los dos árboles.

---

## IMAGEN

Cómo funciona hoy el módulo y dónde está cada cosa: [MOD_IMAGEN.md](MOD_IMAGEN.md).

### Fase IMG 1 — La tarjeta de Imagen

Las líneas de información de la tarjeta de Imagen (dimensiones, duración...; las de la vista individual ya se piden por archivo: `fetch_media_file`), con el perfil de tarjeta común (`GEN 16`).

### Fase IMG 3 — Reconocimiento facial

Anotado el 03/11/2026: personas como palabras clave especiales (Lightroom las guarda en «[Personas]»). Si procede, importar las regiones de caras de Lightroom (`XMP-mwg-rs:RegionInfo`: nombre y rectángulo de cada cara, tipo `Face`), que ya están en los archivos etiquetados. Por decidir: detección y agrupación propias (biblioteca local, sin nube), dónde se guardan las regiones (tabla nueva) y si se escriben de vuelta en el XMP.

---

## MÚSICA (módulo Audio)

Definido con el autor el 16/11/2026. La arquitectura, el detalle de cada paso (archivos, cómo se acepta) y lo que queda por decidir, en [MOD_MUSICA.md](MOD_MUSICA.md). Hechas `MUS 1` (leer las etiquetas), `MUS 2` (verlas: la sección «Audio», el orden y los filtros), `MUS 6` (escribir en los archivos: MP3, FLAC, Ogg, Opus y M4A) y `MUS 9` (las carátulas: verlas, cambiarlas, borrarlas, copiarlas y extraerlas), del 25 al 29/11/2026.

### Fase MUS 3 — Carátulas como miniatura

- Hecho `3.1` (26/11/2026): la carátula incrustada, origen de la miniatura.
- **MUS 3.2** `folder.jpg` o `cover.jpg` de reserva, si se decide (el autor lo pensará más adelante; ninguna de sus 336 carpetas de música tiene una imagen, medido el 29/11/2026).
- **MUS 3.3** (opcional, si el espacio llega a importar) Una sola copia de cada carátula en la caché, por su huella: con la música del autor, unos 76 MB en lugar de 1,1–1,3 GB (medido el 26/11/2026). Cambia la caché, el trabajo de miniaturas, la cuadrícula y el borrado.

### Fase MUS 4 — Navegar

- Hecho `4.1` (26/11/2026): «Artistas» y «Años» en la barra, en lugar de «Fechas».
- **MUS 4.2** Sección «Géneros» (una lista simple). **Aparcado** (29/11/2026, el autor): duplicaría la columna «Género» de «Metadatos» de la barra de filtros ([DECISIONES.md](DECISIONES.md)); se retoma si en el uso real hace falta.
- **MUS 4.3** Listas que se recorren con las flechas (álbumes; vale también para las películas, `VID 5.4`): el detalle, en [MOD_MUSICA.md](MOD_MUSICA.md).

### Fase MUS 5 — La lista en Música

La vista de lista es de todos los módulos (`GEN 18`). Aquí, lo de Música:

- **MUS 5.1** Sus columnas (título, artista, álbum, pista, año, duración...).
- Hecho `5.3` (26/11/2026): la vista de álbumes, con su carátula.

### Fase MUS 7 — Editar

- Hechos `7.1`, `7.2` y `7.4` (28 y 29/11/2026): editar en la sección «Audio» del inspector, con una canción o varias, y la lista de géneros en la caja «Género».
- **MUS 7.3** Opcional: editar en la vista de lista.

### Fase MUS 8 — Herramientas por lotes

- **MUS 8.1** Numerar pistas, mayúsculas y minúsculas, buscar y reemplazar.
- **MUS 8.2** Nombre de archivo → etiqueta.
- **MUS 8.3** Etiqueta → nombre de archivo (renombra originales: con el motor de `CAT 4`, M6).
- **MUS 8.4** «Reescribir etiquetas…»: la única forma de cambiar el tipo de etiqueta (convertir de versión, quitar el ID3v1 o el APEv2, limpiar), sobre la selección, con vista previa y aviso (acordado el 27/11/2026; [MOD_MUSICA.md](MOD_MUSICA.md)). Con `MUS 8.2`, «limpiar y escribir desde el nombre del archivo».

### Fase MUS 10 — Internet

Etiquetas y carátulas de MusicBrainz y Cover Art Archive, como una edición más.

### Mejoras menores (MÚSICA)

- **Hacer cuadradas las carátulas** (M9; el autor, 29/11/2026: «útil para homogeneizar la biblioteca»): recortando al centro o rellenando; también como un botón del aviso «Carátula no cuadrada». Cambia la imagen guardada en el archivo: con su aviso.
- **La tasa media de los Ogg, tras escribir en ellos** (anotado por el autor el 29/11/2026, como un ajuste para más adelante): el lector cuenta como audio el relleno que deja mutagen en los comentarios, y la tasa sube 1 o 2 kbps (Mp3tag no; [TRAMPAS.md](TRAMPAS.md)). Medir el paquete de los comentarios de verdad, subiendo `AUDIO_FIELDS_VERSION` (se releen las canciones).

---

## VÍDEO

Definido con el autor el 16/11/2026 y perfilándose desde el 06/12/2026. La arquitectura, el detalle de cada paso y las decisiones (V1 a V22), en [MOD_VIDEO.md](MOD_VIDEO.md). La ficha es de la **obra** (película, serie, documental, evento deportivo), no del archivo; las obras salen solas de los archivos. El archivo y la obra, cada uno con su título y su fecha o su año (V15).

**Orden** (acordado el 07/12/2026; el detalle y lo que hay que decidir antes de cada paso, en [MOD_VIDEO.md](MOD_VIDEO.md), parte II, «Orden de implementación»):

1. **Películas, sin internet**: ~~`VID 4.1`~~, ~~`1.1`~~, ~~`1.2`~~, ~~`2.1`~~, `2.2`, ~~`2.3`~~, ~~`3.4`~~, ~~`3.5`~~, `3.1`, `3.2`, `3.3`, `5.1`, `8.1`, `6.6`, `6.1`, `6.2` a `6.5`, `6.7`, `4.2` y `5.2`.
2. **Internet**: `GEN 19`, `GEN 15.4` (si hace falta), `VID 7.1` a `7.6` y `8.3`.
3. **Series**: `VID 5.3`, `9.1`, `9.2` y `5.4`.
4. **Extras**: `VID 5.5`, `10`, `11` y `12`. Hasta `VID 6` no hace falta internet.

### Fase VID 2 — Obras

- ~~**VID 2.2** Crear las obras y enlazar los archivos~~: hecho el 08/12/2026 (`core/catalog/video_works.py`; [MOD_VIDEO.md](MOD_VIDEO.md) §10.1 y §10.5, V25): `2.2a` y `2.2b` (al momento, tras quitar archivos y tras cambiar la biblioteca a mano), verificados.
- ~~**VID 2.3** El tipo de obra~~: hecho el 08/12/2026 (`core/video/kinds.py` y el menú «Tipo de vídeo» de la cuadrícula; [MOD_VIDEO.md](MOD_VIDEO.md) V26), verificado. «Concierto», más adelante; los tipos propios desde las Opciones (idea del autor), por pensar ([MOD_VIDEO.md](MOD_VIDEO.md), «Abierto»).

### Fase VID 3 — Verlas

- ~~**VID 3.1** Secciones «Ficha» y «Vídeo» del inspector~~: hechas el 09/12/2026, de solo lectura (`ui_helpers/inspector/work_section.py` y `video_section.py`; [MOD_VIDEO.md](MOD_VIDEO.md) V30): `3.1a`, «Vídeo», los datos técnicos, y `3.1b`, «Ficha», verificadas.
- ~~**VID 3.2** Orden propio~~: hecho el 09/12/2026 (`core/catalog/grid_orders.py` y `video_module.py`; [MOD_VIDEO.md](MOD_VIDEO.md) V31): «Título» (el de partida), «Año», «Duración» y «Resolución», sin «Hora de captura»; cada obra, junta y en su orden. Verificado.
- **VID 3.3** Campos del grupo «Vídeo» en filtros y colecciones inteligentes (decididos con el autor el 09/12/2026, [MOD_VIDEO.md](MOD_VIDEO.md) V33): «Ficha» (el título, el de la obra o, sin obra, el del archivo, también en «Texto» > «Todos los campos disponibles»; el tipo de vídeo; el año; la versión), «Formato» (la resolución, por sus clases de `VID 3.6`; el códec; el contenedor; la profundidad de color; HDR, sí o no; la tasa de bits y la duración, en minutos) y «Pistas» (el idioma del audio, el de los subtítulos y el códec del audio: un vídeo cuenta en cada uno de los suyos); las columnas de partida de «Metadatos» en Vídeo, «Tipo de vídeo», «Resolución» e «Idioma del audio». En tres partes: ~~`3.3a`~~, los nombres de los formatos, a `core/video/codecs.py` (hecho y verificado el 09/12/2026); ~~`3.3b`~~, los campos de un solo valor, el título en «Texto» y las columnas de partida (hecho el 09/12/2026; falta verificarlo); `3.3c`, los de las pistas (un vídeo cuenta en varios valores, como con las palabras clave: servirá también para los géneros y las personas). Los campos sin datos todavía, con el paso que los rellene (`VID 6.1` a `6.3` y `VID 7`).
- ~~**VID 3.4** La tarjeta con el título de la obra~~: hecho el 08/12/2026 (`ui_helpers/models/video_cards.py`; [MOD_VIDEO.md](MOD_VIDEO.md) §10.2, V27): `3.4a` (las filas de la cuadrícula traen su obra), verificado; `3.4b` (los textos: «Lucky · S01E01», «El Padrino 1 · 4K HDR»...) y `3.4c` (el episodio, sin recortar), verificados.
- ~~**VID 3.6** La resolución por clases~~: hecho el 09/12/2026, idea del autor (`core/video/resolution.py` y la fila «Resolución» de la sección «Vídeo», entre «Vídeo» y «Color», con el tamaño y una insignia con su clase; [MOD_VIDEO.md](MOD_VIDEO.md) V32): 4K, FHD, HD y SD, por el ancho o el alto, el que dé más; con varios vídeos, la insignia solo si todos son de la misma clase. Verificado. Las mismas clases, en el filtro (`VID 3.3`).
- ~~**VID 3.5** La vista de obras~~: hecha el 08/12/2026 (la vista «Títulos»: `core/catalog/work_rows.py` y `ui_helpers/models/work_cards.py`; [MOD_VIDEO.md](MOD_VIDEO.md) §10.2, V28 y V29): `3.5a` (la reorganización del controlador de las vistas) y `3.5b` (la vista, con la primera tarjeta seleccionada al entrar), verificados.

### Fase VID 4 — Miniaturas

- **VID 4.2** El cartel como miniatura, cuando la obra lo tiene.

### Fase VID 5 — Navegar

- **VID 5.1** «Biblioteca - Vídeos» por tipo; «Sin ficha» (ni identificada en internet ni editada a mano); «Años» (el de la obra).
- **VID 5.2** «Géneros», «Directores» y «Reparto» (después de `VID 6.3`: antes estarían vacías).
- **VID 5.3** Series: sección «Series» (serie ▸ temporada) y «Agrupar en una obra» / «Separar» (la tarjeta agrupada ya está, en la vista «Títulos»: `VID 3.5`).
- **VID 5.4** Listas que se recorren con las flechas (lo de `MUS 4.3`).
- **VID 5.5** Las columnas de Vídeo en la vista de lista (`GEN 18`).

### Fase VID 6 — Visto / no visto y ficha a mano

- **VID 6.1** Visto / no visto (en `play_count` y `last_played_at` de `media_items`, V19): botón, menú, atajo, filtro en «Atributos» y «No vistos» en la barra.
- **VID 6.2** Editar los campos de texto de la ficha en el inspector (en principio, todos; por perfilar). Con el primer paso que rellene los países o las productoras (este o `VID 7.2`): sus campos en los filtros y la separación de los campos con «; » en la barra de filtros, para que «España» cuente las coproducciones (también el género y el artista de Música; V24, aplazada en `VID 3.3` porque no había datos: V33).
- **VID 6.3** Editar géneros, director y reparto. Sus campos en los filtros, «Género», «Director» y «Reparto», con lo de las pistas de `VID 3.3c` (V33).
- **VID 6.4** Poner el cartel a mano.
- **VID 6.5** Cambiar la temporada y el número de un episodio, la parte y la versión (en el hito 1: el nombre se leerá mal a veces).
- **VID 6.6** La identificación, visto y lo editado, en el `.arca.json` (el archivo de vídeo no se escribe). Antes que `6.1`: antes que la edición.
- **VID 6.7** «Comentarios» de cada archivo (V18), en `media_items.user_notes` y en el `.arca.json`.

### Fase VID 7 — Descargar de la web

Antes de empezar: comprobar las condiciones de TMDb para el uso interno de la empresa (V2).

- **VID 7.1** El proveedor de fichas (`core/video/providers/`) y Opciones > Vídeo.
- **VID 7.2** «Identificar…» para una obra: candidatos, elegir, descargar la ficha, el reparto, el cartel y el fondo.
- **VID 7.3** Por lotes, en segundo plano y cancelable.
- **VID 7.4** «Actualizar la ficha» sin pisar lo editado a mano.
- **VID 7.5** Las fotos del director y de los actores, para la ficha.
- **VID 7.6** Exportar e importar la ficha completa (V22): «Vídeo > Exportar a archivos sidecar» (texto provisional) reescribe, junto a cada vídeo, su `.nfo` (Kodi) y sus imágenes; al añadir un vídeo con `.nfo`, su ficha se importa de él. Para reconstruir el catálogo sin internet. Sus ajustes (confirmados el 07/12/2026: el cartel y el fondo, cuándo se importa, lo que Arca no conoce de un `.nfo` ajeno, con el vídeo al renombrar, mover y eliminar, y el escáner), en [MOD_VIDEO.md](MOD_VIDEO.md).

### Fase VID 8 — La ficha (vista individual)

- **VID 8.1** La ficha completa en la vista individual de Vídeo, al estilo de VisualDivX, de solo lectura (HTML en un `QTextBrowser`), con «Reproducir» (reproductor del sistema). Antes, en su propio paso y si no se ha hecho ya con `GEN 18.1`, `AUD 5.4` de [AUDITORIA.md](AUDITORIA.md): cada vista del centro dice en `center_views.py` lo que hoy decide el controlador.
- **VID 8.3** Pulsar un director, un actor o un género lleva a sus obras.
- (`VID 8.2`, la edición en la propia ficha, descartado el 06/12/2026: se edita solo en el inspector.)

### Fase VID 9 — Series a fondo

- **VID 9.1** Los episodios en la ficha de la serie, con su título y su sinopsis descargados.
- **VID 9.2** Progreso de episodios vistos; «siguiente episodio».

### Fase VID 10 — Extras (sin orden)

Sagas en la barra; tráiler; un proveedor para eventos deportivos; obras sin archivo (por pensar con el autor si se permiten, como en Ant Movie Catalog: [MOD_VIDEO.md](MOD_VIDEO.md) §10.5); importar el `Listado.xlsx` del autor (opcional; su año ayudaría a identificar las películas si se hace antes de `VID 7.3`).

### Fase VID 11 — Estadísticas

Pedida por el autor el 06/12/2026. Pasos, por definir.

### Fase VID 12 — Exportar e imprimir

Pedida por el autor el 06/12/2026: la ficha o una lista de obras, en PDF o similar; y la lista en CSV, como su `Listado.xlsx` (07/12/2026). Pasos, por definir.

### Mejoras menores (VÍDEO)

- **Vídeo convertido** (`.MOV` → `.mp4` en HEVC, pregunta del autor): hoy, al sincronizar, el `.MOV` queda ausente y el `.mp4` entra como nuevo (pierde valoración, marca, color y colecciones). Idea: si un ausente y un nuevo de la misma carpeta comparten nombre base y duración (± 1 s), proponer reasociarlos (mismo id, ruta nueva).

---

## EBOOKS (Libros)

Definido con el autor el 16/11/2026, como punto de partida. La arquitectura, lo básico de los formatos, el detalle de cada paso y las decisiones (E1 a E10), en [MOD_EBOOKS.md](MOD_EBOOKS.md). El módulo aún no existe. Hasta `EBK 6` no se escribe en ningún libro; el escritor (`EBK 7`) va antes que la edición (`EBK 8`). Antes de `EBK 2` hace falta una carpeta de prueba con libros reales (en el catálogo del autor no hay ninguno).

### Fase EBK 1 — El módulo

- **EBK 1.1** Su línea en `MODULES` (`config/app_modules.py`), botón en la toolbar, icono y `EbookModule` (sobre `LibraryModule`: biblioteca, carpetas y fechas). Con él, las claves de los módulos en un solo sitio: las `MODE_*` de `mode_toolbar.py` repiten las de `MODULES` (`AUD 5.5` de [AUDITORIA.md](AUDITORIA.md)).
- **EBK 1.2** Los formatos que se catalogan: `.azw` y, solo en carpetas declaradas de libros, `.pdf`.

### Fase EBK 2 — Leer los metadatos

- **EBK 2.1** Lector de OPF y de EPUB (`core/ebooks/`): campos, portada y DRM.
- **EBK 2.2** La tabla `ebook_details` (una migración).
- **EBK 2.3** El extractor (`core/metadata/ebook/`, `EBOOK_FIELDS_VERSION`), con EPUB.
- **EBK 2.4** El `metadata.opf` de Calibre, si está junto al libro.
- **EBK 2.5** PDF y Kindle (MOBI, AZW3), con ExifTool: a comprobar con archivos reales.

### Fase EBK 3 — Verlos

- **EBK 3.1** Sección «Libro» del inspector, de solo lectura.
- **EBK 3.2** Orden propio: autor, título, serie y número, año.
- **EBK 3.3** Campos del grupo «Libros electrónicos» en filtros y colecciones inteligentes.

### Fase EBK 4 — Portadas como miniatura

- **EBK 4.1** La portada del EPUB y el `cover.jpg` de Calibre.
- **EBK 4.2** La de MOBI / AZW3.
- **EBK 4.3** La primera página del PDF (necesita una dependencia nueva: E4).

### Fase EBK 5 — Navegar

- **EBK 5.1** Secciones «Autores» (autor ▸ serie) y «Series».
- **EBK 5.2** Secciones «Materias», «Idiomas» y «Años».
- **EBK 5.3** La vista de lista (`GEN 18`) y las listas que se recorren con las flechas (lo de `MUS 4.3`).

### Fase EBK 6 — Leído / no leído y abrir

- **EBK 6.1** Leído / no leído: menú, atajo, filtro en «Atributos» y «No leídos» en la barra; en el `.arca.json`.
- **EBK 6.2** Abrir el libro con el programa del sistema.

### Fase EBK 7 — Escribir en los archivos

Sin interfaz: se prueba con copias.

- **EBK 7.1** Escritor de EPUB (el OPF dentro del ZIP), comprobando que el resto del libro no cambia.
- **EBK 7.2** En la cola de escritura; lo que no sabe guardar, y los libros con DRM, al `.arca.json`.
- **EBK 7.3** PDF con ExifTool, si la prueba con lectores reales sale bien (E5).

### Fase EBK 8 — Editar

- **EBK 8.1** Edición en la sección «Libro», de un libro y de varios.
- **EBK 8.2** Cambiar la portada de un EPUB.
- **EBK 8.3** Por lotes: nombre del archivo → título y autor; mayúsculas y minúsculas; buscar y reemplazar.

### Fase EBK 9 — Un libro, varios formatos

Una tarjeta por libro (EPUB, MOBI y PDF del mismo), con la tarjeta agrupada común (`GEN 17`).

### Fase EBK 10 — Internet

Datos y portada por ISBN, o por título y autor, como una edición más.

### Fase EBK 11 — Extras (sin orden)

Cómics (CBZ, CBR); FB2 completo; exportar un `metadata.opf` para Calibre.

---

## TRACKS

Plan revisado con el autor el 14/11/2026: lo básico, el perfil de elevación, la edición y la creación, de lo más útil a lo menos necesario. El detalle de cada paso (archivos, de qué depende, cómo se acepta) está en [MOD_TRACKS.md](MOD_TRACKS.md) §10; las decisiones, en §11.

### Fase TRK 5 — Perfil de elevación (queda un paso)

- **TRK 5.4** Extras, **en espera** (el autor, 15/11/2026): eje por tiempo además de por distancia.

### Fase TRK 6 — Edición

Imprescindibles (6.1 a 6.5) y útiles (6.6 a 6.8).

- **TRK 6.1** Guardar sin pérdidas, sobre el propio GPX (D2, decidida el 16/11/2026). Incluye que la actividad elegida en el inspector se escriba en el `<type>` del GPX, también sin editar el recorrido, con un escritor de GPX registrado en `core/userdata/writers.py` (decidido el 22/11/2026, [DECISIONES.md](DECISIONES.md): en todos los `<trk>`; «Sin actividad» lo quita; solo se toca el `<type>` y el resto queda byte a byte; sin migrar lo que ya está en el `.arca.json`). **Antes de empezar**, el autor recarga los GPX originales de `5 Tracks` (para quitar las actividades de prueba). Por resolver al empezar: las claves `activity` que queden en un `.arca.json` y los GPX 1.0.
- **TRK 6.2** El modelo de edición, con deshacer y rehacer.
- **TRK 6.3** Editar en el mapa: mover, borrar e insertar con el punto medio fantasma.
- **TRK 6.4** Tramos: seleccionar, estadísticas, borrar, recortar el principio o el final.
- **TRK 6.5** Dividir, unir e invertir.
- **TRK 6.6** Simplificar.
- **TRK 6.7** Limpiar errores del GPS: duplicados, picos, saltos de velocidad, nubes estando parado.
- **TRK 6.8** La elevación (modelo de elevaciones): rellenar, sustituir, suavizar.

### Fase TRK 7 — Creación

- **TRK 7.1** Dibujar punto a punto (estadísticas en vivo, altitud del modelo, exportar).
- **TRK 7.2** El enrutado por caminos.
- **TRK 7.3** Los waypoints (nombre, descripción, símbolo).

### Fase TRK 8 — Fotos y tracks

Para después; no depende de la edición y se puede adelantar. Pasos, por definir:

- Las fotos de la ruta y «Crear colección con esta ruta y sus fotos».
- Ubicar fotos por la hora con un GPX.

### Por decidir (TRACKS)

Detalle y recomendación en [MOD_TRACKS.md](MOD_TRACKS.md) §11; ninguna bloquea hasta su paso. **D2, decidida** (el autor, 16/11/2026): un GPX editado se guarda sobre el propio archivo, sin generar copias; cómo se hace con seguridad, en `TRK 6.1`.

| Decisión | Para | Qué |
|---|---|---|
| **D8** | `TRK 6.2` | Hora de los puntos insertados (recomendado: interpolada) |
| **D12** | `TRK 6.5` | Las horas al invertir un track (recomendado: quitarlas con aviso) |
| **D13** | `TRK 7.2` | El servicio de enrutado (a comparar al llegar) |
| **D4** | `TRK 8` | Cómo se calculan las fotos de una ruta |
| **D9** | Cada paso | Los textos del módulo (se proponen en cada paso) |

### Mejoras menores (TRACKS)

- **Sección «Track» del inspector**: sin selección no sale (el inspector solo da a las secciones los id seleccionados); si se quiere el total de lo que se ve («Todos los tracks: 93,7 km»), hace falta pasarles el origen. Tiempo en movimiento (sin las paradas): `core/tracks/profile.py` aún no lo calcula.
- **Waypoints**: el símbolo de cada uno (`<sym>`, que ya se lee) con un dibujo propio.
- **Perfil**: el resto de su estilo (`ProfileStyle`), si se quiere, en Opciones > Tracks.
- **Sin fecha** ([MOD_TRACKS.md](MOD_TRACKS.md) §10): MDT05 del IGN; otros formatos de track.

---

## Equivalencia con la numeración anterior

Para leer [HISTORIAL.md](HISTORIAL.md), [DECISIONES.md](DECISIONES.md) y las cabeceras del código, que citan los bloques de antes. Lo que no aparece (A.1, A.2, casi todo A.3) está terminado.

| Antes | Ahora |
|---|---|
| A.3 (lo que queda: guardar el filtro como colección inteligente) | `GEN 7` |
| A.4 (módulo Imagen completo) | `GEN 16`; `IMG 1` |
| A.5 (vista de lista; vista de mapa) | `GEN 18` y `MUS 5`; `GEN 8` y las fases de TRACKS |
| A.6 (módulos Vídeo, Audio y Tracks) | `MUS 1` a `MUS 10`, `VID 1` a `VID 10`, fases de TRACKS |
| A.7 («Abrir en su módulo») | Mejoras menores (GENERAL) |
| B (mejoras anotadas) | Las «Mejoras menores» de cada categoría; el deshacer, `GEN 1`; el reconocimiento facial, `IMG 3`; la edición para Audio y Vídeo, `MUS 6`, `MUS 7` y `VID 6` |
| C.2 (miniaturas de vídeo y audio) | `VID 4`, `VID 7` (carteles), `MUS 3` y `MUS 9` |
| C.3 (miniaturas, extras) | `GEN 4` |
| C.4 (datos del usuario, lo que falta) | `GEN 3`; la valoración en POPM, M5 de [MOD_MUSICA.md](MOD_MUSICA.md) |
| C.5 (más metadatos editables) | `GEN 2` |
| C.6 (extractores de audio y ebooks) | `MUS 1`; `EBK 2` |
| `GEN 9` (módulo Ebooks; solo del 16/11/2026) | La categoría EBOOKS: `EBK 1` a `EBK 11` |
| C.7 (hashes) | `CAT 2` |
| C.8 (archivos sueltos, ubicaciones solapadas) | `CAT 1` |
| C.9 (empaquetado) | `GEN 5` |
| C.10 (interfaz) | `GEN 6` |
| C.11 (optimizaciones) | `GEN 10` |
| C.12 (omitido de la v1) | Mejoras menores (GENERAL) |
| Fases 4 a 8 de [MOD_TRACKS.md](MOD_TRACKS.md) §10 | `TRK 4` a `TRK 8` (el mismo número) |
