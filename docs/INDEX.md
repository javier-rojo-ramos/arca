# Arca Media — Índice de la documentación

Catalogador de archivos multimedia (tipo DAM) de escritorio y multiplataforma (Windows, macOS, Linux), inspirado en Lightroom, FastStone, Mp3tag y VisualDivX. Gestiona colecciones de **imágenes** (en curso), **vídeo, audio y ebooks** (previstos). Python 3.14 + PySide6 (vía `qtpy`), SQLite y ExifTool. Uso interno de la empresa; se empaquetará con PyInstaller (pendiente: [PENDIENTE.md](PENDIENTE.md), `GEN 5`).

**¿En qué punto está el proyecto?** → [ESTADO.md](ESTADO.md) (qué está hecho, qué falta por verificar y los últimos cambios).
**¿Qué viene después?** → [PENDIENTE.md](PENDIENTE.md).
**¿Qué ha cambiado en cada versión?** → [CHANGELOG.md](../CHANGELOG.md) (para quien usa la aplicación).
**Reglas de trabajo** (para personas y para la IA) → [CLAUDE.md](../CLAUDE.md).

## Documentos

| Documento | Qué contiene | Cuándo leerlo |
|---|---|---|
| [ESTADO.md](ESTADO.md) | Lo entregado pendiente de verificar, lo verificado en los últimos días, lo nunca probado y los últimos cambios | Siempre, al empezar |
| [PENDIENTE.md](PENDIENTE.md) | Hoja de ruta por categorías (GENERAL y una por módulo: CATÁLOGO, IMAGEN, MÚSICA, VÍDEO, EBOOKS y TRACKS), en fases y pasos (`TRK 6.3`); al final, la equivalencia con la numeración anterior (A, B, C) | Al decidir el siguiente paso |
| [AUDITORIA.md](AUDITORIA.md) | La auditoría del código por bloques (del 03 al 06/12/2026, sobre la 26.12; cerrada): criterio, cómo se trabajó, el estado de cada bloque (con su fecha, versión y commit), sus hallazgos, con su gravedad y su estado, y el cierre (la línea base al empezar y al cerrar, lo que queda abierto y las lecciones) | Al retomar uno de sus aplazados (cada uno, apuntado en su paso de [PENDIENTE.md](PENDIENTE.md)) |
| [ARQUITECTURA.md](ARQUITECTURA.md) | Principios, componentes, reglas de arquitectura, **mapa del proyecto (qué hace cada archivo)** y qué corre en cada hilo | Para orientarse o encontrar dónde está algo |
| [MODELO_DE_DATOS.md](MODELO_DE_DATOS.md) | Convenciones de los datos, tablas, bloques de columnas (quién escribe cada una), migraciones | Al tocar la base de datos o una consulta |
| [FLUJOS.md](FLUJOS.md) | Paso a paso de cada operación: arranque, catálogo, añadir carpeta, metadatos, miniaturas, cuadrícula, datos del usuario, opciones, barra lateral, cierre, módulos, inspector, eliminar, barra inferior, barra de filtros | Al cambiar el comportamiento de una operación |
| [METADATOS.md](METADATOS.md) | Dónde se guarda cada dato y el **mapa de campos por módulo** (comunes, Imagen, Tracks y Música: dónde se guarda cada dato, de qué etiqueta sale, dónde se ve y si se cambia); cómo se leen las imágenes (prioridad entre etiquetas), equivalencias con Lightroom y la escritura de los metadatos | Al añadir o corregir un campo, o para saber dónde está un dato |
| [MINIATURAS.md](MINIATURAS.md) | Tamaños, reglas, orígenes por formato, caché | Al tocar las miniaturas |
| [FORMATOS.md](FORMATOS.md) | Los formatos admitidos, por biblioteca: si se catalogan, si tienen miniatura, si se leen sus metadatos y dónde se guardan los datos del usuario; qué se ha probado con archivos reales y qué falta | Al preguntar si se admite un formato o al añadir uno |
| [MOD_TRACKS.md](MOD_TRACKS.md) | **Módulo Tracks y componente de mapa** (antes `MAPA.md`; `MapView` lo usan también el Catálogo e Imagen): arquitectura (tecnología, API, capas, elevación, datos, correlación foto-track, edición de GPX; qué hay hecho y dónde) y plan en fases (`TRK`). Hechas las fases 0 a 5; pendientes, la 6, la 7 y la 8 | Al tocar el mapa o seguir con el módulo Tracks |
| [MOD_CATALOGO.md](MOD_CATALOGO.md) | **Módulo Catálogo** y lo que es del catálogo entero: qué es un catálogo, añadir y sincronizar carpetas, bibliotecas, ausentes, colecciones, eliminar; dónde está cada cosa y lo que falta (`CAT 1`, `CAT 2` y lo de otras categorías que le afecta). Escrito a posteriori, desde el código | Para orientarse en el Catálogo |
| [MOD_IMAGEN.md](MOD_IMAGEN.md) | **Módulo Imagen** (fotos y vídeos personales): cómo funciona hoy (barra, vistas, inspector, filtros, datos, lo que se guarda en los archivos, miniaturas), dónde está cada cosa y lo que falta (`IMG 1` a `IMG 3` y lo de otras categorías que le afecta). Escrito a posteriori, desde el código | Para orientarse en el módulo Imagen |
| [MOD_MUSICA.md](MOD_MUSICA.md) | **Módulo Música** (Audio): arquitectura (mutagen, `audio_details`, tabla campo ↔ etiqueta, escritura en los archivos, carátulas, la barra, el orden, los filtros y la vista de álbumes) y plan en fases `MUS 1` a `MUS 10`. Diseño acordado el 16/11/2026; hechas la lectura de las canciones, la sección «Audio» del inspector, «Artistas» y «Años», el orden, los filtros, las carátulas como miniatura, la vista de álbumes, la carátula en el inspector, la escritura en los archivos (`MUS 6`), la edición en el inspector con la lista de géneros (`MUS 7.1` y `7.4`) y cambiar, borrar, copiar y extraer las carátulas (`MUS 9`); pendientes, entre otras, las herramientas por lotes (`MUS 8`) e Internet (`MUS 10`) | Antes de cada paso del módulo Música |
| [MOD_VIDEO.md](MOD_VIDEO.md) | **Módulo Vídeo** (películas, series, documentales...): arquitectura prevista (fichas por obra, una tarjeta por obra, géneros y personas, descarga de la web, visto / no visto) y plan en fases `VID 1` a `VID 10`. Diseño acordado el 16/11/2026 y perfilado el 06 y el 07/12/2026; hechos el fotograma como miniatura (`VID 4.1`), los datos técnicos (`VID 1.1`), leer el nombre (`VID 1.2`), el esquema de las obras (`VID 2.1`), crearlas y enlazar los archivos (`VID 2.2`), su tipo (`VID 2.3`), la tarjeta con el título de la obra (`VID 3.4`), la vista «Títulos», una tarjeta por obra (`VID 3.5`), y la sección «Vídeo» del inspector, con los datos técnicos (`VID 3.1a`) | Antes de cada paso del módulo Vídeo |
| [MOD_EBOOKS.md](MOD_EBOOKS.md) | **Módulo Ebooks** (Libros): lo básico de los formatos (EPUB, PDF, Kindle) y arquitectura prevista (lectura, portadas, escritura en EPUB, convivencia con Calibre); plan en fases `EBK 1` a `EBK 11`. Diseño acordado el 16/11/2026 como punto de partida; sin implementar | Antes de cada paso del módulo Ebooks |
| [ATAJOS.md](ATAJOS.md) | Los atajos de teclado y de ratón, por el sitio donde actúan (toda la ventana, clasificar, cuadrícula, vista individual, mapa, inspector, barras, botones laterales del ratón) y todas las teclas por orden | Para saber qué hace una tecla o si está libre |
| [COMO_AMPLIAR.md](COMO_AMPLIAR.md) | La tabla «Quiero... → toco...» | Antes de añadir algo nuevo |
| [PRUEBAS.md](PRUEBAS.md) | Autopruebas, ventanas que se abren solas, diagnóstico con ExifTool | Para comprobar un cambio |
| [DECISIONES.md](DECISIONES.md) | Por qué las cosas son como son (con fecha), por apartados: proyecto, catálogo, metadatos, miniaturas, datos del usuario, interfaz, palabras clave, colecciones y filtros, mapa y Tracks, Música, Vídeo y Ebooks; en su cabecera, qué entra | Antes de cambiar algo que parece raro (solo su apartado) |
| [TRAMPAS.md](TRAMPAS.md) | Comportamientos que sorprenden y errores fáciles de cometer, por apartados: Qt e interfaz, el mapa, la escritura en los archivos (ExifTool y mutagen), los datos del usuario, el catálogo, la cuadrícula y las miniaturas, el arranque y las pruebas; en su cabecera, qué entra | Antes de tocar un área delicada (solo su apartado) |
| [HISTORIAL.md](HISTORIAL.md) | Registro de cambios, detalle de cómo se probó cada entrega y lo verificado por el autor que ya no está en `ESTADO.md` | Solo si hace falta el detalle de algo pasado |

