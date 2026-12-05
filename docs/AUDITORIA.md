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
| 1 | Escritura en los archivos del usuario | Robustez y seguridad | Revisado: 6 hallazgos; hechos y verificados AUD 1.1 a 1.5; AUD 1.6 aplazado | 03/12/2026 · 26.12 · `cce2210` |
| 2 | El catálogo: base de datos, transacciones y trabajos | Robustez | Revisado: 8 hallazgos; hechos y verificados AUD 2.1 a 2.7; AUD 2.8 descartado | 03/12/2026 · 26.12 · `4a54a1e` |
| 3 | Ingesta: recorrer, detectar, metadatos y miniaturas | Rendimiento y robustez | Revisado: 3 hallazgos; hechos y verificados AUD 3.1 a 3.3 | 04/12/2026 · 26.12 · `f6017d8` |
| 4 | Fluidez del hilo principal | Rendimiento | Revisado y medido (con el vigilante y la sesión del autor): 1 hallazgo opcional, AUD 4.1, aplazado al bloque 6 | 05/12/2026 · 26.12 · `7e021cb` |
| 5 | Capas y acoplamiento | Modularidad | Revisado: 5 hallazgos por decidir (1 mejora y 4 opcionales) | 05/12/2026 · 26.12 · `de54925` |
| 6 | Duplicación, código sin uso y abstracciones prematuras | Simplicidad | Pendiente | |
| 7 | Periferia: configuración, programas externos, red y empaquetado | Robustez y seguridad | Pendiente | |

## 0. Línea base

03/12/2026 · 26.12 · `cce2210` (con cambios solo en `docs/`).

- **ruff**: sin avisos.
- **Autopruebas** (`scripts/run_selftests.py`): 184 bien, 0 con fallo, 3 con ventana sin ejecutar (28 s).
- **Prueba de humo** (`scripts/smoke_main_window.py`): **falla a veces**. Una vez en 120 ejecuciones (en la primera; después, 119 seguidas bien, 110 de ellas en bucles que se paraban en el primer fallo para guardar la traza), en el paso 9 («Cambiar nombre»: `foto_01.jpg` → `Renombrada.jpg`); la traza no se guardó. **Explicado** el 03/12/2026 (al revisar AUD 2.3): no es un fallo de la aplicación, sino la trampa ya apuntada en [TRAMPAS.md](TRAMPAS.md) («Repositorio, pruebas y herramientas»): con la salida redirigida, en Windows va en `cp1252`, y el `print` del paso 9 lleva un «→», así que falla siempre que no se ejecuta con `PYTHONIOENCODING=utf-8` (comprobado, también con el código de antes). Las 119 siguientes debieron de ejecutarse con UTF-8 (con `cp1252` falla siempre).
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

- **AUD 1.1** · Grave · `core/userdata/xmp_writer.py:495` (`_remove_stale_temp`) y `:572` · **Hecho** (03/12/2026; `xmp_writer` 1.5.0, `writers` 1.2.1, autoprueba de `sync` 1.14.1): `restore_exiftool_temp` devuelve su nombre al temporal si el original no está, nada más escribir y antes de cada lote; `writers.py`, antes de mirar el archivo y de elegir el sidecar de un RAW; un temporal antiguo solo se borra si el original está. **Verificado** por el autor el 03/12/2026.
  **Un caso queda así, decidido por el autor** (03/12/2026, al probarlo; [DECISIONES.md](DECISIONES.md)): el temporal que ya estaba de antes, con la foto marcada ausente (si al recuperarlo seguía bloqueado más de 1 s, o si la aplicación se cerró en ese instante). La escritura salta los ausentes (`is_missing = 0` en `sync._PENDING_SQL`), y la comprobación de disponibilidad (cada 5 s) marca ausente la foto antes de que se escriba. No vuelve sola, aunque el temporal ya no se borra. Se descartó que la comprobación le devolviera el nombre (opción A): «ausente» junto a un `_exiftool_tmp` es la señal de que algo ha pasado, y se arregla a mano ([TRAMPAS.md](TRAMPAS.md)). Con esta decisión, AUD 1.3 ganaba importancia: «Sincronizar carpeta» catalogaba el temporal como una foto nueva y la señal se confundía (hecho el mismo día).
  Qué pasa: en Windows, si ExifTool no puede cambiar su temporal por el original (p. ej., un antivirus tiene abierto el temporal recién escrito), borra el original y lo intenta otra vez; si vuelve a fallar, deja el temporal `archivo_exiftool_tmp` como **única copia** (`exiftool.pl:3627`, «it is all we have left»). Después, la aplicación: con una foto, dice «El archivo no existe», la marca ausente y el temporal se catalogaría como una foto nueva (AUD 1.3); con un sidecar `.xmp`, `_remove_stale_temp` **borra** el temporal a los 10 minutos y crea un sidecar nuevo solo con lo de la aplicación: se pierden los ajustes de revelado de Lightroom. Visto leyendo los dos códigos; no reproducido (hace falta que fallen dos cambios de nombre seguidos).
  Propuesta: si el original no está y su `_exiftool_tmp` sí, devolverle su nombre (es la versión nueva y completa: ExifTool solo llega ahí tras escribirla entera) y apuntarlo en el registro; borrar el temporal solo si el original existe. Pequeño (una función y su caso en la autoprueba).

- **AUD 1.2** · Mejora · `core/userdata/sync.py:391` y `core/userdata/audio_writer.py` (`_write_one`) · **Hecho** (03/12/2026; `audio_writer` 1.0.3, `sync` 1.14.2): el escritor de canciones apunta en la canción cualquier error no previsto; `sync.py` protege cada `writer.write`. En los dos casos, la traza va al registro. En la autoprueba de `sync`, apartado 9: un escritor que falla así y un motor de canciones de mentira (con la firma de `write_tags`) que lanza `IndexError`. **Verificado** por el autor el 03/12/2026.
  Qué pasa: un error no previsto con un solo archivo (una excepción de mutagen que no está en `WRITE_ERRORS`, como `IndexError` o `AttributeError` ante un archivo raro) para el trabajo «Guardando en los archivos» entero: no se anota nada de su lote (lo ya escrito en el disco sigue pendiente y se verá como «cambiado fuera») y, como el trabajo empieza siempre por el `id` pendiente más bajo, vuelve a fallar en el mismo archivo en cada pasada (2 s después de cada clic), con el aviso «Ha fallado el trabajo» cada vez. Los datos siguen en el catálogo, pero no llegan a ningún archivo de después. El contrato de `UserDataWriter` dice que un escritor no lanza excepciones por un archivo; el de audio solo captura `AudioWriteError`, `ValueError` y `TypeError`, y `sync.py` no protege la llamada a `writer.write`.
  Propuesta: en `_write_one`, un último `except Exception` que apunte el error en ese archivo (con la traza en el registro); en `sync.py`, `writer.write` protegido: un fallo general de un escritor deja sus archivos pendientes y los demás siguen. Pequeño. Relacionado con `GEN 3.2` (no reintentar en cada pasada lo que falla siempre).

- **AUD 1.3** · Mejora · `core/catalog/scan_filter.py:142` · **Hecho** (03/12/2026; `scan_filter` 1.1.0): un nombre que acaba en `_exiftool_tmp` es un temporal (`EXIFTOOL_TEMP_SUFFIX`), con sus casos en la autoprueba. En el catálogo del autor no había ninguno (15 305 elementos, mirado en solo lectura). **Verificado** por el autor el 03/12/2026.
  Qué pasa: el escáner no salta los temporales de ExifTool (`foto.jpg_exiftool_tmp`: su extensión es `.jpg_exiftool_tmp`) y el detector los reconoce por el contenido: se catalogan como fotos (comprobado con un JPEG de prueba). Pasa si se añade o sincroniza una carpeta mientras se escribe en ella (no se esperan: `folder_import` no mira `busy_reason` ni la escritura mira la importación) o si quedó uno de una escritura cortada; después el temporal desaparece y queda una ficha ausente. El del motor de audio (`.cancion.mp3.arca.tmp`) sí se salta.
  Propuesta: tratar como temporal el final `_exiftool_tmp` en `ScanFilter`, con su caso en la autoprueba. Pequeño.

