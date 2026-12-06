"""Fondo del mapa con QtWebEngine + Leaflet: el que pinta de verdad.

Cumple el contrato de 'map_backend.MapBackend' con una página local (resources/map/)
dentro de un 'QWebEngineView'. Python llama a las funciones de la página ('arca.xxx',
siempre con los argumentos en JSON) y la página avisa por 'MapBridge' (QWebChannel).
Decidido tras la prueba de concepto del 13/11/2026 (docs/MOD_TRACKS.md, §1 y §10).

Arranque: se carga 'arca-map://app/index.html' -> la página avisa ('loaded') -> se le
pasan los colores del tema, los textos y el encuadre inicial ('arca.init') -> crea el
mapa y avisa ('ready'). Hasta 'ready' no se le puede pedir nada: de guardar lo que se
pida antes se encarga 'MapView'.

Cosas que no son evidentes (comprobadas en la prueba de concepto):
    - La vista web y sus widgets internos van SIN foco ('NoFocus'): el teclado sigue en
      las fotos, como con las barras (docs/DECISIONES.md, 12/11/2026). Los widgets
      internos aparecen después de crear la vista: se vigilan los hijos que se añaden.
    - Los colores de la página salen del tema: se le pasan como variables CSS. Los
      translúcidos de Qt ('#aarrggbb') se convierten al orden de CSS ('#rrggbbaa').
    - La página solo puede navegar dentro de su esquema: nunca abre una web.

Soltar tarjetas (comprobado en la fase 0): los eventos de arrastre NO llegan a la vista
web ni a la página, sino a un widget interno de la vista. Se recogen con un filtro de
eventos en sus hijos ('_WebView'); si el arrastre trae tarjetas de la cuadrícula
('application/x-arca-media-ids') y está permitido, se acepta sin pasarlo a Chromium, se
pinta en la página dónde caería y, al soltar, la página traduce el píxel a coordenadas.

Botones laterales del ratón («atrás» y «adelante»; 19/11/2026): también llegan a un
widget interno, que se queda con ellos (Chromium navegaría por el historial de la
página). El mismo filtro los aparta y los reenvía a la vista, desde la que suben por sus
padres hasta la página del mapa: allí el 'CenterViewController' cambia de vista.

1.11.1 Comentario: la negrita a 600, en docs/DECISIONES.md (su trampa sale de docs/TRAMPAS.md).
1.11.0 La fuente de la página, del tema: '_theme_fonts' (la familia, los tamaños y la
       negrita de 'theme_fonts', como variables '--arca-font-*'), en 'init' junto a los
       colores (GEN 21.4).
1.10.1 La chincheta, con su relleno, su borde y su punto, y su halo ('search-pin',
       'search-pin-dark' y 'search-pin-halo'; antes, 'pin-border').
1.10.0 'set_search_pin' ('setSearchPin' de la página): la chincheta del lugar encontrado con
       la caja de búsqueda, con sus colores ('search-pin' y 'pin-border'; GEN 8.4c).
1.9.0 'set_track_cursor(..., waypoint_tip=)': el tercer argumento de 'setTrackCursor'.
1.8.0 Botones laterales del ratón: no van a Chromium; '_WebView' los reenvía a la vista,
      para que lleguen a la página del mapa (cambiar de vista; lo pidió el autor).
1.7.0 El botón «Encuadrar» (encima del zoom): su texto y su aviso ('fit_requested');
      'DEFAULT_VIEW' pasa a 'map_types.py' (se sigue pudiendo importar de aquí).
1.6.0 'set_track_colors': los colores de los tracks que elige el usuario (Opciones > Tracks).
1.5.0 'set_track_range': el tramo elegido en el perfil, en ámbar encima del track (paso 5.3b).
1.4.0 'set_waypoints': los puntos de interés del track activo (paso 4.3b).
1.3.0 Al verse y al cambiar de tamaño, la página vuelve a medir su espacio ('refreshSize'):
      al pasar del mapa de un módulo al de otro, se quedaba pintado solo en parte hasta
      moverlo (lo vio el autor el 13/11/2026).
1.2.1 La revisión de los widgets internos ya no falla si la vista se destruye antes
      (al cerrar la aplicación).
1.2.0 Paso 1.5: soltar tarjetas, arrastrar las fotos sueltas, vista previa y botón
      derecho. Con esto cumple todo el contrato de 'MapBackend'.
1.1.0 Tracks (paso 1.4): líneas con borde claro, track activo, punto señalado y avisos
      de clic y de punto bajo el ratón; colores de los tracks y del texto emergente.
1.0.0 Primera versión (docs/MOD_TRACKS.md, paso 1.3): capas, marcadores agrupados con
      miniatura, selección, encuadre.
"""

