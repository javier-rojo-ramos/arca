"""Vistas del centro en pantalla: página, botones de vista, deslizador y navegación.

Une piezas que no se conocen entre sí:
    - el 'ModuleHost', que sabe qué vistas ofrece el módulo activo y cuál tiene elegida
      ('active_views', 'active_view', señal 'view_changed', 'set_view');
    - los botones de vista de la barra inferior ('ViewButtons', 'widget_view_buttons');
    - la pila del centro ('stacked_widget_main': 'page_grid', 'page_single'...) y el
      deslizador del tamaño de las tarjetas, que solo se ve en la cuadrícula;
    - la cuadrícula, la vista individual y el mapa, que comparten modelo y selección.

Flujo: pulsar un botón -> 'ModuleHost.set_view' (lo recuerda por módulo y por catálogo)
-> 'view_changed' -> aquí: página, botones, deslizador y foco. Lo mismo al cambiar de
módulo o al abrir y cerrar un catálogo (el host emite 'view_changed').

Lo que hace cada vista al entrar y al salir lo decide su clase, no su nombre (AUD 5.4): cada
una dice en 'center_views.py' para qué sirve ('CenterView.role': recorrer, un archivo o el
mapa), qué página usa ('page') y si lleva el deslizador ('shows_slider'). Aquí solo se
nombran las vistas a las que llevan las teclas y los botones: G, la cuadrícula; M, el mapa;
Intro, la vista individual.

Teclado y ratón (sin Ctrl, Alt ni Mayús; decidido por el autor el 08/11 y el 13/11/2026):
    cuadrícula         doble clic o Intro -> vista individual del archivo pulsado / actual;
                       en un módulo sin ella pero con mapa (Tracks), ese archivo en el
                       mapa, como con la chincheta ('map_requested'; el autor, 19/11/2026)
                       M -> mapa (si el módulo lo ofrece)
    mapa y su tira     G -> cuadrícula. Intro, o doble clic en una foto -> vista
                       individual (el doble clic lo pide el controlador del mapa con
                       'open_single'). La tira se da con 'watch_map_widget'
    una vista que      (los álbumes de Música; las que tengan 'CenterView.grouping')
    agrupa             doble clic o Intro -> entra en el grupo: la cuadrícula con sus
                       archivos (un álbum: su fila de «Artistas», elegida en la barra;
                       el filtro se queda: MUS 5.3)
                       G -> cuadrícula (todos los archivos de lo que se ve)
    cuadrícula de un   Esc -> vuelve a la vista desde la que se entró, con ese grupo
    grupo              seleccionado (también «atrás» y el botón de esa vista). Solo si
                       se entró desde ella y se sigue viendo ese grupo
    vista individual   G -> cuadrícula, con el archivo visto seleccionado y visible
                       Esc -> la vista de la que se vino (el mapa, una vista que agrupa,
                       como los álbumes, o la cuadrícula)
                       M -> mapa (si el módulo lo ofrece)
                       ← ↑ anterior, → ↓ siguiente, Inicio el primero, Fin el último
                       (en el orden de la cuadrícula); también la rueda del ratón:
                       hacia delante la anterior, hacia atrás la siguiente (la cuenta
                       la vista: 'step_requested'; a 1:1 y con Ctrl la usa el zoom)
Botones laterales del ratón (decidido por el autor el 19/11/2026), al soltarlos:
    «atrás»            vista individual -> como Esc; mapa -> la cuadrícula, como G;
                       cuadrícula de un grupo -> la vista que agrupa, como Esc
    «adelante»         cuadrícula y mapa -> la vista individual del archivo actual, como
                       Intro (con «atrás» se sale y con «adelante» se vuelve a entrar);
                       en la cuadrícula de Tracks, el mapa con ese archivo, como Intro;
                       en una vista que agrupa, entra en el grupo actual
    Llegan desde cualquier punto de la vista: la cuadrícula y la tira no los usan y los
    dejan subir ('MediaGridView'), y la vista web del mapa los reenvía hacia su página
    ('web_backend._WebView'). La pulsación no selecciona nada.
Al elegir otra cosa en una barra (decidido por el autor el 12/11/2026, como Lightroom): el
teclado vuelve a la vista del centro (los árboles de las barras no lo cogen: 'NoFocus') y,
al terminar de cargar, en la cuadrícula queda seleccionada la PRIMERA foto que se ve (la
primera que cumple el filtro): el inspector la muestra y un atajo («3», «P»...) se le
aplica. Lo avisa el 'ModuleHost' ('source_chosen'): no al abrir el catálogo ni al cambiar
de módulo (entonces, el archivo que recuerda el módulo: ver abajo).
Al entrar en la vista individual queda seleccionado SOLO el archivo que se ve (decidido
por el autor el 08/11/2026): así la barra inferior, los atajos de clasificación y el
inspector actúan sobre él sin cambios.

Al recargar la lista, siempre queda un archivo actual si hay alguno (decidido por el autor
el 12/11/2026, como Lightroom), en la cuadrícula y en la vista individual:
    - recién elegido en una barra ('source_chosen') o al entrar en un grupo (una obra, un
      álbum): el primero que se ve;
    - el mismo origen (otro orden, otro filtro, archivos quitados, metadatos leídos...): en
      la cuadrícula, lo seleccionado que siga en la lista; si no queda nada, el archivo
      actual de antes, el que recuerda el módulo o, si tampoco están, el que ocupa su
      lugar (al borrar, el siguiente: la cuadrícula no salta al principio);
    - otro origen (al volver a un módulo, al abrir el catálogo): el que recuerda el módulo
      ('ModuleHost.active_current_media', guardado por catálogo), si está en la lista;
    - si no, el primero. Este primero «de reserva» no se apunta como el del módulo: al abrir
      el catálogo, Imagen recibe antes otra lista (todo el catálogo), y lo recordado tiene
      que seguir valiendo cuando llegue la suya.
Cada vez que cambia el archivo actual (el último pulsado, o el que se ve en la vista
individual), el módulo activo lo apunta ('ModuleHost.set_current_media'). Lo recordado no
se mantiene al día: si se borra o deja de verse, se busca al cargar y no se encuentra.

Uso (en el controlador principal, que solo lo crea):
    CenterViewController(
        module_host, buttons=..., stack=..., pages={CenterView.GRID: page_grid, ...},
        size_slider=..., grid=list_view_grid, single=widget_single_view,
        map_page=pagina_del_mapa, parent=window,
    )

1.11.0 Cada vista, por su clase y no por su nombre (AUD 5.4): la página, el deslizador, el
       foco, Esc, las flechas y los botones laterales del ratón salen de 'CenterView.role',
       'page' y 'shows_slider'. Esc desde la vista individual vuelve a la vista de la que se
       vino (antes, «el mapa o una que agrupa; si no, la cuadrícula»: lo mismo con las vistas
       de hoy). Nada cambia.
1.10.5 El deslizador se muestra en la vuelta siguiente del bucle ('_show_slider'): de Mapa
       a Cuadrícula salía cuando los controles del mapa, en la misma barra, aún se veían,
       y las barras laterales se encogían un instante (el autor, 09/12/2026).
1.10.4 Al entrar en un grupo, la primera tarjeta que se ve queda seleccionada, como al
       elegir otra fila de la barra. Antes, el archivo que recordaba el módulo: el
       primero del grupo en su orden, que dentro puede no ser el primero (en una obra,
       la versión sin marca, detrás de la 4K por nombre; visto por el autor, VID 3.5b).
1.10.3 Las vistas que agrupan, sin escribir «Álbumes» a mano: cualquiera con
       'CenterView.grouping' ('_is_grouped'), y al salir de un grupo, la vista desde la
       que se entró. Nada cambia: prepara la vista de obras de Vídeo (VID 3.5a).
1.10.2 Las filas elegidas y la que se muestra, con 'grid_selection' ('selected_rows' y
       'current_or_first_row', la misma regla que la vista individual). Nada cambia
       (AUD 4.1).
1.10.1 Fuera 'current_view', sin uso (docs/AUDITORIA.md, AUD 6.1).
1.10.0 La vista de álbumes de Música (MUS 5.3): usa la página de la cuadrícula, con su
       deslizador; doble clic, Intro y «adelante» entran en el álbum ('_enter_group'); Esc,
       «atrás» y el botón «Álbumes» vuelven a él ('_leave_group'); G, a la cuadrícula.
1.9.0 En un módulo sin vista individual pero con mapa (Tracks), doble clic, Intro y
      «adelante» en la cuadrícula llevan ese archivo al mapa ('map_requested'; antes no
      hacían nada). Lo pidió el autor: entrar al mapa con doble clic y volver con «atrás».
1.8.0 Botones laterales del ratón: «atrás» sale de la vista individual (como Esc) y del
      mapa a la cuadrícula; «adelante» abre la vista individual (lo pidió el autor).
1.7.2 Autoprueba: con una sola vista, su botón se ve ('ViewButtons' 1.3.0).
1.7.1 Autoprueba: lo elegido al recargar sigue seleccionado con la tira del mapa conectada
      (la vaciaba: arreglado en 'MapFilmstrip.reset').
1.7.0 'focus_view': el teclado, a la vista del centro (la usa 'SidebarVisibility' al
      ocultar la barra que lo tenía; antes, solo por dentro al elegir en una barra).
1.6.0 'watch_map_widget': otras piezas de la vista de mapa que cogen el teclado (la tira
      de fotos), con la G y el Intro; Intro en el mapa abre la vista individual.
1.5.0 El mapa: M lo abre desde la cuadrícula y la vista individual; G, desde el mapa, a la
      cuadrícula; Esc en la vista individual vuelve a la vista de la que se vino; el
      teclado va a la página del mapa (los atajos de clasificación, a la selección).
1.4.0 Al recargar, siempre un archivo actual: el que recuerda cada módulo (al volver a él y
      al abrir el catálogo), la selección que había (mismo origen) o el que ocupa su lugar.
1.3.0 Al elegir otra cosa en una barra, el teclado vuelve al centro y la primera foto de la
      cuadrícula queda seleccionada ('source_chosen' del 'ModuleHost').
1.2.0 La rueda del ratón en la vista individual: foto anterior o siguiente.
1.1.0 Navegación (paso A.1, subpaso 5): doble clic / Intro, Esc / G, flechas, Inicio y
      Fin; selección de un solo archivo en la vista individual y vuelta a él al recargar.
1.0.0 Primera versión (paso A.1, subpaso 3): botones, páginas y deslizador.
"""