- **AUD 1.4** · Mejora · `core/file_ops/moves.py:821` (y `:780`, `:1182`) · **Hecho** (03/12/2026; `moves` 1.6.3): `_rename` reintenta durante un segundo los errores 5, 32 y 33 de Windows, en los siete cambios de nombre del módulo (mover, renombrar, sus sidecars, deshacer, la carpeta y lo que termina `reconcile_file_operations`). Autoprueba, apartado 16: un archivo abierto 0,3 s en otro hilo se renombra; abierto todo el rato, falla sin tocar nada; una carpeta con un archivo abierto un momento, también. Comprobado aparte que, sin reintentos, Windows lo impide (`WinError 32` el archivo, `WinError 5` la carpeta). Solo en `moves.py`: juntar los reintentos de los cuatro sitios es del bloque 6. **Verificado** por el autor el 03/12/2026.
  Qué pasa: renombrar y mover usan `os.rename` sin reintentar: si Windows tiene el archivo en uso un instante (antivirus, indexador, la vista individual a 1:1), falla con `WinError 32` y el usuario ve «No se pudo mover». El motor de audio (`tag_writer._replace`) y la caché de miniaturas sí reintentan esos errores. Puede ser la causa del fallo intermitente de la prueba de humo (sin confirmar: no se guardó la traza).
  Propuesta: los mismos reintentos (errores 5, 32 y 33, unas décimas de segundo), con una sola función para todos (ver el bloque 6: la escritura atómica, repetida). Pequeño.

- **AUD 1.5** · Opcional · `core/audio/tag_writer.py:181`, `core/catalog/cover_export.py` (`save_cover_file`) · **Hecho** (03/12/2026; `tag_writer` 1.5.1, `cover_export` 1.0.1): el temporal de una canción se fuerza al disco (`_flush_to_disk`) tras comprobarlo y antes de mirar si el original ha cambiado y sustituirlo; el de la carátula extraída, al escribirlo. Si no se puede, la canción queda como estaba (autoprueba de `tag_writer`, apartado 12). **Verificado** por el autor el 03/12/2026.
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

**Revisado**: 03/12/2026 · 26.12 · `4a54a1e`. Leídos el gestor de la base de datos, el de los trabajos, la apertura y las migraciones, el cierre del catálogo (`_close_catalog`, `job_coordinator.detach`) y las transacciones de los trabajos (metadatos, miniaturas, añadir carpeta, eliminar, escribir, mover, disponibilidad). Comprobado con guiones aparte: lo que hace SQLite con la URI de una ruta de red y con una migración que rehace una tabla. Mirados los 20 registros de la aplicación que hay (ningún «database is locked»).

**Hallazgos** (de más a menos importante):

- **AUD 2.1** · Grave · `core/catalog/catalog_opener.py:66`, `core/database/db_manager.py:257` · **Hecho** (03/12/2026; `catalog_lock` 1.0.0, `catalog_opener` 1.3.0, `db_manager` 1.2.0 y `_open_catalog` y `_on_new_catalog` del controlador): `open_catalog` coge el candado (`catalogo.lock`) tras ver que existe el `.db` y antes de tocar nada, y lo suelta si la apertura falla; el gestor de la base de datos se queda con él y lo suelta en `shutdown`. Con «Nuevo catálogo…», la carpeta del catálogo abierto ya no lo vuelve a abrir: «Este catálogo ya está abierto.» (elegido por el autor; [DECISIONES.md](DECISIONES.md)). Autopruebas de `catalog_lock` (otro proceso con el candado, muerto de golpe: queda libre), `catalog_opener` y `db_manager`; en la ventana real sin pantalla (guion en el scratchpad), los dos avisos, que el catálogo abierto sigue igual tras ellos y que el candado se suelta al cambiar de catálogo y al cerrar. **Verificado** por el autor el 03/12/2026
  Qué pasa: nada impide abrir el mismo catálogo en dos ventanas de la aplicación a la vez. SQLite lo aguanta en un mismo equipo, pero la aplicación no: cada ventana lanza sus trabajos sobre lo pendiente del catálogo común, así que las dos pueden escribir a la vez en el mismo archivo. En una canción, las dos usan el mismo temporal (`.cancion.mp3.arca.tmp`): en Windows, lo peor es que una sustituya el original por la copia sin editar de la otra y dé lo editado por escrito (se pierde la edición sin aviso); en macOS y Linux podría quedar la canción a medias. Además, cada ventana repite el trabajo de la otra (metadatos, miniaturas) y no ve lo que cambia la otra.
  Propuesta: un candado en la carpeta del catálogo (`catalogo.lock`, con el bloqueo del sistema: `msvcrt.locking` en Windows y `fcntl.flock` en macOS y Linux, que el sistema suelta solo si la aplicación se cierra mal; sin Qt, en `core/catalog/`). Si ya está cogido, un aviso del tipo «Este catálogo ya está abierto en otra ventana de Arca Media» y no se abre. El texto, elegido por el autor el 03/12/2026: «Este catálogo ya está abierto en otra instancia del programa». Pequeño.

- **AUD 2.2** · Mejora · `core/database/db_manager.py:268` · **Hecho** (04/12/2026; `catalog_builder` 1.04, `catalog_opener` 1.4.0 y `_on_new_catalog` del controlador): el autor elige rechazarlas («por ahora es mejor que el catálogo se guarde en local»). `open_catalog` no abre un catálogo de una unidad de red (en el paso 1, antes de coger el candado) y `CatalogBuilder.check_location` no lo crea (lo llaman `build` y, antes de preguntar por la carpeta no vacía, el controlador), con los textos aprobados por el autor ([DECISIONES.md](DECISIONES.md)). Autopruebas de `catalog_builder` y `catalog_opener` (con la unidad de red simulada); con una ruta de red de verdad (`\\localhost\C$\...`, guion en el scratchpad), los dos avisos, sin crear nada ni coger el candado; en la ventana real sin pantalla, «Nuevo catálogo…» con una carpeta de red llena (solo el aviso, sin preguntar por la carpeta) y con un catálogo (se ofrece abrirlo y avisa), y el catálogo abierto sigue igual. Las carpetas sincronizadas (OneDrive, Dropbox) no se detectan: en [TRAMPAS.md](TRAMPAS.md). **Verificado** por el autor el 04/12/2026
  Qué pasa: un catálogo en una unidad de red se abre (`open_catalog` usa la ruta tal cual), pero después fallan todas las consultas con «invalid uri authority»: `Path.resolve()` convierte la letra de una unidad mapeada en su ruta UNC (`\\servidor\fotos\...`) y la URI que se da a SQLite lleva el servidor como «autoridad», que SQLite no admite (comprobado). Y aunque se arreglara la URI, SQLite no garantiza el modo WAL en una unidad de red (necesita memoria compartida entre procesos de un mismo equipo); con dos equipos a la vez, el catálogo se podría dañar. Lightroom, por lo mismo, no abre catálogos en unidades de red.
  Propuesta: al crear o abrir un catálogo, si está en una unidad de red (`is_network_path`, que ya existe), no abrirlo y decir por qué, con un texto claro. Así se evita también el caso de dos equipos. Si el autor prefiere permitirlo (un solo equipo), arreglar la URI (`file:////servidor/...`) y avisar del riesgo. Pequeño.

