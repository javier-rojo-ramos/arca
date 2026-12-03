# Arca Media — Auditoría del código

> Revisión del código por bloques, para pulir lo que hay antes de seguir con lo nuevo (Vídeo, Ebooks, la edición de Tracks). Se hace **de forma atómica**: un bloque o un arreglo cada vez, no de principio a fin. Como el código cambia entre un bloque y otro, cada uno apunta la fecha, la versión y el commit sobre los que se revisó.
> Índice: [INDEX.md](INDEX.md).

**Empezada**: 03/12/2026, sobre Arca Media 26.12 (commit `cce2210`, del 01/12/2026).

## Criterio

Prioridades del autor: **modularidad y bajo acoplamiento** (la interfaz, aparte de la lógica, de la lectura de metadatos y del acceso a los datos y a los archivos); **rendimiento** (recorrer carpetas, miniaturas y metadatos, el hilo principal de Qt fluido); **simplicidad** (duplicación, sobreingeniería, abstracciones prematuras) y **seguridad y robustez** (rutas, archivos corruptos o malformados, programas externos, transacciones y escritura de metadatos).

No es exhaustiva: se buscan los problemas que importan, no se lee todo. **Orden** (acordado con el autor el 03/12/2026): primero lo que, si falla, no tiene arreglo (los originales del usuario), después el catálogo, el rendimiento, la estructura y la periferia. La modularidad va después de la robustez porque un fallo en ella cuesta tiempo, no datos, y lo que salga antes dirá qué refactorizaciones merecen la pena.

Fuera del alcance: el aspecto de la interfaz, la documentación, la página del mapa (salvo el esquema `arca-map://`), el `ui/main_window.py` generado y la cobertura de las autopruebas (salvo lo que pida un arreglo).

## Cómo se trabaja

1. **Revisar un bloque**: las cabeceras y el `LEEME.md` de su carpeta, búsquedas dirigidas y solo las funciones que importan; donde se habla de rendimiento, se mide antes de opinar. El resultado son sus hallazgos, aquí, en su bloque.
2. **El autor decide** qué se arregla. Cada arreglo es un paso propio (sin mezclar una refactorización con una funcionalidad; si toca varios archivos, un commit antes), y al terminarlo se actualiza su estado aquí y lo de siempre (`ESTADO.md`, `HISTORIAL.md`...).
3. Lo que valga para siempre (una trampa, una decisión) va a [TRAMPAS.md](TRAMPAS.md) o [DECISIONES.md](DECISIONES.md); aquí, el enlace.

Cada hallazgo, con este formato (el número no se reutiliza):

```
- **AUD 1.3** · Grave · `core/.../archivo.py:120` · Por decidir
  Qué pasa: el problema y, si se puede, cómo se reproduce.
  Propuesta: qué se haría y lo que cuesta (pequeño, medio, grande).
```

- **Gravedad**: **Grave** (puede perder o estropear datos del usuario o del catálogo, o colgar la aplicación), **Mejora** (rendimiento, mantenimiento o robustez sin pérdida de datos) u **Opcional**.
- **Estado**: Por decidir · Elegido · Hecho (fecha y versión del módulo) · Verificado · Descartado (con el porqué) · Aplazado (a qué fase de [PENDIENTE.md](PENDIENTE.md)).

## Estado de los bloques

| # | Bloque | Prioridad | Estado | Revisado (fecha · versión · commit) |
|---|---|---|---|---|
| 0 | Línea base | — | Hecho | 03/12/2026 · 26.12 · `cce2210` |
| 1 | Escritura en los archivos del usuario | Robustez y seguridad | Revisado: 6 hallazgos; hechos AUD 1.1 a 1.5; AUD 1.6 aplazado | 03/12/2026 · 26.12 · `cce2210` |
| 2 | El catálogo: base de datos, transacciones y trabajos | Robustez | Pendiente | |
| 3 | Ingesta: recorrer, detectar, metadatos y miniaturas | Rendimiento y robustez | Pendiente | |
| 4 | Fluidez del hilo principal | Rendimiento | Pendiente | |
| 5 | Capas y acoplamiento | Modularidad | Pendiente | |
| 6 | Duplicación, código sin uso y abstracciones prematuras | Simplicidad | Pendiente | |
| 7 | Periferia: configuración, programas externos, red y empaquetado | Robustez y seguridad | Pendiente | |

