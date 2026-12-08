# Arca Media — Atajos de teclado y ratón

> Consulta rápida: qué hace cada tecla y dónde. Están agrupados por el **sitio donde actúan**, porque una misma tecla hace cosas distintas según dónde esté el teclado (Esc sale de la vista individual, cancela una caja del inspector o quita el tramo del perfil). Lo propio de un módulo va en «Notas». Al final, **todas las teclas por orden**, para ver si una está libre antes de usarla.
> Las teclas sueltas (G, P, 3...) funcionan sin Ctrl, Alt ni Mayús; las cifras, también las del teclado numérico. En macOS, Ctrl es ⌘ (lo cambia Qt; sin probar todavía).
> Al añadir o cambiar un atajo, su fila aquí (la tabla de [CLAUDE.md](../CLAUDE.md), «Al terminar cada paso»). Debajo de cada apartado, en qué archivo se define.
> Índice: [INDEX.md](INDEX.md).

## Toda la ventana

| Tecla | Qué hace | Notas |
|---|---|---|
| Ctrl+Q | Salir | Menú «Archivo» |
| Ctrl+Z | Deshacer el último cambio | Hoy, solo lo del mapa: ubicar, mover y quitar la ubicación (el resto, `GEN 1`). En una caja de texto, deshace lo escrito |
| Ctrl+F | Filtro «Texto»: lo enciende y pone el cursor en su caja | Barra de filtros |
| Ctrl+L | Enciende o apaga el filtro (a «Ninguno» y vuelta a lo último encendido) | Barra de filtros; también con la barra oculta |
| Ctrl+K | Lleva a la caja de «Palabras clave» del inspector | Lista para escribir otra palabra |
| Tab | Muestra u oculta las dos barras laterales a la vez | Escribiendo en una caja, pasa a la siguiente |
| F7 | Muestra u oculta la barra izquierda | Menú «Ver» |
| F8 | Muestra u oculta la barra derecha (el inspector) | Menú «Ver» |
| F9 | Muestra u oculta la tira de fotos bajo el mapa | Solo con el mapa a la vista |
| F10 | Muestra u oculta el perfil de elevación | Solo con el mapa, en Tracks |

Código: `ui/main_window.ui` (Ctrl+Q, F7, F8), `controllers/undo_history.py`, `controllers/filter_controller.py`, `ui_helpers/inspector/keyword_editor_section.py`, `controllers/sidebar_visibility.py`, `controllers/map_controller.py` (F9), `controllers/track_profile_controller.py` (F10).

## Clasificar lo seleccionado

En la cuadrícula, la vista individual, el mapa y su tira (como Lightroom).

| Tecla | Qué hace | Notas |
|---|---|---|
| 0 – 5 | Valoración (0 la quita) | |
| 6 · 7 · 8 · 9 | Etiqueta roja · amarilla · verde · azul; pulsarla otra vez la quita | La púrpura, desde el menú o la barra inferior |
| P | Marcar | |
| X | Rechazar | |
| U | Quitar la marca | |
| B | Selección rápida: mete lo seleccionado; si ya estaba todo, lo saca | |
| Supr (o Retroceso) | En una colección estática, quitar de la colección; en cualquier otro sitio, «Eliminar…» | Con su ventana: del catálogo o a la Papelera |
| F2 | «Cambiar nombre…» | Con un solo archivo seleccionado |

Código: `ui_helpers/helpers/grid_actions.py`.

## Cuadrícula

También la vista de álbumes de Música y la de «Títulos» de Vídeo.

| Tecla o ratón | Qué hace | Notas |
|---|---|---|
| Intro o doble clic | La vista individual de ese archivo | En Tracks, ese track en el mapa; en «Álbumes», entra en el álbum (sus canciones); en «Títulos», en la obra (sus archivos; con uno solo, su vista individual) |
| M | El mapa | Si el módulo lo tiene |
| G | La cuadrícula de todos los archivos (las canciones, los vídeos) | Desde «Álbumes» y «Títulos» |
| Esc | Vuelve a los álbumes, con ese álbum seleccionado (o a «Títulos», con esa obra) | En la cuadrícula de un álbum al que se entró desde «Álbumes» (o de una obra, desde «Títulos») |
| Flechas, Inicio, Fin, RePág, AvPág | Moverse por las tarjetas | |
| Mayús + flechas o clic | Ampliar la selección | |
| Ctrl + clic | Añadir o quitar de la selección | Sobre las estrellas o la marca, solo selecciona |
| Ctrl+A | Seleccionar todo lo que se ve | |
| Clic en una estrella | Esa valoración (si ya era esa, la quita) | En la tarjeta; con varias seleccionadas, a todas |
| Clic en el recuadro de la marca | Marcada ↔ sin marca | Mayús + clic: rechazada ↔ sin marca |
| Clic en el círculo de arriba a la derecha | Entra o sale de la selección rápida | |
| Clic en la chincheta | Ese archivo, en el mapa | En los módulos con mapa |
| Botón derecho | Menú de la tarjeta (colecciones, biblioteca, cambiar nombre, eliminar...) | |
| Arrastrar tarjetas | A una colección de la barra, añadirlas; a una carpeta del Catálogo, moverlas | Al mapa, desde su tira (abajo) |