- **AUD 2.3** · Mejora · `core/catalog/catalog_schema.py:733` y `:784` · **Hecho** (03/12/2026; `catalog_schema` 2.7.1): `apply_migrations` desactiva las claves foráneas antes de migrar (fuera de la transacción) y las vuelve a activar al terminar; cada migración se confirma solo si `PRAGMA foreign_key_check` no da referencias rotas nuevas (las que ya hubiera no impiden migrar; si da alguna, se deshace y el catálogo no se abre, con el porqué). Autoprueba, apartado 19: rehacer `storage_locations` conserva la foto, sus detalles y la colección; una migración que rompe referencias se deshace; una referencia rota antigua no impide migrar. Probado también con una copia del catálogo del autor: rehacer `media_items` (15 306 elementos) conserva todo lo que cuelga de ella, en 69 ms. En [TRAMPAS.md](TRAMPAS.md). **Verificado** por el autor el 03/12/2026
  Qué pasa: las migraciones se aplican con las claves foráneas activas (`configure_connection`) y `PRAGMA foreign_keys` no se puede cambiar dentro de su transacción. La forma de SQLite de cambiar una columna o una restricción es rehacer la tabla (crear otra, copiar, borrar la vieja, renombrar). Con las claves activas, borrar la vieja borra en cascada todo lo que cuelga de ella: comprobado al rehacer `storage_locations`, que dejó vacías `media_items`, `photo_details` y `collection_items`. Hoy ninguna migración lo hace (las siete añaden o quitan columnas y tablas), pero la primera que lo haga vaciaría el catálogo del autor al abrirlo.
  Propuesta: `apply_migrations` desactiva las claves foráneas antes de migrar (fuera de la transacción), comprueba `PRAGMA foreign_key_check` antes de confirmar cada migración (si algo no cuadra, la deshace) y las vuelve a activar. Con una autoprueba que rehace una tabla y conserva lo que cuelga de ella, y una línea en `TRAMPAS.md`. Pequeño.

- **AUD 2.4** · Mejora · `core/catalog/catalog_opener.py:94` · **Hecho** (04/12/2026; `catalog_backup` 1.0.0, nuevo, y `catalog_opener` 1.5.0; elegido por el autor, con la propuesta del asistente): la copia, en `backups/`, dentro de la carpeta del catálogo, con el nombre `catalogo_2026-12-04_1032_v7.db` (la fecha primero, para que se ordenen solas; `v7`, la versión del esquema que tiene la copia, la de antes de migrar: la del programa cambia cada mes sin que cambie el catálogo, y en un mes puede haber varias migraciones); hasta 10 (al hacer la 11.ª se borra la más antigua, y solo archivos con ese nombre); si no se puede hacer, no se migra ni se abre el catálogo. Con la API de copia de SQLite, a un temporal que se renombra al terminar, en un módulo propio que reutilizará `CAT 7`. Autopruebas de `catalog_backup` (el nombre, dos en el mismo minuto, las 10 más recientes sin tocar lo demás de la carpeta, el temporal de una copia interrumpida, el fallo sin dejar nada) y `catalog_opener` (sin migrar, sin copia; al migrar, la copia con la versión de antes; sin poder hacerla, ni se migra ni se abre, y el candado queda suelto). Con una copia del catálogo del autor (12 MB, 15 306 elementos) y una migración falsa: abrir, copiar y migrar, 100 ms (la copia, con su comprobación, unos 70). **Verificado** por el autor el 04/12/2026
  Qué pasa: un catálogo de una versión anterior se migra sin copia de seguridad. Una migración que falla se deshace sola (cada una va en su transacción), pero una que «sale bien» y hace algo mal (un fallo en la copia de los datos, como la de `folders` en la 6) no tiene vuelta atrás, y lo que solo está en el catálogo (colecciones, carpetas, lo pendiente de escribir) se perdería.
  Propuesta: antes de aplicar las migraciones a un catálogo existente, una copia con la API de copia de SQLite junto al catálogo (p. ej. `catalogo.v7.bak`, la versión de la que viene). Cuántas se guardan y dónde, el autor (ver la copia de seguridad prevista en `CAT 7`). Pequeño.

- **AUD 2.5** · Mejora · `controllers/folder_import.py:164` y `:221` · **Hecho** (04/12/2026; `job_coordinator` 1.4.0, `folder_import` 1.2.0 y la conexión en el controlador; con el ajuste y los textos aprobados por el autor): «Añadir carpeta» (antes de abrir el selector) y «Sincronizar carpeta» no empiezan mientras se elimina, se mueven archivos o se cambia una carátula, con el aviso «Hay un trabajo en marcha: «Moviendo archivos».» y, debajo, «Espera a que termine para añadir una carpeta.» (o «… para sincronizar la carpeta.»). **Ajuste a la propuesta**: no con `busy_reason`, que incluye la lectura de metadatos y las miniaturas (tras añadir una carpeta grande no se podría añadir otra en mucho rato), sino solo con los trabajos exclusivos (`_EXCLUSIVE_JOBS`: `JobCoordinator.exclusive_busy_reason`, nuevo). Autopruebas de `job_coordinator` (la lectura no cuenta; los tres exclusivos, sí) y `folder_import` (5b: ni añadir, sin abrir el selector, ni sincronizar; al terminar, sí); en la ventana real sin pantalla, los avisos con cada trabajo exclusivo y, con la lectura, las miniaturas o la escritura en marcha, el selector se abre. **Verificado** por el autor el 04/12/2026
  Qué pasa: eliminar, mover y cambiar la carátula no empiezan mientras se añade una carpeta, pero al revés no se comprueba: «Añadir carpeta» y «Sincronizar carpeta» empiezan aunque se estén moviendo o eliminando archivos. Si se sincroniza la carpeta que se está moviendo, el recorrido puede ver los archivos ya en su sitio nuevo antes de que el catálogo lo sepa: los da de alta como nuevos (fichas repetidas) y el resumen ofrece quitar los «ausentes», que son los mismos archivos con sus colecciones.
  Propuesta: que `request_add` y `request_sync` miren antes `busy_reason` (el aviso ya existe: «Hay un trabajo en marcha: …»). Pequeño.

- **AUD 2.6** · Opcional · `core/file_ops/moves.py:710` y `:1200`, `core/catalog/catalog_schema.py:736` · **Hecho** (04/12/2026; `moves` 1.6.4; elegido por el autor): las dos notas del registro (la de los archivos, `_record`, y la de una carpeta, `execute_folder_rename`) se confirman en `_durable_transaction`, que pide `synchronous = FULL` antes de abrir la transacción y vuelve al de antes al cerrarla (también si falla: entonces la deshace). SQLite no deja cambiarlo con la transacción abierta (comprobado: «Safety level may not be changed inside a transaction»; en [TRAMPAS.md](TRAMPAS.md)); si ya hubiera una abierta, se confirma como siempre. Medido en el scratchpad (modo WAL, disco C:): confirmar con NORMAL, 0,012 ms; con FULL, 1,1 ms (una vez por operación, no por archivo). Autoprueba de `moves`, apartado 17 (FULL mientras se apunta; después, NORMAL; si falla, deshecha; con una transacción abierta, como siempre). **Verificado** por el autor el 04/12/2026
  Qué pasa: el registro de operaciones se confirma antes de tocar el disco, pero con `synchronous = NORMAL` (modo WAL) una confirmación no llega al disco hasta un rato después. Si se va la luz justo después de mover, el disco puede tener el cambio de nombre y el catálogo no tener la nota: el archivo sale ausente y, al sincronizar, entra como nuevo (sin sus colecciones). Un cierre de la aplicación no tiene este problema, solo un corte del equipo.
  Propuesta: confirmar esa nota con `PRAGMA synchronous = FULL` (y volver a `NORMAL`). Es una nota por operación, no por archivo: no se nota. Pequeño.

- **AUD 2.7** · Opcional · `core/catalog/availability.py:159` · **Hecho** (04/12/2026; `availability` 1.2.1; elegido por el autor): el `UPDATE` que marca un archivo ausente lleva también su ubicación y su ruta (`AND storage_location_id = ? AND relative_path = ?`; la ubicación, pensando en mover entre discos, `CAT 4.5`) y solo se cuenta como cambio si ha marcado algo (`rowcount`). Autoprueba de `availability`, caso 8: la carrera simulada (al mirar la ruta antigua, el archivo y el catálogo ya están en la nueva) no lo deja ausente; el mismo caso con la línea antigua (copia en el scratchpad) falla: lo marcaba ausente. **Verificado** por el autor el 04/12/2026
  Qué pasa: la comprobación de cada 5 s salta las carpetas mientras hay una operación con archivos a medias, pero no los archivos: si lee la ruta antigua justo antes de que se mueva el archivo, lo marca ausente ya en su ruta nueva. Se arregla solo a los 5 s, pero mientras tanto sale el círculo naranja, la escritura lo salta y «Quitar archivos ausentes» lo quitaría.
  Propuesta: marcarlo ausente solo si su ruta sigue siendo la que se miró (`AND relative_path = ?`). Una línea.

