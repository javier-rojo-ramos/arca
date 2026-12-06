"""Gestor de configuración basado en JSON (Thread-Safe).

Este módulo proporciona la clase 'ConfigManager', encargada de inicializar,
cargar, guardar y mantener la configuración de la aplicación en un archivo JSON.

En DEFAULTS se establecen las variables que se guardarán en el archivo JSON.

Cómo se guarda (como el '.arca.json' de las carpetas): en un temporal que se fuerza al
disco ('fsync') y sustituye al archivo; el anterior queda como copia ('settings.json.bak').
Así, un corte de luz no deja el archivo lleno de ceros sin nada a lo que volver.

Cómo se carga: lo que haya sobre los valores de partida. El archivo puede estar en UTF-8
(con o sin BOM, el que pone PowerShell 5.1), UTF-16 o UTF-32. Si falta o está dañado (no se
puede leer, no es JSON o no es un diccionario), se usa la copia; si tampoco sirve, los
valores de partida. Uno dañado se aparta ('settings.corrupt.<fecha>'), para que no se pierda
ni pase a ser la copia. La carga nunca impide arrancar la aplicación. Para volver a los
valores de partida, hay que borrar 'settings.json' y su copia.

El 'ConfigManager' se crea al importar 'config.app_config', antes de que 'main.py' prepare
el registro: lo que pasa al cargarlo se guarda y lo apunta 'report_load_problems'.

Cada ajuste que cambia se apunta en el registro con su clave; el valor de antes y el nuevo,
solo si son cortos ('_describe_value'): de lo largo, cuánto ocupa.

1.26 En el registro, los valores largos ya no se copian enteros (AUD 7.5): de las listas,
      los diccionarios y los textos de más de 260 caracteres, solo cuánto ocupan.
1.25 Más robusto (AUD 7.1): lee el BOM y UTF-16; un archivo que no se puede leer o
      decodificar ya no impide arrancar (se trata como dañado); uno dañado se aparta
      siempre (también si no es un diccionario); el temporal, al disco antes de sustituir;
      la copia 'settings.json.bak', que se usa si el principal falta o está dañado; los
      avisos de la carga, al registro con 'report_load_problems'. Con autoprueba.
1.24 Se añade 'confirm_unapplied_edit' (aviso «Metadatos modificados» del inspector;
      GEN 22).
1.23 Se añaden 'audio_id3_version' y 'audio_include_id3v1' (la etiqueta preferida de los
      MP3; Opciones > Música).
1.22 Se añaden 'map_search_history' (las últimas búsquedas de la caja del mapa) y
      'geocoding_url' (la dirección del servicio de búsqueda de lugares; None = Nominatim).
1.21 Se añade 'profile_waypoint_tips' (el texto de los waypoints también al recorrer el
      perfil de elevación; Opciones > Tracks).
1.20 Se añade 'sidebars_visible' (si se ven las dos barras laterales).
1.19 Se añaden 'map_track_colors' (colores de los tracks en el mapa) y
      'profile_slope_mode' (cómo se ve la pendiente en el perfil); Opciones > Tracks.
1.18 Se añade 'map_profile' (la banda del perfil de elevación: si se ve y su alto).
1.17 Se añade 'section_layout' (orden, visibilidad y plegado de las secciones de las barras).
1.16 Se añade 'map_filmstrip' (la tira de fotos del mapa: si se ve y su alto).
1.15 Se añade 'gpu_rendering' (dibujar la ventana con la GPU).
1.14 Se añaden 'map_user_layers' y 'map_cache_mb' (Opciones > Mapa).
1.13 Se añade 'map_layer' (capa del mapa que se ve).
1.12 Se añade 'confirm_multi_edit' (aviso «Edición múltiple» del inspector).
1.11 Se añade 'filter_presets' (ajustes personalizados de la barra de filtros).
1.10 Se añade 'filter_metadata_height' (alto del panel «Metadatos» de la barra de filtros).
1.09 Se añade 'last_add_folder_parent' (dónde se abre «Añadir carpeta»).
1.08 Se añade 'active_module' (módulo activo al cerrar la aplicación).
1.07 Se añade 'inspector_sections' (secciones del inspector plegadas o desplegadas).
1.06 Se añade 'sidebar_state' (lo desplegado en la barra lateral, por catálogo).
1.05 Se añade 'show_subfolder_items' (carpetas con o sin sus subcarpetas).
1.04 Se añade 'main_splitter_state' (anchos de las barras laterales).
1.03 Se implementa 'threading.RLock' para garantizar la seguridad en entornos multihilo,
      previniendo colisiones de memoria al leer o escribir simultáneamente.
1.02 Se utiliza la librería estándar 'copy' para realizar copias profundas (copy.deepcopy()).
1.01 Se modifica el método 'set' para evitar restauraciones parciales.
"""