Código: `controllers/center_view_controller.py`, `ui_helpers/widgets/media_grid_view.py`, `ui_helpers/delegates/thumbnails_delegate.py` (los clics en la tarjeta).

## Vista individual

| Tecla o ratón | Qué hace | Notas |
|---|---|---|
| G | La cuadrícula, con este archivo seleccionado y a la vista | |
| Esc | Vuelve a donde se estaba: la cuadrícula, el mapa, los álbumes o «Títulos» | |
| M | El mapa | Si el módulo lo tiene |
| ← o ↑ · → o ↓ | Anterior · siguiente | En el orden de la cuadrícula |
| Inicio · Fin | El primero · el último | |
| Rueda | Anterior (hacia delante) · siguiente (hacia atrás) | En la vista ajustada |
| Z | A 1:1 desde el centro, y vuelta | Solo si hay más detalle (la lupa) |
| Clic | A 1:1 con el punto pulsado bajo el ratón; otro clic, vuelta | |
| Ctrl + rueda | A 1:1 en el punto del ratón (hacia delante) y vuelta (hacia atrás) | |
| A 1:1: rueda · Mayús + rueda | Mover la foto en vertical · en horizontal | No cambia de foto |
| A 1:1: arrastrar | Mover la foto | |

Código: `controllers/center_view_controller.py`, `ui_helpers/widgets/single_view_zoom.py`.

## Mapa y su tira

El mapa no coge el teclado: las teclas van a la página (G, Intro, F9, F10 y las de clasificar).

| Tecla o ratón | Qué hace | Notas |
|---|---|---|
| G | La cuadrícula | |
| Intro | La vista individual del archivo actual | Esc vuelve al mapa |
| Doble clic en una foto (en el mapa o en la tira) | La vista individual | Esc vuelve al mapa |
| Doble clic en un grupo | Acercarse hasta que se separe | |
| Clic · Ctrl + clic | Seleccionar esa foto, ese grupo o ese track · añadir o quitar | Clic en el mapa vacío: nada seleccionado |
| Rueda · arrastrar | Acercarse o alejarse · desplazar el mapa | |
| Botón derecho | Menú de una foto, un grupo, un track o el mapa vacío | |
| Arrastrar fotos de la tira al mapa | Ubicarlas | Imagen; a partir de 50, pregunta. Ctrl+Z deshace |
| Arrastrar un marcador | Moverlo | Imagen. Ctrl+Z deshace |
| Esc | Quitar el tramo elegido en el perfil | Tracks |

**Buscar un lugar** (la caja de la barra de filtros, con el mapa a la vista): Intro o la lupa, buscar; Esc, el teclado vuelve al mapa; ↑ o ↓, abre las búsquedas recientes.

**Perfil de elevación** (Tracks): arrastrar, elegir un tramo (se resalta en el mapa); clic, quitarlo; botón derecho, cómo se pinta la pendiente.

Código: `controllers/map_controller.py`, `controllers/center_view_controller.py`, `resources/map/arca_map.js`, `ui_helpers/widgets/map_search_box.py`, `controllers/track_profile_controller.py`, `ui_helpers/widgets/elevation_profile.py`.

## Inspector

**Las cajas de «Metadatos» y «Audio»**:

| Tecla | Qué hace | Notas |
|---|---|---|
| Intro | Aplica y suelta la caja | |
| Esc | Vuelve al valor de antes | |
| Tab · Mayús+Tab | Aplica y pasa a la caja siguiente · anterior | |
| Mayús+Intro o Ctrl+Intro | Salto de línea | En las de varias líneas: el pie y el comentario |
| Un clic fuera del inspector con un cambio sin aplicar | Pregunta si se guarda | Se puede quitar en Opciones > Imagen - Metadatos |

**La caja «Género»**: ↓, Alt+↓ o F4 abren la lista. Con la lista abierta: Intro (o clic) elige y aplica; Tab elige y deja seguir escribiendo; Esc la cierra.