- **AUD 2.8** · Opcional · `core/database/db_manager.py:345` · **Descartado** (04/12/2026, el autor, con la recomendación del asistente): muy improbable (los registros no muestran ninguna espera en la cola) y el arreglo tiene su contrapartida: una carpeta añadida justo antes de cerrar quedaría dada de alta sin recorrer
  Qué pasa: al cerrar el catálogo, `shutdown` descarta lo que está en la cola sin empezar. Si los 4 hilos estuvieran ocupados (añadir una carpeta, metadatos, miniaturas y la comprobación de disponibilidad), un cambio del usuario hecho justo antes de cerrar (unas estrellas) se perdería. Muy improbable: los registros no muestran ninguna espera en la cola.
  Propuesta: no descartar la cola (los trabajos ya cancelados terminan al empezar). Pero «Añadir carpeta» dejaría dada de alta la carpeta aunque no se recorra. Recomiendo dejarlo como está.

**Revisado sin hallazgos**:
- `db_manager`: una conexión por tarea, `commit` al terminar y `rollback` si falla; las respuestas llegan al hilo principal por señales, y las que llegan tarde tras cerrar el catálogo se ignoran (`_pending` se vacía). Las 44 llamadas a `execute_async` de la interfaz tienen su `on_error`.
- Los trabajos largos (metadatos, miniaturas, añadir carpeta, eliminar, escribir): leen los archivos sin transacción abierta y guardan cada lote en una transacción corta; la cancelación, entre lote y lote. Lo que lee y después escribe abre la transacción con `BEGIN IMMEDIATE` (así no falla por otro que escribió entre medias).
- La regla de la conexión como primer parámetro y sin `commit`: se cumple (los `commit` fuera de los trabajos están en las autopruebas).
- Las migraciones: cada una, con su `user_version`, en una sola transacción; se rechaza un catálogo más nuevo o ajeno.
- La cola de los 4 hilos: en los 20 registros, ninguna tarea esperó 100 ms o más.
- Los errores que se tragan en `core/catalog/`: solo los esperados (un texto que no es un número) o en las autopruebas.

**Riesgos aceptados**: con `synchronous = NORMAL`, un corte de luz puede perder las últimas confirmaciones (unos segundos de cambios), pero el catálogo no se daña; lo que se pierde de los datos del usuario se vuelve a escribir o a leer del archivo (el registro de operaciones, desde AUD 2.6, se confirma con FULL). Cerrar la aplicación espera al lote en curso de cada trabajo (un lote de ExifTool, unos segundos como mucho): se mira en el bloque 4.

## 3. Ingesta: recorrer, detectar, metadatos y miniaturas

**Alcance**: `core/catalog/scan_filter.py`, `media_detector.py`, `folder_scanner.py`, `catalog_writer.py`, `folder_importer.py`; `core/metadata/` (`processor`, `exiftool_runner`, los extractores); `core/thumbnails/` (`job`, `generator`, `sources/`).

**Qué se busca**:
- **Rendimiento**, medido sin ventana con una carpeta de prueba (`core/` no usa Qt): lo que cuesta cada fase por archivo. Con los números se decide lo de [PENDIENTE.md](PENDIENTE.md) `GEN 10` (`-stay_open` de ExifTool) y, si sale, `GEN 15.4`.
- **Archivos malformados**: imágenes enormes o truncadas en Pillow; GPX con XML malicioso; etiquetas de audio corruptas; ExifTool que se cuelga (tiempo de espera); un archivo que falla siempre y atasca la cola.

**Revisado**: 04/12/2026 · 26.12 · `f6017d8`. Leídos el lector de ExifTool (`exiftool_runner`, `exiftool_extractor`), cómo trata el procesador cada resultado, el trabajo y el generador de miniaturas, el origen de Pillow, los lectores de GPX y de audio, el recorrido (`folder_scanner`, `scan_filter`), el detector y el cierre de `add_folder` (los ausentes). Comprobado con guiones aparte, sin ventana: matar el `exiftool.exe` incluido a mitad de una lectura; un archivo que cuelga ExifTool, con un ExifTool falso; y el rendimiento, con 200 fotos del catálogo del autor (solo leídas; el catálogo, con `immutable=1`; las miniaturas, en una caché aparte). Mirados los 20 registros de la aplicación.

**Medidas** (04/12/2026, en el equipo del autor: 16 núcleos lógicos; 200 fotos repartidas por su catálogo: 192 JPG, 4 HEIC, 2 JPEG y 2 DNG, 700 MB):
- **Metadatos**: ExifTool, 14,8 ms por foto en lotes de 100 (arrancarlo cuesta 0,1 s por lote: 1 ms por foto); el extractor de fotos entero, 15,7 ms (la traducción a campos, 0,8 ms; el JSON, 15 KB y 333 etiquetas por foto, se analiza en 0,05 ms). En la aplicación, según sus registros, unos 20 a 30 ms por foto, con la escritura en el catálogo.
- **`GEN 10`**: con `-stay_open`, 14,0 ms por foto (un 5 % menos); pidiendo solo 12 etiquetas, 10,3 ms (un 27 % menos; con la lista real serían más, y cada campo nuevo tendría que añadir las suyas). No compensan por ahora.
- **Miniaturas** (los cuatro tamaños): 192 ms por JPEG en cada hilo (HEIC y DNG, unos 450 ms); con los 4 hilos del trabajo, 50 ms por foto de tiempo real, tres veces lo de los metadatos: es la fase más lenta. El tamaño de 2560 es dos tercios de ese tiempo (sin él, 17 ms por foto) y el 78 % de lo que ocupa la caché de fotos del autor (13 GB para 37 GB de originales). Dato para `GEN 4.5` (el 2560, a demanda), que pedía medirlo.
- Añadir y sincronizar carpetas: en los registros, ninguno pasa de 5 s.

**Hallazgos** (de más a menos importante):

- **AUD 3.1** · Mejora · `core/metadata/exiftool_extractor.py:160` · **Hecho** (04/12/2026; `exiftool_extractor` 1.3.0 y `exiftool_runner` 1.3.0; elegido por el autor): el plazo vencido es una excepción propia (`ExifToolTimeoutError`, una `ExifToolFileError`: quien ya capturaba esta sigue igual) y, con ella, `_read_isolating` lee el lote de uno en uno, mirando la cancelación entre archivo y archivo; con los demás fallos lo sigue partiendo por mitades. Autoprueba del extractor, caso 6: 8 archivos, uno de ellos cuelga el ExifTool simulado: 2 plazos agotados y 9 llamadas, y solo ese falla; contra el código de antes (copia en el scratchpad), 4 plazos: falla. Queda: si un disco deja de responder sin desconectarse, cada archivo agota su plazo (por mitades eran casi el doble de llamadas), pero se puede cancelar al momento (AUD 3.2). **Verificado** por el autor el 04/12/2026
  Qué pasa: un archivo que cuelga ExifTool (o con el que tarda más de 120 s) cuesta unos 14 minutos con la aplicación bloqueada por la ventana «Leyendo metadatos». Al vencer el plazo, el lote se parte en dos para aislar al culpable, y cada mitad que lo contiene vuelve a esperar los 120 s: 7 esperas en un lote de 100 (medido con un ExifTool falso y un plazo de 1 s: 13 llamadas, 7 s). Si se cancela antes, no queda nada anotado y la lectura siguiente empieza por el mismo lote: los archivos que vienen detrás no se leen nunca. Muy improbable (ExifTool es robusto; en los registros no ha pasado), pero el plazo está para eso.
  Propuesta: si un lote falla por el plazo (con otros errores, que fallan al momento, se sigue partiendo en dos), leer sus archivos de uno en uno: una espera para el lote y otra para el culpable, unos 4 minutos en lugar de 14 (los demás, 0,1 s cada uno por arrancar ExifTool). Pequeño: una excepción propia para el plazo en `exiftool_runner` y el cambio en `exiftool_extractor`, con su autoprueba (con un ExifTool falso).
