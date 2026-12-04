# Arca Media — Módulo Catálogo: arquitectura y plan

> Documento del módulo Catálogo (`CatalogModule`: todos los archivos, de todas las bibliotecas) y de lo que es **del catálogo entero**: crearlo y abrirlo, añadir y sincronizar carpetas, las bibliotecas, las colecciones, los archivos ausentes y eliminar. Tiene dos partes: **I, arquitectura** (cómo funciona hoy) y **II, planificación** (lo que falta, con los códigos de [PENDIENTE.md](PENDIENTE.md)).
> **Estado (16/11/2026): funciona de punta a punta.** Escrito **a posteriori**, a partir del código, para tener en un solo sitio qué hace y dónde está cada cosa. No repite el detalle de [FLUJOS.md](FLUJOS.md), [MODELO_DE_DATOS.md](MODELO_DE_DATOS.md) ni [ARQUITECTURA.md](ARQUITECTURA.md): enlaza a ellos. Si el código y este documento no coinciden, manda el código.
> Índice: [INDEX.md](INDEX.md).

## Resumen

**Qué es**: el módulo que ve **todo** lo catalogado, sea del tipo que sea, y desde el que se gestiona el catálogo: qué carpetas tiene, qué hay en cada una, qué falta y cómo se agrupa en colecciones. Los demás módulos ([Imagen](MOD_IMAGEN.md), [Música](MOD_MUSICA.md), [Vídeo](MOD_VIDEO.md), [Tracks](MOD_TRACKS.md)) miran cada uno su biblioteca.

| Función | Estado |
|---|---|
| Crear y abrir un catálogo (carpeta autónoma, migraciones) | Hecho y verificado |
| Añadir y sincronizar carpetas; ubicaciones sin solapes | Hecho y verificado (más de 20 000 imágenes en segundos) |
| Bibliotecas: «¿Qué contiene esta carpeta?», clasificación de los vídeos, submenú «Biblioteca» | Hecho y verificado |
| Archivos ausentes y ubicaciones desconectadas | Hecho y verificado; la detección con el catálogo abierto, por comprobar. Carpetas que faltan, en el árbol, y sus archivos (`CAT 6.2`) y «Localizar...» una ubicación (`CAT 6.3`), hechos y verificados el 20/11/2026 |
| Barra: Catálogo, Carpetas y Colecciones | Hecho y verificado |
| Colecciones: del sistema, conjuntos, estáticas e inteligentes (con grupos de reglas) | Hecho y verificado |
| Quitar del catálogo y eliminar del disco (papelera) | Hecho y verificado; unidades de red y la papelera real, sin probar. Al quitar una carpeta, las vacías se eliminan también del disco (`CAT 3`, 19/11/2026), verificado; las que se vacían al eliminar o mover, se quedan con 0 (`CAT 5`) |
| Renombrar y mover archivos y carpetas en el mismo disco, crear carpetas; el árbol replica las carpetas del disco | Hecho y verificado (`CAT 4.1` a `4.4` y `CAT 5`, 19/11/2026); mover entre discos y renombrado múltiple, pendientes (`CAT 4.5` y `4.6`) |
| Vista de mapa (ver y seleccionar) | Hecho y verificado |
| Archivos sueltos, fusión de ubicaciones, duplicados (hashes) | Pendiente (`CAT 1`, `CAT 2`) |
| Resumen del catálogo abierto en Opciones > Catálogo; después, su mantenimiento | Acordado el 30/11/2026; el resumen, hecho el 01/12/2026 (`CAT 7.1` y `7.2`; el plan, en la parte II); el mantenimiento, por definir |

---

# Parte I — Arquitectura

## 1. Qué es un catálogo

