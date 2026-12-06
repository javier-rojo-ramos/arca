# Arca Media — Estado del proyecto

> Dónde está el proyecto HOY. Se actualiza al terminar cada paso: lo nuevo entra en «Pendiente de verificar» y en «Últimos cambios»; cuando el autor lo comprueba, pasa a «Verificado», que guarda solo lo de los últimos días (lo anterior, en [HISTORIAL.md](HISTORIAL.md)). El detalle de cómo se probó cada entrega está en [HISTORIAL.md](HISTORIAL.md).
> Índice: [INDEX.md](INDEX.md).

**Actualizado**: 06/12/2026.

**En resumen**: el Catálogo funciona de punta a punta con imágenes: añadir y sincronizar carpetas, metadatos con ExifTool, miniaturas, cuadrícula y vista individual, clasificación (valoración, marca, color y selección rápida) guardada también en los archivos, palabras clave, colecciones (también inteligentes, con grupos de reglas), barra de filtros («Texto», «Atributos», «Metadatos» y ajustes personalizados) e inspector, que edita las palabras clave en todos los módulos y, en las fotos y vídeos de Imagen, el título, el pie, el creador, el copyright, la ubicación y el GPS (también guardados en los archivos). El módulo Imagen navega por carpetas, fechas y palabras clave. Vídeo, audio, GPX y ebooks se catalogan y se clasifican en bibliotecas. Música lee las etiquetas de las canciones (y las edita en el inspector y las escribe en el propio archivo: MP3, FLAC, Ogg, Opus y M4A) y tiene su sección «Audio» en el inspector, «Artistas» y «Años» en la barra, su orden y sus campos en los filtros y las colecciones, la vista de álbumes y las carátulas (como miniatura y en el inspector, donde se cambian, se borran, se copian y se extraen); Vídeo muestra su biblioteca con la barra de Tracks (biblioteca, carpetas y fechas), a falta de su navegación propia. Lo siguiente, en [PENDIENTE.md](PENDIENTE.md).

## Pendiente de verificar en Windows (lo último entregado)

| Entrega | Qué comprobar |
|---|---|
| **`MOD_VIDEO.md`: la ficha se lee en la vista individual y se edita en el inspector** (06/12/2026; solo documentación: también `PENDIENTE.md` y `DECISIONES.md`; se sigue perfilando) | Que lo apuntado es lo que se habló: en `MOD_VIDEO.md`, §9 y §9.1 (lo que queda por perfilar), §12 (las funciones), `VID 7.5`, las fases `VID 8`, `11` y `12` y las decisiones V12 a V14. |

## Comprobaciones sueltas

Detalles concretos de entregas ya verificadas que todavía no se han mirado. Se hacen cuando haya ocasión; no bloquean nada.

- **`GEN 22.1`, los cambios sin aplicar**: «Guardar» y «Cancelar» del aviso (en Mp3tag o Lightroom) y que la tarjeta pulsada queda elegida sin arrastrar nada al mover el ratón; un clic en la barra, el mapa, la caja de «Texto» u otro módulo (pregunta); Tab o un clic en otra caja del inspector (guarda sin preguntar); Alt+Tab a otro programa y volver (se sigue escribiendo); con «Varios», solo «Edición múltiple»; «No volver a mostrar» y la opción de Opciones > Metadatos; el pie y el comentario; la lista de «Género» abierta y un clic en otra tarjeta.
- **El escritor de MP3 (`MUS 6.1c`) fuera de Mp3tag**: las copias de la carpeta de prueba (el autor las tiene en el escritorio, «Pruebas MUS») en **foobar2000** (suenan y enseñan los campos), en el **Explorador** (Propiedades > Detalles: título, artista, álbum, año y pista) y en el **móvil** (suenan y salen con lo editado).
- **Vídeos**: uno de Android y uno de cámara (Sony, Canon sin espejo, GoPro, DJI, `.MTS`) con `python -m core.metadata.inspect_cli archivo --json salida.json`: fecha de captura (sobre todo los de cámara: ¿UTC o local?), tamaño girado, cámara y duración; pasar las salidas para ajustar las etiquetas (hechos el 21/11/2026 un MOV de una Nikon D3100, AVI de compactas Canon y Ricoh y una película MKV, que va a Vídeo; su códec no se lee: `VID 1.1`). Que «Sin clasificar» se vacía casi entero. Que los vídeos del iPhone tienen objetivo, focal y apertura (inspector, vista «EXIF»).
- **Recorte de Lightroom** (fila «Recorte» del inspector): una foto vertical (orientación 6 u 8) recortada, un RAW con el recorte en el sidecar `.xmp` y un HEIC.
- **Inspector**: en «Metadatos», la fila «Flash» y la exposición redondeada como Lightroom («1/50 s», con el tiempo exacto en el texto emergente) en más fotos del móvil; Ctrl+A en un catálogo grande; en «Selección», un archivo ausente, un disco desconectado y el panel estrecho.
- **Marcador y duración**: canciones y GPX con su marcador; una foto con la miniatura fallida (paisaje); selección rápida, rechazada y no disponible sobre un marcador.
- **Palabras clave**: mover, borrar, purgar y marcar revisada, con los avisos de nombre repetido o no válido; «Familia > Ana» en «Últimas palabras clave» con dos «Ana»; la escritura comparada con Lightroom (`HierarchicalSubject` y `dc:subject`).
- **Eliminar**: archivos de una unidad de red (aviso).
- **Colecciones inteligentes**: abrir el editor con doble clic; reglas con cada tipo de valor.
- **Detección con el catálogo abierto**: la comprobación (cada 5 s y al volver a la ventana) de archivos que vuelven (los que desaparecen, vistos el 20/11 al borrar una carpeta fuera de la aplicación).
- **Datos del usuario con Lightroom**: qué hace Lightroom con un sidecar de RAW **creado** por la aplicación al «Leer metadatos del archivo» (con un sidecar que ya existía, de Lightroom, va bien: 14/11/2026); que `-overwrite_original` conserve en Windows la fecha de creación.
- **Metadatos de imagen**: `city` y `region` (se añadieron después de verificar `sublocation` y `country`).