- **AUD 3.2** · Mejora · `core/metadata/exiftool_runner.py:356` · **Hecho** (04/12/2026; `exiftool_runner` 1.2.0; elegido por el autor): `_execute` lanza ExifTool con `Popen` y espera en pasos de 0,2 s (`communicate(timeout=...)`), mirando entre paso y paso el `cancel_event` y el plazo; al cancelar, `_run_batch` devuelve el lote vacío (como no leído) y `_stop_process` lo detiene (`kill()` y `communicate` con un plazo de 5 s, por si otro ExifTool dejara un proceso hijo con las tuberías). Autoprueba, caso 6b: cancelar a mitad de un lote vuelve a los 1,7 s (el ExifTool simulado tarda 3 s; el plazo es de 30 s) con el lote anterior, y ni ese ExifTool ni el del plazo vencido llegan a terminar; el mismo caso contra el código de antes (copia en el scratchpad) falla. Con el ExifTool real y 200 fotos del autor: lee igual de rápido (14,7 ms por foto) y cancelar a los 0,5 s un lote de unos 3 s vuelve a los 0,62 s, sin `exiftool.exe` en marcha. **Verificado** por el autor el 04/12/2026
  Qué pasa: «Cancelar» no corta una lectura de ExifTool en curso: se mira entre lote y lote, y `subprocess.run` espera a que ExifTool termine o venza su plazo. Normalmente un lote dura 2 o 3 s y no se nota, pero con un archivo que lo cuelga, «Cancelar» tarda hasta 2 minutos en responder (medido con un plazo de 5 s: vuelve a los 5,0 s).
  Propuesta: lanzar ExifTool con `Popen` y esperar en pasos cortos (`communicate(timeout=0.2)`, que se puede repetir sin perder la salida), mirando el `cancel_event`; al cancelar, `kill()`. Comprobado que basta: el `exiftool.exe` incluido lleva Perl dentro del mismo proceso, así que matarlo corta la lectura al momento, sin procesos huérfanos. Pequeño (`exiftool_runner` y su autoprueba). Con AUD 3.1, un archivo que cuelga ExifTool ya no bloquea: se espera unos minutos o se cancela al momento.
- **AUD 3.3** · Opcional · `core/thumbnails/job.py:284` · **Hecho** (04/12/2026; `core/thumbnails/job.py` 1.3.0; elegido por el autor): `_default_workers` da 4 hilos (con menos núcleos, uno por núcleo, como antes) o, en los equipos con más de 8 núcleos lógicos, la mitad de ellos, hasta 8 (la propuesta, `min(8, núcleos // 2)`, habría bajado a 2 los equipos de 4 núcleos). Medido con el trabajo real, sobre una copia del catálogo en el scratchpad y las mismas 200 fotos: con 4 hilos, 71 ms por foto y 500 MB de memoria como mucho; con 8, 40 ms (1,75 veces más rápido) y 820 MB; con 8 y lotes de 96, 39 ms (no compensa: siguen en 48). Las cifras de arriba (50 y 31 ms) eran de `generate_thumbnails` sin lotes ni base de datos. Autoprueba de `core.thumbnails.job`, caso 11 (los hilos para 1 a 32 núcleos); sin indicarle los hilos, el trabajo usa 8 en el equipo del autor (35 ms por foto). [DECISIONES.md](DECISIONES.md), «Miniaturas». **Verificado** por el autor el 04/12/2026: unas 600 miniaturas regeneradas, y la cuadrícula y los módulos, mientras tanto, fluidos como antes
  Qué pasa: las miniaturas se generan con 4 hilos como mucho (`min(4, núcleos)`). En el equipo del autor, con las 200 fotos: 50 ms por foto con 4 hilos y 31 ms con 8 (1,6 veces más rápido); 10 000 fotos, unos 8,5 minutos o 5.
  Propuesta: hasta 8 hilos (p. ej. `min(8, núcleos // 2)`, para dejar sitio a la interfaz). Una línea, pero hay que comprobar en la aplicación que la cuadrícula sigue fluida mientras se generan (el bloque 4 lo medirá) y la memoria (cada hilo tiene una foto decodificada a medio tamaño: unos 20 MB). Pequeño.

**Revisado sin hallazgos**:
- ExifTool: al vencer el plazo, `kill()` termina el `exiftool.exe` incluido (el lanzador de Windows, con Perl dentro) y la lectura vuelve al momento: comprobado, sin `perl.exe` aparte que pudiera dejarla colgada para siempre. Un archivo que falla se anota en `scan_errors` y no se reintenta hasta que cambie o suba la versión de los campos: no atasca la cola (salvo lo de AUD 3.1).
- Cualquier error de un extractor, también los inesperados, queda como fallo de ese archivo sin parar a los demás (`extract_batch` y `_to_outcome`).
- Pillow, con sus valores por defecto: una imagen truncada o de más de unos 179 megapíxeles da un error de miniatura, sin cerrar nada (`translated_errors`). Los JPEG se decodifican reducidos (`draft`) y los cuatro tamaños se hacen en cascada (`build_ladder`).
- El trabajo de miniaturas: un fallo deja el estado 2 y su error, sin reintentos; si la caché no se puede escribir, se para sin culpar a los archivos.
- GPX: con `defusedxml` y por partes (`iterparse`), en el lector y en `gpx_document`: protegidos del XML malicioso y de los archivos enormes.
- Audio: los errores de mutagen y los de estructura (`struct.error`, `IndexError`...) pasan a `AudioReadError`; una imagen de Vorbis que no se descifra se salta.
- El recorrido: sin recursión (con una pila), no sigue enlaces ni uniones (y si se siguieran, detecta los bucles), anota las carpetas sin permiso y no entra en las carpetas de catálogo.
- Los ausentes tras recorrer: no se marcan si se canceló, si la raíz no se pudo leer o si la carpeta sale vacía; las rutas que no se pudieron leer quedan fuera.
- El detector decide por la extensión y solo lee la cabecera (`puremagic`) de las desconocidas; la escritura en el catálogo, por lotes (`executemany`, hasta 900).

**Riesgos aceptados**: una foto de más de unos 179 megapíxeles (una panorámica enorme) se queda sin miniatura: es el límite de Pillow contra las «bombas de descompresión», ya apuntado en `pillow_source`. En el catálogo del autor, la mayor tiene 64 MP y no hay ninguna miniatura con error.

## 4. Fluidez del hilo principal

**Alcance**: `ui_helpers/models/media_grid_model.py`, `ui_helpers/delegates/thumbnails_delegate.py`, la lectura de las miniaturas, las recargas de la cuadrícula, la comprobación de disponibilidad, las barras al recargar y el inspector al cambiar la selección.

**Qué se busca**: lo que bloquea el hilo principal. **Cómo se mide**: un vigilante del bucle de eventos que apunta en el registro cada bloqueo de más de unos milisegundos, con su pila; el autor usa la aplicación un rato con su catálogo (unos 15 000 archivos). Sin medir, no se optimiza. Decidido por el autor el 05/12/2026: el vigilante se activa al arrancar con `--vigilante` (si no, no hace nada) y se queda como herramienta de diagnóstico.

**Revisado sobre el código** (paso 1): 05/12/2026 · 26.12 · `7e021cb`. Leídos el modelo y el delegado de la cuadrícula, la lectura de las miniaturas, las recargas y lo que se encadena tras ellas (la selección, las barras, el inspector y la barra inferior), la comprobación de disponibilidad y el cierre del catálogo. Medido sin ventana (con la plataforma de Windows, sin mostrarla), con la cuadrícula y la barra del Catálogo reales y los datos del catálogo del autor en solo lectura: 15 306 filas, 1 425 carpetas, tarjetas de 160 px y una pantalla de 2560 × 1440 al 100 %.