- **Una carpeta autónoma**: `catalogo.db` (SQLite en modo WAL), `cache/<tipo>/` (las miniaturas) , `media_assets/` (`backdrops`, `covers`, `posters`) y, tras la primera migración, `backups/` (las copias de antes de migrar). La crea `core/catalog/catalog_builder.py`; la abre `catalog_opener.py` (coge su candado, comprueba que es SQLite y de esta aplicación, `APPLICATION_ID`, y aplica las migraciones).
- **Una sola instancia por catálogo** (03/12/2026, AUD 2.1; [DECISIONES.md](DECISIONES.md)): mientras está abierto, la instancia que lo abrió tiene bloqueado `catalogo.lock` (`core/catalog/catalog_lock.py`); otra instancia no lo abre («Este catálogo ya está abierto en otra instancia del programa.»), y la misma no lo vuelve a abrir («Este catálogo ya está abierto.»).
- **En un disco de este equipo** (04/12/2026, AUD 2.2; [DECISIONES.md](DECISIONES.md)): un catálogo en una unidad de red (un NAS, una carpeta compartida) no se crea (`CatalogBuilder.check_location`) ni se abre (`open_catalog`); los originales sí pueden estar allí.
- **Una copia antes de migrar** (04/12/2026, AUD 2.4; [DECISIONES.md](DECISIONES.md)): al abrir un catálogo de una versión anterior, antes de migrarlo, `open_catalog` guarda una copia de `catalogo.db` en `backups/` (`core/catalog/catalog_backup.py`): `catalogo_AAAA-MM-DD_HHMM_vN.db`, con la versión de antes; se guardan las 10 más recientes. Si no se puede hacer, no se migra ni se abre. Para volver a una: con la aplicación cerrada, borrar `catalogo.db-wal` y `catalogo.db-shm` si están y copiarla como `catalogo.db` ([TRAMPAS.md](TRAMPAS.md)).
- **Esquema**: `core/catalog/catalog_schema.py` (`MIGRATIONS`, solo se añade al final; hoy, v7). Tablas, bloques de columnas y quién escribe cada uno: [MODELO_DE_DATOS.md](MODELO_DE_DATOS.md).
- **Lo que no está en el catálogo**: la configuración (`settings.json`, en la carpeta de la aplicación; el catálogo abierto, el estado de cada barra por catálogo) y la caché de teselas del mapa.
- **Sobrevive a recrearlo**: lo que el usuario pone en los archivos (valoración, marca, color, palabras clave, metadatos editados; `core/userdata/`) vuelve al añadir de nuevo las carpetas. Las colecciones, no: solo están en la base de datos.
- **Acceso a la base de datos**: la interfaz nunca la toca en el hilo principal. Consultas con `db.execute_async` (`core/database/db_manager.py`); trabajos largos con `JobManager` (`core/workers/job_manager.py`), que lanza y encadena `JobCoordinator` (`controllers/job_coordinator.py`). Qué corre en cada hilo: [ARQUITECTURA.md](ARQUITECTURA.md).
- Crear, abrir y cerrar, paso a paso: [FLUJOS.md](FLUJOS.md) §2 y §10.

## 2. El módulo (`controllers/app_modules/catalog_module.py`)

| Qué declara | Valor |
|---|---|
| Vistas (`views`) | Cuadrícula (la inicial), vista individual y mapa |
| Mapa | Solo ver y seleccionar (con la tira de fotos); no se ubican fotos aquí |
| Tipos del filtro (`filter_media_types`) | Foto, vídeo, audio y track |
| Columnas de partida de «Metadatos» (`filter_metadata_fields`) | Tipo de archivo, fecha de captura y palabra clave |
| Campos de orden (`sort_fields`) | Los seis comunes (`COMMON_SORT_FIELDS`) |
| Orden de partida (`default_order`) | Nombre (con tipos mezclados, la hora de captura dejaría al final lo que no la tiene) |

- `refresh` rellena la barra en segundo plano: los contadores de las filas (`count_grid_items`), el árbol de carpetas (`fetch_folder_tree`) y el de colecciones (`fetch_collection_tree`).
- Crea y conecta `CollectionActions` (`controllers/collection_actions.py`): la barra, el menú de la cuadrícula y la base de datos.
- `save_state` / `restore_state`: lo desplegado y la fila elegida, por catálogo.
- **Lo que sigue en el controlador principal** (`main_window_controller.py`, con `controllers/folder_actions.py`): las operaciones con el catálogo entero que se piden desde la barra (añadir, sincronizar o mostrar una carpeta, quitar ausentes, vaciar la selección rápida).

## 3. Barra izquierda (`ui_helpers/sidebars/catalog_sidebar.py`)

Tres secciones plegables; cada fila lleva un `GridSource` (qué mostrar) y su recuento. La barra no sabe nada de SQL. Detalle: [FLUJOS.md](FLUJOS.md) §9.

| Sección | Filas | Notas |
|---|---|---|
| «Catálogo» | «Todos los archivos», «Selección rápida» y «Sin clasificar» | «Sin clasificar» solo se ve si hay algo sin biblioteca |
| «Carpetas» | Una raíz por ubicación y su árbol, con recuentos: replica las carpetas del disco tal como estaban al sincronizar, también las vacías o sin nada que se catalogue, con 0 (`CAT 5`, tabla `folders`) | Botón «+»: añadir carpeta. Menú: «Sincronizar carpeta», «Mostrar en el Explorador», «Crear nueva carpeta...» (`CAT 4.4a`), «Cambiar nombre...» (`CAT 4.3`), «Quitar del catálogo...» y «Quitar archivos ausentes del catálogo...»; qué se puede en cada estado, en el §5. La opción «Mostrar los elementos de las subcarpetas» (Opciones > Catálogo) decide qué se ve al elegir una |
| «Colecciones» | Las del sistema (Clasificación, Etiqueta, Marcadas, Rechazadas) y las del usuario | Botón «+» y menú: crear conjunto, colección o colección inteligente; renombrar; borrar; soltar tarjetas sobre una colección |

## 4. Carpetas, ubicaciones y bibliotecas

**Añadir una carpeta** (sirve también para reescanear; [FLUJOS.md](FLUJOS.md) §3):

