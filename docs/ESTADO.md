# Arca Media — Estado del proyecto

> Dónde está el proyecto HOY. Se actualiza al terminar cada paso: lo nuevo entra en «Pendiente de verificar» y en «Últimos cambios»; cuando el autor lo comprueba, pasa a «Verificado», que guarda solo lo de los últimos días (lo anterior, en [HISTORIAL.md](HISTORIAL.md)). El detalle de cómo se probó cada entrega está en [HISTORIAL.md](HISTORIAL.md).
> Índice: [INDEX.md](INDEX.md).

**Actualizado**: 03/12/2026.

**En resumen**: el Catálogo funciona de punta a punta con imágenes: añadir y sincronizar carpetas, metadatos con ExifTool, miniaturas, cuadrícula y vista individual, clasificación (valoración, marca, color y selección rápida) guardada también en los archivos, palabras clave, colecciones (también inteligentes, con grupos de reglas), barra de filtros («Texto», «Atributos», «Metadatos» y ajustes personalizados) e inspector, que edita las palabras clave en todos los módulos y, en las fotos y vídeos de Imagen, el título, el pie, el creador, el copyright, la ubicación y el GPS (también guardados en los archivos). El módulo Imagen navega por carpetas, fechas y palabras clave. Vídeo, audio, GPX y ebooks se catalogan y se clasifican en bibliotecas. Música lee las etiquetas de las canciones (y las edita en el inspector y las escribe en el propio archivo: MP3, FLAC, Ogg, Opus y M4A) y tiene su sección «Audio» en el inspector, «Artistas» y «Años» en la barra, su orden y sus campos en los filtros y las colecciones, la vista de álbumes y las carátulas (como miniatura y en el inspector, donde se cambian, se borran, se copian y se extraen); Vídeo muestra su biblioteca con la barra de Tracks (biblioteca, carpetas y fechas), a falta de su navegación propia. Lo siguiente, en [PENDIENTE.md](PENDIENTE.md).

## Pendiente de verificar en Windows (lo último entregado)

| Entrega | Qué comprobar |
|---|---|
| **AUD 2.3: las migraciones del catálogo, sin borrar en cascada al rehacer una tabla** (03/12/2026; `catalog_schema` 2.7.1) | El caso que protege (una migración futura que rehaga una tabla) no se puede provocar desde la aplicación: lo prueban la autoprueba y una copia del catálogo del autor. Basta con que abrir el catálogo y cambiar de catálogo sigan como siempre. |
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

