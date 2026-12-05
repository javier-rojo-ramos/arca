"""Vigilante del hilo principal: apunta en el registro cada vez que la interfaz se queda
bloqueada, con lo que estaba haciendo en ese momento (bloque 4 de docs/AUDITORIA.md).

Qué hace:
    - Un temporizador de Qt «late» cada 'tick_ms' (20 ms) en el hilo principal. Si entre un
      latido y el siguiente pasa bastante más de lo previsto, el hilo principal ha estado
      ocupado (una consulta, un cálculo, un pintado largo...) y la ventana, sin responder:
      es un BLOQUEO, y se apunta si llega a 'threshold_ms' (50 ms por defecto).
    - Un hilo de Python aparte mira cada 10 ms cuánto hace del último latido y, mientras el
      hilo principal está bloqueado, toma muestras de su PILA ('sys._current_frames'): así
      se sabe qué lo bloquea mientras ocurre, no después. Las muestras iguales se juntan.
    - Al desbloquearse, el propio latido apunta en el registro la duración, DÓNDE se fue el
      tiempo (la función más interna del proyecto de cada muestra) y la pila más repetida.
      Al terminar ('stop', al cerrar la aplicación), un resumen: cuántos bloqueos, de qué
      duración y dónde se fue el tiempo.

Cómo se usa: arrancar con el argumento '--vigilante' (o '--vigilante=100', con otro umbral
en ms; como mínimo, 20):
    .venv\\Scripts\\python.exe main.py --vigilante
Sin el argumento no se crea nada ('start_stall_watchdog' devuelve None). En 'main.py':
    watchdog = start_stall_watchdog(app)   # antes de crear la ventana
    exit_code = app.exec()
    if watchdog is not None:
        watchdog.stop()

Cómo se lee: en el registro (%LOCALAPPDATA%\\arca\\logs\\arca_<pid>.log), las líneas que
empiezan por «Vigilante:». Las pilas van de fuera adentro, como una traza de Python: la
última línea es lo que se estaba ejecutando. Si la función más interna del proyecto es la
de 'main.py' (en 'app.exec()': «dentro de Qt»), el tiempo se fue en Qt (colocar o pintar
widgets, p. ej.). El primer latido llega al entrar en el bucle de eventos: ese bloqueo es
el ARRANQUE (crear la ventana y abrir el catálogo) y se apunta como tal, aparte.

Limitaciones:
    - Un diálogo modal o un menú abierto NO cuentan como bloqueo: su bucle de eventos sigue
      atendiendo el latido.
    - Lo que corre en Qt (C++) sin soltar el GIL no deja muestrear hasta que lo suelta: las
      muestras pueden llegar tarde o faltar («sin muestras»).
    - Con el equipo en reposo, al volver sale un bloqueo largo sin muestras: no es de la
      aplicación.
    - Cuesta poco (50 latidos por segundo y una comprobación cada 10 ms), pero es una
      herramienta de diagnóstico: solo con el argumento (decidido por el autor el 05/12/2026).

1.0.0 Primera versión (05/12/2026; auditoría, bloque 4, paso 2).

Autoprueba (desde la raíz del proyecto; sin ventana):
    python -m ui_helpers.helpers.ui_stall_watchdog
"""

__version__ = "1.0.0"
__all__ = [
    "DEFAULT_THRESHOLD_MS",
    "DEFAULT_TICK_MS",
    "WATCHDOG_ARGUMENT",
    "Stall",
    "StallWatchdog",
    "start_stall_watchdog",
    "watchdog_threshold",
]

# Librerías estándar
import sys
import threading
import time
from collections import Counter, deque
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import QObject, Qt, QTimer

# Módulos del proyecto
from config.app_paths import APP_DIR

# Argumento de la línea de órdenes que lo activa ('--vigilante' o '--vigilante=<ms>')
WATCHDOG_ARGUMENT = "--vigilante"