1. Se elige la carpeta y se responde a **«¿Qué contiene esta carpeta?»** (`FolderContentDialog`): «Detectar automáticamente» o una biblioteca.
2. `storage_locations.register_folder`: la reutiliza si está dentro de una ubicación existente, crea una nueva si no, y **rechaza** la que contiene ubicaciones existentes (`OverlappingLocationError`) y la del propio catálogo.
3. `folder_scanner.py` la recorre (`scan_filter.py`, `media_detector.py`) y `folder_importer.py` inserta por lotes; lo que no encaja con el contenido declarado de su carpeta se ignora.
4. Lo que ya no está se marca **ausente** (solo si el recorrido fue completo y fiable).
5. Después se encadenan, en segundo plano: leer los metadatos, generar las miniaturas y escribir lo pendiente en los archivos.

Una carpeta cada vez. Añadir y sincronizar no empiezan mientras se elimina, se mueven archivos o se cambia una carátula (AUD 2.5: el recorrido daría de alta como nuevos los archivos que se mueven); al revés, tampoco. Con la lectura de metadatos y las miniaturas en marcha, sí.

**Bibliotecas** (`core/catalog/libraries.py`): qué módulo gestiona cada archivo (`media_items.library`), aparte de su tipo técnico (`media_type`). Se decide por carpeta, no archivo a archivo:

| La carpeta contiene | Se cataloga | Biblioteca |
|---|---|---|
| Detectar automáticamente | Todo lo soportado | Por tipo; el vídeo, por su nombre y, después, por sus metadatos; lo dudoso queda «Sin clasificar» |
| Imágenes | Fotos y vídeos | `image` |
| Vídeos | Solo vídeos | `video` |
| Música | Solo audio | `audio` |
| Libros | Solo ebooks | `ebook` |
| Tracks GPS | Solo GPX | `tracks` |

La biblioteca se corrige a mano con el submenú «Biblioteca» de la cuadrícula (queda fijada: ni el escáner ni la detección la cambian). Los nombres para el usuario salen siempre de `LIBRARY_NAMES`.

## 5. El árbol de «Carpetas»: estados, ausentes y desconectados

Resumen del 20/11/2026 (`CAT 5`, `CAT 6.1`, `CAT 6.2` y `CAT 4.4c`), para tener en un sitio cómo se comporta. Paso a paso, en [FLUJOS.md](FLUJOS.md) §9; las órdenes, en el §8 de este documento.

**Qué muestra**

- **Una raíz por ubicación** (cada carpeta añadida con «Añadir carpeta» o con «+») y, debajo, sus subcarpetas, en orden natural y sin distinguir acentos.
- **Las carpetas salen de dos sitios**: las de los archivos del catálogo y las apuntadas en la tabla `folders` al sincronizar (también las vacías o con solo archivos que no se catalogan, con 0; `catalog_folders.py`). El árbol replica el disco **tal como estaba al sincronizar**; no lo lee entero en cada momento (sí mira qué carpetas faltan: abajo).
- **Recuentos**: con las subcarpetas (o solo lo de la carpeta, con «Mostrar los elementos de las subcarpetas» desactivada) y de todo lo que hay en el catálogo, también lo ausente o de discos desconectados (como Lightroom).
- **En los módulos** (Imagen, Vídeo, Música, Tracks): solo las carpetas con algo de su biblioteca, sin las vacías; es para navegar (el menú, solo «Mostrar en el Explorador»). Las marcas de abajo, igual.

**Estados de una fila**

| Estado | Cómo se ve | Cuándo se sabe |
|---|---|---|
| Normal | Icono de carpeta (de disco en la raíz); desplegada, en el color de acento | — |
| Vacía, pero en el disco | Normal, con 0 | Al sincronizar |
| **Ubicación desconectada** | Atenuada, con el círculo gris (disco tachado) en lugar del disco y «(desconectada)» en el emergente; sus carpetas, atenuadas | La comprobación de cada 5 s, siempre (`CAT 6.1`; `availability.check_availability`) |
| **Carpeta que falta** (borrada, renombrada o movida fuera, con el disco conectado) | Atenuada, con el círculo naranja en lugar de su icono y «No se encuentra en el disco (…)» en el emergente; las de dentro, solo atenuadas | Cada vez que se lee el árbol (`folder_tree.find_missing_folders`): tras un cambio, al volver a la ventana y cuando la comprobación de cada 5 s marca sus archivos (`CAT 6.2a`) |

Los círculos son el aviso de las tarjetas (`card_glyphs.availability_icon`). Precauciones para no marcar de más: solo cuenta como que falta lo que el sistema dice que no existe, y con la raíz de la ubicación vacía (un disco desmontado) no se marca nada.

**Estados de un archivo (su tarjeta)**

| Estado | Aviso | Se marca | Vuelve |
|---|---|---|---|
| Disponible | — | — | — |
| **Ausente** (`is_missing`) | Círculo naranja con «!» y velo | Al sincronizar (con un recorrido completo); las tarjetas visibles, cada 5 s y al volver a la ventana; todos los de una carpeta que falta (`CAT 6.2b`, con la ventana activa); un trabajo que no lo encuentra | Al verlo, si está igual (si cambió, se relee), o al sincronizar |
| **Sin conexión** | Círculo gris y velo | Su ubicación se desconecta (no se marcan ausentes) | Al conectar el disco |