## 0. Línea base

03/12/2026 · 26.12 · `cce2210` (con cambios solo en `docs/`).

- **ruff**: sin avisos.
- **Autopruebas** (`scripts/run_selftests.py`): 184 bien, 0 con fallo, 3 con ventana sin ejecutar (28 s).
- **Prueba de humo** (`scripts/smoke_main_window.py`): **falla a veces**. Una vez en 120 ejecuciones (en la primera; después, 119 seguidas bien, 110 de ellas en bucles que se paraban en el primer fallo para guardar la traza), en el paso 9 («Cambiar nombre»: `foto_01.jpg` → `Renombrada.jpg`); la traza no se guardó. En el bloque 1, una causa posible: AUD 1.4.
- **Reglas de arquitectura**, comprobadas con búsquedas:
  - `core/` no importa Qt fuera de `core/database/` y `core/workers/`.
  - La interfaz solo usa `sqlite3` en las autopruebas, salvo `controllers/track_detail_controller.py`, que tiene funciones de base de datos (bloque 5).
  - Los `commit()` de `catalog_summary`, `relocation`, `storage_locations` y `user_collections` son de sus autopruebas (no es un hallazgo). Los demás de `core/`, de trabajos largos o de las migraciones: se repasan en el bloque 2.
- **Tamaño**: `core/`, 133 archivos y unas 50 900 líneas; `controllers/`, 36 y 15 400; `ui_helpers/`, 128 y 39 600.
- **Errores capturados**: `except Exception` 30 veces en `core/`, 7 en `controllers/` y 4 en `ui_helpers/`; ningún `except:` sin tipo.

## 1. Escritura en los archivos del usuario

**Alcance**: `core/userdata/` (`sync`, `xmp_writer`, `folder_file`, `writers`, `audio_writer`), los escritores de `core/audio/` (`tag_writer`, `write_base`, `id3_writer`, `vorbis_writer`, `mp4_writer`, `cover_image`), `core/file_ops/` (`moves`, `naming`), eliminar (`core/catalog/media_removal.py`, `empty_folders.py`) y `core/catalog/cover_changes.py`.

**Qué se busca**: que «temporal → comprobar → sustituir» se cumpla en todos los caminos (disco lleno, archivo abierto en otro programa o bloqueado por el antivirus, la aplicación cerrada a medias; el registro `file_operations` al reabrir); dos trabajos sobre el mismo archivo (escritura, miniaturas, mover); ExifTool con nombres que empiezan por «-», con caracteres fuera de ASCII o con rutas de más de 260 caracteres; que lo que falla se diga y no deje nada a medias.

**Revisado**: 03/12/2026 · 26.12 · `cce2210`. Leídos los caminos de escritura y sustitución de cada pieza y, en la fuente de ExifTool 13.59 (`tools/exiftool/exiftool_files/exiftool.pl`), lo que hace al cambiar su temporal por el original.

**Hallazgos** (de más a menos importante):

