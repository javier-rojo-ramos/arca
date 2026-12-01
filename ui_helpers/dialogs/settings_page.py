"""La base de las páginas de la ventana de opciones ('SettingsPage') y lo que comparten.

Cada página es una sección de la columna izquierda de 'SettingsDialog'
('settings_dialog.py'), en su propio archivo ('xxx_settings_page.py'), y hereda de
'SettingsPage', que pone la cabecera (el título y una raya) y deja 'self.body' para sus
controles, en el orden en que se añaden. Cada página sabe:
    - 'load()': poner en sus controles lo que hay en settings.json.
    - 'save()': guardar en settings.json lo que el usuario cambió y devolver qué claves
      han cambiado (el controlador reacciona a eso).

Para que todas las páginas se monten igual (y sea fácil añadir o mover algo), la base
pone las piezas comunes:
    - 'add_heading(texto)': el título de un apartado, con su aire encima.
    - 'add_checkbox(clave, texto, ayuda, default=)': una opción de sí o no con su ayuda;
      la base la carga y la guarda sola. La mayoría de las opciones son así.
    - 'make_help_label(texto, indent=)': la ayuda de cualquier otro control; sangrada
      (debajo de una casilla o un botón de opción) o sin sangrar (debajo de una lista...).
Una opción de otro tipo (un desplegable, unos botones de opción...) se crea a mano y se
carga y se guarda en 'load()' y 'save()' de su página, que llaman a los de la base.

Lo que tarda (recorrer una carpeta para saber lo que ocupa, vaciar una caché) no puede ir
en el hilo principal: 'run_in_background(tarea, al_terminar)' la ejecuta en un hilo aparte
y entrega el resultado en el hilo principal; si la ventana se cierra antes, no pasa nada.
Para una respuesta que llega sola más tarde (una consulta con 'execute_async'), lo mismo
con 'safe_callback(al_terminar)': la función que se le pasa como 'on_result'.

Uso:
    class XxxPage(SettingsPage):
        title = "Xxx"
        icon = AppIcons.XXX

        def __init__(self, config, context, parent=None):
            super().__init__(config, context, parent)
            self.add_heading("Un apartado")
            self.check_algo = self.add_checkbox(SETTING_ALGO, "Hacer algo", "Ayuda…")
            self.body.addWidget(...)  # otros controles

        def _measure(self):
            # 'size_bytes', en otro hilo; '_on_size(resultado)', después, en el principal
            self.run_in_background(store.size_bytes, self._on_size)

    escape_text(ruta)       # un texto para una etiqueta con formato ('<', '&'...)

Estaban en 'settings_dialog.py' hasta su 1.9.1. Se separaron para que cada página tenga
su archivo y ninguna importe de la ventana (antes, las que tenían archivo propio importaban
'SettingsPage' de 'settings_dialog.py', que a su vez las importaba al final).

1.4.0 'safe_callback': una respuesta que llega más tarde (de la base de datos), solo si la
      página sigue abierta; 'run_in_background' la usa (CAT 7.2b).
1.3.0 'run_in_background': lo que tarda, en un hilo aparte, con el resultado en el hilo
      principal (antes, '_Relay' e '_in_background' de 'map_settings_page.py', tal cual;
      para que lo use también la página «Catálogo»; CAT 7.2a).
1.2.0 Las piezas comunes de las páginas: 'add_heading', 'add_checkbox' (la base carga y
      guarda sus casillas; sustituye a '_load_bool' y '_save_bool') y 'make_help_label(...,
      indent=False)'. Una casilla se guarda solo si cambia lo que se aplica (antes, también
      si lo guardado no era un sí o un no). Con autoprueba (30/11/2026; GEN 23.3).
1.1.0 El contenido de la página, desplazable ('scroll_area'): si no cabe, se baja o se
      agranda la ventana; la cabecera (el título y la raya), fija. Cabiendo, se ve igual
      que antes (30/11/2026; docs/PENDIENTE.md, GEN 23.2).
1.0.0 Primera versión (30/11/2026; docs/PENDIENTE.md, GEN 23.1): 'SettingsPage' y
      'escape_text' (antes '_escape'), tal cual, de 'settings_dialog.py'.

Prueba rápida (desde la raíz del proyecto; no abre ninguna ventana):
    python -m ui_helpers.dialogs.settings_page
"""

__version__ = "1.4.0"
__all__ = ["SettingsPage", "escape_text"]

# Librerías estándar
import threading
from collections.abc import Callable
from typing import Any, ClassVar

# Librerías de terceros (Qt)
from qtpy.QtCore import QObject, Qt, Signal
from qtpy.QtWidgets import QCheckBox, QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