__version__ = "1.11.0"
__all__ = ["CenterViewController"]

# Librerías estándar
from collections.abc import Mapping
from typing import Any

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import (
    QEvent,
    QItemSelection,
    QItemSelectionModel,
    QModelIndex,
    QObject,
    Qt,
    QTimer,
    Signal,
)
from qtpy.QtWidgets import QAbstractItemView, QListView, QStackedWidget, QWidget

# Módulos del proyecto
from config.app_constants import AppIcons
from controllers.app_modules.center_views import CenterView, ViewRole
from controllers.app_modules.module_host import ModuleHost
from ui_helpers.helpers import grid_selection  # la autoprueba tiene su propia 'selected_rows'
from ui_helpers.widgets.view_buttons import ViewButtons

_KEY = Qt.Key
# Teclas de la cuadrícula que abren la vista individual
_OPEN_KEYS = {_KEY.Key_Return, _KEY.Key_Enter}
# Teclas de las vistas (como Lightroom: G, la cuadrícula; M, el mapa)
_GRID_KEY = _KEY.Key_G
_MAP_KEY = _KEY.Key_M
# En la vista individual: volver a la vista de la que se vino
_BACK_KEY = _KEY.Key_Escape
# Pasos de las flechas en la vista individual
_STEP_KEYS = {_KEY.Key_Left: -1, _KEY.Key_Up: -1, _KEY.Key_Right: 1, _KEY.Key_Down: 1}
# Modificadores que no impiden los atajos (el del teclado numérico)
_NO_MODIFIER = (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier)
# Botones laterales del ratón (decidido por el autor el 19/11/2026): «atrás», como Esc en
# la vista individual y como G en el mapa; «adelante», como Intro en la cuadrícula y el mapa
_BACK_BUTTON = Qt.MouseButton.BackButton
_FORWARD_BUTTON = Qt.MouseButton.ForwardButton
_SIDE_BUTTONS = (_BACK_BUTTON, _FORWARD_BUTTON)
_BUTTON_EVENTS = (
    QEvent.Type.MouseButtonPress,
    QEvent.Type.MouseButtonRelease,
    QEvent.Type.MouseButtonDblClick,
)


def _is_grouped(view: CenterView | None) -> bool:
    """Si la vista agrupa las filas de la cuadrícula (los álbumes de Música): usa su
    página, con el deslizador, y se entra en sus grupos con doble clic."""
    return view is not None and view.grouping is not None


def _has_role(view: CenterView | None, role: ViewRole) -> bool:
    """Si la vista es de esa clase (None, ninguna: aún no hay vista en pantalla)."""
    return view is not None and view.role is role