__version__ = "1.11.1"
__all__ = ["DEFAULT_VIEW", "WebMapBackend", "css_color", "marker_payload", "track_payload"]

# Librerías estándar
import json
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import QCoreApplication, QEvent, QObject, QPoint, QPointF, Qt, QTimer, QUrl
from qtpy.QtGui import QColor, QMouseEvent, QResizeEvent, QShowEvent
from qtpy.QtWebChannel import QWebChannel
from qtpy.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from qtpy.QtWebEngineWidgets import QWebEngineView
from qtpy.QtWidgets import QVBoxLayout, QWidget

# Módulos del proyecto
from core.maps.tile_layers import TileLayer
from ui_helpers.helpers.theme_fonts import FONT_FAMILY, FONT_SIZES, SEMIBOLD_CSS
from ui_helpers.helpers.ui_theme import CARD_COLORS, COLORS
from ui_helpers.map.map_backend import MapBackend
from ui_helpers.map.map_scheme import SCHEME, START_URL, shared_handler
from ui_helpers.map.map_types import (
    DEFAULT_VIEW,
    MapBounds,
    MapHit,
    MapMarker,
    MapMode,
    MapTrack,
    MapViewport,
    MapWaypoint,
    Position,
    is_valid_position,
)
from ui_helpers.map.web_bridge import MapBridge
from ui_helpers.models.media_mime import MediaDrag, decode_media_ids

# Espera tras verse o cambiar de tamaño antes de que la página vuelva a medir su espacio
_REFRESH_SIZE_MS = 60

# Eventos de un arrastre
_DRAG_EVENTS = (
    QEvent.Type.DragEnter,
    QEvent.Type.DragMove,
    QEvent.Type.DragLeave,
    QEvent.Type.Drop,
)
# Botones laterales del ratón («atrás» y «adelante») y sus eventos: no van a Chromium sino
# a la página del mapa, que cambia de vista con ellos ('_WebView._pass_side_button')
_SIDE_BUTTONS = (Qt.MouseButton.BackButton, Qt.MouseButton.ForwardButton)
_BUTTON_EVENTS = (
    QEvent.Type.MouseButtonPress,
    QEvent.Type.MouseButtonRelease,
    QEvent.Type.MouseButtonDblClick,
)

# Textos de los botones del mapa (al pasar el ratón): el zoom y «Encuadrar»
_TEXTS = {
    "zoom_in": "Acercar",
    "zoom_out": "Alejar",
    "fit": "Encuadrar la selección (o todo)",
}


def css_color(color: str) -> str:
    """Un color del tema en el formato de CSS: Qt escribe los translúcidos '#aarrggbb'
    y CSS los quiere '#rrggbbaa'. Los opacos ('#rrggbb') no cambian."""
    if len(color) == 9 and color.startswith("#"):
        return f"#{color[3:]}{color[1:3]}"
    return color