- **AUD 1.1** · Grave · `core/userdata/xmp_writer.py:495` (`_remove_stale_temp`) y `:572` · **Hecho** (03/12/2026; `xmp_writer` 1.5.0, `writers` 1.2.1, autoprueba de `sync` 1.14.1): `restore_exiftool_temp` devuelve su nombre al temporal si el original no está, nada más escribir y antes de cada lote; `writers.py`, antes de mirar el archivo y de elegir el sidecar de un RAW; un temporal antiguo solo se borra si el original está. Pendiente de verificar por el autor ([ESTADO.md](ESTADO.md)).
  **Un caso queda así, decidido por el autor** (03/12/2026, al probarlo; [DECISIONES.md](DECISIONES.md)): el temporal que ya estaba de antes, con la foto marcada ausente (si al recuperarlo seguía bloqueado más de 1 s, o si la aplicación se cerró en ese instante). La escritura salta los ausentes (`is_missing = 0` en `sync._PENDING_SQL`), y la comprobación de disponibilidad (cada 5 s) marca ausente la foto antes de que se escriba. No vuelve sola, aunque el temporal ya no se borra. Se descartó que la comprobación le devolviera el nombre (opción A): «ausente» junto a un `_exiftool_tmp` es la señal de que algo ha pasado, y se arregla a mano ([TRAMPAS.md](TRAMPAS.md)). Con esta decisión, AUD 1.3 ganaba importancia: «Sincronizar carpeta» catalogaba el temporal como una foto nueva y la señal se confundía (hecho el mismo día).
  Qué pasa: en Windows, si ExifTool no puede cambiar su temporal por el original (p. ej., un antivirus tiene abierto el temporal recién escrito), borra el original y lo intenta otra vez; si vuelve a fallar, deja el temporal `archivo_exiftool_tmp` como **única copia** (`exiftool.pl:3627`, «it is all we have left»). Después, la aplicación: con una foto, dice «El archivo no existe», la marca ausente y el temporal se catalogaría como una foto nueva (AUD 1.3); con un sidecar `.xmp`, `_remove_stale_temp` **borra** el temporal a los 10 minutos y crea un sidecar nuevo solo con lo de la aplicación: se pierden los ajustes de revelado de Lightroom. Visto leyendo los dos códigos; no reproducido (hace falta que fallen dos cambios de nombre seguidos).
  Propuesta: si el original no está y su `_exiftool_tmp` sí, devolverle su nombre (es la versión nueva y completa: ExifTool solo llega ahí tras escribirla entera) y apuntarlo en el registro; borrar el temporal solo si el original existe. Pequeño (una función y su caso en la autoprueba).

- **AUD 1.2** · Mejora · `core/userdata/sync.py:391` y `core/userdata/audio_writer.py` (`_write_one`) · **Hecho** (03/12/2026; `audio_writer` 1.0.3, `sync` 1.14.2): el escritor de canciones apunta en la canción cualquier error no previsto; `sync.py` protege cada `writer.write`. En los dos casos, la traza va al registro. En la autoprueba de `sync`, apartado 9: un escritor que falla así y un motor de canciones de mentira (con la firma de `write_tags`) que lanza `IndexError`. Pendiente de verificar por el autor ([ESTADO.md](ESTADO.md)).
  Qué pasa: un error no previsto con un solo archivo (una excepción de mutagen que no está en `WRITE_ERRORS`, como `IndexError` o `AttributeError` ante un archivo raro) para el trabajo «Guardando en los archivos» entero: no se anota nada de su lote (lo ya escrito en el disco sigue pendiente y se verá como «cambiado fuera») y, como el trabajo empieza siempre por el `id` pendiente más bajo, vuelve a fallar en el mismo archivo en cada pasada (2 s después de cada clic), con el aviso «Ha fallado el trabajo» cada vez. Los datos siguen en el catálogo, pero no llegan a ningún archivo de después. El contrato de `UserDataWriter` dice que un escritor no lanza excepciones por un archivo; el de audio solo captura `AudioWriteError`, `ValueError` y `TypeError`, y `sync.py` no protege la llamada a `writer.write`.
  Propuesta: en `_write_one`, un último `except Exception` que apunte el error en ese archivo (con la traza en el registro); en `sync.py`, `writer.write` protegido: un fallo general de un escritor deja sus archivos pendientes y los demás siguen. Pequeño. Relacionado con `GEN 3.2` (no reintentar en cada pasada lo que falla siempre).

- **AUD 1.3** · Mejora · `core/catalog/scan_filter.py:142` · **Hecho** (03/12/2026; `scan_filter` 1.1.0): un nombre que acaba en `_exiftool_tmp` es un temporal (`EXIFTOOL_TEMP_SUFFIX`), con sus casos en la autoprueba. En el catálogo del autor no había ninguno (15 305 elementos, mirado en solo lectura). **Verificado** por el autor el 03/12/2026.
  Qué pasa: el escáner no salta los temporales de ExifTool (`foto.jpg_exiftool_tmp`: su extensión es `.jpg_exiftool_tmp`) y el detector los reconoce por el contenido: se catalogan como fotos (comprobado con un JPEG de prueba). Pasa si se añade o sincroniza una carpeta mientras se escribe en ella (no se esperan: `folder_import` no mira `busy_reason` ni la escritura mira la importación) o si quedó uno de una escritura cortada; después el temporal desaparece y queda una ficha ausente. El del motor de audio (`.cancion.mp3.arca.tmp`) sí se salta.
  Propuesta: tratar como temporal el final `_exiftool_tmp` en `ScanFilter`, con su caso en la autoprueba. Pequeño.