## Nunca probado

- ExifTool con un `.hif` (HEIF de Canon o Fujifilm) (los RAW, comparados con Lightroom el 21/11/2026: [FORMATOS.md](FORMATOS.md)).
- La escritura de los datos del usuario de un BMP en el `.arca.json` (la del JPEG 2000, que va igual, verificada el 21/11/2026).
- macOS y Linux.
- Empaquetado con PyInstaller (incluir `tools/exiftool`, datos de `pillow-heif` y `puremagic`).
- Cuadrícula con catálogos muy grandes (decenas de miles de tarjetas visibles a la vez; con una carpeta de unas 10 000 fotos va bien).
- Detección de unidades de red en Windows (`GetDriveTypeW`) y la papelera real (`QFile.moveToTrash`).

## Verificado por el autor (Windows)

Se guardan las 20 entradas más recientes, más o menos (las de los últimos días); las anteriores pasan a [HISTORIAL.md](HISTORIAL.md), «Verificado por el autor», tal cual.

- **Los clips del móvil recomprimidos, a Imagen** (06/12/2026; `libraries` 1.6.0; «comprobado, los clips ya están en Imagen»): los 5 clips `IMG_…_HEVC`, de Vídeos a Imagen al sincronizar sus carpetas, y `20180819133641.mp4`, de «Sin clasificar» a Imagen al abrir el catálogo (visto también en el catálogo, en solo lectura: los 6 en Imagen, sin marca de puestos a mano); en Vídeos, solo las 5 películas MKV.
- **El comentario de la cabecera de `controllers/app_modules/base.py`** (06/12/2026; `base` 1.9.2, solo el comentario; «revisado»): las operaciones con el catálogo entero, en `folder_import`, `remove_actions` y `job_coordinator`, no en el controlador principal.
- **`DECISIONES.md`, más corto y al día** (06/12/2026; solo documentación: también la fila de `INDEX.md` y el «Resumen» de `MOD_MUSICA.md`; «revisado»): 12 decisiones menos (de 236 a 224), las que ya no valían corregidas, las repetidas juntadas, las largas acortadas al porqué y, en la cabecera, qué entra.
- **`TRAMPAS.md`, más corto y por apartados** (06/12/2026; solo documentación, y dos comentarios del código: `theme_fonts` 1.4.1 y `web_backend` 1.11.1; «revisado»): 24 trampas menos (de 183 a 159), el apartado «Mapa», cada una en su sitio y, en la cabecera, qué entra; el atributo «oculto» de macOS, en `GEN 5`.
- **Cierre de la auditoría** (06/12/2026; solo documentación: `AUDITORIA.md`, «8. Cierre»; `CLAUDE.md`, la línea «Robustez» y la fila de la auditoría; `PENDIENTE.md`, AUD 6.4 y 6.6 en «Mejoras menores» y la regla de las descargas en `GEN 19`; `TRAMPAS.md`, dos riesgos; «revisado»): la línea base al empezar y al cerrar, lo que queda abierto y las lecciones.
- **AUD 7.1 a 7.6: la periferia, más robusta** (06/12/2026; `app_config_manager` 1.26, `map_scheme` 1.3.0, `ui_file_manager` 1.1.1, `exiftool_runner` 1.4.0, `main.py`; `GEN 5` en `PENDIENTE.md`; «comprobados los 5 puntos»): la aplicación arranca con todos los ajustes y deja `settings.json.bak` al guardar; con BOM arranca con todos ellos, y con el archivo dañado, con los de la copia (y lo dice el registro); «Mostrar en el Explorador», las teselas del mapa y el registro (una sola línea de ExifTool, los ajustes largos en una línea corta), bien.
- **`docs/AUDITORIA.md`: la auditoría del código, por bloques** (03/12/2026; nuevo; enlazado desde `INDEX.md` y `PENDIENTE.md`; solo documentación; verificado el 06/12/2026, tras usarlo en seis bloques): el criterio y el orden, cómo se trabaja (formato, gravedad y estado de cada hallazgo), la tabla de los bloques, la línea base y los hallazgos de cada bloque.
- **AUD 6.3: tres copias pequeñas de la interfaz, una sola vez; «1.204 canciones»** (05/12/2026; `metadata_section` 1.4.0, `formatting` 1.10.0, `full_image_loader` 1.2.0, `audio_section` 1.2.2 y seis módulos más en `x.x.1`; borrado `hard_drive.svg`; «comprobados los puntos 1 y 2», después «lo que faltaba»): el aviso «Edición múltiple» en «Metadatos», «Audio» y «Track»; «1.204 canciones» en los avisos de las carátulas y en el texto emergente de la duración (en `CHANGELOG.md`); las miniaturas, como siempre.
- **AUD 4.1: las tarjetas elegidas se leen de una vez, no de una en una** (05/12/2026; `grid_selection` 1.0.0, nuevo, y siete módulos en `x.x.1`; refactorización; «comprobados los 6 puntos»): el inspector, la barra inferior, la valoración, la marca y el color con el teclado y con un clic, «Crear colección...», la vista individual y el orden, como siempre, con unas pocas elegidas y con Ctrl+A. El mapa, igual (y así se queda: con varios tracks elegidos, el activo es el primero de la selección).
- **AUD 6.2: una sola regla para los `.xmp` que comparten dos RAW** (05/12/2026; `policy` 1.7.0, `media_removal` 1.3.2, `moves` 1.6.5; refactorización; «comprobado»): renombrar y eliminar un RAW con su `.xmp`, solo y con otro RAW del mismo nombre, como siempre.
- **AUD 6.1: fuera el código que nadie usaba** (05/12/2026; cuatro módulos y 15 iconos borrados; `keywords` 1.9.0 y diez módulos más en `x.x.1`; `recursos_rc.py` regenerado; refactorización; «comprobado»): la aplicación arranca y se ve como siempre, con sus iconos, las palabras clave y la tira de fotos del mapa.
- **AUD 5.2: las tarjetas deciden el marcador solo por el estado de su miniatura** (05/12/2026; `thumbnails_delegate` 2.24.0; refactorización; «comprobados los 4 puntos»): en la cuadrícula, las fotos y las canciones con su miniatura y sin parpadeos, los vídeos con su marcador y la duración, los tracks con su recorrido y la tira de fotos del mapa, como siempre.
- **AUD 5.1: leer el recorrido de un track, de un controlador a `core/`** (05/12/2026; `core/catalog/track_detail.py` 1.0.0, nuevo; `track_detail_controller` 1.4.0, `track_profile_controller` 1.3.1; refactorización; «comprobado en Tracks, funciona como antes»): en Tracks, con el mapa, el recorrido completo del track elegido, la banda del perfil y volver a un track ya visto, como siempre.
- **Auditoría, bloque 4: el vigilante del hilo principal** (05/12/2026; `ui_helpers/helpers/ui_stall_watchdog.py` 1.0.0, nuevo, y `main.py`; «lo he notado todo muy fluido», «sin el argumento va como siempre»): con `main.py --vigilante`, la sesión del autor (10,6 min) dejó en el registro sus 10 bloqueos y el resumen; sin el argumento, la aplicación, como siempre.
- **AUD 3.3: las miniaturas, con más hilos en los equipos con muchos núcleos** (04/12/2026; `core/thumbnails/job.py` 1.3.0; «comprobado»): unas 600 miniaturas regeneradas; la cuadrícula y los módulos, mientras tanto, fluidos como antes.
- **AUD 3.1: un archivo que cuelga ExifTool se busca de uno en uno** (04/12/2026; `exiftool_extractor` 1.3.0, `exiftool_runner` 1.3.0; «comprobado»): la lectura de metadatos, como siempre.
- **AUD 3.2: «Cancelar» detiene la lectura de ExifTool al momento** (04/12/2026; `exiftool_runner` 1.2.0; «comprobado»): la lectura de metadatos, como siempre, y «Cancelar» en «Leyendo metadatos» la cierra enseguida.
- **AUD 2.7: un archivo movido no queda ausente por la comprobación de cada 5 s** (04/12/2026; `availability` 1.2.1; «comprobado»): los ausentes se ven como siempre.
- **AUD 2.6: la nota de una operación con archivos, a salvo de un corte de luz** (04/12/2026; `moves` 1.6.4; «comprobado»): renombrar y mover archivos y carpetas, como siempre.
- **AUD 2.5: añadir y sincronizar carpetas esperan a eliminar y mover** (04/12/2026; `job_coordinator` 1.4.0, `folder_import` 1.2.0, controlador; «comprobado»): añadir y sincronizar, como siempre, también con la lectura de metadatos o las miniaturas en marcha; mientras se elimina, se mueve o se cambia una carátula, avisan y no empiezan.