Un ausente conserva sus datos (valoración, colecciones...) hasta que se quita del catálogo.

**Menú de una carpeta (Catálogo)**

| Opción | Normal | Raíz de la ubicación | Desconectada | Falta |
|---|---|---|---|---|
| Localizar... (arriba, solo donde se puede) | — | — | ✓ (solo la raíz) | — (`CAT 6.4`) |
| Sincronizar carpeta | ✓ | ✓ | — | — |
| Mostrar en el Explorador | ✓ | ✓ | — | — |
| Crear nueva carpeta... | ✓ | ✓ | — | — |
| Cambiar nombre... | ✓ | — | — | — |
| Quitar del catálogo... | ✓ | ✓ (quita la ubicación) | ✓ | ✓ |
| Quitar archivos ausentes del catálogo... | ✓ | ✓ | — | ✓ |

- **Localizar...** (`CAT 6.3`): en una ubicación desconectada (un disco que vuelve con otra letra, la raíz movida o renombrada), le dice al catálogo dónde está ahora. Se elige la carpeta; se mira si vale (sin solapes) y cuántos de sus archivos están (hasta 1 000 repartidos; si ninguno, no se deja); se pregunta y se cambian la ruta de la raíz y el nombre (el de la carpeta nueva). Todo conserva su `id` y sus datos; en el disco no se toca nada y no se sincroniza.
- **Sincronizar**: entra lo nuevo, lo que ya no está pasa a ausente y las carpetas apuntadas se ponen al día (las que ya no existen salen); el resumen ofrece quitar los ausentes.
- **Quitar del catálogo...**: la carpeta y todo lo de dentro (presente o ausente), sin tocar los archivos; las carpetas que se quedan vacías en el disco se borran también del disco, con su aviso (`CAT 3`). Es la forma de borrar una carpeta vacía.
- **Quitar archivos ausentes del catálogo...**: los ausentes de la carpeta y sus subcarpetas y, además, las carpetas apuntadas que ya no existen en el disco (`CAT 6.2c`); la pregunta y el mensaje final las nombran. Las vacías que siguen en el disco se quedan.
- **Soltar tarjetas** sobre una carpeta: moverlas (`CAT 4.4b`); no en una desconectada ni en una que falta.
- **Arrastrar una carpeta** sobre otra de su ubicación (o sobre la fila de la ubicación): moverla, con su confirmación (`CAT 4.4c`). No la raíz, ni a ella misma ni a una de dentro, ni a la que ya tiene encima, ni a una desconectada o que falta; solo a una con su mismo «¿Qué contiene esta carpeta?» y sin otra con su nombre. La raíz de una ubicación, una desconectada o una que falta se arrastran igual, con el cursor de prohibido (si no, pulsar y mover el ratón iba eligiendo las filas de debajo). Mientras se arrastra algo (también tarjetas), la barra se desplaza cerca del borde y una carpeta plegada se despliega al pararse encima.
- Con una desconectada o una que falta, el menú lleva una nota en gris que lo explica.

**Cuándo se lee el árbol**: al terminar de cargar la cuadrícula, tras los cambios del usuario (400 ms después), al volver a la ventana, al conectarse o desconectarse un disco y cuando la comprobación de cada 5 s marca los archivos de una carpeta que falta. Leerlo mira el disco (unas 900 carpetas en unos 6 ms en un disco local; sin probar en una unidad de red).

**Lo que aún no hay**: «Localizar…» una carpeta que falta (`CAT 6.4`, en espera); mover varias carpetas a la vez o a otra ubicación; reconocer un disco que vuelve con otra letra; quitar en lote las carpetas vacías que siguen en el disco (posible «Eliminar carpetas vacías…», sin decidir); los archivos nuevos solo entran al sincronizar.

## 6. Colecciones

- **Del sistema** (`system_collections.py`): inteligentes fijas (Clasificación 1 a 5, Etiqueta por color, Marcadas, Rechazadas).
- **Del usuario** (`user_collections.py`; tablas `collections` y `collection_items`): **conjuntos** (carpetas de colecciones), **estáticas** (los archivos que se le añaden: arrastrando, o con el menú de la cuadrícula) e **inteligentes** (unas reglas).
- **Inteligentes**: reglas en JSON con versión (`collections.rules_json`, versión 2, con grupos de un nivel); los campos, en `smart_fields.py`; el SQL, en `smart_rules.py`. El editor (`SmartCollectionDialog`) cuenta en vivo cuántos archivos cumplen. Unas reglas ilegibles no rompen la barra.
- **El mismo motor** sirve a la barra de filtros de todos los módulos y a las secciones «Fechas» y «Sin clasificar»: un solo sitio traduce origen y filtro a SQL (`media_queries.source_condition`).

## 7. Centro, inspector y filtros

Son los comunes a todos los módulos:

- **Cuadrícula y vista individual**: [FLUJOS.md](FLUJOS.md) §6 y §11. Con tipos mezclados, cada tarjeta se dibuja según el suyo (foto, vídeo con su duración, canción, track con su recorrido).
- **Mapa**: lo del origen elegido, como marcadores y líneas; solo ver y seleccionar ([MOD_TRACKS.md](MOD_TRACKS.md), [FLUJOS.md](FLUJOS.md) §16).
- **Inspector**: las secciones según la biblioteca de lo seleccionado ([FLUJOS.md](FLUJOS.md) §12); las palabras clave y la clasificación se editan aquí con cualquier tipo de archivo.
- **Barra de filtros** y **barra inferior** (clasificar la selección, vistas, orden, tamaño de las tarjetas): [FLUJOS.md](FLUJOS.md) §14 y §15.

## 8. Quitar y eliminar

| Orden | Qué hace | Dónde |
|---|---|---|
| «Crear nueva carpeta…» | Crea una carpeta dentro de otra (o de la raíz de una ubicación), en el disco y en el catálogo; con «Incluir los N archivos seleccionados» (marcada si hay algo elegido), mueve a ella lo elegido; sin ella, vacía, con 0 en el árbol (`CAT 4.4a` y `CAT 5`, como Lightroom) | `core/file_ops/moves.py`, `controllers/file_actions.py`, `ui_helpers/dialogs/new_folder_dialog.py` |
| Mover arrastrando a una carpeta | Soltar tarjetas sobre una carpeta (o ubicación) conectada de «Carpetas»: con su confirmación, se mueven también en el disco (con su `.xmp` y su `.arca.json`) y conservan todo lo suyo; no a una carpeta declarada de otra biblioteca; las carpetas de origen que se quedan vacías, eliminadas (`CAT 4.4b`) | `core/file_ops/moves.py`, `controllers/file_actions.py` |
| Mover una carpeta arrastrándola | Soltar una carpeta sobre otra de su ubicación (o sobre la ubicación): con su confirmación, se mueve también en el disco con todo lo de dentro, que conserva todo lo suyo; solo a una carpeta con su mismo «¿Qué contiene esta carpeta?»; nunca se fusionan (`CAT 4.4c`) | `core/file_ops/moves.py` (`plan_folder_move`), `ui_helpers/sidebars/folder_drag.py`, `controllers/file_actions.py` |
| «Cambiar nombre…» de una carpeta | Cambia su nombre en el disco y, en el catálogo, la ruta de todo lo de dentro (que conserva todo lo suyo); las barras de los módulos siguen con lo desplegado y lo elegido. No en la raíz de una ubicación (`CAT 4.3`) | `core/file_ops/moves.py`, `controllers/file_actions.py` |
| «Cambiar nombre…» (F2) | Cambia el nombre de un archivo en el disco (con su `.xmp` y su entrada del `.arca.json`) y en el catálogo, que conserva todo lo suyo; la extensión no cambia (`CAT 4.2`) | `core/file_ops/moves.py`, `controllers/file_actions.py` |
| «Eliminar del catálogo» | Quita los archivos del catálogo; siguen en su carpeta y vuelven al sincronizar | `media_removal.py` |
| «Eliminar del disco» | Además, los envía a la Papelera (con el sidecar de un RAW). Los ausentes, los de una ubicación desconectada y los de una unidad de red solo se quitan del catálogo. La carpeta que se queda vacía se queda, con 0 en el árbol (`CAT 5`, como Lightroom; para borrarla, «Quitar del catálogo…») | `media_removal.py`, `empty_folders.py`; la papelera se le pasa como función desde la interfaz |
| «Quitar del catálogo…» (carpeta o ubicación) | Quita esa carpeta entera, también desconectada; los archivos del disco no se tocan. Las carpetas que ya no tienen archivos en el disco se eliminan también del disco, con su aviso (`CAT 3.2`, como Lightroom) | `folder_removal.py`, `empty_folders.py` |
| «Quitar archivos ausentes del catálogo» | Borra del catálogo los ausentes de una carpeta y las carpetas apuntadas que ya no existen en el disco (`CAT 6.2c`) | `missing_items.py` |
| «Localizar...» (ubicación desconectada) | Cambia en el catálogo la ruta de su raíz y su nombre; nada en el disco (`CAT 6.3`) | `relocation.py`, `controllers/locate_actions.py` |

Paso a paso y la ventana (`RemoveDialog`): [FLUJOS.md](FLUJOS.md) §13.

## 9. Dónde está cada cosa

| Qué | Archivos |
|---|---|
| Crear, abrir, esquema | `core/catalog/catalog_builder.py`, `catalog_opener.py`, `catalog_schema.py` |
| Carpetas y escaneo | `storage_locations.py`, `folder_scanner.py`, `scan_filter.py`, `media_detector.py`, `folder_importer.py`, `folder_tree.py` |
| Bibliotecas | `libraries.py`, `media_types.py` |
| Disponibilidad | `availability.py`, `missing_items.py`; «Localizar...», `relocation.py` |
| Colecciones y reglas | `system_collections.py`, `user_collections.py`, `smart_fields.py`, `smart_rules.py` |
| Qué muestra la cuadrícula | `grid_source.py`, `media_queries.py`, `grid_orders.py`, `grid_filter.py` |
| Quitar y eliminar | `media_removal.py`, `folder_removal.py`, `empty_folders.py` (carpetas vacías, `CAT 3`) |
| Carpetas del catálogo | `catalog_folders.py` (tabla `folders`, `CAT 5`); el árbol, `folder_tree.py` |
| Módulo y barra | `controllers/app_modules/catalog_module.py`, `ui_helpers/sidebars/catalog_sidebar.py`, `controllers/collection_actions.py`, `controllers/folder_actions.py`, `controllers/locate_actions.py` |
| Base de datos y trabajos | `core/database/db_manager.py`, `core/workers/job_manager.py` |