**Un documento `MOD_` por módulo de la aplicación** (acordado el 16/11/2026): `MOD_<MÓDULO>.md` describe, por un lado, la arquitectura del módulo y, por otro, su planificación (fases y pasos, con los códigos de [PENDIENTE.md](PENDIENTE.md)). Existen los seis: `MOD_CATALOGO.md`, `MOD_IMAGEN.md`, `MOD_MUSICA.md`, `MOD_VIDEO.md`, `MOD_TRACKS.md` y `MOD_EBOOKS.md` (este, de un módulo que aún no existe).

Documentación por carpeta del código (detalle y recetas): [core/metadata/LEEME.md](../core/metadata/LEEME.md) · [core/thumbnails/LEEME.md](../core/thumbnails/LEEME.md) · [core/userdata/LEEME.md](../core/userdata/LEEME.md). Cada archivo `.py` explica en su cabecera qué hace y cómo se usa, y cada función, en su docstring.

## Versiones actuales

Al cambiar una de estas versiones, actualizar esta tabla.

| | |
|---|---|
| Aplicación | Arca Media 26.12 (`config/app_version.py`: `APP_NAME` «arca», `APP_NAME_COMERCIAL` y `APP_VERSION`; desde el 01/12/2026, con el formato año.mes) |
| Esquema de la base de datos | v9: la v1, consolidada el 05/11/2026, la migración 2 (`metadata_edit_pending`, 10/11/2026), la 3 (`gps_direction` en `media_items`, 11/11/2026), la 4 (`track_details.overview`, contorno de los tracks, 13/11/2026) la 5 (`file_operations`, registro de las operaciones con archivos, 19/11/2026) la 6 (`folders`, las carpetas del catálogo, 19/11/2026), la 7 (`audio_details`, los datos de las canciones, 25/11/2026), la 8 (los datos técnicos de los vídeos: columnas en `video_details` y la tabla `video_tracks`, 08/12/2026) y la 9 (las obras del módulo Vídeo: `video_works`, los géneros, las personas, los créditos y la obra de cada archivo en `video_details`, 08/12/2026) (`PRAGMA user_version` = número de migraciones de `core/catalog/catalog_schema.py`; los catálogos llevan la marca `APPLICATION_ID` en `PRAGMA application_id`) |
| Lista de campos de imagen | versión 14 (`IMAGE_FIELDS_VERSION`; incluye la lectura de los datos del usuario y de las palabras clave; GPS con el XMP primero; el tamaño de HEIC, HEIF y AVIF girado con su `irot`; el área útil de los RAW de Nikon, Olympus y Pentax; el objetivo sin códigos numéricos y, en las réflex Nikon, con sus números; los CRW, sin EXIF; la marca de la cámara, con su nombre corto) |
| Lista de campos de vídeo | versión 7 (`VIDEO_FIELDS_VERSION`; desde el 08/12/2026, los datos técnicos —contenedor, códec, fotogramas, profundidad de color, HDR, tasas y las pistas de audio y de subtítulos— con `ffprobe`, no con ExifTool; la marca de la cámara, con su nombre corto; con el objetivo, sin códigos numéricos y, en las réflex Nikon, con sus números; la hora local de las Nikon y de los AVI de compactas; comprobada con vídeos de iPhone, una Nikon D3100 y compactas Canon y Ricoh) |
| Lector de GPX | versión 5 (`TRACK_EXTRACTOR_VERSION`; umbral de desnivel 8 m; con el contorno simplificado del recorrido, como mucho 1 000 puntos; la actividad, como clave de la lista) |
| Lista de campos de audio | versión 2 (`AUDIO_FIELDS_VERSION`, en `core/metadata/audio/extractor.py`; desde el 28/11/2026, los saltos de línea de Windows de los textos, como «\n»; las etiquetas con mutagen, la tabla de `core/audio/tag_map.py`; el año con su precisión y, sin año, sin fecha; los datos técnicos y la carátula con su huella) |
| Motor de miniaturas | versión 2 (`THUMBNAIL_VERSION`) |
| Reglas de las colecciones inteligentes | versión 2 (`collections.rules_json`; con grupos de un nivel; se sigue leyendo la 1); 55 campos en `core/catalog/smart_fields.py` (23 Estándar, 11 Imagen, 15 Audio, 6 Tracks GPS; grupos Vídeo y Ebooks aún vacíos); 40 también como columnas de «Metadatos» (`browse`) |

## Al retomar el proyecto

- **Con Claude Code (VS Code)**: `CLAUDE.md` se lee solo al empezar. Basta con decir qué se quiere hacer.
- **En un chat de claude.ai**: adjuntar el REPOMIX (incluye `CLAUDE.md` y `docs/`) y pedir que lea `CLAUDE.md` y este índice. Si el código y la documentación no coinciden, **manda el código**: hay que corregir la documentación.
- Las salidas de `python -m core.metadata.inspect_cli archivo --json salida.json` de los archivos con los que se esté trabajando ahorran muchas dudas (cuidado: incluyen coordenadas GPS y rutas).
