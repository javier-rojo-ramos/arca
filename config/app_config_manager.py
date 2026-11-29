"""Gestor de configuración basado en JSON (Thread-Safe).

Este módulo proporciona la clase 'ConfigManager', encargada de inicializar,
cargar, guardar y mantener la configuración de la aplicación en un archivo JSON.

En DEFAULTS se establecen las variables que se guardarán en el archivo JSON.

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

__version__ = "1.24"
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

        with self._lock:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        """Carga el JSON y aplica mecanismos de seguridad y fusión de forma segura."""
        with self._lock:
            if not CONFIG_FILE.exists():
                self._save(self.DEFAULTS)
                return copy.deepcopy(self.DEFAULTS)

            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()

            # Si el archivo está vacío, se repara guardando el estado por defecto
            if not content:
                logger.warning(
                    "Archivo de configuración vacío. Restableciendo valores por defecto."
                )
                self._save(self.DEFAULTS)
                return copy.deepcopy(self.DEFAULTS)

            try:
                loaded = json.loads(content)
                if not isinstance(loaded, dict):
                    logger.error(
                        "El JSON no contiene un diccionario válido. Restableciendo configuración."
                    )
                    loaded = {}

                # Fusión inteligente asegurando aislamiento de memoria
                merged = copy.deepcopy(self.DEFAULTS)
                merged.update(loaded)

                if merged != loaded:
                    self._save(merged)
                return merged

            except json.JSONDecodeError as e:
                logger.error(f"Archivo de configuración corrupto detectado: {e}")

                # Intento de respaldo del archivo corrupto
                try:
                    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
                    corrupt_path = CONFIG_FILE.with_suffix(f".corrupt.{ts}")
                    CONFIG_FILE.replace(corrupt_path)
                    logger.warning(
                        f"Backup del archivo corrupto guardada: {corrupt_path}"
                    )
                except Exception as backup_error:  # noqa: BLE001
                    logger.error(f"No se pudo respaldar el archivo: {backup_error}")

                # Restauración de valores por defecto
                self._save(self.DEFAULTS)
                return copy.deepcopy(self.DEFAULTS)

    def _save(self, data: dict[str, Any]) -> None:
        """Guarda el diccionario en disco de forma atómica y protegida frente a otros hilos."""
        with self._lock:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            # Se añade el PID para aislar el temporal de cada instancia abierta
            temp_file = CONFIG_FILE.with_suffix(f".tmp.{os.getpid()}")
            try:
                with open(temp_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)

                if sys.platform == "win32":
                    # Mitigación en Windows: reintentos ante bloqueos de EDR/Antivirus
                    for intento in range(3):
                        try:
                            os.replace(temp_file, CONFIG_FILE)
                            break
                        except PermissionError:
                            if intento == 2:  # Si falla en el último intento, se lanza
                                raise
                            time.sleep(0.05)
                else:
                    # POSIX (macOS/Linux): la sustitución es atómica nativamente
                    os.replace(temp_file, CONFIG_FILE)

            except Exception:
                logger.exception("Error al guardar el archivo de configuración.")
                if temp_file.exists():
                    temp_file.unlink(missing_ok=True)
                raise  # Se relanza para notificar al llamador que no se pudo guardar

    def get(self, key: str, default: Any = None) -> Any:
        """Devuelve un valor de la configuración protegiendo la lectura de modificaciones simultáneas."""
        with self._lock:
            return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Actualiza un valor sincronizando primero con el disco de forma aislada."""
        with self._lock:
            valor_anterior = self.data.get(key)

            if valor_anterior != value:
                # Respaldo atómico de todo el estado garantizando desvinculación de referencias
                estado_respaldo = copy.deepcopy(self.data)

                if CONFIG_FILE.exists():
                    self.data = self._load()

                self.data[key] = value
                try:
                    self._save(self.data)
                    logger.info(
                        f"Configuración actualizada [{key}]: '{valor_anterior}' -> '{value}'"
                    )
                except Exception:
                    # Restauración total para evitar inconsistencias
                    self.data = estado_respaldo
                    raise