- **AUD 1.4** · Mejora · `core/file_ops/moves.py:821` (y `:780`, `:1182`) · **Hecho** (03/12/2026; `moves` 1.6.3): `_rename` reintenta durante un segundo los errores 5, 32 y 33 de Windows, en los siete cambios de nombre del módulo (mover, renombrar, sus sidecars, deshacer, la carpeta y lo que termina `reconcile_file_operations`). Autoprueba, apartado 16: un archivo abierto 0,3 s en otro hilo se renombra; abierto todo el rato, falla sin tocar nada; una carpeta con un archivo abierto un momento, también. Comprobado aparte que, sin reintentos, Windows lo impide (`WinError 32` el archivo, `WinError 5` la carpeta). Solo en `moves.py`: juntar los reintentos de los cuatro sitios es del bloque 6. Pendiente de verificar por el autor ([ESTADO.md](ESTADO.md)).
  Qué pasa: renombrar y mover usan `os.rename` sin reintentar: si Windows tiene el archivo en uso un instante (antivirus, indexador, la vista individual a 1:1), falla con `WinError 32` y el usuario ve «No se pudo mover». El motor de audio (`tag_writer._replace`) y la caché de miniaturas sí reintentan esos errores. Puede ser la causa del fallo intermitente de la prueba de humo (sin confirmar: no se guardó la traza).
  Propuesta: los mismos reintentos (errores 5, 32 y 33, unas décimas de segundo), con una sola función para todos (ver el bloque 6: la escritura atómica, repetida). Pequeño.

- **AUD 1.5** · Opcional · `core/audio/tag_writer.py:181`, `core/catalog/cover_export.py` (`save_cover_file`) · **Hecho** (03/12/2026; `tag_writer` 1.5.1, `cover_export` 1.0.1): el temporal de una canción se fuerza al disco (`_flush_to_disk`) tras comprobarlo y antes de mirar si el original ha cambiado y sustituirlo; el de la carátula extraída, al escribirlo. Si no se puede, la canción queda como estaba (autoprueba de `tag_writer`, apartado 12)
  Qué pasa: el temporal de una canción no se fuerza al disco (`fsync`) antes de sustituir el original: un corte de luz justo después de escribir podría dejar la canción con su nombre y el contenido sin llegar al disco. El `.arca.json` sí lo hace. Las fotos (ExifTool) tienen el mismo riesgo y no se puede cambiar desde aquí.
  Propuesta: `os.fsync` del temporal antes de sustituir (y en `save_cover_file`). Pequeño; algo más lento en discos mecánicos.

- **AUD 1.6** · Opcional · `core/userdata/xmp_writer.py:676`, `core/metadata/exiftool_runner.py:351` · Aplazado (a `GEN 5`, al probar en macOS y Linux)
  Qué pasa: las rutas van a ExifTool en un archivo de argumentos, una por línea, sin escapar. En Linux y macOS un nombre puede llevar un salto de línea: la ruta se partiría en dos argumentos, y uno que empiece por «-» sería una opción de ExifTool. En Windows no puede pasar. El daño posible es pequeño (un nombre no puede llevar «/»), pero ese archivo fallaría siempre.
  Propuesta: que el escáner no catalogue nombres con caracteres de control (los que crea la aplicación ya no pueden llevarlos: `naming.py`), con un aviso en el registro. Pequeño.

