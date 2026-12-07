# Arca Media — Miniaturas

> Tamaños, reglas, orígenes por formato y caché. Detalle y recetas en [core/thumbnails/LEEME.md](../core/thumbnails/LEEME.md).
> Índice: [INDEX.md](INDEX.md).

Motor en `core/thumbnails/` (detalle y recetas en `core/thumbnails/LEEME.md`). No usa Qt; solo `job.py` toca la BD.

**Qué se genera**: hasta cuatro JPEG por archivo, medidos por su **lado largo**:

| Tamaño | Lado largo | Calidad JPEG | Uso previsto |
|---|---|---|---|
| `THUMBNAIL` | 160 px | 80 | cuadrícula densa |
| `MEDIUM` | 480 px | 85 | tarjeta de contenido |
| `PREVIEW` | 1200 px | 85 | panel de inspección rápida / vista ampliada; la carátula del inspector (`MUS 9.1`) |
| `FULLSCREEN` | 2560 px | 88 | vista individual o pantalla completa, sin abrir el original |

Reglas:

- **La escalera sale siempre completa y nunca se amplía**: todo archivo con miniaturas tiene los cuatro tamaños; si la imagen de partida es más pequeña que un tamaño, ese tamaño contiene la propia imagen, a su medida (partida de 1024 px → 160, 480, 1024 y 1024; de 100 px → 100 en los cuatro). La misma regla vale para las carátulas de las canciones (una de 600 px: 160, 480, 600 y 600).
- **Una decodificación, todos los tamaños**: cada tamaño se obtiene reduciendo el anterior. Los JPEG se decodifican ya reducidos (`draft`).
- **JPEG, sRGB y derecho, sin EXIF ni perfil**: orientación y color ya aplicados (Display P3 de los iPhone, Adobe RGB y CMYK se convierten a sRGB; la transparencia se aplana sobre gris). Así la cuadrícula carga el archivo sin más.
- **Sin ediciones de Lightroom ni recorte**: la miniatura son los píxeles del archivo tal cual (ver [DECISIONES.md](DECISIONES.md)).
- **Ruta derivada del id** (no se guarda en la BD): `cache/<tipo>/<lado largo>/<id // 1000>/<id>.jpg`. Escritura atómica. `ThumbnailCache.resolve(tipo, id, tamaño)` devuelve el mayor tamaño disponible sin pasar del pedido; `smallest_covering(píxeles)` elige el tamaño según lo que se va a mostrar (píxeles físicos = lado lógico × `devicePixelRatio`).

**Orígenes** (cadena por tipo de medio y extensión; se registran en `registry.default_registry()`; se prueban en orden y se rinde cuando fallan todos):

| Origen | Extensiones | Cómo |
|---|---|---|
| `pillow` | jpg, jpeg, jpe, jfif, png, gif, bmp, tif, tiff, webp, avif, jp2 | Pillow (AVIF y JPEG 2000, con las librerías que traen las ruedas oficiales de Pillow 12). La orientación EXIF la aplica `load_pillow_image`, salvo en los TIFF, que Pillow 12 ya endereza al cargarlos ([TRAMPAS.md](TRAMPAS.md)) |
| `heif` | heic, heif, hif | Pillow + `pillow-heif` o `pi-heif`; sin ellas, error con instrucciones. La rotación la aplica la librería (en un HEIC vive en `irot`) |
| `psd` | psd, psb | Pillow: la **imagen combinada** que guarda Photoshop (con «Maximizar compatibilidad», activada de fábrica); las capas no se leen. Antes de abrirlo se mira la cabecera: los PSB, los de 16 y 32 bits y los guardados sin esa opción (recurso 1057) fallan con el motivo, sin miniatura. Un cuarto canal que no es transparencia (una selección guardada: capas no en negativo) se descarta |
| `raw_preview` | dng y los RAW con sidecar: nef, nrw, cr2, cr3, crw, arw, srf, sr2, orf, rw2, raw, pef, raf, srw, x3f, 3fr, fff, iiq, rwl, mrw, erf, kdc, dcr, mos | La mayor vista previa JPEG incrustada, con **una** llamada a ExifTool por archivo (`-b -JpgFromRaw -PreviewImage -OtherImage -ThumbnailImage -Orientation`; en JSON salen en base64). Orientación: la del RAW, salvo que la vista previa traiga la suya |
| `audio_cover` | Las canciones (cualquier extensión: mutagen reconoce el formato) | La carátula incrustada, con mutagen (`core/audio/tag_reader.read_cover`): la primera «Portada» o, si no hay, la primera imagen, la misma cuyos datos guarda el catálogo. Sin carátula, `NoImageError`: estado 2 sin fila en `scan_errors` (no es un error) y el marcador |
| `video_frame` (`video_frame:hdr` si lleva el ajuste de tono) | Los vídeos (cualquier extensión) | Un fotograma, con `ffprobe` y `ffmpeg` (`tools/ffmpeg`; los lanza `core/video/ffmpeg_runner.py`), una llamada a cada uno: el del 25 % de la duración (sin duración, o si ahí no sale ninguno, el primero), girado (los del móvil), con píxeles cuadrados (los de la televisión) y reducido a 2560 px. Los HDR (PQ o HLG: los 4K, los del iPhone y también películas de 1080p; lo dice `ffprobe`), pasados a SDR con el ajuste de tono (`zscale` y `tonemap`, Hable); si falla (un `ffmpeg` sin `libzimg`), sin él. Sin `ffmpeg`, `UnsupportedSourceError` con cómo instalarlo |