# Módulos del proyecto
from config.app_constants import AppIcons
from ui_helpers.helpers.theme_fonts import FONT_SIZES, rich_text, ui_font

# Margen de la cabecera y del contenido a los lados de la página (px)
_SIDE_MARGIN = 16
# Aire encima del título de un apartado que no es lo primero de la página (px)
_HEADING_SPACING = 6
# Sangrado de una ayuda: alineada con el texto de la casilla o del botón de encima (px)
_HELP_INDENT = 22


class _Relay(QObject):
    """Lleva al hilo principal el resultado de una tarea en segundo plano y se borra al
    entregarlo. Es hija de la página: si la página se cierra antes, se va con ella y el
    resultado se pierde sin error (ver 'SettingsPage.run_in_background')."""

    done = Signal(object)

    def __init__(self, on_done: Callable[[object], None], parent: QObject) -> None:
        super().__init__(parent)
        self._on_done = on_done
        # Un método de este objeto, que vive en el hilo principal: la señal, emitida desde
        # el hilo de la tarea, llega en cola al principal
        self.done.connect(self._deliver)

    def _deliver(self, result: object) -> None:
        self.deleteLater()
        self._on_done(result)


class SettingsPage(QWidget):
    """Una sección de la ventana de opciones (clase base).

    Attributes:
        title: Nombre de la sección (columna izquierda y cabecera de la página).
        icon: Ruta del icono SVG (una constante de 'AppIcons').
    """

    title: ClassVar[str] = ""
    icon: ClassVar[str] = AppIcons.SETTINGS

    def __init__(self, config: Any, context: dict[str, Any], parent: QWidget | None = None) -> None:
        """Crea la página con su cabecera; las subclases añaden sus controles a 'self.body'.

        Args:
            config: Gestor de settings.json ('ConfigManager').
            context: Datos de la aplicación que la página puede mostrar (p. ej. la
                carpeta del catálogo abierto).
            parent: Widget padre.
        """
        super().__init__(parent)
        self.config = config
        self.context = context
        # Las opciones de sí o no de 'add_checkbox': (clave, casilla, valor por defecto)
        self._checkbox_options: list[tuple[str, QCheckBox, bool]] = []

        # Sin margen a los lados: la barra de desplazamiento, pegada al borde derecho. Los
        # 16 px de los lados, en la cabecera y en el contenido (como antes de desplazarse)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 12, 0, 12)
        layout.setSpacing(10)

        # La cabecera, fija: no se desplaza con el contenido
        head = QVBoxLayout()
        head.setContentsMargins(_SIDE_MARGIN, 0, _SIDE_MARGIN, 0)
        head.setSpacing(10)
        header = QLabel(self.title)
        header.setFont(ui_font(FONT_SIZES.settings_header, semibold=True))
        head.addWidget(header)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        head.addWidget(line)
        layout.addLayout(head)

        # El contenido, desplazable: una opción nueva solo alarga la página (se baja, o se
        # agranda la ventana). Las barras salen solo si no cabe (GEN 23.2)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)  # a lo ancho, el de la ventana
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(_SIDE_MARGIN, 0, _SIDE_MARGIN, 0)
        content_layout.setSpacing(0)

        # Las subclases añaden aquí sus controles
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        content_layout.addLayout(self.body)
        content_layout.addStretch(1)
        self.scroll_area.setWidget(content)
        layout.addWidget(self.scroll_area, 1)

    # -------------------------------------------------------------------------
    # Para montar la página (en el '__init__' de cada una, en el orden en que se ven)
    # -------------------------------------------------------------------------

    def add_heading(self, text: str) -> QLabel:
        """Pone el título de un apartado de la página (en SemiBold), con un poco de aire
        encima si no es lo primero. Devuelve la etiqueta."""
        if self.body.count():
            self.body.addSpacing(_HEADING_SPACING)
        label = QLabel(rich_text(f"<b>{text}</b>"))
        self.body.addWidget(label)
        return label

    def add_checkbox(
        self, key: str, text: str, help_text: str = "", *, default: bool = True
    ) -> QCheckBox:
        """Pone una opción de sí o no: la casilla y, si la hay, su ayuda debajo. La página
        la carga y la guarda sola ('load' y 'save'); solo falta su clave, con el mismo valor
        por defecto, en 'ConfigManager.DEFAULTS'. Devuelve la casilla.

        Args:
            key: Clave de settings.json.
            text: Texto de la casilla.
            help_text: Su ayuda (admite '<b>', '<i>', '<br>', listas...); vacía, sin ayuda.
            default: Lo que vale si no hay nada guardado o no es un sí o un no.
        """
        checkbox = QCheckBox(text)
        self.body.addWidget(checkbox)
        if help_text:
            self.body.addWidget(self.make_help_label(help_text))
        self._checkbox_options.append((key, checkbox, default))
        return checkbox

    @staticmethod
    def make_help_label(text: str, *, indent: bool = True) -> QLabel:
        """Texto explicativo de una opción: atenuado y con saltos de línea. Con 'indent',
        alineado con el texto de la casilla o del botón de encima; sin él, con el borde
        (debajo de una lista, de unos botones...)."""
        label = QLabel(rich_text(text))
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setContentsMargins(_HELP_INDENT if indent else 0, 0, 0, 4)
        label.setEnabled(False)  # gris de la paleta: se lee como ayuda, no como opción
        return label

    # -------------------------------------------------------------------------
    # Cargar y guardar
    # -------------------------------------------------------------------------

    def load(self) -> None:
        """Pone en los controles los valores de settings.json: aquí, las casillas de
        'add_checkbox'. Una página con otros controles la amplía (y llama a esta)."""
        for key, checkbox, default in self._checkbox_options:
            checkbox.setChecked(self._saved_bool(key, default))

    def save(self) -> set[str]:
        """Guarda en settings.json lo que cambió y devuelve las claves cambiadas: aquí, las
        casillas de 'add_checkbox', solo si cambia lo que se aplica. Una página con otros
        controles la amplía (y une lo que devuelve esta)."""
        changed: set[str] = set()
        for key, checkbox, default in self._checkbox_options:
            value = checkbox.isChecked()
            if value != self._saved_bool(key, default):
                self.config.set(key, value)
                changed.add(key)
        return changed

    def _saved_bool(self, key: str, default: bool) -> bool:
        """Lo que vale una opción de sí o no guardada ('default' si no es un sí o un no)."""
        value = self.config.get(key, default)
        return value if isinstance(value, bool) else default

    # -------------------------------------------------------------------------
    # Lo que tarda, en segundo plano
    # -------------------------------------------------------------------------

    def run_in_background(
        self, task: Callable[[], object], on_done: Callable[[object], None]
    ) -> None:
        """Ejecuta 'task' en un hilo aparte y llama a 'on_done', en el hilo principal, con
        lo que devuelva o, si falla con un 'OSError', con la excepción (con otra, 'on_done'
        no se llama). Si la página se ha cerrado mientras tanto, no pasa nada.

        Args:
            task: Lo que tarda (no debe tocar ningún widget: va en otro hilo).
            on_done: Qué hacer con el resultado (en el hilo principal: puede tocar la página).
        """
        deliver = self.safe_callback(on_done)

        def run() -> None:
            try:
                result: object = task()
            except OSError as error:
                result = error
            deliver(result)

        threading.Thread(target=run, daemon=True).start()

    def safe_callback(self, on_done: Callable[[object], None]) -> Callable[[object], None]:
        """Una función que lleva lo que reciba a 'on_done', en el hilo principal, solo si la
        página sigue existiendo; se puede llamar desde cualquier hilo. Es de un solo uso (al
        entregar, su intermediario se borra). Para las respuestas que llegan más tarde,
        cuando Opciones puede estar ya cerrada (p. ej. 'on_result' y 'on_error' de
        'execute_async', que nunca llegan los dos).

        Args:
            on_done: Qué hacer con lo recibido (en el hilo principal: puede tocar la página).
        """
        relay = _Relay(on_done, self)

        def deliver(result: object) -> None:
            try:
                relay.done.emit(result)
            except RuntimeError:
                pass  # la página (y con ella 'relay') ya no existe

        return deliver