- **AUD 1.4: renombrar y mover reintentan si Windows tiene el archivo en uso un momento** (03/12/2026; `moves` 1.6.3; «sin encontrar funcionamientos anómalos»): cambiar el nombre de archivos y carpetas, arrastrar tarjetas y carpetas a otra carpeta y crear una carpeta con lo elegido, como siempre.
- **AUD 1.2: un error no previsto con un archivo ya no para la escritura en los archivos** (03/12/2026; `audio_writer` 1.0.3, `sync` 1.14.2; ídem): editar las etiquetas de unas canciones y valorar fotos llega a los archivos, como siempre.
- **AUD 1.1: el temporal de ExifTool que queda como única copia vuelve a su nombre** (03/12/2026; `xmp_writer` 1.5.0, `writers` 1.2.1; ídem): estrellas, color y palabras clave en un JPEG y en un RAW con sidecar llegan al archivo, como siempre.
- **AUD 1.5: el temporal de una canción se fuerza al disco antes de sustituir el original** (03/12/2026; `tag_writer` 1.5.1, `cover_export` 1.0.1; «comprobado que funciona como siempre»): editar las etiquetas y la carátula de unas canciones llega a los archivos, como antes.
- **AUD 1.3: los temporales de ExifTool no se catalogan** (03/12/2026; `scan_filter` 1.1.0; «comprobado»): una copia de un JPEG llamada `copia.jpg_exiftool_tmp`, al sincronizar la carpeta, no aparece en el catálogo.
- **`CHANGELOG.md`: el registro de cambios para quien usa la aplicación** (01/12/2026; nuevo, en la raíz; solo documentación; verificado el 03/12/2026): por versión, una línea por cambio en Añadido, Cambiado, Corregido y Quitado; lo de la 26.12 y el resumen de la 26.11.001.
- **`docs/ATAJOS.md`: los atajos de teclado y de ratón** (01/12/2026; nuevo, sacado del código; «comprobado»): por el sitio donde actúa la tecla y todas por orden; su fila en la tabla de `CLAUDE.md`.
- **Los documentos, recortados** (01/12/2026; `ESTADO.md`, `PENDIENTE.md`, `DECISIONES.md`, `HISTORIAL.md`, `INDEX.md` y dos filas de `CLAUDE.md`; «comprobado»): «Verificado» con lo de los últimos días; `PENDIENTE.md` sin lo terminado; `DECISIONES.md` por apartados.
- **Las cifras, todas del mismo ancho** (01/12/2026; `theme_fonts` 1.4.0, `resources/map/arca_map.css`; «todo bien»): en las barras, las fechas de las carpetas y los años alineados, y los números cifra bajo cifra; en el resto de la aplicación y en el mapa, nada cortado ni descolocado. A 12 px, cada cifra mide 8 px (10 px: 6; 11: 7; 13: 8; 15 y 16: 10; 22: 14), en Regular, SemiBold y cursiva.
- **`CAT 7.1` y `7.2b`: el resumen del catálogo, en Opciones > Catálogo** (01/12/2026; `core/catalog/catalog_summary.py` 1.0.0, `catalog_settings_page` 1.2.0, `general_settings_page` 1.1.0, `settings_page` 1.4.0, `settings_dialog` 2.2.3; «funciona», con una captura; después, los grises, «comprobado»): «Catálogo abierto» con «Mostrar en el Explorador»; el resumen con sus cifras (15 305 archivos, 2 ausentes, 8 ubicaciones, 13,6 GB de catálogo), calculado al ver la página; «General» sin «Catálogo abierto»; los nombres de las filas en gris y en blanco la cabecera, «Total» y «Espacio del catálogo». Con él, el resumen de `CAT 7` verificado; el mantenimiento, aparcado por el autor para planificarlo.
- **`CAT 7.2a`: lo que tarda en Opciones, en la base de las páginas** (01/12/2026; `settings_page` 1.3.0, `map_settings_page` 1.0.2; refactorización; «comprobado»): en Opciones > Mapa, lo que ocupa la caché, vaciarla y cerrar Opciones enseguida, como antes.
- **El módulo Música, «Música» para el usuario** (30/11/2026; `app_modules` 1.0.1, `ui/main_window.ui`; comprobado el 01/12/2026): el texto de ayuda del botón del módulo y el desplegable «Módulo» de Opciones > Paneles, «Música»; la sección «Audio» del inspector y el tipo «Audio» de «Atributos», como antes.
- **La raya de la carátula, siempre cuadrada** (30/11/2026; `ui_helpers/widgets/cover_image.py` 1.1.0; comprobado el 01/12/2026): con una carátula no cuadrada, la raya rodea el cuadrado entero y la imagen va centrada dentro; con una cuadrada y con el marcador, como antes; el marco, cuadrado con el inspector más ancho y más estrecho.
- **Opciones se abre en la última página** (30/11/2026; `settings_dialog` 2.2.0; «comprobado»): durante la sesión, en la que se veía al cerrarla; al reiniciar, en «General». El autor, además, movió «Música» detrás de «Metadatos» en `PAGES` y llamó a esta «Imagen - Metadatos».
- **`GEN 23.3`: las piezas comunes de las páginas de Opciones** (30/11/2026; `settings_page` 1.2.0 y las páginas; refactorización; «funciona»): las páginas, como antes; las casillas se guardan y se cargan. Con él, `GEN 23` verificada entera.
- **`GEN 23.2`: las páginas de Opciones, con desplazamiento** (30/11/2026; `settings_page` 1.1.0, `settings_dialog` 2.1.0; «comprobado»): Opciones a 720 × 520, sin barra en ninguna página; en «Paneles», las flechas debajo de las listas; en «General», las ayudas sangradas; achicada, el título fijo y el resto se desplaza.
- **`GEN 23.1`: cada página de Opciones, en su archivo** (30/11/2026; `settings_page`, `general_settings_page`, `catalog_settings_page`, `metadata_settings_page` y `map_settings_page` 1.0.0, nuevos; `settings_dialog` 2.0.0; refactorización; «comprobado»): las 7 páginas, la caché del mapa y guardar las opciones, como antes.
- **El nombre y la versión del programa, en `config/app_version.py`** (30/11/2026; `app_version` 1.0.0, `app_paths` 1.1.0 y los que los importan; refactorización; «comprobado»): todo como antes (el título de la ventana y de Opciones, «Versión 26.11.001», los avisos, el mapa y los logs). El autor lo deja así: en sus otros programas creará también `config/app_version.py`, del que importa `app_logging_manager.py`, el módulo compartido.
- **`MUS 9.4`: copiar y extraer la carátula** (29/11/2026; `cover_section` 1.2.0, `cover_actions` 1.2.0, `cover_export` 1.0.0, `image_sources` 1.1.1, `cover_image` 1.4.0, `ui_file_dialogs` 1.03, `inspector_controller` 1.14.0; «comprobados los 6 puntos» el 30/11/2026): el menú del «+» y del botón derecho; copiar y pegar en otra canción (también una de más de 1 200 px, tal cual) y en otro programa; «Extraer carátula…» con «folder.jpg» en la carpeta de la canción; con varias canciones; con el disco desconectado. Con él, `MUS 9` verificada entera. Al verla, el autor pidió la raya de la carátula siempre cuadrada (hecho el 30/11/2026, pendiente de verificar).
- **El aviso de una carátula no cuadrada** (29/11/2026; `cover_actions` 1.1.0, `cover_image` 1.3.0; «comprobado»): con una canción, «Carátula no cuadrada»; con varias, en el aviso de «Cambiar la carátula»; casi cuadrada, sin aviso.