# Bloqueos que se apuntan: desde 50 ms (a partir de ahí, un retraso se nota al usar la
# ventana). Por debajo de 20 ms se confundiría con el propio latido
DEFAULT_THRESHOLD_MS = 50
_MIN_THRESHOLD_MS = 20

# Cada cuánto late el temporizador del hilo principal y cada cuánto mira el hilo vigilante
DEFAULT_TICK_MS = 20
_POLL_SECONDS = 0.01

# Lo que se guarda de cada muestra y lo que se escribe en el registro
_MAX_FRAMES = 60  # marcos por muestra (los más internos)
_SHOWN_FRAMES = 14  # marcos de la pila que se escriben (los más internos)
_SHOWN_PLACES = 5  # «dónde» de un bloqueo
_SUMMARY_PLACES = 10  # «dónde» del resumen
_KEPT_STALLS = 1000  # bloqueos que se conservan en 'stalls' (el resumen los cuenta todos)

# Límites de los grupos del resumen, en ms
_BUCKET_EDGES_MS = (100, 250, 1000)

# Un marco de una pila: (archivo, línea, función)
Frame = tuple[str, int, str]

_NO_SAMPLES = "sin muestras"
_INSIDE_QT = "dentro de Qt (el bucle de eventos de main.py)"


@lru_cache(maxsize=4096)
def _is_project(file_name: str) -> bool:
    """True si el archivo es del proyecto (no de la biblioteca estándar ni de '.venv')."""
    # Solo rutas absolutas: los módulos congelados ('<frozen importlib._bootstrap>') y los
    # que PySide lleva dentro ('shibokensupport/feature.py') traen un nombre que, resuelto
    # contra la carpeta actual (la raíz del proyecto), parecería del proyecto
    if not Path(file_name).is_absolute():
        return False
    try:
        parts = Path(file_name).resolve().relative_to(APP_DIR).parts
    except (ValueError, OSError):
        return False
    return bool(parts) and parts[0] not in (".venv", "venv")


@lru_cache(maxsize=4096)
def _short_path(file_name: str) -> str:
    """El archivo, corto: relativo al proyecto, desde 'site-packages' o sus dos últimos
    tramos."""
    path = Path(file_name)
    if _is_project(file_name):
        return path.resolve().relative_to(APP_DIR).as_posix()
    parts = path.parts
    if "site-packages" in parts:
        return "/".join(parts[parts.index("site-packages") + 1 :])
    return "/".join(parts[-2:])


def _frame_text(frame: Frame) -> str:
    file_name, line, function = frame
    return f"{_short_path(file_name)}:{line} {function}"


def _place_of(stack: tuple[Frame, ...]) -> str:
    """La función más interna del proyecto de una pila (sin la línea, para que se junten
    las muestras de una misma función; la línea está en la pila). Si es la de 'main.py'
    (el bucle de eventos), el tiempo se fue dentro de Qt."""
    for file_name, _line, function in reversed(stack):
        if _is_project(file_name):
            short = _short_path(file_name)
            if short == "main.py":
                return _INSIDE_QT
            return f"{short} {function}()"
    return "fuera del proyecto"


@dataclass(frozen=True)
class Stall:
    """Un bloqueo del hilo principal.

    Attributes:
        duration_ms: Cuánto duró, aproximadamente (el hueco entre dos latidos menos lo que
            tarda un latido: ± 'tick_ms').
        startup: True si es el arranque (hasta el primer latido, al entrar en el bucle de
            eventos).
        samples: Las pilas que se vieron mientras duraba, de fuera adentro, con las veces
            que se vio cada una; la más repetida, primero.
    """

    duration_ms: float
    startup: bool
    samples: tuple[tuple[tuple[Frame, ...], int], ...]

    @property
    def sample_count(self) -> int:
        """Cuántas muestras se tomaron."""
        return sum(count for _stack, count in self.samples)

    def places(self) -> list[tuple[str, int]]:
        """Dónde se fue el tiempo: la función más interna del proyecto de cada muestra, con
        sus muestras (la más repetida, primero). Sin muestras, una sola entrada."""
        if not self.samples:
            return [(_NO_SAMPLES, 0)]
        counts: Counter[str] = Counter()
        for stack, count in self.samples:
            counts[_place_of(stack)] += count
        return counts.most_common()

    def place(self) -> str:
        """El sitio donde más tiempo se fue (ver 'places')."""
        return self.places()[0][0]


