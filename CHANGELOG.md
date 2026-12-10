# Arca Media — Registro de cambios

> Qué cambia en la aplicación de una versión a otra, contado para quien la usa: una línea por cambio, con su fecha, en cuatro grupos (Añadido, Cambiado, Corregido y Quitado). Se escribe cuando el autor ha comprobado el cambio en la aplicación, no al entregarlo. Lo que no se nota al usarla (una refactorización, la documentación) no va aquí.
> La versión es la de `config/app_version.py` (año.mes, desde la 26.12): la de arriba, «en curso», recoge lo del mes; cuando el autor cambia la versión, se cierra con su fecha y se abre la nueva.
> Cómo se hizo y cómo se probó cada cambio, en [docs/HISTORIAL.md](docs/HISTORIAL.md); en qué punto está el proyecto, en [docs/ESTADO.md](docs/ESTADO.md).

## 26.12 (en curso)

### Añadido

- En Vídeo, en la barra izquierda, la sección «Años», en lugar de «Fechas» (la fecha de un vídeo es la de su copia, no la de la película): el año de la película o la serie, por décadas («2020 – 2029») y, dentro, por años, con «Sin año» al final; cuenta títulos, como «Tipos» (10/12/2026).
- En Vídeo, en la barra izquierda: «Sin ficha», debajo de «Selección rápida», con los vídeos cuya película o serie no se ha identificado en internet ni se ha editado a mano, y la sección «Tipos», con las películas, las series, los documentales y demás (cuenta títulos; al pasar el ratón, también los archivos: «10 títulos · 12 archivos»). En la barra de filtros («Metadatos») y en las colecciones inteligentes, «Tiene ficha», dentro del grupo «Vídeo» (10/12/2026).
- En la barra de filtros («Metadatos») y en las colecciones inteligentes, dentro del grupo «Vídeo», el apartado «Pistas»: códec del audio, idioma del audio e idioma de los subtítulos. Un vídeo cuenta en cada uno de sus idiomas y códecs (con audio en español y en inglés, sale en los dos); una pista sin idioma sale como «Sin idioma definido» y un vídeo sin pistas de ese tipo, como «Ninguno». En Vídeo, «Metadatos» empieza también con «Idioma del audio» (09/12/2026).
- En la barra de filtros («Metadatos») y en las colecciones inteligentes, el grupo «Vídeo», para las películas, series y demás vídeos: tipo de vídeo, año, versión, resolución (4K, FHD, HD o SD), códec, contenedor, profundidad de color y HDR y, en las colecciones, también título, tasa de bits y duración. En Vídeo, «Metadatos» empieza con «Tipo de vídeo» y «Resolución», y «Texto» busca también por el título de la película o de la serie (09/12/2026).
- En el inspector, en la sección «Vídeo», la fila «Resolución»: el tamaño y, a la derecha, una insignia con su clase, 4K, FHD, HD o SD (al pasar el ratón, «Full HD (1080p)», «SD (definición estándar)»...); con varios vídeos, la de todos si son de la misma clase. La fila «Vídeo» ya no lleva el tamaño (09/12/2026).
- En Vídeo, el orden propio: «Título» (el de partida), «Año», «Duración» y «Resolución». Los episodios de una serie y las versiones de una película salen juntos y en su orden, también al invertir el orden (09/12/2026).
- En el inspector, la sección «Ficha», para las películas y series de la biblioteca Vídeos: el título, el tipo y el año de la película o de la serie y, en un episodio, cuál es («S01E01 · Pilot»); también la parte y la versión («4K HDR»). Con varios vídeos, lo que tienen en común; al cambiar el «Tipo de vídeo», se pone al día (09/12/2026).
- En el inspector, la sección «Vídeo», para las películas y series de la biblioteca Vídeos: el contenedor, el códec, el tamaño, los fotogramas, el color (los bits y si es HDR), la tasa de bits y la duración y, debajo, cada pista de audio y de subtítulos, con su idioma y su formato («Español · AC-3 5.1 · 640 kbps · 48 kHz», «Español · Forzados · SRT»); con varios vídeos, lo que tienen en común (09/12/2026).
- En Vídeo, la vista «Títulos» (el botón de la claqueta; es con la que se abre el módulo): una tarjeta por película o serie, con su título y, en la insignia, sus episodios o lo que dura; al pasar el ratón, el año, el tipo, sus versiones o partes y la duración. Doble clic o Intro entra en ella (los episodios, «S01E01 · Pilot»), y Esc vuelve; una película de un solo archivo se abre en la vista individual (08/12/2026).
- Las tarjetas de las películas y series de la biblioteca Vídeos muestran su título, con el episodio, la parte o la versión detrás («Lucky · S01E01», «El Padrino 1 · 4K HDR»), en lugar del nombre del archivo; si no cabe, nunca se corta el episodio. Al pasar el ratón, el título con el año y el nombre del archivo (08/12/2026).
- En el menú de las tarjetas (clic derecho), «Tipo de vídeo», para las películas, series y demás vídeos de la biblioteca Vídeos: Película, Serie, Documental, Evento deportivo u Otro (el actual, marcado). Se cambia también en muchos a la vez, y en un episodio cambia toda su serie (08/12/2026).
- Los vídeos tienen miniatura, en Imágenes y en Vídeos: un fotograma del propio vídeo (los verticales, de pie, y los HDR, con su color), que también se ve en grande en la vista individual. En Vídeos, hasta que la película tenga cartel. Hace falta `ffmpeg` en la carpeta `tools/ffmpeg`; sin él, cada vídeo avisa de cómo instalarlo (07/12/2026).
- Un catálogo solo se puede abrir en una instancia del programa a la vez: en otra, avisa «Este catálogo ya está abierto en otra instancia del programa.» (03/12/2026).
- Opciones > Catálogo: el resumen del catálogo abierto (cuándo se creó, sus ubicaciones, los archivos y lo que ocupan por biblioteca, los ausentes y lo que ocupa el propio catálogo) y el botón «Mostrar en el Explorador» (01/12/2026).

