# Arca Media — Estado del proyecto

> Dónde está el proyecto HOY. Se actualiza al terminar cada paso: lo nuevo entra en «Pendiente de verificar» y en «Últimos cambios»; cuando el autor lo comprueba, pasa a «Verificado», que guarda solo lo de los últimos días (lo anterior, en [HISTORIAL.md](HISTORIAL.md)). El detalle de cómo se probó cada entrega está en [HISTORIAL.md](HISTORIAL.md).
> Índice: [INDEX.md](INDEX.md).

**Actualizado**: 05/12/2026.

**En resumen**: el Catálogo funciona de punta a punta con imágenes: añadir y sincronizar carpetas, metadatos con ExifTool, miniaturas, cuadrícula y vista individual, clasificación (valoración, marca, color y selección rápida) guardada también en los archivos, palabras clave, colecciones (también inteligentes, con grupos de reglas), barra de filtros («Texto», «Atributos», «Metadatos» y ajustes personalizados) e inspector, que edita las palabras clave en todos los módulos y, en las fotos y vídeos de Imagen, el título, el pie, el creador, el copyright, la ubicación y el GPS (también guardados en los archivos). El módulo Imagen navega por carpetas, fechas y palabras clave. Vídeo, audio, GPX y ebooks se catalogan y se clasifican en bibliotecas. Música lee las etiquetas de las canciones (y las edita en el inspector y las escribe en el propio archivo: MP3, FLAC, Ogg, Opus y M4A) y tiene su sección «Audio» en el inspector, «Artistas» y «Años» en la barra, su orden y sus campos en los filtros y las colecciones, la vista de álbumes y las carátulas (como miniatura y en el inspector, donde se cambian, se borran, se copian y se extraen); Vídeo muestra su biblioteca con la barra de Tracks (biblioteca, carpetas y fechas), a falta de su navegación propia. Lo siguiente, en [PENDIENTE.md](PENDIENTE.md).

## Pendiente de verificar en Windows (lo último entregado)

| Entrega | Qué comprobar |
|---|---|
| **AUD 4.1: las tarjetas elegidas se leen de una vez, no de una en una** (05/12/2026; `grid_selection` 1.0.0, nuevo, y siete módulos en `x.x.1`; refactorización: nada debería cambiar, salvo que con miles de elegidas va más rápido) | Con unas tarjetas elegidas (sueltas con Ctrl y seguidas con Mayús) y después con Ctrl+A en tu catálogo: el inspector y la barra inferior reflejan lo elegido; una valoración, una marca o un color con el teclado, y un clic en las estrellas de una tarjeta elegida, van a todas las elegidas (en una sin elegir, solo a ella); en «Crear colección...», «Incluir los N elementos seleccionados» cuenta las que son; la vista individual abre la tarjeta actual; al cambiar el orden, lo elegido sigue elegido. El mapa, sin cambios. |
| **`docs/AUDITORIA.md`: la auditoría del código, por bloques** (03/12/2026; nuevo; enlazado desde `INDEX.md` y `PENDIENTE.md`; solo documentación) | Que sirve para ir bloque a bloque: el criterio y el orden, cómo se trabaja (formato, gravedad y estado de cada hallazgo), la tabla de los bloques, la línea base y los candidatos de cada bloque. |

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
- **AUD 2.4: una copia del catálogo antes de migrarlo** (04/12/2026; `catalog_backup` 1.0.0, `catalog_opener` 1.5.0; «comprobado»): abrir y cambiar de catálogo, como siempre, y sin la carpeta `backups/` (sin migración pendiente). La copia de verdad, con la próxima migración (la v8).
- **AUD 2.2: el catálogo, en un disco de este equipo** (04/12/2026; `catalog_builder` 1.04, `catalog_opener` 1.4.0, controlador; «comprobado»): abrir y crear catálogos en un disco de este equipo, como siempre; en una unidad de red, no se crean ni se abren, con su aviso.
- **AUD 2.1: un catálogo, una sola instancia del programa** (03/12/2026; `catalog_lock` 1.0.0, `catalog_opener` 1.3.0, `db_manager` 1.2.0, controlador; «comprobado lo que me decías», con una captura): una segunda instancia, al reabrir el último catálogo, avisa «Este catálogo ya está abierto en otra instancia del programa.» con la ruta debajo y se queda sin catálogo.
- **AUD 2.3: las migraciones del catálogo, sin borrar en cascada al rehacer una tabla** (03/12/2026; `catalog_schema` 2.7.1; «comprobado que abrir y cambiar a otro catálogo funcionan como antes»).
- **AUD 1.4: renombrar y mover reintentan si Windows tiene el archivo en uso un momento** (03/12/2026; `moves` 1.6.3; «sin encontrar funcionamientos anómalos»): cambiar el nombre de archivos y carpetas, arrastrar tarjetas y carpetas a otra carpeta y crear una carpeta con lo elegido, como siempre.
- **AUD 1.2: un error no previsto con un archivo ya no para la escritura en los archivos** (03/12/2026; `audio_writer` 1.0.3, `sync` 1.14.2; ídem): editar las etiquetas de unas canciones y valorar fotos llega a los archivos, como siempre.
- **AUD 1.1: el temporal de ExifTool que queda como única copia vuelve a su nombre** (03/12/2026; `xmp_writer` 1.5.0, `writers` 1.2.1; ídem): estrellas, color y palabras clave en un JPEG y en un RAW con sidecar llegan al archivo, como siempre.
- **AUD 1.5: el temporal de una canción se fuerza al disco antes de sustituir el original** (03/12/2026; `tag_writer` 1.5.1, `cover_export` 1.0.1; «comprobado que funciona como siempre»): editar las etiquetas y la carátula de unas canciones llega a los archivos, como antes.
- **AUD 1.3: los temporales de ExifTool no se catalogan** (03/12/2026; `scan_filter` 1.1.0; «comprobado»): una copia de un JPEG llamada `copia.jpg_exiftool_tmp`, al sincronizar la carpeta, no aparece en el catálogo.