**Medidas** (en el hilo principal):
- Recargar la cuadrícula (cambiar las filas del modelo y colocar las 15 306 tarjetas): 22 a 25 ms. La consulta (37 ms) va en un hilo de la base de datos.
- Pintar la vista entera (28 tarjetas): 4,5 ms (0,15 ms por tarjeta), también con la miniatura de 480 px reducida al pintar; cada paso al desplazarse, unos 5 ms.
- Ctrl+A: seleccionar las 15 306, de 33 a 56 ms (lo hace Qt); leer la selección con `selectedIndexes()`, 35 ms cada vez (pregunta al modelo por cada fila); por tramos (`selection()`), 0,3 ms.
- Reconstruir el árbol de carpetas de la barra del Catálogo (cuando cambia un contador): 18 ms. Su consulta (138 ms) va en un hilo de la base de datos.

**Revisado sin hallazgos**:
- Las miniaturas se leen y se decodifican en hilos aparte (3, `_LoadTask`); en el principal solo se convierten en `QPixmap` y se pintan. Lo mismo, las imágenes de la vista individual y del inspector (`full_image_loader`, `original_image_loader`).
- La comprobación de disponibilidad corre en un hilo de la base de datos (`execute_async`), una sola a la vez: con una unidad de red lenta ocupa ese hilo, pero no congela la ventana.
- Recargar entera la cuadrícula al terminar los metadatos (en las mejoras menores de GENERAL) cuesta lo de cualquier recarga (25 ms): no afecta a la fluidez.
- Tras recargar, la selección se recupera por tramos (`_select_rows`), y lo seleccionado antes se lee también por tramos (`_remember_shown`).
- Las barras no se reconstruyen si el árbol no ha cambiado, y sus consultas van en segundo plano.
- El inspector y la barra inferior juntan con un temporizador los avisos seguidos antes de leer la selección.

**Candidatos para el vigilante** (paso 2; sin hallazgos todavía):
- Leer la selección con `selectedIndexes()` tras un Ctrl+A: 35 ms cada vez con 15 000 archivos, y crece con ellos. Lo hacen el inspector, la barra inferior, los atajos de clasificación (`grid_actions`) y un clic en las estrellas o la marca de una tarjeta con muchas seleccionadas (`_target_rows` del delegado). Por tramos cuesta 0,3 ms (así lo hacen ya `center_view_controller` y el mapa).
- Cerrar la aplicación o cambiar de catálogo con trabajos en marcha: `db.shutdown()` espera en el hilo principal (`waitForDone`) a lo que esté en curso. Las miniaturas paran tras la foto en curso de cada hilo y la lectura de ExifTool, al momento (AUD 3.2); la escritura termina su lote (25 archivos por llamada a ExifTool), que no se debe cortar a medias.
- Las comprobaciones del disco al pulsar algo (`exists` o `is_dir` antes de «Mostrar en el Explorador»): con una unidad de red que no responde, Windows puede tardar segundos.
- Sin mirar: el inspector al mostrar el resumen, la barra de filtros, abrir un catálogo y cambiar de módulo.

**El vigilante** (paso 2, 05/12/2026; `ui_helpers/helpers/ui_stall_watchdog.py` 1.0.0): con `main.py --vigilante`, cada bloqueo del hilo principal de 50 ms o más (`--vigilante=<ms>`, otro umbral) va al registro, con su duración, la función más interna del proyecto de sus muestras y la pila más repetida; al cerrar, un resumen. Cómo se lee, en [PRUEBAS.md](PRUEBAS.md). Probado con la ventana real sin mostrarla y una copia del catálogo del autor (sus ubicaciones, desviadas a una carpeta que no existe), un primer adelanto:
- Abrir el catálogo (15 306 tarjetas) y quitar la selección: ningún bloqueo de 50 ms.
- Ctrl+A: 67 ms, en `inspector_controller._selected_ids` (`selectedIndexes()`): confirma el primer candidato.
- La primera vez que se abre el mapa (el módulo Tracks): 863 ms (importar QtWebEngine y crear la vista). Una vez por sesión.
- La primera tesela que se descarga: 205 ms en `QNetworkAccessManager.get` (`map_scheme._download`; la descarga en sí es asíncrona). Por ver en la sesión si se repite o es solo la primera vez (en Windows, preparar la red).

**La sesión con el vigilante** (paso 3, el autor): arrancar con `.venv\Scripts\python.exe main.py --vigilante` (reabre el último catálogo) y usar la aplicación unos 15 minutos, como siempre. Si algo se nota lento, apuntar la hora (el registro la lleva). En especial:
1. En cada módulo (Catálogo, Imagen, Vídeo, Música y Tracks): elegir otra carpeta, fecha, colección o artista en la barra; desplazarse deprisa por la cuadrícula (rueda y barra) y cambiar el tamaño de las miniaturas.
2. Ctrl+A en todo el catálogo; con todo elegido, una valoración con el teclado y un clic en las estrellas de una tarjeta; después, quitar la selección.
3. Elegir una tarjeta y varias con el inspector a la vista (Metadatos, palabras clave, Audio).
4. La barra de filtros: «Texto», «Atributos» y «Metadatos» (abrir columnas y elegir valores).
5. La vista individual: pasar de foto con las flechas y ampliar a 1:1.
6. El mapa, en Tracks y en Imagen: abrirlo, moverse y elegir un track.
7. Opciones: ver cada página.
8. Con un trabajo largo en marcha (p. ej. «Regenerar miniaturas» de unos cientos de fotos): moverse por la cuadrícula y las barras mientras tanto y, si puede ser, cerrar la aplicación antes de que termine (se mide el cierre).

Al cerrar, avisar: el asistente lee el registro más reciente (`%LOCALAPPDATA%\arca\logs`) y apunta aquí los hallazgos.

**La sesión del autor** (05/12/2026, de 13:19 a 13:30, 10,6 min, con su catálogo de 15 306 archivos; registro `arca_19980.log`; todo lo de la lista; «lo he notado todo muy fluido»): 10 bloqueos de 50 ms o más (6 de menos de 100 ms, 3 de 100 a 250 y 1 de 255 ms) y el arranque, 231 ms (crear la ventana). Uno a uno:
- 255 ms: la primera vez que se abre el mapa (con la chincheta de una tarjeta, en Imagen): se crea el motor web (`map_scheme.shared_handler`). Una vez por sesión.
- 66 a 128 ms (cuatro): al abrir el selector de archivos de Windows (cambiar y extraer la carátula): lo que tarda el propio Explorador en abrirlo (`QFileDialog`); mientras está abierto, el bucle de eventos sigue.
- 96 ms: abrir Opciones (crear sus páginas). 70 ms: volver a Música desde Tracks (colocar y pintar las tarjetas). 57 ms: cerrar el catálogo al salir (`media_grid_model.detach`). 54 ms: crear un aviso. 51 ms: el primer pintado tras abrir el catálogo.
- Ctrl+A, desplazarse, los filtros, el inspector, la vista individual y cambiar de capa del mapa (con teselas nuevas): ninguno de 50 ms (la primera tesela de la prueba sin ventana, 205 ms, fue solo la primera vez).
- Regenerar 430 miniaturas (14 s, con 8 hilos: AUD 3.3) sin ningún bloqueo mientras tanto.
- La cola de la base de datos: 1 036 tareas, ninguna esperó 100 ms (la que más, 79 ms).

**Hallazgos**:

- **AUD 4.1** · Opcional · `controllers/inspector_controller.py:272` (y `ui_helpers/widgets/organize_bar.py:168`, `ui_helpers/helpers/grid_actions.py:145`, `ui_helpers/delegates/thumbnails_delegate.py:749`, `controllers/collection_actions.py:439`) · **Aplazado** al bloque 6 (05/12/2026, el autor, con la recomendación del asistente: hoy no se nota, y es también una duplicación)
  Qué pasa: tras un Ctrl+A, cada uno de estos sitios lee la selección con `selectedIndexes()`, que pregunta al modelo por cada fila: 35 ms con los 15 306 archivos del autor, cada vez (el inspector y la barra inferior, tras cada cambio de selección; los atajos de clasificación y un clic en las estrellas de una tarjeta, con cada pulsación). Hoy no se nota: en la sesión del autor no llegó a 50 ms (en la prueba sin ventana, 67 ms una vez). Crece con el catálogo: con 50 000 archivos, unos 115 ms. `center_view_controller` y el mapa ya la leen por tramos (`selection()`), en 0,3 ms.
  Propuesta: una sola función que lea las filas elegidas por tramos (p. ej. `selected_rows(selection_model)`) en lugar de las cinco copias de `sorted({index.row() for index in selectedIndexes()})`. Pequeño. Como hoy no se nota, se recomienda aplazarlo al bloque 6 (es también una duplicación) o a cuando el catálogo crezca.