def _theme_colors() -> dict[str, str]:
    """Variables CSS de la página ('--arca-<nombre>'), todas del tema."""
    return {
        "bg": css_color(CARD_COLORS.grid_bg),  # fondo sin tesela: el de la cuadrícula
        "panel": css_color(COLORS.bg_panel),
        "hover": css_color(COLORS.bg_hover),
        "line": css_color(COLORS.line),
        "text": css_color(COLORS.text),
        "text-dim": css_color(COLORS.text_dim),
        "text-disabled": css_color(COLORS.text_disabled),
        "accent": css_color(COLORS.accent),
        "text-on-accent": css_color(COLORS.text_on_accent),
        "shadow": css_color(COLORS.shadow),
        "tooltip": css_color(COLORS.bg_tooltip),
        "track": css_color(COLORS.map_track),
        "track-active": css_color(COLORS.map_track_active),
        "track-halo": css_color(COLORS.map_track_halo),
        # La chincheta del lugar buscado: el relleno, el borde y el punto, y el halo
        "search-pin": css_color(COLORS.map_search_pin),
        "search-pin-dark": css_color(COLORS.map_search_pin_dark),
        "search-pin-halo": css_color(COLORS.map_search_pin_halo),
    }


def _theme_fonts() -> dict[str, str]:
    """Variables CSS de la fuente de la página ('--arca-<nombre>'), de 'theme_fonts': la
    familia (sus archivos los declara 'arca_map.css' y los sirve 'map_scheme'), los
    tamaños en px y la negrita, siempre 600 (docs/DECISIONES.md, 24/11/2026)."""
    return {
        "font-family": f'"{FONT_FAMILY}", sans-serif',
        "font-size": f"{FONT_SIZES.base}px",
        "font-size-count": f"{FONT_SIZES.map_count}px",
        "font-size-zoom": f"{FONT_SIZES.map_zoom_sign}px",
        "font-weight-semibold": str(SEMIBOLD_CSS),
    }


def marker_payload(markers: Sequence[MapMarker]) -> list[list]:
    """Los marcadores como los espera la página: [id, lat, lon, tipo, miniatura (1/0)]."""
    return [
        [m.media_id, m.latitude, m.longitude, m.media_type, 1 if m.has_thumbnail else 0]
        for m in markers
    ]


def track_payload(track: MapTrack) -> dict:
    """Un track como lo espera la página: cada segmento, una lista plana
    [lat, lon, lat, lon...] con 6 decimales (unos 10 cm: de sobra, y la mitad de texto)."""
    return {
        "id": track.track_id,
        "name": track.name,
        "detailed": track.detailed,
        "segments": [
            [round(value, 6) for point in segment for value in point]
            for segment in track.segments
        ],
    }


class _MapPage(QWebEnginePage):
    """Página del mapa: sus mensajes van al registro y no sale de su esquema."""

    def javaScriptConsoleMessage(  # nombre de Qt
        self, level: object, message: str, line: int, source: str
    ) -> None:
        text = f"Mapa (página): {message} ({Path(source).name}:{line})"
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            logger.error(text)
        else:
            logger.debug(text)

    def acceptNavigationRequest(  # nombre de Qt
        self, url: QUrl, _navigation_type: object, _is_main_frame: bool
    ) -> bool:
        return url.scheme() == SCHEME