## Últimos cambios

Los más recientes primero; se guardan los 10 últimos (los anteriores, en [HISTORIAL.md](HISTORIAL.md)).

- 05/12/2026: verificado AUD 6.2. Hecho AUD 4.1: las tarjetas elegidas se leen por tramos en un solo sitio (`ui_helpers/helpers/grid_selection.py`), en lugar de cinco copias que preguntaban por cada tarjeta (35 ms tras un Ctrl+A con 15 306 archivos; ahora, menos de 1). Nada más cambia. El mapa sigue leyendo la selección a su manera (de ella sale el track activo).
- 05/12/2026: verificado AUD 6.1. Hecho AUD 6.2: la regla de qué `.xmp` comparten dos RAW con el mismo nombre (que decide qué va a la Papelera con el RAW y qué se copia al moverlo o renombrarlo), una sola vez, en `core/userdata/policy.py`. Nada cambia en la aplicación.
- 05/12/2026: hecho AUD 6.1: fuera el código que nadie usaba (cuatro módulos, diez nombres, 13 constantes y 15 iconos, y el árbol de palabras clave de antes de K3). Nada cambia en la aplicación. Elegidos también AUD 6.2, 6.3 y 4.1 (con «1.204 canciones» en los avisos de las carátulas).
- 05/12/2026: auditoría, bloque 6 (duplicación, código sin uso y abstracciones prematuras) revisado, sin cambiar el código: 7 hallazgos y AUD 4.1 (del bloque 4), por decidir con el autor. Los más útiles: quitar lo que nadie usa (cuatro módulos, diez nombres y quince iconos; AUD 6.1) y una sola regla de qué `.xmp` es de qué RAW, hoy copiada al eliminar y al mover (AUD 6.2). En [AUDITORIA.md](AUDITORIA.md).
- 05/12/2026: verificado AUD 5.2. El bloque 5 de la auditoría (capas y acoplamiento), cerrado: AUD 5.1 y 5.2, hechos y verificados; AUD 5.3 (el controlador principal) y AUD 5.4 (las vistas del centro), aplazados a los pasos que los tocarán (`GEN 1.2`; `VID 8.1` o `GEN 18.1`); AUD 5.5, descartado salvo las claves de los módulos (con `EBK 1.1`). Lo siguiente de la auditoría, el bloque 6.
- 05/12/2026: hecho AUD 5.2: las tarjetas de la cuadrícula deciden si llevan el marcador solo por el estado de su miniatura, sin una lista propia de los tipos con miniatura; con `VID 4.1`, los vídeos saldrán con su fotograma sin tocar la cuadrícula. Nada cambia en la aplicación. En `DECISIONES.md`, dónde va el código de los tracks (`core/tracks/` o `core/catalog/`).
- 05/12/2026: hecho AUD 5.1: leer el recorrido completo de un track y su perfil pasa de `controllers/track_detail_controller.py` a `core/catalog/track_detail.py` (sin Qt), listo para la edición de los tracks y las fotos de un track. Nada cambia en la aplicación.
- 05/12/2026: auditoría, bloque 5 (capas y acoplamiento) revisado, sin cambiar el código: las capas se respetan y no hay ciclos al importar; un módulo nuevo cuesta su ficha, una clase corta y su botón. 5 hallazgos por decidir con el autor (el más útil, AUD 5.1: leer el recorrido de un track, de un controlador a `core/`), en [AUDITORIA.md](AUDITORIA.md).
- 05/12/2026: verificado el vigilante (`--vigilante`; sin el argumento, como siempre). AUD 4.1, aplazado al bloque 6 (el autor): el bloque 4 de la auditoría (la fluidez del hilo principal), cerrado. Lo siguiente, el bloque 5 (capas y acoplamiento), en [AUDITORIA.md](AUDITORIA.md).
- 05/12/2026: la sesión del autor con el vigilante (10,6 min, su catálogo de 15 306 archivos; «lo he notado todo muy fluido»): 10 bloqueos de 50 ms o más, el mayor de 255 ms (abrir el mapa por primera vez); ninguno se nota. El bloque 4 de la auditoría, revisado y medido: 1 hallazgo opcional (AUD 4.1, leer la selección por tramos), por decidir, en [AUDITORIA.md](AUDITORIA.md).