### Cambiado

- La caja de búsqueda del mapa (en la barra de filtros, con el mapa a la vista) es más estrecha, para que no quede pegada a «Ninguno», y dice «Buscar en el mapa»; su lista de búsquedas recientes se abre tan ancha como haga falta para leerlas enteras (10/12/2026).
- La vista «Mapa» y el módulo Tracks muestran el mapa al instante también la primera vez: se prepara en segundo plano al abrir la aplicación, con «Usar aceleración por GPU si está disponible» activada (09/12/2026).
- En Vídeo, en la vista «Títulos», la tarjeta de una película con varias versiones o partes lleva, a la derecha de la duración, cuántas tiene («2»); las series siguen con sus episodios (09/12/2026).
- Al entrar en un álbum de la vista «Álbumes», queda seleccionada la primera canción que se ve (antes, la primera pista, aunque el orden fuera otro) (08/12/2026).
- Los avisos de las carátulas y el texto emergente de la duración (en la sección «Audio» del inspector) escriben el número de canciones con el punto de los miles, como el resto de la aplicación: «¿Asignar esta carátula a 1.204 canciones?», «Suma de las 1.204 canciones» (antes, «1204») (05/12/2026).
- Las miniaturas se generan más deprisa en los equipos con más de 8 núcleos (en uno de 16, casi el doble de rápido) (04/12/2026).
- «Cancelar» en «Leyendo metadatos» responde al momento (antes esperaba a que terminara el grupo de archivos que se estaba leyendo y, si un archivo bloqueaba la lectura, hasta 2 minutos) (04/12/2026).
- «Añadir carpeta» y «Sincronizar carpeta» esperan a que termine lo que se esté eliminando, moviendo o la carátula que se esté cambiando: avisan «Hay un trabajo en marcha…» (04/12/2026).
- Un catálogo en una unidad de red (un NAS o una carpeta compartida) ya no se crea ni se abre: avisa de que su base de datos se podría dañar (antes se abría, pero no funcionaba) (04/12/2026).
- Elegir en «Nuevo catálogo…» la carpeta del catálogo abierto ya no lo cierra y lo vuelve a abrir (lo que estuviera en marcha se cancelaba): solo avisa «Este catálogo ya está abierto.» (03/12/2026).
- «Catálogo abierto» pasa de Opciones > General a Opciones > Catálogo (01/12/2026).
- Todas las cifras ocupan lo mismo: las fechas y los números de las listas y las columnas quedan alineados (01/12/2026).

### Corregido