**Riesgos aceptados**:
- Abrir el mapa por primera vez (unos 250 ms, una vez por sesión) y el selector de archivos de Windows (hasta unos 130 ms al abrirse): son de QtWebEngine y del Explorador.
- Cerrar la aplicación o cambiar de catálogo con un trabajo en marcha (no medido: en la sesión, el trabajo terminó antes de cerrar): según el código, se espera como mucho a la foto en curso de cada hilo de miniaturas o al lote de escritura en curso (25 archivos), que no se debe cortar a medias.
- Las comprobaciones del disco al pulsar algo («Mostrar en el Explorador») con una unidad de red que no responde (no medido): solo al pulsarlo, y Windows termina por responder.

## 5. Capas y acoplamiento

**Alcance**: el grafo de importaciones entre `core/`, `controllers/` y `ui_helpers/` (dirección y ciclos); los controladores grandes (`job_coordinator`, `center_view_controller`, `map_controller` y `file_actions`, de unas 1 000 líneas; `main_window_controller`, 1 373) y `ui_helpers/sidebars/catalog_sidebar.py` (1 477); `controllers/app_modules/` (`AppModule`, `LibraryModule`, el registro).

**Qué se busca**: **cuánto cuesta añadir Vídeo y Ebooks**: los sitios que hay que tocar para un módulo, una biblioteca o un campo nuevo (contrastado con [COMO_AMPLIAR.md](COMO_AMPLIAR.md)); la lógica de negocio que está en controladores o widgets y debería estar en `core/` (comprobable sin ventana).

**Revisado**: 05/12/2026 · 26.12 · `de54925`, sin cambiar el código. El grafo de importaciones de los 310 módulos, con un guion (`ast`, en el scratchpad) que separa lo que se importa al cargar el módulo, dentro de una función o en la autoprueba; las funciones de fuera de `core/` que reciben la conexión; lo que decide por el tipo de archivo o la biblioteca en `controllers/` y `ui_helpers/`; el alta de un módulo (`config/app_modules.py`, `controllers/app_modules/`) y las vistas del centro, contrastados con [COMO_AMPLIAR.md](COMO_AMPLIAR.md); el esquema (clases, métodos y su tamaño) de los controladores grandes y de la barra del Catálogo; y dónde ponen su código [MOD_VIDEO.md](MOD_VIDEO.md), [MOD_EBOOKS.md](MOD_EBOOKS.md) y [MOD_TRACKS.md](MOD_TRACKS.md).

**Medidas** (sin las autopruebas):
- Importaciones entre paquetes: `controllers` → `core`, 209; → `ui_helpers`, 146; → `config`, 51. `ui_helpers` → `core`, 315 (3 dentro de funciones); → `config`, 63. **Ninguna** de `core/` hacia la interfaz ni de `ui_helpers/` hacia `controllers/`; de `config/` hacia `core/`, solo en una autoprueba.
- Ciclos: ninguno al importar. Contando las importaciones dentro de funciones, uno: `core/userdata/writers.py` ↔ `audio_writer.py` (el registro de escritores; a propósito y explicado en `default_writers`).
- Subcarpetas que se importan en los dos sentidos (sin ciclos entre módulos): en `core/`, siete pares (`catalog` ↔ `userdata`, `metadata` ↔ `userdata`, `catalog` ↔ `metadata`, `catalog` ↔ `thumbnails`, `catalog` ↔ `file_ops`, `metadata` ↔ `tracks` y `audio` ↔ `thumbnails`); en `ui_helpers/`, seis, casi todos por un módulo que está en la carpeta que no le toca (AUD 5.5).
- Tamaño (el código, sin cabecera ni autoprueba): `main_window_controller`, 1 383 líneas (44 métodos; sin autoprueba); `catalog_sidebar`, 1 346 (57; sin autoprueba); `map_controller`, 884 (54; sin autoprueba); `job_coordinator`, 675; `file_actions`, 589; `center_view_controller`, 499; `folder_import`, 453. `core/catalog/`: 47 módulos y 21 400 líneas, el 42 % de `core/`.

**Hallazgos** (de más a menos importante):

- **AUD 5.1** · Mejora · `controllers/track_detail_controller.py:111` (`_read_path`, `load_track_detail`) · Por decidir
  Qué pasa: leer el recorrido completo de un track (buscarlo en el catálogo; decir por qué no se puede leer: no está, disco desconectado, ausente, GPX ilegible o sin puntos; leer el GPX y calcular su perfil) es lógica sin Qt, con la conexión como primer parámetro, pero está en un controlador. Es la única función de base de datos de `controllers/` con lógica propia (las otras, `fetch_library_sidebar_data` y `_fetch_sidebar_data`, solo juntan consultas de `core/`), y su autoprueba tiene que importar Qt y los tipos del mapa. La edición de los GPX (`TRK 6`, con `core/tracks/track_model.py`) y las fotos de un track (`TRK 8`, `core/tracks/correlation.py`) tendrán que leer el recorrido de un track del catálogo: o lo importan de un controlador o lo repiten. Además, `load_track_path` solo la usa su autoprueba desde la 1.2.0 (código sin uso).
  Propuesta: `DetailFailure`, `TrackDetail`, `_read_path` y `load_track_detail`, a un módulo nuevo de `core/tracks/` (p. ej. `track_detail.py`), con los casos de la autoprueba que no necesitan Qt; en el controlador, lo de Qt (la memoria, las señales) y `path_segments` y `path_waypoints` (dan los tipos del mapa). Quitar `load_track_path`. Refactorización sin cambios en la aplicación; toca el controlador y `track_profile_controller` (importa `DetailFailure` y `TrackDetail`). Pequeño.

- **AUD 5.2** · Opcional · `ui_helpers/delegates/thumbnails_delegate.py:173` (`_WITH_THUMBNAILS`) · Por decidir
  Qué pasa: qué tipos de archivo tienen miniatura lo decide `core/` por los orígenes registrados (`core/thumbnails/job.py:271`), pero el delegado de la cuadrícula tiene su propia lista (fotos y canciones) y, con cualquier otro tipo, dibuja el marcador sin mirar más. Con `VID 4.1` (el fotograma de los vídeos con `ffmpeg`, un origen más), si nadie se acuerda de esta lista, las miniaturas de los vídeos se generarían y las tarjetas seguirían con el marcador. La lista sobra: un tipo sin origen nunca llega a tener la miniatura hecha (estado 1), y el delegado ya dibuja el marcador mientras no la tenga. En el catálogo del autor, los 57 vídeos y los 20 tracks están en el estado 0 (mirado en solo lectura).
  Propuesta: quitar `_WITH_THUMBNAILS` y decidir solo por el estado de la miniatura: hoy se ve igual, y un tipo con un origen nuevo sale solo. Unas líneas; el delegado no tiene autoprueba: se comprueba con un guion sin ventana. Pequeño.

- **AUD 5.3** · Opcional · `controllers/main_window_controller.py:554` y `:1247` · Por decidir
  Qué pasa: tras `GEN 15` (los trabajos), al controlador principal le quedan dos piezas con lógica propia que no son conexiones: guardar la clasificación y la biblioteca cambiadas en la cuadrícula (`_on_grid_user_field_changed`, `_on_user_field_saved`, `_on_grid_save_error`, `_on_clear_quick_selection`, `_on_quick_selection_cleared`, `_on_library_change_requested`, `_on_library_changed` y `_on_videos_classified`: unas 140 líneas) y la comprobación de disponibilidad de cada 5 s (`_visible_media_ids`, `_check_availability` y sus respuestas, con su temporizador: unas 70). Ninguna falla, pero el archivo tiene 1 383 líneas, no tiene autoprueba y `CLAUDE.md` pide no añadirle lógica. Abrir, crear y cerrar el catálogo (unas 210 líneas) es sobre todo el orden en que se conectan y desconectan unas diez piezas: eso es lo suyo y se queda.
  Propuesta: cada pieza, a su módulo, como en `GEN 15` (p. ej. `controllers/grid_edits.py` y `controllers/availability_watch.py`), con la conexión en el controlador: unas 210 líneas menos. Sin cambios en la aplicación; la prueba de humo, antes y después. Medio. Se recomienda la de la clasificación con `GEN 1.2` (deshacer la valoración, la marca y el color), que la tocará, y la de la disponibilidad cuando haga falta cambiarla.