**Revisado sin hallazgos**:
- `folder_file.write_folder_file`: temporal con `fsync`, copia `.bak` y `os.replace`; al leer, la copia si el principal falta o está dañado.
- `tag_writer`: temporal en la misma carpeta, comprobación, «¿ha cambiado mientras tanto?» y `ReplaceFileW` con reintentos; si el original faltara, el temporal se conserva.
- La coordinación de los trabajos: eliminar, mover y la carátula son exclusivos; la escritura espera a la lectura de metadatos. Las miniaturas pueden leer un original mientras se escribe: como mucho falla ese intento y sigue pendiente.
- `moves.py`: se apunta en el registro antes de tocar el disco, nunca sobrescribe (en Windows; en macOS y Linux, comprobado justo antes), deshace si el catálogo falla y `reconcile_file_operations` termina lo que quedó a medias.
- Eliminar: primero la Papelera y después el catálogo, por lotes (si se corta en medio, el archivo está en la Papelera y su ficha, ausente); las unidades de red, solo del catálogo; `move_to_trash` comprueba lo que devuelve Qt.
- `empty_folders.py`: vuelve a mirar justo antes y borra con `os.rmdir`, que no borra nada con contenido.
- `naming.py` (caracteres, nombres reservados, 255 bytes) y `cover_export.save_cover_file` (temporal y `os.replace`).
- ExifTool: al agotarse el tiempo, `subprocess.run` mata el lanzador y con él Perl (no deja procesos hijos: comprobado). Las rutas de más de 260 caracteres: ExifTool las admite (`Win32::API` está en el paquete) y Windows también en el equipo del autor (`LongPathsEnabled = 1`; en otros equipos, ver el bloque 7).

**Riesgos aceptados** (sin arreglo barato): si otro programa guarda una foto justo mientras ExifTool la escribe (un instante), lo de ese programa se pierde: ExifTool no comprueba que el original no haya cambiado mientras tanto (el motor de audio sí).

## 2. El catálogo: base de datos, transacciones y trabajos

**Alcance**: `core/database/db_manager.py`, `core/workers/job_manager.py`, `core/jobs/progress.py`, `core/catalog/catalog_schema.py`, `catalog_opener.py`, `catalog_builder.py` y cómo usan la conexión los trabajos largos.

**Qué se busca**: cancelar un trabajo o cerrar el catálogo con tareas en marcha; una migración que falla a medias; el mismo catálogo abierto dos veces (dos ventanas o dos equipos); las transacciones de los trabajos (lotes, `cancel_event`, lo que queda si fallan); la regla de la conexión como primer parámetro y sin `commit`; los errores que se tragan sin decir nada.

**Candidatos vistos al planificar**: ninguno concreto.

**Hallazgos**: todavía ninguno.

## 3. Ingesta: recorrer, detectar, metadatos y miniaturas

**Alcance**: `core/catalog/scan_filter.py`, `media_detector.py`, `folder_scanner.py`, `catalog_writer.py`, `folder_importer.py`; `core/metadata/` (`processor`, `exiftool_runner`, los extractores); `core/thumbnails/` (`job`, `generator`, `sources/`).

**Qué se busca**:
- **Rendimiento**, medido sin ventana con una carpeta de prueba (`core/` no usa Qt): lo que cuesta cada fase por archivo. Con los números se decide lo de [PENDIENTE.md](PENDIENTE.md) `GEN 10` (`-stay_open` de ExifTool) y, si sale, `GEN 15.4`.
- **Archivos malformados**: imágenes enormes o truncadas en Pillow; GPX con XML malicioso; etiquetas de audio corruptas; ExifTool que se cuelga (tiempo de espera); un archivo que falla siempre y atasca la cola.

**Candidatos vistos al planificar**: ninguno concreto.

**Hallazgos**: todavía ninguno.

## 4. Fluidez del hilo principal

**Alcance**: `ui_helpers/models/media_grid_model.py`, `ui_helpers/delegates/thumbnails_delegate.py`, la lectura de las miniaturas, las recargas de la cuadrícula, la comprobación de disponibilidad, las barras al recargar y el inspector al cambiar la selección.

**Qué se busca**: lo que bloquea el hilo principal. **Cómo se mide**: un vigilante temporal del bucle de eventos que apunta en el registro cada bloqueo de más de unos milisegundos, con su pila; el autor usa la aplicación un rato con su catálogo (unos 15 000 archivos). Sin medir, no se optimiza.

**Candidatos vistos al planificar** (sin comprobar):
- La comprobación de disponibilidad cada 5 s y al volver a la ventana: en qué hilo corre y qué pasa con una unidad de red lenta.
- La cuadrícula se recarga entera al terminar los metadatos (anotado en las mejoras menores de GENERAL).

**Hallazgos**: todavía ninguno.

## 5. Capas y acoplamiento