def _format_stall(stall: Stall) -> str:
    """El texto del registro de un bloqueo: duración, dónde y la pila más repetida."""
    if stall.startup:
        what = "arranque (hasta entrar en el bucle de eventos)"
    else:
        what = "hilo principal bloqueado"
    lines = [f"Vigilante: {what}: {stall.duration_ms:.0f} ms ({stall.sample_count} muestras)"]
    if not stall.samples:
        return lines[0]
    lines.append("  dónde (la función más interna del proyecto de cada muestra):")
    places = stall.places()
    for place, count in places[:_SHOWN_PLACES]:
        lines.append(f"    {count:4d} × {place}")
    if len(places) > _SHOWN_PLACES:
        lines.append(f"    ... y {len(places) - _SHOWN_PLACES} sitios más")
    # La pila más repetida del sitio principal, de fuera adentro
    main_place = places[0][0]
    stack = next(stack for stack, _count in stall.samples if _place_of(stack) == main_place)
    lines.append("  su pila más repetida (de fuera adentro):")
    if len(stack) > _SHOWN_FRAMES:
        lines.append("    ...")
    lines.extend(f"    {_frame_text(frame)}" for frame in stack[-_SHOWN_FRAMES:])
    return "\n".join(lines)


class StallWatchdog(QObject):
    """Vigila el hilo principal y apunta en el registro cada bloqueo (ver el docstring del
    archivo). Crearlo y arrancarlo en el hilo principal.

    Args:
        threshold_ms: Bloqueos que se apuntan, desde estos ms.
        tick_ms: Cada cuánto late el temporizador.
        parent: El dueño Qt (normalmente, la aplicación).
    """

    def __init__(
        self,
        threshold_ms: int = DEFAULT_THRESHOLD_MS,
        *,
        tick_ms: int = DEFAULT_TICK_MS,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._threshold_ms = threshold_ms
        self._tick_ms = tick_ms
        self._main_ident = threading.main_thread().ident

        # Compartido con el hilo vigilante: la hora del último latido (una asignación, que
        # el GIL hace atómica) y las muestras, por la hora del latido tras el que se tomaron
        self._last_tick = time.perf_counter()
        self._lock = threading.Lock()
        self._samples: dict[float, Counter[tuple[Frame, ...]]] = {}
        self._stopping = threading.Event()
        self._thread: threading.Thread | None = None

        self._running = False
        self._waiting_first_tick = False
        self._started_at = 0.0
        self._stopped_at = 0.0

        # Lo que se ha visto (para el resumen)
        self.stalls: deque[Stall] = deque(maxlen=_KEPT_STALLS)
        self._startup_ms: float | None = None
        self._count = 0
        self._longest_ms = 0.0
        self._buckets = [0] * (len(_BUCKET_EDGES_MS) + 1)
        self._ms_by_place: Counter[str] = Counter()
        self._stalls_by_place: Counter[str] = Counter()

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(tick_ms)
        self._timer.timeout.connect(self._on_tick)

    @property
    def threshold_ms(self) -> int:
        """Desde cuántos ms se apunta un bloqueo."""
        return self._threshold_ms

    def start(self) -> None:
        """Empieza a vigilar (el primer latido llegará al entrar en el bucle de eventos)."""
        if self._running:
            return
        self._running = True
        self._waiting_first_tick = True
        self._started_at = self._last_tick = time.perf_counter()
        self._stopping.clear()
        self._thread = threading.Thread(target=self._watch, name="arca-vigilante", daemon=True)
        self._thread.start()
        self._timer.start()

    def stop(self) -> None:
        """Deja de vigilar y apunta el resumen en el registro."""
        if not self._running:
            return
        self._running = False
        self._stopped_at = time.perf_counter()
        self._timer.stop()
        self._stopping.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
        logger.info(self.summary())

    def summary(self) -> str:
        """El resumen: cuántos bloqueos, de qué duración y dónde se fue el tiempo."""
        end = self._stopped_at if not self._running else time.perf_counter()
        minutes = max(0.0, end - self._started_at) / 60 if self._started_at else 0.0
        startup = f" El arranque, {self._startup_ms:.0f} ms." if self._startup_ms else ""
        head = f"Vigilante: resumen de {minutes:.1f} min:"
        if not self._count:
            return f"{head} ningún bloqueo de {self._threshold_ms} ms o más.{startup}"
        edges = _BUCKET_EDGES_MS
        labels = [f"menos de {edges[0]} ms"]
        labels += [f"de {low} a {high} ms" for low, high in pairwise(edges)]
        labels.append(f"{edges[-1]} ms o más")
        groups = "; ".join(
            f"{label}: {count}" for label, count in zip(labels, self._buckets) if count
        )
        lines = [
            (
                f"{head} {self._count} bloqueos de {self._threshold_ms} ms o más ({groups}); "
                f"el mayor, {self._longest_ms:.0f} ms.{startup}"
            ),
            "  dónde se fue el tiempo (la función más interna del proyecto de cada muestra):",
        ]
        for place, total_ms in self._ms_by_place.most_common(_SUMMARY_PLACES):
            stalls = self._stalls_by_place[place]
            lines.append(f"    {total_ms:7.0f} ms en {stalls:3d} bloqueos · {place}")
        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _watch(self) -> None:
        """Hilo vigilante: mientras el hilo principal no late, toma muestras de su pila."""
        # Se muestrea desde la mitad del umbral: un bloqueo que llega justo a él ya tiene
        # alguna muestra (las de uno que se queda corto se descartan en el latido)
        limit = (self._tick_ms + self._threshold_ms / 2) / 1000
        while not self._stopping.wait(_POLL_SECONDS):
            last_tick = self._last_tick
            if time.perf_counter() - last_tick > limit:
                self._sample(last_tick)

    def _sample(self, key: float) -> None:
        """Una muestra de la pila del hilo principal, apuntada con la hora de su latido."""
        frame = sys._current_frames().get(self._main_ident)
        stack: list[Frame] = []
        while frame is not None and len(stack) < _MAX_FRAMES:
            code = frame.f_code
            stack.append((code.co_filename, frame.f_lineno, code.co_name))
            frame = frame.f_back
        del frame
        stack.reverse()  # de fuera adentro, como una traza
        with self._lock:
            self._samples.setdefault(key, Counter())[tuple(stack)] += 1

    def _on_tick(self) -> None:
        """El latido (hilo principal): si ha tardado demasiado, apunta el bloqueo."""
        now = time.perf_counter()
        previous, self._last_tick = self._last_tick, now
        with self._lock:
            samples, self._samples = self._samples, {}
        startup, self._waiting_first_tick = self._waiting_first_tick, False
        late_ms = (now - previous) * 1000 - self._tick_ms
        if startup:
            # (si el bucle de eventos ya estaba libre, el primer latido llega a su hora)
            self._startup_ms = max(0.0, late_ms)
        if late_ms < self._threshold_ms:
            return
        # Solo las muestras de este hueco (alguna puede ser de un latido anterior, tomada
        # justo cuando llegaba)
        counts = samples.get(previous, Counter())
        stall = Stall(late_ms, startup, tuple(counts.most_common()))
        self.stalls.append(stall)
        logger.info(_format_stall(stall))
        if not startup:
            self._add_to_summary(stall)

    def _add_to_summary(self, stall: Stall) -> None:
        self._count += 1
        self._longest_ms = max(self._longest_ms, stall.duration_ms)
        bucket = sum(stall.duration_ms >= edge for edge in _BUCKET_EDGES_MS)
        self._buckets[bucket] += 1
        # El tiempo del bloqueo, repartido entre sus sitios según sus muestras
        places = stall.places()
        total = sum(count for _place, count in places) or 1
        for place, count in places:
            self._ms_by_place[place] += stall.duration_ms * (count or 1) / total
            self._stalls_by_place[place] += 1


def watchdog_threshold(arguments: Sequence[str] | None = None) -> int | None:
    """El umbral pedido en la línea de órdenes: None sin '--vigilante'; con él, 50 ms;
    con '--vigilante=<ms>', esos ms (como mínimo, 20).

    Args:
        arguments: Argumentos de la línea de órdenes (por defecto, 'sys.argv').
    """
    for argument in sys.argv if arguments is None else arguments:
        if argument == WATCHDOG_ARGUMENT:
            return DEFAULT_THRESHOLD_MS
        if argument.startswith(WATCHDOG_ARGUMENT + "="):
            value = argument.split("=", 1)[1]
            try:
                return max(_MIN_THRESHOLD_MS, int(value))
            except ValueError:
                logger.warning(
                    f"Umbral no válido en {argument!r}: se usa el de por defecto, "
                    f"{DEFAULT_THRESHOLD_MS} ms."
                )
                return DEFAULT_THRESHOLD_MS
    return None


def start_stall_watchdog(
    parent: QObject, arguments: Sequence[str] | None = None
) -> StallWatchdog | None:
    """Crea y arranca el vigilante si se ha pedido con '--vigilante'; si no, None.

    Llamar en el hilo principal, antes de crear la ventana (así se mide también el
    arranque) y, al salir del bucle de eventos, 'stop()' (apunta el resumen).

    Args:
        parent: El dueño Qt del vigilante (la aplicación).
        arguments: Argumentos de la línea de órdenes (por defecto, 'sys.argv').
    """
    threshold = watchdog_threshold(arguments)
    if threshold is None:
        return None
    watchdog = StallWatchdog(threshold, parent=parent)
    watchdog.start()
    logger.info(
        f"Vigilante activado: se apuntan los bloqueos del hilo principal de {threshold} ms "
        "o más."
    )
    return watchdog


if __name__ == "__main__":
    # Autoprueba SIN ventana (solo un QCoreApplication). Ejecutar desde la raíz:
    #   python -m ui_helpers.helpers.ui_stall_watchdog
    # Las duraciones se comprueban con margen: las autopruebas corren a la vez y el equipo
    # puede ir cargado.
    from qtpy.QtCore import QCoreApplication

    app = QCoreApplication(sys.argv[:1])

    # 1. El argumento
    assert watchdog_threshold(["main.py"]) is None
    assert watchdog_threshold(["main.py", "--sin-gpu"]) is None
    assert watchdog_threshold(["main.py", WATCHDOG_ARGUMENT]) == DEFAULT_THRESHOLD_MS
    assert watchdog_threshold(["main.py", "--vigilante=120"]) == 120
    assert watchdog_threshold(["main.py", "--vigilante=5"]) == _MIN_THRESHOLD_MS
    assert watchdog_threshold(["main.py", "--vigilante=mucho"]) == DEFAULT_THRESHOLD_MS
    assert start_stall_watchdog(app, ["main.py"]) is None
    print("1. El argumento '--vigilante' (y su umbral): correcto")

    # 2. Rutas cortas y «dónde» de una pila
    project_file = str(APP_DIR / "controllers" / "inspector_controller.py")
    library_file = str(APP_DIR / ".venv" / "Lib" / "site-packages" / "qtpy" / "QtCore.py")
    main_file = str(APP_DIR / "main.py")
    assert _is_project(project_file) and not _is_project(library_file)
    assert _short_path(project_file) == "controllers/inspector_controller.py"
    assert _short_path(library_file) == "qtpy/QtCore.py"
    assert not _is_project(str(Path(sys.executable)))
    # Nombres que no son rutas absolutas: aunque se resuelvan dentro del proyecto, no lo son
    assert not _is_project("<frozen importlib._bootstrap>")
    assert not _is_project("shibokensupport/feature.py")
    assert _short_path("<frozen importlib._bootstrap>") == "<frozen importlib._bootstrap>"
    in_code = ((main_file, 132, "main"), (project_file, 272, "_selected_ids"), (library_file, 9, "x"))
    in_qt = ((main_file, 132, "main"), (library_file, 9, "x"))
    stall = Stall(80.0, False, ((in_code, 3), (in_qt, 1)))
    assert stall.sample_count == 4
    assert stall.place() == "controllers/inspector_controller.py _selected_ids()"
    assert stall.places()[1] == (_INSIDE_QT, 1)
    assert Stall(80.0, False, ()).place() == _NO_SAMPLES
    # Dos líneas de una misma función, un solo sitio
    other_line = ((main_file, 132, "main"), (project_file, 275, "_selected_ids"))
    assert Stall(80.0, False, ((in_code, 2), (other_line, 1))).places() == [
        ("controllers/inspector_controller.py _selected_ids()", 3)
    ]
    text = _format_stall(stall)
    assert text.startswith("Vigilante: hilo principal bloqueado: 80 ms (4 muestras)")
    assert text.splitlines()[-1] == "    qtpy/QtCore.py:9 x"
    assert "ningún bloqueo de 50 ms o más" in StallWatchdog(50).summary()
    print("2. Rutas cortas, «dónde» y el texto de un bloqueo: correctos")

    # 3. De verdad, con el bucle de eventos: un bloqueo que suelta el GIL (time.sleep) y
    #    otro que lo retiene (un bucle de Python, que lo cede cada 5 ms)
    def _block_sleeping() -> None:
        time.sleep(0.3)

    def _block_busy() -> None:
        end = time.perf_counter() + 0.2
        while time.perf_counter() < end:
            pass

    logged: list[str] = []
    sink = logger.add(logged.append, level="INFO", format="{message}")
    watchdog = start_stall_watchdog(app, ["main.py", "--vigilante=50"])
    assert watchdog is not None and watchdog.threshold_ms == 50
    QTimer.singleShot(150, _block_sleeping)
    QTimer.singleShot(700, _block_busy)
    QTimer.singleShot(1200, app.quit)
    app.exec()
    watchdog.stop()
    watchdog.stop()  # dos veces, sin efecto
    logger.remove(sink)
    assert watchdog._thread is not None and not watchdog._thread.is_alive()

    def stalls_in(function: str) -> list[Stall]:
        return [
            stall
            for stall in watchdog.stalls
            if any(frame[2] == function for stack, _count in stall.samples for frame in stack)
        ]

    sleeping, busy = stalls_in("_block_sleeping"), stalls_in("_block_busy")
    assert len(sleeping) == 1 and 250 <= sleeping[0].duration_ms < 1500, sleeping
    assert len(busy) == 1 and 150 <= busy[0].duration_ms < 1500, busy
    here = "ui_helpers/helpers/ui_stall_watchdog.py"
    assert sleeping[0].place() == f"{here} _block_sleeping()", sleeping[0].places()
    # (alguna muestra puede caer justo al terminar, ya en quien lo llamó: no se cuentan)
    assert busy[0].place() == f"{here} _block_busy()", busy[0].places()
    assert sum("Vigilante: hilo principal bloqueado" in line for line in logged) >= 2
    summary = logged[-1]
    assert summary.startswith("Vigilante: resumen de") and "_block_sleeping" in summary, summary
    print(
        f"3. Bloqueos vistos: {sleeping[0].duration_ms:.0f} ms con time.sleep "
        f"({sleeping[0].sample_count} muestras) y {busy[0].duration_ms:.0f} ms con un bucle "
        f"de Python ({busy[0].sample_count} muestras), con su sitio y el resumen"
    )

    print("Autoprueba finalizada correctamente.")