- **AUD 5.4** · Opcional · `controllers/center_view_controller.py:337` (`_show`, `eventFilter` y la navegación) · Por decidir
  Qué pasa: las vistas del centro se declaran (`CenterView` y las `views()` de cada módulo), pero lo que hace cada una al entrar y al salir está escrito vista por vista en el controlador (44 veces se nombra una vista concreta): qué página se ve, cuándo se ve el deslizador, a dónde vuelve Esc, qué hacen G, M e Intro y quién coge el teclado. Una vista nueva (la lista, `GEN 18` y `MUS 5`, o la ficha de Vídeo, `VID 8`) obliga a tocar esas reglas en cinco o seis métodos, no solo a declararla. Hoy son cinco vistas y el controlador tiene una buena autoprueba (398 líneas).
  Propuesta: nada por ahora. Con `GEN 18`, que cada vista diga en `center_views.py` lo que hoy decide el controlador (su página, si lleva deslizador, si es «de cuadrícula», a dónde vuelve con Esc), y que el controlador lo pregunte en lugar de enumerar las vistas. Medio. Se recomienda aplazarlo a `GEN 18`.

- **AUD 5.5** · Opcional · `ui_helpers/inspector/formatting.py`, `ui_helpers/models/album_cards.py:30`, `ui_helpers/helpers/mode_toolbar.py:54` · Por decidir
  Qué pasa: piezas en la carpeta que no les toca; por ellas, las subcarpetas de `ui_helpers/` se importan en los dos sentidos:
  - `inspector/formatting.py` (sin Qt, 741 líneas) es el formato de los números, las fechas, los tamaños y las duraciones de toda la interfaz: lo usan nueve módulos de fuera del inspector (ventanas, barras, modelos, widgets y un controlador). Por él, `helpers/` y `models/` dependen del inspector.
  - `models/album_cards.py` toma «Sin álbum» y «Sin artista» de una sección de la barra (`sidebars/sections/music_sections.py`).
  - Las claves de los módulos (`MODE_CATALOG`… `MODE_TRACKS`) están en `helpers/mode_toolbar.py` (la barra de botones) y repiten las de `MODULES` (`config/app_modules.py`): un módulo nuevo necesita las dos, y [COMO_AMPLIAR.md](COMO_AMPLIAR.md) no lo dice.
  - Menor: `helpers/grid_actions.py` (el menú y los atajos de la cuadrícula) toma de una ventana los textos de las bibliotecas.
  Propuesta: `formatting.py`, a `ui_helpers/helpers/` (cambia la importación en 16 archivos); los dos textos de la música, a un sitio que compartan la barra y el modelo; las claves de los módulos, junto a `MODULES`. Mover archivos, con el visto bueno del autor. Pequeño, pero toca muchos archivos sin nada que se note: se recomienda hacerlo cuando se toque esa parte, o descartarlo.

**Revisado sin hallazgos**:
- Las capas (en las medidas). La interfaz no tiene SQL ni `conn.execute` fuera de las autopruebas. Fuera de `core/`, las funciones que reciben la conexión son las de AUD 5.1, `fetch_library_sidebar_data` y `_fetch_sidebar_data` (`library_module.py`: juntan consultas de `core/` en una sola visita al hilo de la base de datos) y `keyword_menu._delete_unused_without_count` (cambia lo que devuelve una función de `core/`).
- **Un módulo nuevo** cuesta su ficha en `MODULES`, una clase corta (Vídeo, 71 líneas; Música, 112), su línea en `registry.create_modules`, su icono, su botón en el `.ui` y su clave (AUD 5.5); el registro de secciones, el icono del inspector y la barra de modos lo toman de `MODULES`. El de Ebooks, además, saca su línea de `_LIBRARIES_WITHOUT_MODULE`. [COMO_AMPLIAR.md](COMO_AMPLIAR.md) coincide con el código en las filas de lo que traerán Vídeo y Ebooks: módulo, secciones de la barra y del inspector, tarjeta agrupada (las obras y las series), campos de las colecciones inteligentes, órdenes, filtros y biblioteca.
- Lo que en la interfaz depende del tipo de archivo o de la biblioteca está en tablas (la proporción del marcador y su dibujo, las columnas de «Metadatos» del inspector por tipo, los textos de cada biblioteca en «¿Qué contiene esta carpeta?»), salvo la lista de AUD 5.2.
- Los controladores grandes: `job_coordinator`, `center_view_controller`, `file_actions` y `folder_import`, con una tarea cada uno, métodos cortos (ninguno de más de 70 líneas, salvo el constructor) y autoprueba. `map_controller` (sin autoprueba) junta el mapa, la tira de fotos (unas 85 líneas) y ubicar fotos (unas 120), que se podrían separar; no se propone porque la edición de los GPX (`TRK 6`) irá en su propio controlador (`TrackEditController`, [MOD_TRACKS.md](MOD_TRACKS.md)) y el mapa no crecerá mucho más. `catalog_sidebar` es un widget que no toca la base de datos; partirlo en secciones, como la barra de los módulos, es el candidato del bloque 6 (los dos árboles de carpetas).
- Las subcarpetas de `core/` que se importan en los dos sentidos lo hacen por lo que son (editar el catálogo deja pendiente la escritura en los archivos; leer los metadatos lee también los datos del usuario), sin ciclos entre módulos. `core/catalog/` es grande, pero tiene un módulo por tema, y Vídeo sigue el mismo reparto que Música (el formato y la web, en `core/video/`; las consultas, en `core/catalog/video_works.py`).
- `ui_helpers/inspector/value_parsing.py` (el GPS que se escribe) y `audio_values.py` (las cajas de «Audio»): reglas sin Qt, con autoprueba, que solo usa el inspector. Si las herramientas por lotes de `MUS 8` necesitan las mismas reglas, se llevarán a `core/` entonces.

## 6. Duplicación, código sin uso y abstracciones prematuras

**Alcance**: todo el código, con búsquedas, sin leerlo entero.

**Qué se busca**: código sin uso; lo mismo hecho en varios sitios; abstracciones con un solo uso; módulos de `core/` que hacen demasiado.

**Candidatos vistos al planificar** (sin comprobar):
- Sin uso, según [ARQUITECTURA.md](ARQUITECTURA.md): `controllers/app_modules/placeholder_module.py`, `ui_helpers/inspector/keywords_section.py`, `config/app_info.py`, `ui_helpers/helpers/ui_info.py`.
- La escritura atómica (temporal y sustituir), hecha en varios sitios: `core/thumbnails/cache.py`, `core/maps/tile_store.py`, `core/userdata/folder_file.py`, `core/catalog/cover_export.py`, `core/audio/tag_writer.py`.
- Los reintentos ante un archivo en uso en Windows (errores 5, 32 y 33, con su espera), en cuatro sitios: `core/audio/tag_writer.py` (`_replace`), `core/thumbnails/cache.py` (`_retry_while_locked`) y, desde la auditoría, `core/userdata/xmp_writer.py` (`restore_exiftool_temp`, AUD 1.1) y `core/file_ops/moves.py` (`_rename`, AUD 1.4).
- Leer las filas elegidas de la cuadrícula: `sorted({index.row() for index in selectedIndexes()})`, copiado en cinco sitios, y lento con muchas elegidas (AUD 4.1, aplazado aquí desde el bloque 4): una sola función, por tramos.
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
- Al cambiar a la capa OSM del mapa, tres avisos de Qt «QIODevice::read (QSslSocket): device not open» en el registro (sesión del autor del 05/12/2026, bloque 4): ver si alguna descarga de teselas se corta.

**Hallazgos**: todavía ninguno.