- En la cuadrícula, pulsar G (ya en la cuadrícula) u otra letra que no es un atajo ya no elige otra tarjeta: antes elegía la siguiente cuyo nombre empieza por esa letra y la cuadrícula se desplazaba hasta ella (10/12/2026).
- La barra lateral izquierda y el inspector ya no cambian de ancho al entrar en la vista «Mapa» o al cambiar de módulo con la zona central estrecha: la zona central tiene ahora un ancho mínimo, y la ventana no se puede estrechar por debajo de unos 1270 px (09/12/2026).
- Al pasar de la vista «Mapa» a «Cuadrícula», la barra lateral izquierda y el inspector ya no cambian de ancho un instante (09/12/2026).
- En el inspector, en la sección «Vídeo», la raya que separa los datos del vídeo de sus pistas deja debajo el mismo espacio que las de las demás secciones (antes, menos) (09/12/2026).
- Los vídeos del móvil recomprimidos, como «IMG_0389_HEVC.mp4», ya no van a la biblioteca Vídeos, sino a Imágenes, como los demás vídeos del móvil; los que ya estaban en el catálogo se corrigen con «Sincronizar carpeta». Y los que llevan en el nombre la fecha y la hora sin separador, como «20180819133641.mp4», ya no se quedan sin clasificar (06/12/2026).
- Si el archivo de ajustes (`settings.json`) se estropea, por ejemplo con un corte de luz justo al guardarlo, o se edita a mano con otra codificación, la aplicación ya no deja de arrancar ni vuelve a los ajustes de partida: usa la copia que guarda de la vez anterior (`settings.json.bak`) (06/12/2026).
- El mapa ya no se queda sin cargar las teselas de una capa cuyo servidor deja de contestar: a los 30 segundos se dan por fallidas y se pueden volver a pedir (06/12/2026).
- Al añadir o sincronizar una carpeta, los archivos temporales que deja ExifTool al escribir en una foto (`foto.jpg_exiftool_tmp`) ya no aparecen como fotos (03/12/2026).
- Si ExifTool falla justo al guardar en una foto o en su sidecar, el archivo ya no se queda con el nombre del temporal (y la foto, como ausente): recupera su nombre (03/12/2026).
- Un error inesperado con una canción o una foto ya no impide guardar los cambios en los demás archivos: ese archivo se queda pendiente, con su aviso (03/12/2026).
- «Cambiar nombre» y mover archivos o carpetas ya no fallan si otro programa (el antivirus, el indexador de Windows) está leyendo el archivo en ese momento (03/12/2026).

## 26.11.001 — primera versión de uso interno (hasta el 30/11/2026)

Lo que ya hacía la aplicación, a grandes rasgos:

- **Catálogo**: crear y abrir catálogos; añadir y sincronizar carpetas, diciendo qué contienen (imágenes, vídeos, música, libros o tracks); el árbol de carpetas como en el disco, también las vacías; los archivos ausentes y los discos desconectados, marcados; «Localizar…» una ubicación que ha cambiado de sitio; renombrar y mover archivos y carpetas (también arrastrando), crear carpetas y eliminar (del catálogo o a la Papelera).
- **Metadatos**: los de las fotos, los RAW y los vídeos, con ExifTool (comparados con Lightroom); las etiquetas de la música; la distancia, el desnivel y la duración de los tracks GPX.
- **Miniaturas**: de fotos, RAW, PSD y carátulas, en segundo plano.
- **Clasificar**: valoración, marca, etiqueta de color y selección rápida, desde la tarjeta, la barra inferior o el teclado; guardado también en los propios archivos (en el XMP, compatible con Lightroom, o en el `.arca.json` de la carpeta).
- **Palabras clave**: leídas de los archivos, con su árbol; se asignan y se gestionan en el inspector y se guardan en los archivos.
- **Colecciones**: las del sistema, las estáticas y las inteligentes, con grupos de reglas.
- **Barra de filtros**: «Texto», «Atributos», «Metadatos» (columnas en cascada) y ajustes personalizados.
- **Inspector**: la selección, los metadatos (con el título, el pie, el creador, el copyright, la ubicación y el GPS editables), las palabras clave y, según lo elegido, el audio, la carátula o el track; las secciones se pliegan, se ocultan y se ordenan.
- **Vistas**: la cuadrícula, la vista individual (con el 1:1) y el mapa (con la tira de fotos, ubicar fotos arrastrándolas y buscar un lugar).
- **Módulos**: Imagen (carpetas, fechas y palabras clave); Música (artistas, años, la vista de álbumes, editar las etiquetas en MP3, FLAC, Ogg, Opus y M4A, y cambiar, borrar, copiar y extraer las carátulas); Tracks (el mapa con el perfil de elevación); Vídeo (su biblioteca, todavía sin navegación propia).
- **Opciones**: General, Catálogo, Paneles (las secciones de cada barra, por módulo), Mapa, Imagen - Metadatos, Música y Tracks.
- **Aspecto**: tema oscuro propio y la fuente Inter, incluida en la aplicación.
