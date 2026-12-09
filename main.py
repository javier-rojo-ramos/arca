# Librerías estándar
import sys
import types

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtCore import QTranslator
from qtpy.QtWidgets import QApplication

# Módulos del proyecto
from config import app_paths, app_version
from config.app_config import config
from config.app_constants import SETTING_MAP_GPU_RENDERING
from config.app_logging_manager import discard_recovered_crash_dump, setup_logging
from controllers.main_window_controller import MainWindowController
from ui_helpers.helpers.gpu_composition import apply_map_gpu_setting, map_gpu_allowed
from ui_helpers.helpers.ui_stall_watchdog import start_stall_watchdog
from ui_helpers.helpers.ui_theme import apply_theme


def global_exception_handler(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_traceback: types.TracebackType | None,
) -> None:
    """Captura cualquier excepción no controlada en la aplicación, incluso las de Qt."""
    # Ignorar excepciones al presionar Ctrl+C en la consola
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    # Registrar el error completo en el log de 'loguru'
    logger.opt(exception=(exc_type, exc_value, exc_traceback)).critical(
        "Excepción global no capturada:"
    )

    # ACLARACIÓN FUTURA: Al llegar aquí, el error queda registrado en el log
    # pero la interfaz (GUI) sigue funcionando. Si en algún momento se quiere
    # que un error no controlado cierre la aplicación por seguridad para evitar
    # estados inconsistentes, quita el # de la siguiente línea:

    # QApplication.quit()


def main():
    # Se inicializa la configuración del log con 'loguru'
    try:
        setup_logging(app_version.APP_NAME)
    except Exception:  # noqa: BLE001
        # Por si el error ocurrió después de logger.remove() en setup_logging,
        # se fuerza una salida a stderr (solo si existe: con --noconsole es None)
        if sys.stderr is not None:
            logger.add(sys.stderr, level="ERROR")
        logger.opt(exception=True).error(
            "Fallo en setup_logging, posible problema de permisos. Usando consola."
        )

    logger.info(f"Iniciando {app_version.APP_NAME.lower()}...")
    # settings.json se cargó al importar 'config.app_config', antes de preparar el registro:
    # lo que pasó entonces (un archivo dañado, la copia que se usó) se apunta ahora
    config.report_load_problems()

    # Redirigir errores no controlados de PySide6 a nuestro logger, el módulo
    # app_logging_manager.py ya incorpora un hook propio para sys.excepthook
    # pero no hay conflicto, este sustituye al del módulo ya que se ejecuta después...
    # no obstante se podría quitar esta línea y la función global_exception_handler
    sys.excepthook = global_exception_handler

    try:
        # Se asegura el icono en la barra de tareas de Windows
        if sys.platform == "win32":
            import ctypes

            # Se da nombre a la aplicación
            myappid = f"{app_version.APP_NAME.lower()}.app"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:  # noqa: BLE001
        logger.opt(exception=True).warning("Error configurando AppUserModelID Windows.")

    # Mapas sin la GPU si así se eligió (Opciones > General) o con '--sin-gpu': el motor
    # web lee sus opciones una sola vez, así que tiene que ir ANTES de crear QApplication
    apply_map_gpu_setting(map_gpu_allowed(config.get(SETTING_MAP_GPU_RENDERING)))

    # Mapa: Qt exige registrar su esquema ('arca-map://') e importar QtWebEngine ANTES de
    # crear QApplication, aunque el mapa no llegue a abrirse (ver docs/TRAMPAS.md). El
    # motor web no arranca aquí: lo hace al crearse el mapa (escondido, a los 2 s de
    # arrancar, o al abrirlo: 'controllers/map_controller.py'). Si en este equipo falta
    # QtWebEngine, la aplicación sigue adelante sin mapa.
    try:
        from ui_helpers.map.map_scheme import register_map_scheme

        register_map_scheme()
    except ImportError:
        logger.opt(exception=True).warning(
            "QtWebEngine no está disponible: la vista de mapa no funcionará."
        )

    try:
        # Se inicializa la aplicación
        app = QApplication(sys.argv)
        logger.info("QApplication instanciado correctamente (motor gráfico listo).")

        # Carga e instalación de traducciones nativas en español
        traductor = QTranslator()
        ruta_traduccion = app_paths.RESOURCES_DIR / "locales" / "qtbase_es.qm"

        if ruta_traduccion.exists() and traductor.load(str(ruta_traduccion)):
            app.installTranslator(traductor)
            logger.info("Traducción nativa de Qt (español) cargada con éxito.")
        else:
            logger.warning(
                f"No se pudo cargar la traducción nativa desde: {ruta_traduccion}"
            )

        # Para que el menú nativo de macOS muestre el nombre del programa en
        # lugar de "Python", es obligatorio definirlo antes de cargar la ventana
        app.setApplicationName(app_version.APP_NAME_COMERCIAL)

        # Qt a menudo requiere que la "Organización" también esté definida para
        # que ciertas integraciones de macOS funcionen correctamente
        app.setOrganizationName(app_version.ORG_NAME)

        # Estilo Fusion (igual en Windows, macOS y Linux) y, justo después, el tema: tiene
        # que aplicarse ANTES de crear la ventana, porque algunos widgets copian colores
        # de la paleta al construirse (p. ej. las etiquetas en gris del inspector)
        app.setStyle("Fusion")
        apply_theme()

        # Diagnóstico de la fluidez, solo si se arranca con '--vigilante' (si no, None): apunta
        # en el registro cada bloqueo del hilo principal, con su pila. Antes de crear la
        # ventana, para medir también el arranque
        watchdog = start_stall_watchdog(app)

        # Política de cierre: la app termina al cerrar la ventana principal
        app.setQuitOnLastWindowClosed(True)

        # Instanciar y mostrar controlador
        ventana = MainWindowController()
        ventana.iniciar()
        logger.info("Interfaz principal cargada correctamente.")

        # Entrar al bucle de eventos
        logger.info("Entrando en el bucle de eventos de Qt.")
        exit_code = app.exec()
        if watchdog is not None:
            watchdog.stop()  # con el resumen de los bloqueos

        # Cierre limpio. El volcado de errores fatales, vacío si solo trae excepciones que
        # Windows recoge él mismo: no son un cierre (docs/TRAMPAS.md)
        discard_recovered_crash_dump()
        logger.info(f"Aplicación finalizada (exit_code={exit_code})")
        sys.exit(exit_code)

    except Exception:  # noqa: BLE001
        # Esto solo capturará errores de inicialización antes del app.exec()
        # (por ejemplo, si MainWindowController falla al instanciarse)
        logger.exception("Error fatal durante el arranque de la aplicación.")
        sys.exit(1)


if __name__ == "__main__":
    main()