## Últimos cambios

Los más recientes primero; se guardan los 10 últimos (los anteriores, en [HISTORIAL.md](HISTORIAL.md)).

- 03/12/2026: verificados AUD 1.1, 1.2 y 1.4. Hecho AUD 2.3: las migraciones del catálogo se aplican con las claves foráneas desactivadas y comprobadas antes de confirmar, para que una que rehaga una tabla no borre en cascada lo que cuelga de ella. El fallo «a veces» de la prueba de humo, explicado: era la salida en `cp1252` (ya en `TRAMPAS.md`).
- 03/12/2026: verificado AUD 1.5; el bloque 1 de la auditoría, cerrado (AUD 1.6, aplazado). Auditoría, bloque 2 (el catálogo: base de datos, transacciones y trabajos) revisado: 8 hallazgos por decidir con el autor (uno grave: el mismo catálogo abierto en dos ventanas), en [AUDITORIA.md](AUDITORIA.md).
- 03/12/2026: hecho AUD 1.5: el temporal de una canción (y el de una carátula extraída) se fuerza al disco antes de sustituir el original; aplazado AUD 1.6 (nombres con saltos de línea) hasta probar en macOS y Linux (`GEN 5`).
- 03/12/2026: hecho AUD 1.4: renombrar y mover archivos y carpetas reintentan durante un segundo si Windows los tiene en uso un momento (un antivirus, el indexador), en lugar de fallar al primer intento.
- 03/12/2026: verificado AUD 1.3. Hecho AUD 1.2: un error no previsto con una canción (o en un escritor) ya no para la escritura en los archivos ni avisa en cada pasada; se apunta en ese archivo, que sigue pendiente, y lo demás se escribe.
- 03/12/2026: hecho AUD 1.3: los temporales de ExifTool (`foto.jpg_exiftool_tmp`) ya no se catalogan como fotos al añadir o sincronizar una carpeta. Antes, en AUD 1.1, el autor decidió dejar como está el temporal que queda de antes (la foto sale ausente y se arregla a mano).
- 03/12/2026: hecho AUD 1.1 (elegido por el autor): el temporal de ExifTool que queda como única copia de una foto o de un sidecar vuelve a su nombre, en lugar de dar la foto por ausente o borrar el sidecar.
- 03/12/2026: auditoría, bloque 1 (la escritura en los archivos del usuario) revisado: 6 hallazgos por decidir con el autor (uno grave: el temporal de ExifTool que puede quedar como única copia), en [AUDITORIA.md](AUDITORIA.md).
- 03/12/2026: verificado `CHANGELOG.md`. Nuevo `docs/AUDITORIA.md` (acordado con el autor): la auditoría del código por bloques, antes de seguir con lo nuevo; hecha la línea base (la prueba de humo falla a veces, en «Cambiar nombre»).
- 01/12/2026: nuevo `CHANGELOG.md` (acordado con el autor): qué cambia en cada versión, para quien usa la aplicación; la 26.12 en curso y un resumen de la 26.11.001.