__version__ = "1.26"
__all__ = ["ConfigManager"]

# Librerías estándar
import copy
import json
import logging
import os
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, ClassVar

# Módulos del proyecto
from config.app_constants import (
    SETTING_ACTIVE_MODULE,
    SETTING_AUDIO_ID3_VERSION,
    SETTING_AUDIO_INCLUDE_ID3V1,
    SETTING_CONFIRM_MULTI_EDIT,
    SETTING_CONFIRM_UNAPPLIED_EDIT,
    SETTING_FILTER_METADATA_HEIGHT,
    SETTING_FILTER_PRESETS,
    SETTING_GEOCODING_URL,
    SETTING_GPU_RENDERING,
    SETTING_INSPECTOR_METADATA_PRESET,
    SETTING_INSPECTOR_SECTIONS,
    SETTING_LAST_ADD_FOLDER_PARENT,
    SETTING_MAIN_SPLITTER_STATE,
    SETTING_MAP_CACHE_MB,
    SETTING_MAP_FILMSTRIP,
    SETTING_MAP_LAYER,
    SETTING_MAP_PROFILE,
    SETTING_MAP_SEARCH_HISTORY,
    SETTING_MAP_TRACK_COLORS,
    SETTING_MAP_USER_LAYERS,
    SETTING_PROFILE_SLOPE_MODE,
    SETTING_PROFILE_WAYPOINT_TIPS,
    SETTING_SECTION_LAYOUT,
    SETTING_SHOW_SUBFOLDER_ITEMS,
    SETTING_SIDEBAR_STATE,
    SETTING_SIDEBARS_VISIBLE,
    SETTING_WRITE_USER_DATA_TO_FILES,
    THUMBNAIL_SIZE_DEFAULT,
)
from config.app_paths import CONFIG_DIR, CONFIG_FILE

logger = logging.getLogger(__name__)

# Reintentos al sustituir un archivo en Windows (un antivirus puede tenerlo abierto un momento)
_REPLACE_ATTEMPTS = 3
_REPLACE_WAIT_S = 0.05

# Los textos de hasta este largo se apuntan enteros en el registro (cabe una ruta de Windows)
_LOG_TEXT_CHARS = 260


class _DamagedSettings(Exception):
    """settings.json (o su copia) existe pero no se puede usar; el mensaje dice por qué."""


def _describe_value(value: Any) -> str:
    """Cómo se apunta un valor en el registro (AUD 7.5).

    Los números, sí o no, None y los textos de hasta '_LOG_TEXT_CHARS' caracteres, enteros:
    son los que ayudan a diagnosticar (la ruta del catálogo, el módulo activo...). De las
    listas, los diccionarios y los textos más largos, solo cuánto ocupan: así no se copian
    enteros lo desplegado en la barra lateral (decenas de KB en cada cierre) ni las búsquedas
    del mapa (con sus lugares y coordenadas).
    """
    if isinstance(value, str):
        if len(value) <= _LOG_TEXT_CHARS:
            return f"'{value}'"
        return f"(texto de {len(value)} caracteres)"
    if isinstance(value, (dict, list, tuple)):
        kind = "diccionario" if isinstance(value, dict) else "lista"
        count = f"{len(value)} elemento" + ("" if len(value) == 1 else "s")
        size = len(json.dumps(value, ensure_ascii=False, default=str))
        return f"({kind} de {count}, {size} caracteres)"
    return repr(value)  # None, sí o no, números (lo demás no se guarda en JSON)


def _backup_file() -> Path:
    """La copia del archivo anterior ('settings.json.bak'). Se calcula al usarla, para que
    la autoprueba pueda desviar 'CONFIG_FILE'."""
    return CONFIG_FILE.with_name(CONFIG_FILE.name + ".bak")