**Alcance**: el grafo de importaciones entre `core/`, `controllers/` y `ui_helpers/` (dirección y ciclos); los controladores grandes (`job_coordinator`, `center_view_controller`, `map_controller` y `file_actions`, de unas 1 000 líneas; `main_window_controller`, 1 373) y `ui_helpers/sidebars/catalog_sidebar.py` (1 477); `controllers/app_modules/` (`AppModule`, `LibraryModule`, el registro).

**Qué se busca**: **cuánto cuesta añadir Vídeo y Ebooks**: los sitios que hay que tocar para un módulo, una biblioteca o un campo nuevo (contrastado con [COMO_AMPLIAR.md](COMO_AMPLIAR.md)); la lógica de negocio que está en controladores o widgets y debería estar en `core/` (comprobable sin ventana).

**Candidatos vistos al planificar** (sin comprobar):
- `controllers/track_detail_controller.py`: funciones de base de datos (`load_track_path`, `load_track_detail`, con la conexión como primer parámetro) dentro de un controlador.

**Hallazgos**: todavía ninguno.

## 6. Duplicación, código sin uso y abstracciones prematuras

**Alcance**: todo el código, con búsquedas, sin leerlo entero.

**Qué se busca**: código sin uso; lo mismo hecho en varios sitios; abstracciones con un solo uso; módulos de `core/` que hacen demasiado.

**Candidatos vistos al planificar** (sin comprobar):
- Sin uso, según [ARQUITECTURA.md](ARQUITECTURA.md): `controllers/app_modules/placeholder_module.py`, `ui_helpers/inspector/keywords_section.py`, `config/app_info.py`, `ui_helpers/helpers/ui_info.py`.
- La escritura atómica (temporal y sustituir), hecha en varios sitios: `core/thumbnails/cache.py`, `core/maps/tile_store.py`, `core/userdata/folder_file.py`, `core/catalog/cover_export.py`, `core/audio/tag_writer.py`.
- Los reintentos ante un archivo en uso en Windows (errores 5, 32 y 33, con su espera), en cuatro sitios: `core/audio/tag_writer.py` (`_replace`), `core/thumbnails/cache.py` (`_retry_while_locked`) y, desde la auditoría, `core/userdata/xmp_writer.py` (`restore_exiftool_temp`, AUD 1.1) y `core/file_ops/moves.py` (`_rename`, AUD 1.4).
- Dos árboles de carpetas, el del Catálogo y el de los módulos (anotado en las mejoras menores de CATÁLOGO).
- `ui_helpers/map/map_backend.py`: un contrato con un solo fondo.
- Módulos grandes de `core/`: `catalog/keywords.py` (1 312), `maps/geocoding.py` (1 124), `catalog/media_queries.py` (983), `file_ops/moves.py` (1 887).

**Hallazgos**: todavía ninguno.

## 7. Periferia: configuración, programas externos, red y empaquetado

**Alcance**: `config/` (`settings.json`), `core/metadata/exiftool_runner.py` (`find_exiftool`), `ui_helpers/helpers/ui_file_manager.py`, `ui_helpers/map/map_scheme.py`, `core/maps/` (teselas y búsqueda de lugares) y las rutas basadas en `__file__`.

**Qué se busca**: un `settings.json` corrupto o de otra versión; dónde se busca ExifTool (en Windows, el riesgo de ejecutar otro `exiftool.exe`); que `arca-map://` solo sirva lo suyo (sin `..`); los tiempos de espera y los tamaños de lo que llega de la red; lo que se rompería al empaquetar (`GEN 5`); rutas o coordenadas en los registros.

**Candidatos vistos al planificar** (sin comprobar):
- `ui_helpers/helpers/ui_file_manager.py:75`: «Mostrar en el Explorador» lanza `explorer` sin su ruta completa, y Windows lo busca antes en la carpeta actual que en la del sistema. (Que vaya como una sola cadena es a propósito, por cómo lee el Explorador las comillas, y una ruta de Windows no puede llevar comillas: eso no es un problema.)
- Las rutas de más de 260 caracteres en los equipos donde Windows no tenga `LongPathsEnabled` (al empaquetar, `GEN 5`).

**Hallazgos**: todavía ninguno.