## Últimos cambios

Los más recientes primero; se guardan los 10 últimos (los anteriores, en [HISTORIAL.md](HISTORIAL.md)).

- 06/12/2026: verificados los clips del móvil recomprimidos, a Imagen («comprobado, los clips ya están en Imagen»); en `CHANGELOG.md`, en «Corregido».
- 06/12/2026: los clips del móvil recomprimidos, a Imagen (`core/catalog/libraries.py` 1.6.0, pedido por el autor): por el nombre, uno de cámara o de móvil (`IMG_`, `VID_`...) gana a las etiquetas de ripeo (`IMG_0389_HEVC.mp4` iba a Vídeos por «HEVC»), aunque no al episodio ni al año entre paréntesis; y se reconoce la fecha y la hora sin separador (`20180819133641.mp4`). En el catálogo de prueba, cambian 6 de sus 61 vídeos, los esperados.
- 06/12/2026: empezado a perfilar el módulo Vídeo con el autor ([MOD_VIDEO.md](MOD_VIDEO.md)): la ficha completa, en la vista individual (HTML en un `QTextBrowser`, de solo lectura); la edición, solo en el inspector, una fila por campo (`VID 8.2` descartado); nuevas `VID 7.5` (fotos del director y de los actores), `VID 11` (estadísticas) y `VID 12` (exportar e imprimir); §12, las funciones de partida. Visto en una captura: cinco clips del móvil (`IMG_…_HEVC`) en Vídeos, por la regla del nombre (en `PENDIENTE.md`). Solo documentación.
- 06/12/2026: verificado el comentario de la cabecera de `controllers/app_modules/base.py` («revisado»).
- 06/12/2026: corregido el comentario de la cabecera de `controllers/app_modules/base.py` (1.9.2), que aún decía que las operaciones con el catálogo entero están en el controlador principal (desde `GEN 15`, en `folder_import`, `remove_actions` y `job_coordinator`).
- 06/12/2026: verificado `DECISIONES.md`, más corto y al día («revisado»).
- 06/12/2026: `DECISIONES.md`, más corto y al día (con el visto bueno del autor): 12 decisiones menos (de 236 a 224; de 183 a 170 KB): fuera las que ya estaban en otro documento, las sustituidas y las triviales; corregidas las que ya no valían; juntadas las repetidas; acortadas al porqué las que repetían la cabecera del código o un `MOD_`; y, en la cabecera, qué entra.
- 06/12/2026: verificado `TRAMPAS.md`, más corto y por apartados («revisado»).
- 06/12/2026: verificado el cierre de la auditoría («revisado»). `TRAMPAS.md`, más corto y por apartados (con el visto bueno del autor): 24 trampas menos (de 183 a 159; de 78 a 73 KB), las que ya estaban en otro documento, las resueltas, las triviales y las que solo describían cómo funciona algo; un apartado «Mapa»; cada una en su sitio; y en la cabecera, qué entra en él.
- 06/12/2026: cerrada la auditoría del código ([AUDITORIA.md](AUDITORIA.md), «8. Cierre»): la línea base final, igual o mejor que al empezar (189 autopruebas, la prueba de humo 20 de 20 y las reglas de arquitectura, cumplidas); lo que queda abierto, apuntado en su paso de `PENDIENTE.md` (AUD 6.4 y 6.6, en «Mejoras menores» de GENERAL); dos riesgos aceptados, en `TRAMPAS.md`; y, en `CLAUDE.md`, tres reglas de robustez y la fila de la auditoría al día. Solo documentación.