Todos los de la primera columna sin ruta están en `core/catalog/`. El mapa completo, en [ARQUITECTURA.md](ARQUITECTURA.md).

## 10. Lo verificado y lo que no

De [ESTADO.md](ESTADO.md):

- **Verificado por el autor en Windows**: crear y abrir; añadir y sincronizar carpetas; ubicaciones sin solapes; ausentes y desconectadas; quitar ausentes; «Quitar del catálogo…»; las bibliotecas y la clasificación de los vídeos; la barra con sus tres secciones y su estado guardado; las colecciones, también las inteligentes con grupos; eliminar del catálogo y del disco; renombrar y mover archivos y carpetas en el mismo disco, crear carpetas y el árbol que replica el disco (`CAT 4` y `CAT 5`); los casos difíciles (un archivo abierto en otro programa, una carpeta abierta en el Explorador, un RAW con su `.xmp`, nombres con acentos o solo cambios de mayúsculas, una carpeta borrada fuera).
- **Sin probar**: cuadrícula con decenas de miles de tarjetas visibles a la vez; la detección de unidades de red en Windows y la papelera real; macOS y Linux.
- **Comprobaciones sueltas** anotadas: archivos de una unidad de red; abrir el editor de colecciones inteligentes con doble clic y reglas con cada tipo de valor; la detección de archivos que desaparecen o vuelven con el catálogo abierto.

---

# Parte II — Planificación

Lo que falta, con los códigos de [PENDIENTE.md](PENDIENTE.md) (ahí está la lista vigente).

### Fases del módulo

| Fase | Qué | Notas |
|---|---|---|
| `CAT 1.1` | Añadir archivos sueltos | Hoy solo carpetas completas; `action_add_files` está sin conectar. Lo necesita también un track nuevo creado en Tracks |
| `CAT 1.2` | Fusión de ubicaciones solapadas | Hoy se rechazan |
| `CAT 2` | Hashes: duplicados, comprobación de integridad y reasociar un archivo renombrado fuera | Columnas `hash_partial`, `hash_full`, `hash_verified_at`; pasos por definir |
| `CAT 4` | Operaciones con archivos: renombrar un archivo o una carpeta, nueva carpeta, mover (en el mismo disco y entre discos) y renombrado múltiple, con el catálogo al día y un registro de operaciones | Acordado el 19/11/2026 (cambia la regla de los originales). Hechos del `4.1` al `4.4c` (el `4.4c`, mover una carpeta arrastrándola, hecho y verificado el 20/11/2026); quedan el `4.5` y el `4.6` |
| `CAT 6` | Carpetas que faltan y «Localizar…»: el árbol, al día con los discos (`6.1`, hecho el 20/11/2026), marcar la carpeta que falta y la ubicación desconectada (`6.2a`, hecho el 20/11/2026) y sus archivos, ausentes (`6.2b`), y «Quitar archivos ausentes» con las carpetas que ya no existen (`6.2c`), y localizar una ubicación (`6.3`), hechos y verificados el 20/11/2026; localizar una carpeta (`6.4`), en espera (decidido por el autor) | Acordado el 20/11/2026. «Localizar…» solo cambia el catálogo. Detalle en [PENDIENTE.md](PENDIENTE.md) |
| `CAT 7` | El catálogo en Opciones: un resumen del catálogo abierto (`7.1`, los datos; `7.2`, la página) y, más adelante, su mantenimiento | Acordado el 30/11/2026; el plan, abajo. Antes, `GEN 23` (la ventana de Opciones, preparada para crecer), hecha y verificada. Hechos el `7.1` y el `7.2` (01/12/2026); lo siguiente, el mantenimiento (`7.3` y siguientes), por definir |

### Plan de `CAT 7`: el resumen del catálogo en Opciones (acordado el 30/11/2026)

**Para qué** (el autor): de un vistazo, saber dónde está el catálogo, lo que hay y lo que ocupa; más adelante, en la misma página, los botones de mantenimiento y de copias de seguridad. Las decisiones, en [DECISIONES.md](DECISIONES.md) (30/11/2026).

**Cómo se verá**: la variante C, elegida por el autor el 01/12/2026 entre tres en capturas de la ventana real con los datos de su catálogo (A, la de abajo con «Archivos ausentes» en su fila; C, compacta; B, con apartados, que no cabía en 720 × 520), con un cambio suyo: el espacio del catálogo, con su desglose en dos filas. Lo de la derecha de las bibliotecas y del total, en gris. Los grises, elegidos después en capturas (01/12/2026, al ver la página hecha): el nombre de cada fila en gris, como las etiquetas del inspector, y las cifras en blanco; en blanco también, sin negrita, la cabecera de la tabla (Biblioteca, Archivos, Tamaño), «Total» y «Espacio del catálogo»; la base de datos y las miniaturas, enteras en gris:

```
Catálogo abierto                              [Mostrar en el Explorador]
C:\Users\…\Catálogo 5 PRUEBA

Creado            18/11/2026
Ubicaciones       8 (todas conectadas)

Biblioteca          Archivos     Tamaño
Imágenes              10.397    39,5 GB   10.352 fotos · 45 vídeos · 2 ausentes
Vídeos                     6     4,2 GB
Música                 4.876    30,6 GB
Tracks GPS                20     3,4 MB
Sin clasificar             6     592 MB
Total                 15.305    74,8 GB   2 ausentes

Espacio del catálogo            13,6 GB
Base de datos                   12,3 MB
Miniaturas                      13,6 GB
──────────────────────────────────────────────
☑ Mostrar los elementos de las subcarpetas (la opción de hoy, con su ayuda)
```

Los nombres de las bibliotecas, de `LIBRARY_NAMES` (la regla de `CLAUDE.md`; el boceto del 30/11 ponía los de los módulos), en el orden de `MODULES`; «Libros», que aún no tiene módulo, y «Sin clasificar», solo si tienen algo. Sin ausentes, no se dice nada. Mientras se calcula, «Calculando…» en gris (al llegar los datos, la opción baja; aceptado por el autor).

**Lo acordado**: «Catálogo abierto» sale de «General» y pasa aquí, con un botón «Mostrar en el Explorador»; «Creado», la fecha de la primera ubicación añadida (no se guarda la de creación; está en la base de datos y sobrevive a las copias); las bibliotecas de los módulos, siempre y aunque tengan 0, y «Sin clasificar», solo si tiene algo; «Tamaño», lo que ocupan los originales, y aparte, «Espacio del catálogo», lo que ocupa su carpeta; palabras clave y colecciones, quizá más adelante.

**Lo medido** (30/11/2026, en solo lectura, catálogo de prueba del autor: 15 305 archivos, 8 ubicaciones): las consultas, 10 ms; recorrer `cache/` y `media_assets/` (61 000 miniaturas, 13,6 GB) con `os.scandir`, 0,05 s (en caliente; recién encendido el equipo, algo más). `catalogo.db`, 12 MB. Hoy solo hay miniaturas en `cache/photo` (12,4 GB) y `cache/audio` (1,2 GB).

**`CAT 7.1` — Los datos, sin interfaz.** Un módulo nuevo en `core/catalog/` (p. ej. `catalog_summary.py`; sin Qt), con autoprueba sobre un catálogo de prueba en una carpeta temporal:

- `fetch_catalog_summary(conn) -> CatalogSummary` (la conexión primero, sin `commit`; para `execute_async`): una sola consulta `GROUP BY library, media_type` sobre `media_items` (archivos y `SUM(file_size)`; `library IS NULL` es «Sin clasificar»; Imagen, con fotos y vídeos aparte), los ausentes (`SUM(is_missing)`) y, de `storage_locations`, cuántas hay, cuántas desconectadas (`is_online = 0`) y la primera fecha (`MIN(created_at)`, en UTC: `CURRENT_TIMESTAMP`; se pasa a la hora local al mostrarla). Sin ubicaciones, sin fecha. Los ausentes cuentan en los totales, puesto que siguen en el catálogo, y se dicen aparte (decidido por el autor el 01/12/2026).
- `catalog_disk_usage(catalog_dir) -> CatalogDiskUsage`: la base de datos (`catalogo.db` y, si están, `-wal` y `-shm`), las miniaturas por tipo (`cache/<tipo>`) y `media_assets`; con `os.scandir`, sin seguir enlaces; lo que no se pueda leer, se salta (sin fallar). El orden y los nombres de las bibliotecas, en la página (de `MODULES` y `LIBRARY_NAMES`), no aquí.
- Hay un recuento parecido por carpeta (`libraries.count_by_library`), pero sin tamaños ni ausentes: se escribe la consulta propia.
- **Hecho el 01/12/2026**: `core/catalog/catalog_summary.py` 1.0.0. `CatalogSummary`: `libraries` ({biblioteca, o None para «Sin clasificar»: `LibraryTotals`}, solo las que tienen algo; la página usa `libraries.get(Library.X, LibraryTotals())` para las que tienen 0), `total`, `locations`, `offline_locations` y `created_at` (UTC, con su zona: `.astimezone()` para la local). `LibraryTotals`: `files`, `size`, `missing` y `media_types` ({«photo»: 10 352, «video»: 45}). `CatalogDiskUsage`: `database`, `thumbnails` (por carpeta de `cache/`, también las vacías), `assets`, `other` (`export/` y lo suelto), `unreadable`, y `thumbnails_total` y `total` (la carpeta entera). Los archivos de una ubicación desconectada no son ausentes (desconectarla no los marca). Con el catálogo de prueba del autor, en solo lectura: las cifras de arriba (el total, 74,8 GB: arriba se sumaban las cifras ya redondeadas); la consulta, 114 ms en frío; el recorrido, 0,27 s.