class CenterViewController(QObject):
    """Pone en pantalla la vista del centro del módulo activo y la navegación entre
    archivos (ver el docstring del archivo).

    Signals:
        map_requested(int): doble clic, Intro o «adelante» en la cuadrícula de un módulo
            sin vista individual pero con mapa (Tracks): la fila del archivo, para verlo en
            el mapa (lo atiende 'MapController', como la chincheta).
    """

    map_requested = Signal(int)

    def __init__(
        self,
        host: ModuleHost,
        *,
        buttons: ViewButtons,
        stack: QStackedWidget,
        pages: Mapping[CenterView, QWidget],
        size_slider: QWidget,
        grid: QListView,
        single: QWidget,
        map_page: QWidget | None = None,
        parent: QObject | None = None,
    ) -> None:
        """Conecta las piezas y muestra ya la vista del módulo activo.

        Args:
            host: Coordinador de los módulos.
            buttons: Botones de vista de la barra inferior.
            stack: Pila del centro ('stacked_widget_main').
            pages: Página de cada vista (las que no estén usan la de la cuadrícula).
            size_slider: Deslizador del tamaño de las tarjetas (solo en la cuadrícula).
            grid: La cuadrícula (su modelo y su selección son los de la vista individual).
            single: La vista individual (recibe aquí sus teclas de navegación).
            map_page: La página del mapa (recibe el teclado en el mapa), o None.
            parent: Objeto padre (la ventana principal).
        """
        super().__init__(parent)
        self._host = host
        self._buttons = buttons
        self._stack = stack
        self._pages = dict(pages)
        self._slider = size_slider
        self._grid = grid
        self._single = single
        self._map_page = map_page
        # Otras piezas de la vista de mapa con teclado propio (la tira: 'watch_map_widget')
        self._map_widgets: list[QWidget] = []
        # Adónde vuelve Esc desde la vista individual: la vista de la que se vino
        self._single_back = CenterView.GRID
        # Al entrar en un grupo (un álbum) desde la vista que agrupa: (módulo, esa vista, lo
        # que se veía, el grupo y su primer archivo), para volver con Esc ('_leave_group').
        # None si no se entró
        self._group_back: tuple[str, CenterView, Any, Any, int | None] | None = None
        # Al volver a la vista que agrupa: el archivo cuya tarjeta queda seleccionada al
        # recargar
        self._select_id_after_reset: int | None = None
        self._model: Any = grid.model()
        self._shown: CenterView | None = None  # vista que está en pantalla
        # Para volver a lo que se veía tras recargar la lista (el mismo origen): el 'id' del
        # archivo actual, los 'id' seleccionados y la primera fila seleccionada (o la actual)
        self._id_before_reset: int | None = None
        self._ids_selected_before_reset: list[int] = []
        self._row_before_reset: int | None = None
        # El usuario ha elegido otra cosa en una barra: al recargar, la primera, seleccionada
        self._select_first = False
        self._last_source: object = getattr(self._model, "source", None)
        # True mientras se elige el primero «de reserva»: el módulo no lo apunta
        self._choosing_fallback = False

        buttons.view_requested.connect(self._on_view_requested)
        host.view_changed.connect(self._show)
        source_chosen = getattr(host, "source_chosen", None)
        if source_chosen is not None:
            source_chosen.connect(self._on_source_chosen)
        grid.doubleClicked.connect(lambda index: self._open_from_grid(index.row()))
        grid.installEventFilter(self)
        single.installEventFilter(self)
        if map_page is not None:
            map_page.installEventFilter(self)
        # La rueda en la vista individual (si la vista la ofrece): anterior o siguiente
        step_requested = getattr(single, "step_requested", None)
        if step_requested is not None:
            step_requested.connect(self._on_step_requested)
        self._model.modelAboutToBeReset.connect(self._remember_shown)
        self._model.modelReset.connect(self._on_rows_reset)
        # El archivo actual, apuntado en el módulo activo (al recargar, el modelo de
        # selección se vacía SIN avisar: lo apuntado sigue siendo el de antes)
        grid.selectionModel().currentChanged.connect(self._on_current_changed)
        self._show()  # el módulo inicial ya se activó al crear el host

    # -------------------------------------------------------------------------
    # Interfaz pública
    # -------------------------------------------------------------------------

    def watch_map_widget(self, widget: QWidget) -> None:
        """Atiende también las teclas de otra pieza de la vista de mapa que coge el
        teclado (la tira de fotos): G, a la cuadrícula; Intro, la vista individual."""
        if widget not in self._map_widgets:
            self._map_widgets.append(widget)
            widget.installEventFilter(self)

    def open_single(self, row: int | None = None) -> None:
        """Abre la vista individual con el archivo de esa fila (o el actual)."""
        if CenterView.SINGLE not in self._host.active_views():
            return
        target = self._current_row() if row is None else row
        if target >= 0:
            self._select_only(target)
        self._host.set_view(CenterView.SINGLE)

    def _open_from_grid(self, row: int | None = None) -> None:
        """Doble clic, Intro o «adelante» en la cuadrícula: la vista individual con el archivo
        de esa fila (o el actual); en un módulo sin ella pero con mapa (Tracks), ese archivo
        en el mapa ('map_requested'; decidido por el autor el 19/11/2026). En una vista que
        agrupa (los álbumes), entra en el grupo."""
        if _is_grouped(self._shown) and self._enter_group(row):
            return
        views = self._host.active_views()
        if CenterView.SINGLE in views:
            self.open_single(row)
        elif CenterView.MAP in views:
            target = self._current_row() if row is None else row
            if target >= 0:
                self.map_requested.emit(target)

    def _enter_group(self, row: int | None = None) -> bool:
        """Entra en el grupo de esa fila (o la actual): sus archivos en la cuadrícula (un
        álbum, sus canciones: MUS 5.3). False si la fila no es de un grupo."""
        target = self._current_row() if row is None else row
        group_source = getattr(self._model, "group_source", None)
        source = group_source(target) if group_source is not None and target >= 0 else None
        if source is None:
            return False
        module = getattr(self._host, "active_module", None)
        if module is None:
            return False
        ids = self._media_ids([target])
        first_id = ids[0] if ids else None
        self._group_back = (module.key, self._shown, self._model.source, source, first_id)
        # Al cargar, la primera tarjeta que se ve, como al elegir otra fila de la barra: el
        # archivo que recuerda el módulo es el primero del grupo en SU orden (en una obra,
        # la versión sin marca), y dentro van en el del desplegable
        self._select_first = True
        self._host.show_source_in_view(source, CenterView.GRID)
        return True

    def _leave_group(self, to: CenterView | None = None) -> bool:
        """Vuelve a la vista que agrupa (los álbumes) desde el grupo en el que se entró,
        con su tarjeta seleccionada (Esc, «atrás» y el botón de esa vista). False si no se
        entró en ninguno, si ya se ve otra cosa (otro módulo, otra fila de la barra) o, con
        'to', si se entró desde otra vista."""
        if to is not None and (self._group_back is None or self._group_back[1] != to):
            return False
        back, self._group_back = self._group_back, None
        if back is None:
            return False
        module = getattr(self._host, "active_module", None)
        if module is None:
            return False
        module_key, grouped_view, previous_source, entered_source, first_id = back
        if module_key != module.key or self._model.source != entered_source:
            return False
        self._select_id_after_reset = first_id
        self._host.show_source_in_view(previous_source, grouped_view)
        return True

    # -------------------------------------------------------------------------
    # Vista en pantalla
    # -------------------------------------------------------------------------

    def _on_view_requested(self, key: str) -> None:
        """Un botón de vista: se pide al host (que la recuerda y avisa con 'view_changed').
        El de una vista que agrupa («Álbumes»), dentro de un grupo en el que se entró desde
        ella, vuelve a ella, como Esc."""
        view = CenterView.from_key(key)
        if _is_grouped(view) and self._leave_group(view):
            return
        if view is not None:
            self._host.set_view(view)

    def _show(self, _view: object = None) -> None:
        """Página, botones, deslizador y foco según la vista del módulo activo."""
        view = self._host.active_view
        self._buttons.set_views(
            [(v.value, v.tooltip, getattr(AppIcons, v.icon_name, "") if v.icon_name else "")
             for v in self._host.active_views()],
            view.value,
        )  # fmt: skip
        page = self._pages.get(view.page)  # las que agrupan, la de la cuadrícula
        if page is None:
            logger.warning(f"La vista {view.value!r} todavía no tiene página: se ve la cuadrícula.")
            page = self._pages[CenterView.GRID]
        self._stack.setCurrentWidget(page)
        # El tamaño de las tarjetas solo tiene sentido en la cuadrícula. Se oculta solo el
        # deslizador (no su zona), para que la barra de clasificación siga centrada.
        # Se oculta en el acto, pero se muestra en la vuelta siguiente del bucle de eventos
        # ('_show_slider'): mostrar un widget recoloca en el acto todo lo que lo contiene, y
        # en ese momento los controles del mapa, en la misma barra, aún se ven (los oculta
        # 'MapController' con esta misma señal, después). La barra se colocaba dos veces y el
        # divisor de las columnas encogía las barras laterales un instante (de Mapa a
        # Cuadrícula; docs/TRAMPAS.md). Desde el mínimo fijo del centro (860 px, en el .ui) el
        # divisor ya no mira lo que pide la barra; esto evita, además, que se coloque dos
        # veces. Antes de pintar ya está a la vista
        if not view.shows_slider:
            self._slider.setVisible(False)
        elif self._slider.isHidden():
            QTimer.singleShot(0, self, self._show_slider)

        previous, self._shown = self._shown, view
        if view.role is ViewRole.SINGLE:
            if not _has_role(previous, ViewRole.SINGLE):
                # Esc volverá a la vista de la que se viene (el mapa, una que agrupa, como
                # los álbumes, o la cuadrícula; al empezar, la cuadrícula)
                self._single_back = previous if previous is not None else CenterView.GRID
                # Al entrar (también con el botón): solo el archivo que se ve, seleccionado
                row = self._current_row()
                if row >= 0:
                    self._select_only(row)
            self._single.setFocus()
        elif view.role is ViewRole.MAP and self._map_page is not None:
            # El mapa no coge el teclado: lo coge su página, para los atajos y la G
            self._map_page.setFocus()
        elif view.role is ViewRole.BROWSE and previous is not None and (
            previous.role is not ViewRole.BROWSE
        ):
            # De vuelta de un archivo o del mapa: el teclado, a la cuadrícula
            self._grid.setFocus()
            self._grid.scrollTo(self._grid.currentIndex(), QAbstractItemView.ScrollHint.EnsureVisible)

    def _show_slider(self) -> None:
        """Muestra el deslizador, pedido por '_show' una vuelta antes, si la vista que se ve
        lo sigue llevando (pudo cambiar otra vez entretanto)."""
        if self._shown is not None and self._shown.shows_slider:
            self._slider.setVisible(True)

    # -------------------------------------------------------------------------
    # Navegación
    # -------------------------------------------------------------------------

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in _BUTTON_EVENTS:
            return self._on_side_button(event)
        if event.type() != QEvent.Type.KeyPress or event.modifiers() not in _NO_MODIFIER:
            return False
        key = event.key()
        if watched is self._grid:
            if key in _OPEN_KEYS:
                self._open_from_grid()
                return True
            if key == _BACK_KEY:
                return self._leave_group()  # en un grupo en el que se entró: su vista
            if key == _GRID_KEY and _is_grouped(self._shown):
                return self._show_view(CenterView.GRID)
            return key == _MAP_KEY and self._show_view(CenterView.MAP)
        if (watched is self._map_page and self._map_page is not None) or watched in self._map_widgets:
            if not _has_role(self._shown, ViewRole.MAP):
                return False
            if key in _OPEN_KEYS:
                self.open_single()
                return True
            return key == _GRID_KEY and self._show_view(CenterView.GRID)
        if watched is not self._single or not _has_role(self._shown, ViewRole.SINGLE):
            return False
        if key == _GRID_KEY:
            self._host.set_view(CenterView.GRID)
        elif key == _BACK_KEY:
            self._leave_single()
        elif key == _MAP_KEY:
            return self._show_view(CenterView.MAP)
        elif key in _STEP_KEYS:
            self._move_to(self._current_row() + _STEP_KEYS[key])
        elif key == _KEY.Key_Home:
            self._move_to(0)
        elif key == _KEY.Key_End:
            self._move_to(self._model.rowCount() - 1)
        else:
            return False  # el resto (atajos de clasificación...) sigue su camino
        return True

    def _on_side_button(self, event: QEvent) -> bool:
        """Botones «atrás» y «adelante» del ratón en la vista que está en pantalla.

        Se queda con la pulsación (así no selecciona ni mueve nada) y actúa al soltar, como
        los navegadores. Llegan desde cualquier punto de la vista: la cuadrícula y la tira
        los dejan pasar ('MediaGridView') y el mapa los reenvía a su página ('_WebView').
        """
        if event.button() not in _SIDE_BUTTONS:
            return False
        if event.type() != QEvent.Type.MouseButtonRelease:
            return True
        view = self._shown
        if event.button() == _BACK_BUTTON:
            if _has_role(view, ViewRole.SINGLE):
                self._leave_single()
            elif _has_role(view, ViewRole.MAP):
                self._show_view(CenterView.GRID)
            elif _has_role(view, ViewRole.BROWSE) and not _is_grouped(view):
                self._leave_group()  # en un grupo en el que se entró: su vista
        elif _has_role(view, ViewRole.BROWSE):
            self._open_from_grid()
        elif _has_role(view, ViewRole.MAP):
            self.open_single()
        return True

    def _leave_single(self) -> None:
        """Sale de la vista individual a la vista de la que se vino (Esc y «atrás»)."""
        self._show_view(self._single_back) or self._host.set_view(CenterView.GRID)

    def _show_view(self, view: CenterView) -> bool:
        """Pasa a esa vista si el módulo la ofrece. False (y nada cambia) si no."""
        if view not in self._host.active_views():
            return False
        self._host.set_view(view)
        return True

    def _current_row(self) -> int:
        """Fila actual: la de la cuadrícula; si no hay, la primera seleccionada o la primera
        de todas (la misma regla que la vista individual). -1 si no hay filas."""
        return grid_selection.current_or_first_row(self._grid)

    def _on_step_requested(self, step: int) -> None:
        """La rueda en la vista individual: tantos archivos atrás o adelante."""
        if _has_role(self._shown, ViewRole.SINGLE):
            self._move_to(self._current_row() + step)

    def _move_to(self, row: int) -> None:
        """Pasa a otro archivo en la vista individual (se queda en los extremos)."""
        count = self._model.rowCount()
        if count:
            self._select_only(max(0, min(row, count - 1)))

    def _select_only(self, row: int) -> None:
        """Deja seleccionada solo esa fila, como actual, y visible en la cuadrícula."""
        index: QModelIndex = self._model.index(row, 0)
        if not index.isValid():
            return
        self._grid.selectionModel().setCurrentIndex(
            index, QItemSelectionModel.SelectionFlag.ClearAndSelect
        )
        self._grid.scrollTo(index, QAbstractItemView.ScrollHint.EnsureVisible)

    def _select_rows(self, rows: list[int], current: int) -> None:
        """Deja seleccionadas esas filas (por tramos seguidos), con 'current' como actual."""
        ordered = sorted(rows)
        selection = QItemSelection()
        start = end = ordered[0]
        for row in ordered[1:]:
            if row != end + 1:  # fin de un tramo
                selection.select(self._model.index(start, 0), self._model.index(end, 0))
                start = row
            end = row
        selection.select(self._model.index(start, 0), self._model.index(end, 0))
        selection_model = self._grid.selectionModel()
        selection_model.select(selection, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        index = self._model.index(current, 0)
        selection_model.setCurrentIndex(index, QItemSelectionModel.SelectionFlag.NoUpdate)
        self._grid.scrollTo(index, QAbstractItemView.ScrollHint.EnsureVisible)

    def _select_fallback(self) -> None:
        """El primero, porque no se encontró lo que tocaba: sin que el módulo lo apunte."""
        self._choosing_fallback = True
        try:
            self._select_only(0)
        finally:
            self._choosing_fallback = False

    def _on_current_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        """Otro archivo actual: el módulo activo lo apunta (salvo el primero «de reserva»)."""
        if current.isValid() and not self._choosing_fallback:
            self._host.set_current_media(self._media_id(current.row()))

    def _remember_shown(self) -> None:
        """Antes de recargar la lista: el archivo actual y lo seleccionado."""
        current = self._grid.currentIndex()
        selected = grid_selection.selected_rows(self._grid.selectionModel())
        self._id_before_reset = self._media_id(current.row()) if current.isValid() else None
        self._ids_selected_before_reset = self._media_ids(selected)
        if selected:
            self._row_before_reset = selected[0]
        else:
            self._row_before_reset = current.row() if current.isValid() else None

    def _on_source_chosen(self) -> None:
        """El usuario ha elegido otra cosa en una barra: el teclado, a la vista del centro
        (los atajos, a las fotos) y, al recargar, la primera foto seleccionada."""
        self._select_first = True
        self.focus_view()

    def focus_view(self) -> None:
        """El teclado, a la vista del centro que se ve (la individual, el mapa o la
        cuadrícula): ahí van los atajos de las fotos."""
        if _has_role(self._shown, ViewRole.SINGLE):
            self._single.setFocus()
        elif _has_role(self._shown, ViewRole.MAP) and self._map_page is not None:
            self._map_page.setFocus()
        else:
            self._grid.setFocus()

    def _on_rows_reset(self) -> None:
        """Lista recargada: qué queda seleccionado (las reglas, en el docstring del archivo)."""
        source = getattr(self._model, "source", None)
        same_source, self._last_source = source == self._last_source, source
        select_first, self._select_first = self._select_first, False
        before, self._id_before_reset = self._id_before_reset, None
        selected, self._ids_selected_before_reset = self._ids_selected_before_reset, []
        row_before, self._row_before_reset = self._row_before_reset, None
        select_id, self._select_id_after_reset = self._select_id_after_reset, None
        count = self._model.rowCount()
        if count == 0:
            return  # nada que seleccionar (la vista dirá «No hay archivos»)
        # De vuelta a la vista que agrupa: la tarjeta del grupo del que se sale
        row = self._row_of_id(select_id)
        if row is not None:
            self._select_only(row)
            return
        if select_first:
            self._select_only(0)  # recién elegido en una barra (el módulo lo apunta)
            return
        if same_source and not _has_role(self._shown, ViewRole.SINGLE):
            # (sin repetir: varios archivos seleccionados pueden ser una sola tarjeta de
            # grupo, como las canciones de un álbum)
            rows = sorted({row for row in map(self._row_of_id, selected) if row is not None})
            if rows:
                current = self._row_of_id(before)
                self._select_rows(rows, current if current is not None else min(rows))
                return
        remembered = self._host.active_current_media
        candidates = (before, remembered) if same_source else (remembered,)
        row = next((r for r in map(self._row_of_id, candidates) if r is not None), None)
        if row is None and same_source and row_before is not None:
            row = min(row_before, count - 1)  # ya no está: el que ocupa su lugar
        if row is not None:
            self._select_only(row)
        else:
            self._select_fallback()

    def _media_id(self, row: int) -> int | None:
        if hasattr(self._model, "media_ids"):
            ids = self._model.media_ids([row])
            return ids[0] if ids else None
        return row  # modelos de prueba sin 'media_ids'

    def _media_ids(self, rows: list[int]) -> list[int]:
        if hasattr(self._model, "media_ids"):
            return list(self._model.media_ids(rows))
        return list(rows)  # modelos de prueba sin 'media_ids'

    def _row_of_id(self, media_id: int | None) -> int | None:
        """Fila de ese 'id' en la lista recién cargada (None si no está o si es None)."""
        if media_id is None:
            return None
        if hasattr(self._model, "row_of_id"):
            return self._model.row_of_id(media_id)
        return media_id if 0 <= media_id < self._model.rowCount() else None


if __name__ == "__main__":
    # Autoprueba SIN ventana (plataforma 'offscreen'), con un host de mentira.
    # Ejecutar desde la raíz del proyecto:  python -m controllers.center_view_controller
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtGui import QKeyEvent, QStandardItem, QStandardItemModel
    from qtpy.QtWidgets import QApplication, QSlider

    app = QApplication([])

    class _FakeHost(QObject):
        view_changed = Signal(object)
        source_chosen = Signal()

        def __init__(self) -> None:
            super().__init__()
            self.views = (CenterView.GRID, CenterView.SINGLE)
            self.view = CenterView.GRID
            self.current_media: int | None = None  # el archivo que recuerda el módulo

        @property
        def active_view(self) -> CenterView:
            return self.view

        @property
        def active_current_media(self) -> int | None:
            return self.current_media

        def set_current_media(self, media_id: int | None) -> None:
            self.current_media = media_id

        def active_views(self) -> tuple[CenterView, ...]:
            return self.views

        def set_view(self, view: CenterView) -> None:
            if view in self.views and view != self.view:
                self.view = view
                self.view_changed.emit(view)

    class _Model(QStandardItemModel):
        """Con 'source', 'row_of_id' y 'media_ids', como el modelo de la cuadrícula."""

        source = "carpeta A"

        def fill(self, ids: list[int]) -> None:
            self.beginResetModel()
            self.removeRows(0, self.rowCount())
            for media_id in ids:
                item = QStandardItem(str(media_id))
                item.setData(media_id, Qt.ItemDataRole.UserRole)
                self.appendRow(item)
            self.endResetModel()

        def media_ids(self, rows: list[int]) -> list[int]:
            return [self.item(r).data(Qt.ItemDataRole.UserRole) for r in rows if 0 <= r < self.rowCount()]

        def row_of_id(self, media_id: int) -> int | None:
            return next((r for r in range(self.rowCount()) if self.media_ids([r]) == [media_id]), None)

    def press(widget: QWidget, key: Qt.Key) -> None:
        QApplication.sendEvent(widget, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))

    window = QWidget()  # nunca se muestra
    model = _Model(window)
    model.fill([10, 20, 30, 40])
    grid = QListView(window)
    grid.setModel(model)
    grid.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    class _Single(QWidget):
        """Lo que el controlador usa de la vista individual: la señal de la rueda."""

        step_requested = Signal(int)

    single = _Single(window)
    stack = QStackedWidget(window)
    page_grid, page_single = QWidget(stack), QWidget(stack)
    stack.addWidget(page_grid)
    stack.addWidget(page_single)
    slider = QSlider(window)
    buttons = ViewButtons(window)
    host = _FakeHost()
    controller = CenterViewController(
        host, buttons=buttons, stack=stack,  # type: ignore[arg-type]
        pages={CenterView.GRID: page_grid, CenterView.SINGLE: page_single},
        size_slider=slider, grid=grid, single=single, parent=window,
    )  # fmt: skip

    def selected_rows() -> list[int]:
        return sorted(index.row() for index in grid.selectionModel().selectedIndexes())

    # Al empezar: la cuadrícula, con su botón marcado y el deslizador visible
    assert stack.currentWidget() is page_grid and buttons.current == "grid" and not slider.isHidden()

    # Varias seleccionadas, la actual la 2; Intro en la cuadrícula -> individual, solo la 2
    grid.selectionModel().select(model.index(0, 0), QItemSelectionModel.SelectionFlag.Select)
    grid.selectionModel().setCurrentIndex(model.index(2, 0), QItemSelectionModel.SelectionFlag.Select)
    assert selected_rows() == [0, 2]
    press(grid, _KEY.Key_Return)
    assert host.view is CenterView.SINGLE and stack.currentWidget() is page_single
    assert selected_rows() == [2] and grid.currentIndex().row() == 2 and slider.isHidden()

    # Flechas, Inicio y Fin (se queda en los extremos)
    press(single, _KEY.Key_Right)
    assert selected_rows() == [3]
    press(single, _KEY.Key_Down)
    assert selected_rows() == [3]  # ya era la última
    press(single, _KEY.Key_Home)
    assert selected_rows() == [0]
    press(single, _KEY.Key_Up)
    assert selected_rows() == [0]
    press(single, _KEY.Key_End)
    assert selected_rows() == [3]
    press(single, _KEY.Key_Left)
    assert selected_rows() == [2]
    # La rueda (la cuenta la vista y pide pasos): adelante y atrás, en los extremos se queda
    single.step_requested.emit(1)
    assert selected_rows() == [3]
    single.step_requested.emit(5)
    assert selected_rows() == [3]
    single.step_requested.emit(-1)
    assert selected_rows() == [2]
    # Una tecla que no es suya (un atajo de clasificación) no se consume
    event = QKeyEvent(QEvent.Type.KeyPress, _KEY.Key_3, Qt.KeyboardModifier.NoModifier)
    assert controller.eventFilter(single, event) is False

    # El módulo apunta el archivo actual cada vez que cambia
    assert host.current_media == 30
    # Recarga con el mismo origen (otro orden): sigue en el mismo archivo (id 30)
    model.fill([40, 30, 20, 10])
    assert selected_rows() == [1] and model.media_ids([grid.currentIndex().row()]) == [30]
    # Otro origen (al volver a un módulo, al abrir el catálogo): el que recuerda el módulo
    host.current_media = 60
    model.source = "carpeta B"
    model.fill([50, 30, 60])
    assert selected_rows() == [2] and host.current_media == 60
    # Otro origen sin lo recordado: el primero, «de reserva», que el módulo no apunta...
    model.source = "carpeta D"
    model.fill([70, 80])
    assert selected_rows() == [0] and host.current_media == 60
    # ...para que valga cuando llegue su lista (Imagen, al abrir el catálogo)
    model.source = "carpeta B"
    model.fill([50, 30, 60])
    assert selected_rows() == [2]
    # Mismo origen, el archivo visto borrado: el que ocupa su lugar (no el primero)
    model.fill([50, 30])
    assert selected_rows() == [1] and host.current_media == 30
    # Origen vacío: nada seleccionado (la vista dirá «No hay archivos»)
    model.source = "carpeta C"
    model.fill([])
    assert selected_rows() == [] and host.view is CenterView.SINGLE

    # Esc -> cuadrícula, con el archivo visto seleccionado
    model.source = "carpeta A"
    model.fill([10, 20, 30, 40])
    press(single, _KEY.Key_End)
    press(single, _KEY.Key_Escape)
    assert host.view is CenterView.GRID and stack.currentWidget() is page_grid
    assert slider.isHidden()  # el deslizador, en la vuelta siguiente del bucle ('_show')
    app.processEvents()
    assert selected_rows() == [3] and not slider.isHidden()
    # En la cuadrícula, las flechas no son de este controlador; G tampoco
    assert controller.eventFilter(grid, QKeyEvent(QEvent.Type.KeyPress, _KEY.Key_Right,
                                                  Qt.KeyboardModifier.NoModifier)) is False  # fmt: skip

    # Botón de la vista individual con varias seleccionadas: también queda solo la actual
    grid.selectionModel().select(model.index(0, 0), QItemSelectionModel.SelectionFlag.Select)
    assert selected_rows() == [0, 3]
    buttons._buttons["single"].click()
    assert selected_rows() == [3]
    press(single, _KEY.Key_G)
    assert host.view is CenterView.GRID

    # Doble clic en una tarjeta: la vista individual con esa
    grid.doubleClicked.emit(model.index(1, 0))
    assert host.view is CenterView.SINGLE and selected_rows() == [1]

    # Un módulo sin vista individual: Intro no hace nada
    host.set_view(CenterView.GRID)
    host.views = (CenterView.GRID,)
    host.view_changed.emit(CenterView.GRID)
    press(grid, _KEY.Key_Return)
    # (su único botón, el de la cuadrícula, se ve marcado: desde el 15/11/2026)
    assert host.view is CenterView.GRID and not buttons.isHidden()
    assert buttons.keys() == ["grid"] and buttons.current == "grid"
    # Sin vista individual pero con mapa (Tracks): doble clic e Intro piden ese archivo en
    # el mapa ('map_requested'; lo atiende el controlador del mapa, como la chincheta)
    asked_map: list[int] = []
    controller.map_requested.connect(asked_map.append)
    host.views = (CenterView.GRID, CenterView.MAP)
    grid.doubleClicked.emit(model.index(2, 0))
    grid.selectionModel().setCurrentIndex(
        model.index(1, 0), QItemSelectionModel.SelectionFlag.ClearAndSelect
    )
    press(grid, _KEY.Key_Return)
    assert asked_map == [2, 1] and host.view is CenterView.GRID, asked_map
    controller.map_requested.disconnect(asked_map.append)
    host.views = (CenterView.GRID,)
    grid.doubleClicked.emit(model.index(2, 0))  # sin mapa tampoco: nada
    assert asked_map == [2, 1] and host.view is CenterView.GRID

    # En la cuadrícula, una recarga con el mismo origen conserva TODA la selección que siga
    # en la lista, con la misma actual (otro orden)
    def selected_ids() -> list[int]:
        return sorted(model.media_ids(selected_rows()))

    def current_id() -> int:
        return model.media_ids([grid.currentIndex().row()])[0]

    selection = grid.selectionModel()
    model.fill([10, 20, 30, 40, 50])
    for row in (0, 1, 3):
        selection.select(model.index(row, 0), QItemSelectionModel.SelectionFlag.Select)
    selection.setCurrentIndex(model.index(3, 0), QItemSelectionModel.SelectionFlag.NoUpdate)
    assert selected_ids() == [10, 20, 40] and host.current_media == 40
    model.fill([50, 40, 30, 20, 10])
    assert selected_ids() == [10, 20, 40] and current_id() == 40
    # Un filtro deja fuera parte (también la actual): lo que queda, y la actual, la primera
    model.fill([30, 20, 10])
    assert selected_ids() == [10, 20] and current_id() == 20 and host.current_media == 20
    # Se borran las seleccionadas: el siguiente, en su lugar (el módulo lo apunta)
    model.fill([10, 20, 30, 40, 50])
    selection.clearSelection()
    for row in (1, 2):
        selection.select(model.index(row, 0), QItemSelectionModel.SelectionFlag.Select)
    selection.setCurrentIndex(model.index(2, 0), QItemSelectionModel.SelectionFlag.NoUpdate)
    model.fill([10, 40, 50])
    assert selected_ids() == [40] and host.current_media == 40
    # Lista vacía antes (al abrir el catálogo con el mismo origen): el que recuerda el módulo
    model.fill([])
    host.current_media = 50
    model.fill([40, 50])
    assert selected_ids() == [50]
    # Sin nada antes ni recordado: el primero, sin apuntarlo
    model.fill([])
    host.current_media = None
    model.fill([7, 8])
    assert selected_ids() == [7] and host.current_media is None
    # Si se acaba de elegir otra cosa en una barra ('source_chosen'): la primera, apuntada
    host.current_media = 8
    host.source_chosen.emit()
    model.fill([80, 90, 8])
    assert selected_rows() == [0] and grid.currentIndex().row() == 0 and host.current_media == 80
    model.fill([81, 91])  # la siguiente recarga, ya normal: la 80 no está, la que ocupa su lugar
    assert selected_rows() == [0] and host.current_media == 81
    host.source_chosen.emit()
    model.fill([])  # lo elegido no tiene nada: nada que seleccionar
    assert selected_rows() == []

    # Con la tira del mapa, que comparte la selección y se conecta al modelo DESPUÉS (como
    # en la aplicación): lo elegido al recargar sigue seleccionado. Antes de 'MapFilmstrip
    # .reset' (15/11/2026), la tira lo vaciaba sin avisar y no quedaba nada seleccionado
    from ui_helpers.widgets.map_filmstrip import MapFilmstrip

    filmstrip = MapFilmstrip(window)
    filmstrip.attach(model, grid.selectionModel())
    host.current_media = 20
    model.fill([10, 20, 30])  # otro origen: el que recuerda el módulo
    assert selected_ids() == [20] and grid.currentIndex().row() == 1
    host.source_chosen.emit()
    model.fill([5, 6])  # elegido en una barra: el primero
    assert selected_ids() == [5] and host.current_media == 5

    # El mapa (13/11/2026): M lo abre, G vuelve a la cuadrícula; desde el mapa, la vista
    # individual vuelve al mapa con Esc y con M, y a la cuadrícula con G
    page_map = QWidget(stack)
    stack.addWidget(page_map)
    map_controller = CenterViewController(
        host, buttons=ViewButtons(window), stack=stack,  # type: ignore[arg-type]
        pages={CenterView.GRID: page_grid, CenterView.SINGLE: page_single, CenterView.MAP: page_map},
        size_slider=slider, grid=grid, single=single, map_page=page_map, parent=window,
    )  # fmt: skip
    controller.deleteLater()  # el de antes ya no atiende nada
    controller.setParent(None)
    grid.removeEventFilter(controller)
    single.removeEventFilter(controller)
    host.view_changed.disconnect(controller._show)
    host.views = (CenterView.GRID, CenterView.SINGLE)
    host.set_view(CenterView.GRID)
    press(grid, _KEY.Key_M)  # el módulo no ofrece el mapa: no pasa nada
    assert host.view is CenterView.GRID
    host.views = (CenterView.GRID, CenterView.SINGLE, CenterView.MAP)
    model.fill([10, 20, 30, 40])
    selection.setCurrentIndex(model.index(1, 0), QItemSelectionModel.SelectionFlag.ClearAndSelect)
    press(grid, _KEY.Key_M)
    assert host.view is CenterView.MAP and stack.currentWidget() is page_map and slider.isHidden()
    # Del mapa a la cuadrícula, el deslizador sale cuando los demás ya han atendido la señal
    # (el mapa oculta ahí sus controles, en la misma barra): nunca se ven los dos a la vez
    map_control = QWidget(window)

    def _map_controls(_view: object = None) -> None:
        map_control.setVisible(host.view is CenterView.MAP)

    host.view_changed.connect(_map_controls)
    press(page_map, _KEY.Key_G)
    assert host.view is CenterView.GRID and stack.currentWidget() is page_grid
    assert map_control.isHidden() and slider.isHidden()
    app.processEvents()
    assert not slider.isHidden()
    # Si la vista vuelve a cambiar antes de esa vuelta, no sale
    host.set_view(CenterView.MAP)
    host.set_view(CenterView.GRID)
    host.set_view(CenterView.MAP)
    app.processEvents()
    assert slider.isHidden() and not map_control.isHidden()
    host.view_changed.disconnect(_map_controls)
    host.set_view(CenterView.GRID)
    print("Deslizador: sale después de que el mapa oculte sus controles")
    # Desde el mapa, doble clic en una foto (lo pide el controlador del mapa) y Esc: al mapa
    host.set_view(CenterView.MAP)
    map_controller.open_single(2)
    assert host.view is CenterView.SINGLE and selected_rows() == [2]
    press(single, _KEY.Key_Escape)
    assert host.view is CenterView.MAP and selected_rows() == [2]
    map_controller.open_single(3)
    press(single, _KEY.Key_M)
    assert host.view is CenterView.MAP
    map_controller.open_single(3)
    press(single, _KEY.Key_G)
    assert host.view is CenterView.GRID
    # Desde la cuadrícula, Esc sigue volviendo a la cuadrícula; M, al mapa
    press(grid, _KEY.Key_Return)
    press(single, _KEY.Key_Escape)
    assert host.view is CenterView.GRID
    press(grid, _KEY.Key_Return)
    press(single, _KEY.Key_M)
    assert host.view is CenterView.MAP
    # En el mapa, Esc y las demás teclas no son de este controlador (los atajos, a la selección)
    for key in (_KEY.Key_Escape, _KEY.Key_3, _KEY.Key_M):
        event = QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier)
        assert map_controller.eventFilter(page_map, event) is False, key
    # La tira de fotos del mapa: G a la cuadrícula; Intro, la vista individual y Esc, de vuelta
    strip = QWidget(page_map)
    map_controller.watch_map_widget(strip)
    selection.setCurrentIndex(model.index(2, 0), QItemSelectionModel.SelectionFlag.ClearAndSelect)
    press(strip, _KEY.Key_Return)
    assert host.view is CenterView.SINGLE and selected_rows() == [2]
    press(single, _KEY.Key_Escape)
    assert host.view is CenterView.MAP
    press(strip, _KEY.Key_G)
    assert host.view is CenterView.GRID
    press(strip, _KEY.Key_G)  # fuera del mapa, la tira no hace nada
    assert host.view is CenterView.GRID

    # Botones laterales del ratón (19/11/2026): «adelante», la vista individual; «atrás»,
    # de vuelta a la vista de la que se vino y, en el mapa, a la cuadrícula
    from qtpy.QtCore import QPoint, QPointF
    from qtpy.QtGui import QMouseEvent

    def mouse_click(widget: QWidget, button: Qt.MouseButton, at: QPoint | None = None) -> None:
        """Pulsa y suelta un botón del ratón sobre el widget (en 'at'; si no, cerca de la
        esquina)."""
        position = QPointF(at if at is not None else QPoint(4, 4))
        for kind, held in (
            (QEvent.Type.MouseButtonPress, button),
            (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton),
        ):
            QApplication.sendEvent(
                widget,
                QMouseEvent(kind, position, position, button, held, Qt.KeyboardModifier.NoModifier),
            )

    selection.setCurrentIndex(model.index(1, 0), QItemSelectionModel.SelectionFlag.ClearAndSelect)
    mouse_click(grid, _FORWARD_BUTTON)
    assert host.view is CenterView.SINGLE and selected_rows() == [1]
    mouse_click(single, _FORWARD_BUTTON)  # ya en ella: nada
    assert host.view is CenterView.SINGLE
    mouse_click(single, _BACK_BUTTON)
    assert host.view is CenterView.GRID and selected_rows() == [1]
    mouse_click(grid, _BACK_BUTTON)  # en la cuadrícula, «atrás» no hace nada
    assert host.view is CenterView.GRID
    host.set_view(CenterView.MAP)
    mouse_click(page_map, _FORWARD_BUTTON)
    assert host.view is CenterView.SINGLE and selected_rows() == [1]
    mouse_click(single, _BACK_BUTTON)
    assert host.view is CenterView.MAP  # vuelve al mapa, de donde se vino
    mouse_click(page_map, _BACK_BUTTON)
    assert host.view is CenterView.GRID
    # El botón izquierdo sigue su camino (el zoom de la vista individual lo usa)
    left = QMouseEvent(
        QEvent.Type.MouseButtonPress, QPointF(4, 4), QPointF(4, 4), Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
    )  # fmt: skip
    assert map_controller.eventFilter(single, left) is False
    # La tira (una 'MediaGridView', como la cuadrícula): el botón lateral no selecciona la
    # tarjeta de debajo; sube de su 'viewport' a la tira, donde se atiende
    map_controller.watch_map_widget(filmstrip)
    model.fill([10, 20, 30, 40])
    filmstrip.resize(900, 200)
    filmstrip.show()  # plataforma 'offscreen': no se ve nada
    QApplication.processEvents()
    card = filmstrip.visualRect(model.index(2, 0)).center()
    mouse_click(filmstrip.viewport(), Qt.MouseButton.LeftButton, card)
    assert selected_rows() == [2], selected_rows()  # el sitio es el de la tarjeta 2
    selection.setCurrentIndex(model.index(0, 0), QItemSelectionModel.SelectionFlag.ClearAndSelect)
    host.set_view(CenterView.MAP)
    mouse_click(filmstrip.viewport(), _FORWARD_BUTTON, card)
    assert host.view is CenterView.SINGLE and selected_rows() == [0], selected_rows()
    mouse_click(single, _BACK_BUTTON)
    assert host.view is CenterView.MAP
    mouse_click(filmstrip.viewport(), _BACK_BUTTON, card)
    assert host.view is CenterView.GRID and selected_rows() == [0], selected_rows()
    filmstrip.hide()
    # En Tracks (cuadrícula y mapa): «adelante» en la cuadrícula pide el mapa con el archivo
    # actual y «atrás» en el mapa vuelve a la cuadrícula
    asked_map.clear()
    map_controller.map_requested.connect(asked_map.append)
    host.views = (CenterView.GRID, CenterView.MAP)
    mouse_click(grid, _FORWARD_BUTTON)
    assert asked_map == [0] and host.view is CenterView.GRID, asked_map
    host.set_view(CenterView.MAP)  # lo hace el controlador del mapa al recibirlo
    mouse_click(page_map, _FORWARD_BUTTON)  # en el mapa, sin vista individual: nada
    assert host.view is CenterView.MAP and asked_map == [0]
    mouse_click(page_map, _BACK_BUTTON)
    assert host.view is CenterView.GRID
    print("Botones laterales del ratón: «adelante» entra y «atrás» vuelve; no seleccionan")

    window.deleteLater()
    print("Autoprueba finalizada correctamente.")