class _WebView(QWebEngineView):
    """Vista web que no coge el teclado, ni ella ni los widgets que crea por dentro, y
    que enseña a 'drag_handler' los arrastres que llegan a esos widgets.

    'drag_handler(evento, desplazamiento)' devuelve True si se queda el evento; el
    desplazamiento es la esquina del widget que lo recibió, en coordenadas de la vista.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._seen: set[int] = set()
        self.drag_handler: Callable[[QEvent, QPoint], bool] | None = None
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def watch_children(self, *_args: object) -> None:
        """Quita el foco a los widgets internos que aún no se hayan visto."""
        proxy = self.focusProxy()
        for child in [*self.findChildren(QWidget), *([proxy] if proxy is not None else [])]:
            if id(child) in self._seen:
                continue
            self._seen.add(id(child))
            child.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            child.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # nombre de Qt
        if (
            event.type() in _BUTTON_EVENTS
            and event.button() in _SIDE_BUTTONS
            and isinstance(watched, QWidget)
        ):
            self._pass_side_button(event, watched.mapTo(self, QPoint(0, 0)))
            return True  # Chromium no lo ve (navegaría por el historial de la página)
        if (
            event.type() in _DRAG_EVENTS
            and self.drag_handler is not None
            and isinstance(watched, QWidget)
            and self.drag_handler(event, watched.mapTo(self, QPoint(0, 0)))
        ):
            return True
        return super().eventFilter(watched, event)

    def _pass_side_button(self, event: QMouseEvent, offset: QPoint) -> None:
        """Reenvía a la vista un botón lateral que llegó a un widget interno.

        La vista no lo usa: Qt lo pasa a sus padres, como en cualquier widget, hasta la
        página del mapa, donde el 'CenterViewController' cambia de vista con él.
        'offset' es la esquina del widget que lo recibió, en coordenadas de la vista.
        """
        copy = QMouseEvent(
            event.type(),
            event.position() + QPointF(offset),
            event.globalPosition(),
            event.button(),
            event.buttons(),
            event.modifiers(),
        )
        QCoreApplication.sendEvent(self, copy)

    # Por si en otra versión de Qt o en otro sistema los arrastres llegan a la vista
    def dragEnterEvent(self, event: QEvent) -> None:  # nombre de Qt
        if not (self.drag_handler and self.drag_handler(event, QPoint(0, 0))):
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event: QEvent) -> None:  # nombre de Qt
        if not (self.drag_handler and self.drag_handler(event, QPoint(0, 0))):
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event: QEvent) -> None:  # nombre de Qt
        if not (self.drag_handler and self.drag_handler(event, QPoint(0, 0))):
            super().dragLeaveEvent(event)

    def dropEvent(self, event: QEvent) -> None:  # nombre de Qt
        if not (self.drag_handler and self.drag_handler(event, QPoint(0, 0))):
            super().dropEvent(event)

    def childEvent(self, event: QEvent) -> None:  # nombre de Qt
        super().childEvent(event)
        if event.type() == QEvent.Type.ChildAdded:
            # El hijo aún no está construido del todo: se mira al volver al bucle de eventos.
            # Con 'self' como contexto, si la vista se destruye antes, no se llama
            QTimer.singleShot(0, self, self.watch_children)


class WebMapBackend(MapBackend):
    """El mapa con QtWebEngine + Leaflet (ver el docstring del archivo)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ready = False
        self._viewport: MapViewport | None = None
        self._drop_enabled = False
        self._dragging = False  # hay tarjetas arrastrándose por encima
        self._handler = shared_handler()

        # La página vuelve a medir su espacio al poco de verse o de cambiar de tamaño
        self._size_timer = QTimer(self)
        self._size_timer.setSingleShot(True)
        self._size_timer.setInterval(_REFRESH_SIZE_MS)
        self._size_timer.timeout.connect(self._refresh_size)

        self._view = _WebView(self)
        self._view.drag_handler = self._handle_drag
        self._page = _MapPage(QWebEngineProfile.defaultProfile(), self._view)
        # Fondo del tema mientras la página carga (sin esto, un destello blanco)
        self._page.setBackgroundColor(QColor(CARD_COLORS.grid_bg))
        self._bridge = MapBridge(self)
        channel = QWebChannel(self._page)
        channel.registerObject("bridge", self._bridge)
        self._page.setWebChannel(channel)
        self._view.setPage(self._page)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._view)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._bridge.loaded.connect(self._on_page_loaded)
        self._bridge.ready.connect(self._on_map_ready)
        self._bridge.viewport_changed.connect(self._on_viewport)
        self._bridge.selection_requested.connect(self.selection_requested)
        self._bridge.marker_activated.connect(self.marker_activated)
        self._bridge.track_clicked.connect(self.track_clicked)
        self._bridge.track_hovered.connect(self.track_hovered)
        self._bridge.markers_moved.connect(self.markers_moved)
        self._bridge.context_menu_requested.connect(self._on_context_menu)
        self._bridge.fit_requested.connect(self.fit_requested)
        self._page.loadFinished.connect(self._on_load_finished)
        self._page.renderProcessTerminated.connect(self._on_render_terminated)

        self._view.load(QUrl(START_URL))
        self._view.watch_children()

    # -------------------------------------------------------------------------
    # Arranque y fallos
    # -------------------------------------------------------------------------

    def _call(self, function: str, *arguments: object) -> None:
        """Llama a una función de la página. Los argumentos viajan SIEMPRE como JSON:
        nunca se compone JavaScript con textos que vengan de fuera."""
        code = f"arca.{function}({', '.join(json.dumps(argument) for argument in arguments)})"
        self._page.runJavaScript(code)

    def _on_page_loaded(self) -> None:
        self._call(
            "init",
            {
                "colors": _theme_colors(),
                "fonts": _theme_fonts(),
                "texts": _TEXTS,
                "view": list(DEFAULT_VIEW),
            },
        )

    def _on_map_ready(self) -> None:
        self._ready = True
        self._view.watch_children()
        self.ready.emit()

    def _on_load_finished(self, ok: bool) -> None:
        self._view.watch_children()
        if not ok:
            self._fail("la página del mapa no se ha podido cargar")

    def _on_render_terminated(self, _status: object, exit_code: int) -> None:
        self._fail(f"el proceso que pinta el mapa ha terminado (código {exit_code})")

    def _fail(self, reason: str) -> None:
        self._ready = False
        self._viewport = None
        logger.error(f"Mapa: {reason}.")
        self.load_failed.emit(reason)

    def showEvent(self, event: QShowEvent) -> None:  # nombre de Qt
        super().showEvent(event)
        self._size_timer.start()

    def resizeEvent(self, event: QResizeEvent) -> None:  # nombre de Qt
        super().resizeEvent(event)
        self._size_timer.start()

    def _refresh_size(self) -> None:
        if self._ready:
            self._call("refreshSize")

    def _on_viewport(self, viewport: MapViewport) -> None:
        self._viewport = viewport
        self.viewport_changed.emit(viewport)

    def _on_context_menu(self, hit: MapHit, x: int, y: int) -> None:
        """Botón derecho en la página: el punto pasa a coordenadas de pantalla."""
        self.context_menu_requested.emit(hit, self._view.mapToGlobal(QPoint(x, y)))

    # -------------------------------------------------------------------------
    # Arrastre de tarjetas de la cuadrícula
    # -------------------------------------------------------------------------

    def _handle_drag(self, event: QEvent, offset: QPoint) -> bool:
        """Atiende un evento de arrastre si trae tarjetas y se pueden soltar. True = atendido
        (no pasa a Chromium); False = no es cosa del mapa."""
        kind = event.type()
        if kind == QEvent.Type.DragLeave:
            if not self._dragging:
                return False
            self._dragging = False
            self._call("setDropCursor", None, None)
            return True
        drag = decode_media_ids(event.mimeData())
        if drag is None:
            return False  # no son tarjetas: que lo decida la vista web
        if not (self._drop_enabled and self._ready):
            # Son tarjetas, pero aquí no se pueden soltar: se rechazan (cursor de
            # prohibido). Si pasaran a Chromium, las aceptaría sin hacer nada con ellas
            event.ignore()
            return True
        position = event.position()
        x, y = position.x() + offset.x(), position.y() + offset.y()
        event.acceptProposedAction()
        if kind in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            self._dragging = True
            self._call("setDropCursor", x, y)
            return True
        # Soltada: la página dice a qué coordenadas corresponde ese píxel. La respuesta
        # vuelve como texto JSON (una lista de JavaScript no llega bien a Python)
        self._dragging = False
        self._page.runJavaScript(
            f"JSON.stringify(arca.dropPoint({json.dumps(x)}, {json.dumps(y)}))",
            0,
            partial(self._on_drop_point, drag),
        )
        return True

    def _on_drop_point(self, drag: MediaDrag, result: object) -> None:
        try:
            latitude, longitude = (float(value) for value in json.loads(result))
        except (TypeError, ValueError):
            logger.warning("Mapa: no se ha podido saber dónde se han soltado las tarjetas.")
            return
        if is_valid_position(latitude, longitude):
            self.media_dropped.emit(drag, latitude, longitude)

    # -------------------------------------------------------------------------
    # Contrato de MapBackend
    # -------------------------------------------------------------------------

    def set_markers(self, markers: Sequence[MapMarker]) -> None:
        self._call("setMarkers", marker_payload(markers))

    def update_markers(self, markers: Sequence[MapMarker]) -> None:
        self._call("updateMarkers", marker_payload(markers))

    def remove_markers(self, media_ids: Sequence[int]) -> None:
        self._call("removeMarkers", [int(media_id) for media_id in media_ids])

    def set_selected_ids(self, media_ids: Sequence[int]) -> None:
        self._call("setSelected", [int(media_id) for media_id in media_ids])

    def set_preview_markers(self, markers: Sequence[MapMarker]) -> None:
        self._call("setPreviewMarkers", [[m.media_id, m.latitude, m.longitude] for m in markers])

    def set_thumbnail_provider(self, provider: Callable[[int], Path | None] | None) -> None:
        self._handler.set_thumbnail_provider(provider)

    def set_tracks(self, tracks: Sequence[MapTrack]) -> None:
        self._call("setTracks", [track_payload(track) for track in tracks])

    def set_track_geometry(self, track: MapTrack) -> None:
        self._call("setTrackGeometry", track_payload(track))

    def set_active_track(self, track_id: int | None) -> None:
        self._call("setActiveTrack", track_id)

    def set_track_cursor(
        self, track_id: int, point_index: int | None, *, waypoint_tip: bool = False
    ) -> None:
        self._call("setTrackCursor", track_id, point_index, waypoint_tip)

    def set_track_range(self, track_id: int | None, first: int, last: int) -> None:
        self._call("setTrackRange", track_id, first, last)

    def set_track_colors(self, track: str, active: str) -> None:
        self._call("setTrackColors", css_color(track), css_color(active))

    def set_waypoints(self, waypoints: Sequence[MapWaypoint]) -> None:
        self._call(
            "setWaypoints",
            [[round(w.latitude, 6), round(w.longitude, 6), w.name, w.description] for w in waypoints],
        )

    def set_search_pin(self, position: Position | None) -> None:
        if position is None:
            self._call("setSearchPin", None)
        else:
            self._call("setSearchPin", [round(position[0], 7), round(position[1], 7)])

    def fit_bounds(self, bounds: MapBounds, *, animate: bool = True) -> None:
        self._call("fitBounds", bounds.south, bounds.west, bounds.north, bounds.east, animate)

    def set_view(self, latitude: float, longitude: float, zoom: float | None = None) -> None:
        self._call("setView", latitude, longitude, zoom)

    def viewport(self) -> MapViewport | None:
        return self._viewport

    def set_layers(self, layers: Sequence[TileLayer]) -> None:
        self._handler.set_layers(layers)
        self._call(
            "setLayers",
            [
                {
                    "key": layer.key,
                    "attribution": layer.attribution,
                    "min_zoom": layer.min_zoom,
                    "max_zoom": layer.max_zoom,
                }
                for layer in layers
            ],
        )

    def set_base_layer(self, key: str) -> None:
        self._call("setBaseLayer", key)

    def set_mode(self, mode: MapMode) -> None:
        if mode is not MapMode.BROWSE:
            raise NotImplementedError(f"Modo del mapa sin implementar: {mode}")

    def set_drop_enabled(self, enabled: bool) -> None:
        self._drop_enabled = enabled
        self._call("setDropEnabled", enabled)

    def clear(self) -> None:
        self._call("clear")