def escape_text(text: str) -> str:
    """Escapa un texto para mostrarlo en una etiqueta con formato (rutas con '<', '&'...)."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


if __name__ == "__main__":
    # Autoprueba SIN ventana (plataforma 'offscreen'): una página de prueba con una
    # configuración en memoria. Ejecutar desde la raíz:  python -m ui_helpers.dialogs.settings_page
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtWidgets import QApplication, QSpacerItem

    app = QApplication.instance() or QApplication([])

    class _Config:
        """Sustituto de ConfigManager (la misma firma de 'get' y 'set'), en memoria."""

        def __init__(self, data: dict[str, Any] | None = None) -> None:
            self.data: dict[str, Any] = dict(data or {})

        def get(self, key: str, default: Any = None) -> Any:
            return self.data.get(key, default)

        def set(self, key: str, value: Any) -> None:
            self.data[key] = value

    class _Page(SettingsPage):
        title = "Prueba"

        def __init__(self, config: Any) -> None:
            super().__init__(config, {})
            self.add_heading("Primero")
            self.check_a = self.add_checkbox("a", "Opción A", "Su ayuda")
            self.add_heading("Segundo")
            self.check_b = self.add_checkbox("b", "Opción B", default=False)
            self.body.addWidget(self.make_help_label("Sin sangrar", indent=False))

    # 1. Cómo se monta: el primer apartado sin aire encima; el segundo, con él; la ayuda de
    #    una casilla, sangrada; la de B no existe; la última, sin sangrar
    page = _Page(_Config())
    kinds = [
        "aire" if isinstance(page.body.itemAt(i), QSpacerItem) else type(page.body.itemAt(i).widget()).__name__
        for i in range(page.body.count())
    ]
    assert kinds == ["QLabel", "QCheckBox", "QLabel", "aire", "QLabel", "QCheckBox", "QLabel"], kinds
    assert page.body.itemAt(3).sizeHint().height() == _HEADING_SPACING
    margins = page.body.itemAt(2).widget().contentsMargins()
    assert (margins.left(), margins.bottom()) == (_HELP_INDENT, 4)
    margins = page.body.itemAt(6).widget().contentsMargins()
    assert (margins.left(), margins.bottom()) == (0, 4)

    # 2. Sin nada guardado: los valores por defecto; «Aceptar» sin tocar nada no guarda nada
    config = _Config()
    page = _Page(config)
    page.load()
    assert page.check_a.isChecked() and not page.check_b.isChecked()
    assert page.save() == set() and config.data == {}

    # 3. Cambiar una: se guarda solo esa; otra vez, nada
    page.check_b.setChecked(True)
    assert page.save() == {"b"} and config.data == {"b": True}
    assert page.save() == set()

    # 4. Lo guardado se carga; lo que no es un sí o un no vale lo de por defecto y, sin
    #    tocarlo, no se reescribe
    config = _Config({"a": False, "b": "sí"})
    page = _Page(config)
    page.load()
    assert not page.check_a.isChecked() and not page.check_b.isChecked()
    assert page.save() == set() and config.data == {"a": False, "b": "sí"}

    # 5. Las rutas, escapadas
    assert escape_text("C:/<a> & b") == "C:/&lt;a&gt; &amp; b"

    # 6. En segundo plano: el resultado (o el OSError) llega en el hilo principal, y el
    #    intermediario se borra al entregarlo
    import threading
    import time

    from qtpy.QtCore import QEvent

    def wait_for(condition: Any, seconds: float = 3.0) -> bool:
        """Atiende los eventos hasta que se cumpla 'condition' (como mucho, 'seconds')."""
        deadline = time.monotonic() + seconds
        while not condition() and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.005)
        return bool(condition())

    def flush_deletions() -> None:
        """Borra ya lo pendiente de 'deleteLater' (aquí no hay un bucle de eventos)."""
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def disk_fails() -> object:
        raise OSError("sin disco")

    results: list[tuple[object, bool]] = []

    def collect(result: object) -> None:
        results.append((result, threading.current_thread() is threading.main_thread()))

    page = _Page(_Config())
    page.run_in_background(lambda: 42, collect)
    page.run_in_background(disk_fails, collect)
    assert wait_for(lambda: len(results) == 2), results
    assert all(in_main for _result, in_main in results)
    values = [result for result, _in_main in results]
    assert 42 in values and any(isinstance(value, OSError) for value in values), values
    flush_deletions()
    assert not page.findChildren(_Relay)

    # 6b. Una respuesta que llega sola (como la de 'execute_async', en el hilo principal)
    answers: list[object] = []
    deliver = page.safe_callback(answers.append)
    assert len(page.findChildren(_Relay)) == 1
    deliver("resumen")
    assert wait_for(lambda: answers == ["resumen"]), answers
    flush_deletions()
    assert not page.findChildren(_Relay)

    # 7. La página se cierra antes de que termine: el resultado se pierde, sin errores
    release = threading.Event()
    thread_errors: list[BaseException | None] = []
    threading.excepthook = lambda args: thread_errors.append(args.exc_value)
    late: list[object] = []
    destroyed: list[bool] = []
    page = _Page(_Config())
    page.destroyed.connect(lambda *_args: destroyed.append(True))
    page.run_in_background(lambda: release.wait(3), late.append)
    deliver = page.safe_callback(late.append)
    page.deleteLater()
    flush_deletions()
    assert destroyed == [True]
    deliver("tarde")  # la respuesta de la base de datos, con la página ya cerrada
    release.set()
    for thread in threading.enumerate():
        if thread is not threading.main_thread():
            thread.join(3)
    app.processEvents()
    assert late == [] and thread_errors == [], (late, thread_errors)
    print("Autoprueba finalizada correctamente.")