def _read_settings(path: Path) -> dict[str, Any] | None:
    """Lo que hay en un archivo de configuración, o None si no existe.

    Raises:
        _DamagedSettings: Si existe pero no se puede leer, no es JSON (o no está en una
            codificación de las que admite JSON) o no es un diccionario.
    """
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:  # sin permiso, una carpeta con su nombre...
        raise _DamagedSettings(f"no se puede leer: {exc}") from exc
    try:
        # Con bytes, 'json' reconoce UTF-8 (con o sin BOM), UTF-16 y UTF-32
        loaded = json.loads(raw)
    except UnicodeDecodeError as exc:
        raise _DamagedSettings("no está en UTF-8 ni en UTF-16") from exc
    except json.JSONDecodeError as exc:
        raise _DamagedSettings(f"no es un JSON válido: {exc}") from exc
    if not isinstance(loaded, dict):
        raise _DamagedSettings("no contiene un diccionario")
    return loaded


def _is_usable(path: Path) -> bool:
    """True si el archivo existe y se puede usar (sirve como copia)."""
    try:
        return _read_settings(path) is not None
    except _DamagedSettings:
        return False


def _replace(source: Path, target: Path) -> None:
    """'os.replace' con unos reintentos en Windows si el archivo está en uso un momento."""
    for attempt in range(_REPLACE_ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            # En macOS y Linux, un PermissionError es para siempre: no se reintenta
            if sys.platform != "win32" or attempt == _REPLACE_ATTEMPTS - 1:
                raise
            time.sleep(_REPLACE_WAIT_S)


class ConfigManager:
    """Maneja la persistencia y recuperación de los ajustes de forma segura para hilos."""

    # El uso de "ClassVar[dict[str, Any]] = " permite indicarle explícitamente
    # al analizador estático (ej: Pylance) que se trata de una variable de clase
    DEFAULTS: ClassVar[dict[str, Any]] = {
        "window_geometry": None,  # Guardará posición y tamaño en formato Hexadecimal
        # Anchos de las barras laterales y de la zona central ('splitter_main'), en
        # hexadecimal como 'window_geometry'. None = anchos por defecto
        SETTING_MAIN_SPLITTER_STATE: None,
        "catalogo_ruta": "",  # Ruta absoluta del catálogo multimedia activo
        "thumbnail_size": THUMBNAIL_SIZE_DEFAULT,  # Tamaño de miniaturas (slider_thumbnails)
        # Escribir valoración, marca y color en los archivos (Opciones > Metadatos)
        SETTING_WRITE_USER_DATA_TO_FILES: True,
        # Preguntar antes de poner el mismo metadato a varios archivos que lo tienen distinto
        # (aviso «Edición múltiple»; Opciones > Metadatos)
        SETTING_CONFIRM_MULTI_EDIT: True,
        # Preguntar antes de guardar un metadato modificado al salir del inspector sin
        # pulsar Intro ni Tab (aviso «Metadatos modificados»; Opciones > Metadatos)
        SETTING_CONFIRM_UNAPPLIED_EDIT: True,
        # Al elegir una carpeta, mostrar también sus subcarpetas (Opciones > Catálogo)
        SETTING_SHOW_SUBFOLDER_ITEMS: True,
        # Lo desplegado en la barra lateral, por catálogo (ver CatalogSidebar.save_state)
        SETTING_SIDEBAR_STATE: {},
        # Vista de la sección «Metadatos» del inspector (desplegable de su cabecera)
        SETTING_INSPECTOR_METADATA_PRESET: "default",
        # Secciones del inspector plegadas o desplegadas ({clave: True/False}; las que no
        # aparecen, desplegadas)
        SETTING_INSPECTOR_SECTIONS: {},
        # Módulo activo al cerrar (se vuelve a él al arrancar)
        SETTING_ACTIVE_MODULE: "catalog",
        # Carpeta que contiene la última carpeta añadida: ahí se abre «Añadir carpeta»
        # ("" = la carpeta personal)
        SETTING_LAST_ADD_FOLDER_PARENT: "",
        # Alto del panel «Metadatos» de la barra de filtros (None = el de partida)
        SETTING_FILTER_METADATA_HEIGHT: None,
        # Ajustes personalizados de la barra de filtros (None = los de fábrica)
        SETTING_FILTER_PRESETS: None,
        # Capa del mapa que se ve (None = la de partida, el callejero)
        SETTING_MAP_LAYER: None,
        # Dibujar la ventana con la GPU (Opciones > General; al volver a abrir la aplicación).
        # None = según el sistema: sí en Windows y macOS, no en Linux
        SETTING_GPU_RENDERING: None,
        # Capas propias del mapa (Opciones > Mapa)
        SETTING_MAP_USER_LAYERS: [],
        # Tamaño máximo de la caché de teselas, en MB (Opciones > Mapa)
        SETTING_MAP_CACHE_MB: 2048,
        # La tira de fotos del mapa: su alto y si se ve (la de partida; cada módulo guarda
        # la suya en "visible_by_module" al mostrarla u ocultarla)
        SETTING_MAP_FILMSTRIP: {"visible": True, "height": 140},
        # La banda del perfil de elevación (Tracks): si se ve y su alto
        SETTING_MAP_PROFILE: {"visible": True, "height": 160},
        # Colores de los tracks en el mapa (Opciones > Tracks; vacío = los del tema)
        SETTING_MAP_TRACK_COLORS: {},
        # Cómo se ve la pendiente en el perfil (botón derecho u Opciones > Tracks)
        SETTING_PROFILE_SLOPE_MODE: "area",
        # El texto de los waypoints en el mapa, también al recorrer el perfil (Opciones >
        # Tracks; activado de partida: el autor, 22/11/2026)
        SETTING_PROFILE_WAYPOINT_TIPS: True,
        # La etiqueta preferida de los MP3 (Opciones > Música): ID3v2.3, sin ID3v1, como el
        # Mp3tag del autor (27/11/2026)
        SETTING_AUDIO_ID3_VERSION: 3,
        SETTING_AUDIO_INCLUDE_ID3V1: False,
        # Orden, visibilidad y plegado de las secciones de las barras laterales, por modo
        # (None = la colocación de partida; ver 'ui_helpers/layout/')
        SETTING_SECTION_LAYOUT: None,
        # Si se ven las dos barras laterales (menú «Ver», F7, F8 y Tab)
        SETTING_SIDEBARS_VISIBLE: {"left": True, "right": True},
        # Las últimas búsquedas de la caja del mapa, con su lugar (la más reciente primero)
        SETTING_MAP_SEARCH_HISTORY: [],
        # Dirección del servicio de búsqueda de lugares (None = Nominatim; sin opción en la
        # interfaz: para poder cambiar de servicio sin actualizar el programa)
        SETTING_GEOCODING_URL: None,
        # Aquí se añaden nuevas variables
    }

    def __init__(self) -> None:
        # RLock (Reentrant Lock) permite que el mismo hilo adquiera el cerrojo varias veces.
        # Esto previene bloqueos internos si un método de esta clase llama a otro.
        self._lock = threading.RLock()
        # Avisos de la carga, hasta que 'report_load_problems' los apunte (el registro aún
        # no está preparado al crear el objeto); después, None: se apuntan en el momento
        self._pending_notes: list[str] | None = []

        with self._lock:
            self.data: dict[str, Any] = self._load()

    def report_load_problems(self) -> None:
        """Apunta en el registro lo que pasó al cargar settings.json (lo llama 'main.py' tras
        preparar el registro). Los avisos de después se apuntan en el momento."""
        with self._lock:
            notes, self._pending_notes = self._pending_notes or [], None
        for note in notes:
            logger.warning(note)

    def _note(self, text: str) -> None:
        """Un aviso: se guarda hasta 'report_load_problems' o, después, va al registro."""
        if self._pending_notes is not None:
            self._pending_notes.append(text)
        else:
            logger.warning(text)

    def _load(self) -> dict[str, Any]:
        """Carga settings.json (o su copia) sobre los valores de partida. Nunca lanza."""
        with self._lock:
            main_damaged = False
            try:
                loaded = _read_settings(CONFIG_FILE)
            except _DamagedSettings as problem:
                main_damaged = True
                self._note(f"El archivo de configuración está dañado ({problem}).")
                self._set_aside(CONFIG_FILE)
                loaded = None
            from_main = loaded is not None

            if loaded is None:
                backup = _backup_file()
                try:
                    loaded = _read_settings(backup)
                except _DamagedSettings as problem:
                    self._note(f"La copia del archivo de configuración está dañada ({problem}).")
                if loaded is not None:
                    # Sin principal y con copia: la escritura se cortó entre los dos cambios
                    # de nombre, y la copia es la última versión buena
                    self._note(f"Se usa la copia del archivo de configuración ({backup.name}).")
                elif main_damaged or backup.exists():
                    self._note("Se usan los valores de partida de la configuración.")

            # Fusión con los valores de partida, sin compartir nada con DEFAULTS
            merged = copy.deepcopy(self.DEFAULTS)
            merged.update(loaded or {})
            # Se guarda si faltan claves nuevas o si no había un principal que sirviera
            if not from_main or merged != loaded:
                try:
                    self._save(merged)
                except Exception as exc:  # noqa: BLE001
                    # La aplicación arranca igual: con lo cargado, aunque no se pueda guardar
                    self._note(f"No se pudo guardar el archivo de configuración: {exc}")
            return merged

    def _set_aside(self, path: Path) -> None:
        """Aparta un settings.json dañado ('settings.corrupt.<fecha>'), para que no se pierda
        ni pase a ser la copia al guardar."""
        if not path.is_file():
            return  # p. ej. una carpeta con su nombre: no se toca
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        corrupt_path = CONFIG_FILE.with_suffix(f".corrupt.{stamp}")
        try:
            path.replace(corrupt_path)
        except OSError as exc:
            self._note(f"No se pudo apartar el archivo de configuración dañado: {exc}")
            return
        self._note(f"El archivo de configuración dañado se ha apartado: {corrupt_path}")

    def _save(self, data: dict[str, Any]) -> None:
        """Guarda el diccionario: un temporal al disco, el anterior como copia y el temporal
        en su lugar (como el '.arca.json'). Si falla, lanza la excepción, y el archivo
        anterior sigue como estaba (o, si falló entre los dos cambios de nombre, su copia)."""
        with self._lock:
            # Se añade el PID para aislar el temporal de cada instancia abierta
            temp_file = CONFIG_FILE.with_suffix(f".tmp.{os.getpid()}")
            try:
                CONFIG_DIR.mkdir(parents=True, exist_ok=True)
                # 1. El temporal, forzado al disco: tras un corte de luz, NTFS puede tener el
                #    cambio de nombre y no los datos (un archivo lleno de ceros)
                with open(temp_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())

                # 2. El anterior pasa a ser la copia, solo si se puede usar: uno dañado (p. ej.
                #    editado a mano) no debe sustituir a una copia buena
                if _is_usable(CONFIG_FILE):
                    backup = _backup_file()
                    backup.unlink(missing_ok=True)
                    _replace(CONFIG_FILE, backup)

                # 3. El temporal pasa a ser el bueno
                _replace(temp_file, CONFIG_FILE)
            except Exception:
                if temp_file.exists():
                    temp_file.unlink(missing_ok=True)
                raise  # Se relanza para notificar al llamador que no se pudo guardar

    def get(self, key: str, default: Any = None) -> Any:
        """Devuelve un valor de la configuración protegiendo la lectura de modificaciones simultáneas."""
        with self._lock:
            return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Actualiza un valor sincronizando primero con el disco (otra instancia de la
        aplicación puede haber guardado algo). Si no se puede guardar, lanza la excepción y
        el valor no cambia."""
        with self._lock:
            valor_anterior = self.data.get(key)

            if valor_anterior != value:
                # Respaldo atómico de todo el estado garantizando desvinculación de referencias
                estado_respaldo = copy.deepcopy(self.data)

                try:
                    on_disk = _read_settings(CONFIG_FILE)
                except _DamagedSettings as problem:
                    # Lo de la memoria es lo último bueno: se guarda eso
                    self._note(f"El archivo de configuración está dañado ({problem}).")
                    self._set_aside(CONFIG_FILE)
                    on_disk = None
                if on_disk is not None:
                    self.data = copy.deepcopy(self.DEFAULTS)
                    self.data.update(on_disk)

                self.data[key] = value
                try:
                    self._save(self.data)
                    logger.info(
                        f"Configuración actualizada [{key}]: {_describe_value(valor_anterior)}"
                        f" -> {_describe_value(value)}"
                    )
                except Exception:
                    logger.exception("Error al guardar el archivo de configuración.")
                    # Restauración total para evitar inconsistencias
                    self.data = estado_respaldo
                    raise


if __name__ == "__main__":
    # Autoprueba (sin Qt). Ejecutar desde la raíz del proyecto:
    #     python -m config.app_config_manager
    # Desvía 'CONFIG_DIR' y 'CONFIG_FILE' a una carpeta temporal antes de crear ningún
    # 'ConfigManager': nunca toca el settings.json del usuario.
    import shutil
    import tempfile

    logger.addHandler(logging.NullHandler())  # los avisos de después de la carga, callados

    base = Path(tempfile.mkdtemp(prefix="arca_config_"))
    CONFIG_DIR = base / "arca"
    CONFIG_FILE = CONFIG_DIR / "settings.json"
    BACKUP = CONFIG_DIR / "settings.json.bak"

    def fresh(content: bytes | None = None, backup: bytes | None = None) -> None:
        """La carpeta de configuración vacía, con lo que se pida dentro."""
        shutil.rmtree(CONFIG_DIR, ignore_errors=True)
        CONFIG_DIR.mkdir(parents=True)
        if content is not None:
            CONFIG_FILE.write_bytes(content)
        if backup is not None:
            BACKUP.write_bytes(backup)

    def on_disk(path: Path = CONFIG_FILE) -> dict[str, Any]:
        """Lo guardado en un archivo de configuración."""
        return json.loads(path.read_bytes())

    def corrupt_files() -> list[Path]:
        """Los archivos dañados apartados."""
        return sorted(CONFIG_DIR.glob("settings.corrupt.*"))

    def notes(manager: ConfigManager) -> str:
        """Los avisos guardados de la carga, juntos."""
        return " | ".join(manager._pending_notes or [])

    good = json.dumps({"catalogo_ruta": "D:/Catálogo", "thumbnail_size": 200}, ensure_ascii=False)
    older = json.dumps({"catalogo_ruta": "D:/Anterior"})
    defaults = ConfigManager.DEFAULTS

    try:
        assert _backup_file() == BACKUP and base in CONFIG_FILE.parents

        # 1. Sin archivo (la primera vez): los valores de partida, guardados; sin copia ni avisos
        fresh()
        manager = ConfigManager()
        assert manager.data == defaults and on_disk() == defaults
        assert not BACKUP.exists() and manager._pending_notes == []

        # 2. Guardar: el temporal, al disco; el anterior pasa a ser la copia; no queda temporal
        synced: list[int] = []
        real_fsync = os.fsync

        def spy_fsync(descriptor: int) -> None:
            synced.append(descriptor)
            real_fsync(descriptor)

        os.fsync = spy_fsync
        try:
            manager.set("thumbnail_size", 222)
        finally:
            os.fsync = real_fsync
        assert synced, "el temporal no se forzó al disco"
        assert on_disk()["thumbnail_size"] == 222
        assert on_disk(BACKUP)["thumbnail_size"] == defaults["thumbnail_size"]
        assert not list(CONFIG_DIR.glob("settings.tmp.*"))
        manager.set("thumbnail_size", 333)
        assert on_disk(BACKUP)["thumbnail_size"] == 222

        # 3. Se leen UTF-8, UTF-8 con BOM (PowerShell 5.1) y UTF-16, sin apartar nada
        for encoding in ("utf-8", "utf-8-sig", "utf-16"):
            fresh(good.encode(encoding))
            manager = ConfigManager()
            assert manager.get("catalogo_ruta") == "D:/Catálogo", encoding
            assert not corrupt_files() and manager._pending_notes == [], encoding

        # 4. Dañados: se apartan tal cual, se usa la copia (o, sin ella, los valores de
        #    partida), el principal se rehace y la aplicación arranca
        ansi = json.dumps({"catalogo_ruta": "D:/Catálogo"}, ensure_ascii=False).encode("cp1252")
        damaged = {
            "ANSI": ansi,
            "ceros (corte de luz)": b"\x00" * 64,
            "vacío": b"",
            "lista": b"[1, 2]",
            "JSON roto": b'{"catalogo_ruta": ',
        }
        for name, content in damaged.items():
            fresh(content, backup=older.encode())
            manager = ConfigManager()
            assert manager.get("catalogo_ruta") == "D:/Anterior", name
            assert [p.read_bytes() for p in corrupt_files()] == [content], name
            assert on_disk()["catalogo_ruta"] == "D:/Anterior", name
            assert "Se usa la copia" in notes(manager), name
            fresh(content)
            manager = ConfigManager()
            assert manager.data == defaults and on_disk() == defaults, name
            assert "valores de partida" in notes(manager), name

        # 5. Sin principal y con copia (se cortó entre los dos cambios de nombre): la copia,
        #    y el principal, rehecho aunque no falte ninguna clave
        fresh(backup=json.dumps({**defaults, "catalogo_ruta": "D:/Catálogo"}).encode())
        manager = ConfigManager()
        assert manager.get("catalogo_ruta") == "D:/Catálogo"
        assert on_disk()["catalogo_ruta"] == "D:/Catálogo"

        # 6. El principal y la copia, dañados: los valores de partida
        fresh(b"\x00", backup=b"[]")
        manager = ConfigManager()
        assert manager.data == defaults and "copia" in notes(manager)

        # 7. Dañado con la aplicación abierta: se guarda lo de la memoria, el dañado se
        #    aparta y la copia buena no se pierde
        fresh(good.encode())
        manager = ConfigManager()
        manager.set("thumbnail_size", 250)  # la copia: lo cargado (200)
        manager.report_load_problems()  # desde aquí, los avisos van al registro
        CONFIG_FILE.write_bytes(b"\x00" * 10)
        manager.set("thumbnail_size", 260)
        assert on_disk()["thumbnail_size"] == 260 and on_disk()["catalogo_ruta"] == "D:/Catálogo"
        assert on_disk(BACKUP)["thumbnail_size"] == 200
        assert len(corrupt_files()) == 1

        # 8. Un principal dañado (editado a mano) que no se puede apartar no pasa a ser la copia
        fresh(good.encode())
        manager = ConfigManager()
        manager.set("thumbnail_size", 270)  # la copia: 200
        CONFIG_FILE.write_bytes(b"{roto")
        manager._set_aside = lambda _path: None  # como si no se pudiera apartar
        manager.set("thumbnail_size", 280)
        assert on_disk()["thumbnail_size"] == 280 and on_disk(BACKUP)["thumbnail_size"] == 200

        # 9. Lo que no se puede leer ni guardar no impide arrancar: una carpeta con el nombre
        #    del archivo, y la carpeta de configuración imposible de crear
        fresh()
        CONFIG_FILE.mkdir()
        manager = ConfigManager()
        assert manager.data == defaults and "no se puede leer" in notes(manager)
        assert "No se pudo guardar" in notes(manager) and CONFIG_FILE.is_dir()
        shutil.rmtree(CONFIG_DIR)
        CONFIG_DIR.write_text("no soy una carpeta", encoding="utf-8")
        manager = ConfigManager()
        assert manager.data == defaults and "No se pudo guardar" in notes(manager)
        CONFIG_DIR.unlink()

        # 10. 'report_load_problems' apunta lo guardado y, desde entonces, nada se guarda
        fresh(b"\x00")
        manager = ConfigManager()
        assert manager._pending_notes
        manager.report_load_problems()
        assert manager._pending_notes is None

        # 11. El registro de 'set': lo corto, entero; lo largo, solo cuánto ocupa (AUD 7.5)
        assert _describe_value(None) == "None" and _describe_value(True) == "True"
        assert _describe_value(140) == "140"
        assert _describe_value("D:\\Fotos\\catalogo.db") == "'D:\\Fotos\\catalogo.db'"
        assert _describe_value("x" * 261) == "(texto de 261 caracteres)"
        assert _describe_value([{"lat": 40.4}]) == "(lista de 1 elemento, 15 caracteres)"
        assert _describe_value({}) == "(diccionario de 0 elementos, 2 caracteres)"

        class _Collect(logging.Handler):
            def __init__(self) -> None:
                super().__init__()
                self.messages: list[str] = []

            def emit(self, record: logging.LogRecord) -> None:
                self.messages.append(record.getMessage())

        collect = _Collect()
        logger.addHandler(collect)
        logger.setLevel(logging.INFO)
        fresh()
        manager = ConfigManager()
        history = [{"label": "Lugar secreto", "lat": 40.123456, "lon": -3.654321}]
        manager.set(SETTING_MAP_SEARCH_HISTORY, history)
        manager.set(SETTING_ACTIVE_MODULE, "tracks")
        logger.removeHandler(collect)
        assert collect.messages == [
            (
                f"Configuración actualizada [{SETTING_MAP_SEARCH_HISTORY}]: (lista de 0"
                " elementos, 2 caracteres) -> (lista de 1 elemento, 64 caracteres)"
            ),
            f"Configuración actualizada [{SETTING_ACTIVE_MODULE}]: 'catalog' -> 'tracks'",
        ], collect.messages
        assert on_disk()[SETTING_MAP_SEARCH_HISTORY] == history  # en el archivo, entero
    finally:
        shutil.rmtree(base, ignore_errors=True)

    print("Autoprueba finalizada correctamente.")