**Estado y trabajo**: columnas en [MODELO_DE_DATOS.md](MODELO_DE_DATOS.md); flujo y regeneración en [FLUJOS.md §5](FLUJOS.md). `THUMBNAIL_VERSION` (en `generator.py`) se sube cuando cambia el RESULTADO (tamaños, calidad, formato, color, elección de la imagen de partida); la autoprueba de `job.py` avisa si se cambian tamaños, calidad o formato sin subirla.

**Sin miniatura** (ebook y track; o una foto, un vídeo o una canción con la miniatura pendiente de generar o con error, o una canción sin carátula): la cuadrícula dibuja un marcador por tipo y, en vídeo y audio, la duración ([FLUJOS.md §6](FLUJOS.md)). No se guarda ningún archivo por elemento. Si una canción se queda sin carátula (se le borra, `MUS 9.3`), el trabajo de miniaturas borra de la caché las que tenía y avisa a la cuadrícula, que pasa al marcador (`core/thumbnails/job.py` 1.2.0, `media_grid_model` 1.18.1).

**Canciones** (26/11/2026, `MUS 3.1`): su carátula, con los cuatro tamaños, como las fotos (elegido por el autor, por si se amplía a 1:1). Lo que ocupa: con la música del autor (4 876 canciones con 287 carátulas distintas), unos 220–270 KB por canción con los cuatro tamaños: entre 1,1 y 1,3 GB en total; sin el de 2560, unos 730 MB; con una sola copia por carátula, unos 76 MB ([MOD_MUSICA.md](MOD_MUSICA.md) §6; la copia única, `MUS 3.3`, opcional).

**Vídeos** (07/12/2026, `VID 4.1`): su fotograma, con los cuatro tamaños, como las fotos (los de Imagen y las películas y series de Vídeo). Medido con el catálogo de prueba del autor: 136 vídeos en 9,3 s, de 0,08 a 0,4 s cada uno (lo más lento, un 4K AV1 HDR). En la biblioteca Vídeos, la tarjeta enseña el fotograma (16:9) en lugar del marcador de cartel, hasta que la obra tenga cartel (`VID 4.2`, que irá antes en la cadena); en la vista individual, el fotograma, sin 1:1 (solo las fotos). El 25 % (`FRAME_POSITION`) deja atrás la entradilla y los créditos del principio: al 10 %, el primer intento, salían en 12 de 53 episodios de series; al 25 %, en ninguno. Límites conocidos: puede caer en una escena oscura (depende de la serie, no del punto) y las bandas negras grabadas en la imagen se quedan (decidido: [DECISIONES.md](DECISIONES.md), «Miniaturas»). Sin `ffmpeg` (otro equipo, un paquete sin él), cada vídeo queda con el error que dice cómo instalarlo, como un HEIC sin `pillow-heif`; al instalarlo, «Regenerar miniaturas con error».

**Tracks** (14/11/2026): no tienen miniatura en la caché ni la tendrán: su tarjeta dibuja al vuelo la forma del recorrido, con el contorno que guarda el catálogo (`track_details.overview`; `ui_helpers/helpers/track_outline.py`). Un track sin contorno (aún sin leer, o sin puntos) enseña el marcador de su tipo.

**Límites conocidos**: la imagen de partida de un RAW es su vista previa, normalmente menor que el sensor. Con el juego de RAW del 21/11/2026: a tamaño completo o casi en los Canon modernos (CR2, CR3), Nikon (NEF, NRW), Pentax y los DNG del iPhone y de la Ricoh; menores en la Fujifilm X-T4 (4416 px), la OM-1 (3200), la Canon D60 (CRW, 2048), la Panasonic G9 (1920), la Sony a7 III (1616), el DNG del DJI (960) y las Sony antiguas, F828 y R1 (640). La vista individual y el 1:1 de esos RAW no pasan de ese tamaño. El DNG de prueba (guardado por Lightroom) trae un JPEG de 1024 px y tres JPEG XL (1600, 512 y 256 px) que Pillow no abre, así que sus miniaturas llegan a 1024 px (los tamaños de 1200 y 2560 contienen esa misma imagen, sin ampliar). Lightroom re-renderiza esa vista previa con sus ediciones (probablemente incluido el recorte), de modo que la miniatura de un DNG editado puede salir recortada y la de un HEIC o JPG, no. Está prevista una opción con `rawpy` (revelado sin editar) para cuando haga falta.