**La caja de «Palabras clave»**: Intro aplica; Esc deshace lo escrito; Tab aplica y pasa. Con las sugerencias abiertas: Intro elige la palabra y aplica; Tab la elige y se sigue escribiendo; Esc las cierra. Ctrl+K lleva a la caja desde cualquier sitio.

**Con el ratón**: en la «Lista de palabras clave», la flecha que sale junto al número lleva a sus fotos; sobre la carátula (Música), el botón derecho abre su menú y se puede soltar una imagen.

Código: `ui_helpers/inspector/editable_row.py`, `choice_value.py`, `keyword_editor_section.py`, `cover_section.py`; `ui_helpers/widgets/keyword_checklist.py`.

## Barras laterales

Los árboles no cogen el teclado: al elegir algo, el teclado sigue en las fotos.

| Ratón | Qué hace | Notas |
|---|---|---|
| Clic | Elegir lo que se ve en el centro | Al pulsar; arrastrar no va eligiendo |
| Doble clic en una colección inteligente | Editarla | |
| Botón derecho en una cabecera o en el hueco | Mostrar u ocultar secciones, «Restaurar por defecto» y «Ocultar barra» | |
| Arrastrar una cabecera | Cambiar la sección de sitio | |
| Soltar tarjetas en una colección · en una carpeta | Añadirlas · moverlas a esa carpeta | Mover, en el Catálogo |
| Arrastrar una carpeta a otra | Moverla | En el Catálogo |

Código: `ui_helpers/sidebars/catalog_sidebar.py`, `ui_helpers/widgets/sidebar_tree_view.py`, `ui_helpers/sidebars/folder_drag.py`, `controllers/sidebar_visibility.py`.

## Botones laterales del ratón

Al soltarlos, desde cualquier punto de la vista; no seleccionan nada.

| Botón | Qué hace |
|---|---|
| «Atrás» | En la vista individual, como Esc; en el mapa, la cuadrícula (como G); en la cuadrícula de un álbum o de una obra, los álbumes o «Títulos» |
| «Adelante» | En la cuadrícula y el mapa, la vista individual del archivo actual (como Intro); en Tracks, el mapa; en «Álbumes» y «Títulos», entra en el álbum o la obra |

Código: `controllers/center_view_controller.py` (los recibe de la cuadrícula, la tira y la vista web del mapa).

## Todas las teclas, por orden

Para ver si una tecla está libre (y dónde ya se usa).

| Tecla | Dónde |
|---|---|
| 0 – 5 | Clasificar: valoración |
| 6 – 9 | Clasificar: etiqueta de color |
| B | Clasificar: selección rápida |
| G | Vista individual, mapa, álbumes y «Títulos»: a la cuadrícula |
| M | Cuadrícula y vista individual: al mapa |
| P · U · X | Clasificar: marcar · quitar la marca · rechazar |
| Z | Vista individual: 1:1 |
| F2 | Clasificar: cambiar nombre |
| F4 | Inspector, caja «Género»: abre la lista |
| F7 · F8 | Barra izquierda · derecha |
| F9 · F10 | Tira de fotos · perfil de elevación (con el mapa) |
| Intro | Cuadrícula y mapa: a la vista individual (o entrar en el álbum o la obra); inspector: aplicar; buscar un lugar |
| Mayús+Intro · Ctrl+Intro | Inspector: salto de línea |
| Esc | Vista individual: volver; cuadrícula de un álbum o una obra: a los álbumes o a «Títulos»; mapa: quitar el tramo; inspector: deshacer o cerrar la lista; buscar un lugar: el teclado al mapa |
| Tab · Mayús+Tab | Las dos barras laterales; en una caja, la siguiente · la anterior |
| Supr · Retroceso | Clasificar: quitar de la colección o eliminar |
| ← ↑ → ↓ | Vista individual: anterior y siguiente; cuadrícula: moverse; caja «Género» y buscar un lugar (↓): abrir la lista |
| Alt+↓ | Inspector, caja «Género»: abre la lista |
| Inicio · Fin | Vista individual: el primero · el último; cuadrícula: moverse |
| RePág · AvPág | Cuadrícula: moverse |
| Ctrl+A | Cuadrícula: seleccionar todo |
| Ctrl+F | Filtro «Texto» |
| Ctrl+K | Caja de «Palabras clave» |
| Ctrl+L | Encender o apagar el filtro |
| Ctrl+Q | Salir |
| Ctrl+Z | Deshacer (hoy, el mapa) |