**`CAT 7.2` — La página «Catálogo»** (`ui_helpers/dialogs/catalog_settings_page.py`, con las piezas de `SettingsPage`), en dos pasos: `7.2a`, lo que tarda en un hilo aparte, en la base (**hecho el 01/12/2026**: `SettingsPage.run_in_background(tarea, al_terminar)`, con `_Relay`, que antes eran `_Relay` e `_in_background` de la página «Mapa»; refactorización), y `7.2b`, la página (**hecho el 01/12/2026**: `catalog_settings_page` 1.1.0, con `SettingsPage.safe_callback` para la respuesta de la consulta; `general_settings_page` 1.1.0, sin «Catálogo abierto»; en el controlador, `"db": self.db` en el `context`):

- Arriba, «Catálogo abierto» con su ruta (seleccionable) y el botón «Mostrar en el Explorador» (`ui_helpers/helpers/ui_file_manager.py`: `reveal_in_file_manager` y el nombre del explorador de cada sistema). Sale de «General» (`general_settings_page.py`).
- Debajo, el resumen (con `add_heading` si hacen falta apartados) y, al final, la opción de hoy («Mostrar los elementos de las subcarpetas»).
- Los datos: el controlador pasa el gestor de la base de datos en el `context` de la ventana (una línea en `_on_open_settings`; nada más en el controlador). La consulta, con `db.execute_async(fetch_catalog_summary, ...)`; el recorrido de la carpeta, con `self.run_in_background(...)` (`7.2a`). La respuesta de la consulta, con `self.safe_callback(...)` (un intermediario hijo de la página), para que no haga nada si la página ya no existe. El resumen se monta cuando han llegado las dos respuestas (un solo salto); si la consulta falla, «No se ha podido leer el contenido del catálogo.» y el espacio, igualmente. Se calcula al mostrar la página por primera vez, no al abrir Opciones, con «Calculando…» mientras tanto; si la ventana se cierra antes, la respuesta no hace nada.
- Los números con su separador de miles (`formatting.format_count`) y los tamaños con `formatting.format_size`, como en el resto de la aplicación; las fechas, dd/mm/aaaa.
- Sin catálogo abierto: «(ninguno)», sin botón ni resumen; solo la opción.
- Antes de entregar, capturas sin mostrar la ventana para que el autor elija el aspecto (alineación de las columnas, qué va en gris), y que todo quepa en 720 × 520 o se desplace (hechas el 01/12/2026: la variante C, arriba).

**Después** (`CAT 7.3` y siguientes, sin definir): copia de seguridad del catálogo (basta `catalogo.db`; SQLite la hace con el catálogo abierto, con su API de copia; las miniaturas se regeneran; la función ya existe, `catalog_backup.backup_catalog`, la de antes de migrar: AUD 2.4), compactar la base de datos (`VACUUM`), comprobar su integridad (`PRAGMA integrity_check`), limpiar las miniaturas huérfanas (`GEN 4.3`) y, si se quiere, las palabras clave y las colecciones en el resumen. Con «Última copia» haría falta guardar fechas en el catálogo (una migración con una tabla de datos del catálogo; entonces se guardaría también la de creación).

### Fases de otras categorías que afectan al Catálogo

| Fase | Qué |
|---|---|
| `GEN 3` | Datos del usuario, lo que falta: notas y colecciones en el archivo de carpeta (para que las colecciones sobrevivan a recrear el catálogo) |
| `GEN 5` | Empaquetado |
| `GEN 6` | La lista de errores de escaneo (`scan_errors`), las acciones de menú sin conectar y separar «Abrir catálogo» de «Nuevo catálogo» |
| `GEN 7` | Guardar el filtro activo como colección inteligente |
| `EBK 1` a `EBK 11` | Módulo Ebooks ([MOD_EBOOKS.md](MOD_EBOOKS.md)): la biblioteca `ebook` existe; no hay extractor ni módulo |
| `GEN 10` | Optimizaciones: un grupo de hilos propio para los trabajos, más índices |

### Mejoras menores

En la lista de CATÁLOGO de [PENDIENTE.md](PENDIENTE.md): mover colecciones entre conjuntos arrastrando; orden personalizado en las colecciones estáticas; exportar e importar colecciones; «Clasificación» del sistema con «≥»; duplicar una colección del sistema; campo «Colección» en las inteligentes; «Guardar la selección rápida como colección»; «Últimos archivos añadidos»; filtro «ocultar ausentes» y «Localizar…» un archivo ausente; cambiar el tipo de contenido de una carpeta ya catalogada (aparcado).

### Por decidir

Nada bloquea hoy. Al llegar a su paso: en `CAT 1.1`, dónde se registra un archivo suelto (¿una ubicación propia?); en `CAT 2`, cuándo se calculan los hashes (al importar o a petición) y qué se hace con un duplicado.
