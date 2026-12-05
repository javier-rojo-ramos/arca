"""El detalle de un track del catálogo: su recorrido completo y su perfil de elevación.

El catálogo guarda de cada track un resumen ('track_details', con un contorno de pocos
puntos para pintar cientos a la vez). Lo que se quiere al elegir uno (el mapa, nítido al
acercarse; la banda del perfil) es su recorrido ENTERO: este módulo lo lee de su archivo
GPX y calcula su perfil, o dice por qué no se ha podido.

Este módulo NO depende de Qt. Como todas las funciones que tocan la base de datos, recibe
la conexión como primer parámetro y no hace 'commit' (solo lee): se puede mandar tal cual a
'execute_async', así el GPX se lee fuera del hilo de la interfaz.

Qué hace 'load_track_detail(conn, id)':
    - Busca el track en el catálogo ('media_queries.fetch_media_file'). Si no está, o su
      disco está desconectado, o el catálogo lo tiene por ausente, no abre nada y dice por
      qué ('DetailFailure').
    - Lee el GPX entero ('core/tracks/gpx_document.read_gpx_path'). Si el archivo ha
      desaparecido después de la última comprobación, «ausente»; si no es un GPX o está
      dañado, «ilegible» (con un aviso en el registro); sin ningún punto, «vacío».
    - Calcula su perfil ('core/tracks/profile.build_profile') y devuelve los dos juntos
      ('TrackDetail').

Lo usa 'controllers/track_detail_controller.py' (el track activo del mapa y la banda del
perfil, con memoria de los últimos leídos); la edición de los GPX (TRK 6) y las fotos de un
track (TRK 8) pueden partir de aquí.

Uso:
    detalle = load_track_detail(conn, 12)
    if isinstance(detalle, TrackDetail):
        detalle.path.point_count, detalle.profile.totals.distance_m
    else:
        detalle            # DetailFailure.MISSING, OFFLINE...: por qué no

1.0.0 Primera versión (05/12/2026; docs/AUDITORIA.md, AUD 5.1): sacado tal cual de
      'controllers/track_detail_controller.py' 1.3.0, donde se escribió (pasos 4.3 y 5.3 de
      docs/MOD_TRACKS.md).

Prueba rápida (desde la raíz del proyecto; sin Qt):
    python -m core.catalog.track_detail
"""

__version__ = "1.0.0"
__all__ = ["DetailFailure", "TrackDetail", "load_track_detail"]

# Librerías estándar
import sqlite3
from dataclasses import dataclass
from enum import StrEnum

# Librerías de terceros
from loguru import logger

# Módulos del proyecto
from core.catalog.media_queries import AVAILABLE, OFFLINE, fetch_media_file
from core.metadata.track.gpx_reader import GpxError
from core.tracks.gpx_document import TrackPath, read_gpx_path
from core.tracks.profile import ElevationProfileData, build_profile


class DetailFailure(StrEnum):
    """Por qué no se ha podido leer el recorrido de un track (para decírselo al usuario)."""

    NOT_IN_CATALOG = "not_in_catalog"  # ese id no está en el catálogo
    MISSING = "missing"  # ausente: su unidad está, pero el archivo no
    OFFLINE = "offline"  # sin conexión: su disco no está conectado
    UNREADABLE = "unreadable"  # no es un GPX, está dañado o no se puede abrir
    EMPTY = "empty"  # un GPX sin ningún punto de recorrido
    ERROR = "error"  # un error inesperado al leerlo


@dataclass(frozen=True, slots=True)
class TrackDetail:
    """El detalle de un track: su recorrido completo y su perfil de elevación."""

    path: TrackPath
    profile: ElevationProfileData


def _read_path(conn: sqlite3.Connection, track_id: int) -> TrackPath | DetailFailure:
    """El recorrido completo de un track del catálogo, o por qué no se puede leer."""
    media = fetch_media_file(conn, track_id)
    if media is None:
        return DetailFailure.NOT_IN_CATALOG
    if media.availability == OFFLINE:
        return DetailFailure.OFFLINE
    if media.availability != AVAILABLE:
        return DetailFailure.MISSING
    try:
        return read_gpx_path(media.path)
    except FileNotFoundError:
        return DetailFailure.MISSING  # desapareció después de la última comprobación
    except (GpxError, OSError) as error:
        logger.warning(f"No se pudo leer el recorrido de {media.path.name}: {error}")
        return DetailFailure.UNREADABLE


def load_track_detail(conn: sqlite3.Connection, track_id: int) -> TrackDetail | DetailFailure:
    """Lee el recorrido de un track y calcula su perfil (para 'execute_async': las dos
    cosas, fuera del hilo de la interfaz).

    Returns:
        El detalle, o por qué no se ha podido leer (también si no tiene ningún punto).
    """
    path = _read_path(conn, track_id)
    if isinstance(path, DetailFailure):
        return path
    if path.point_count == 0:
        return DetailFailure.EMPTY
    return TrackDetail(path, build_profile(path))


if __name__ == "__main__":
    # Autoprueba (sin Qt): un catálogo en memoria y GPX en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.track_detail
    import tempfile
    from pathlib import Path

    from core.catalog.catalog_schema import apply_migrations, configure_connection

    def _gpx(first_latitude: float, count: int) -> str:
        """Un GPX con 'count' puntos en un segmento (altitud 100, 101...), uno más en otro
        segmento y tantos puntos de interés como puntos tiene el primero."""
        points = "".join(
            f'<trkpt lat="{first_latitude + i * 0.001:.3f}" lon="-3.0"><ele>{100 + i}</ele></trkpt>'
            for i in range(count)
        )
        marks = "".join(
            f'<wpt lat="{first_latitude + i * 0.001:.3f}" lon="-3.0"><name>W{i}</name></wpt>'
            for i in range(count)
        )
        return (
            f'<gpx version="1.1" creator="x">{marks}<trk><trkseg>'
            f"{points}</trkseg><trkseg><trkpt lat=\"50\" lon=\"1\"/></trkseg></trk></gpx>"
        )

    logger.remove()  # los avisos esperados no ensucian la salida

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        conn = sqlite3.connect(":memory:")
        configure_connection(conn)
        apply_migrations(conn)
        conn.execute(
            "INSERT INTO storage_locations(name, absolute_path) VALUES ('P', ?)", (str(base),)
        )
        conn.execute(
            "INSERT INTO storage_locations(name, absolute_path, is_online) VALUES ('Q', ?, 0)",
            (str(base / "desconectado"),),
        )
        # 1: un GPX de 3 puntos (+ 1 en otro segmento); 8: ausente en el disco (el catálogo
        # aún no lo sabe); 9: no es un GPX; 10: ausente según el catálogo (aunque el archivo
        # está); 11: en un disco desconectado; 12: un GPX sin puntos; 999: no está
        (base / "t1.gpx").write_text(_gpx(41.0, 3), encoding="utf-8")
        (base / "t9.gpx").write_text("<kml/>", encoding="utf-8")
        (base / "t10.gpx").write_text(_gpx(41.0, 3), encoding="utf-8")
        (base / "t12.gpx").write_text('<gpx version="1.1" creator="x"><trk/></gpx>', encoding="utf-8")
        for number, location, missing in ((1, 1, 0), (8, 1, 0), (9, 1, 0), (10, 1, 1),
                                          (11, 2, 0), (12, 1, 0)):  # fmt: skip
            name = f"t{number}.gpx"
            conn.execute(
                "INSERT INTO media_items(id, storage_location_id, relative_path, file_name, title, "
                "file_extension, media_type, mime_type, file_size, file_mtime_ns, is_missing) "
                "VALUES (?, ?, ?, ?, ?, 'gpx', 'track', 'application/gpx+xml', 1, 1, ?)",
                (number, location, name, name, name, missing),
            )

        # --- 1. El recorrido entero (los dos segmentos y los puntos de interés) y su perfil
        detail = load_track_detail(conn, 1)
        assert isinstance(detail, TrackDetail), detail
        assert [len(segment) for segment in detail.path.segments] == [3, 1]
        assert detail.path.segments[0].latitudes.tolist() == [41.0, 41.001, 41.002]
        assert [w.name for w in detail.path.waypoints] == ["W0", "W1", "W2"]
        assert detail.profile.point_count == detail.path.point_count == 4
        assert detail.profile.totals.elevation_max_m == 102

        # --- 2. Por qué no se puede leer, en cada caso (sin abrir el archivo si el catálogo
        #        ya sabe que no está)
        failures = {number: load_track_detail(conn, number) for number in (8, 9, 10, 11, 12, 999)}
        assert failures == {
            8: DetailFailure.MISSING, 9: DetailFailure.UNREADABLE, 10: DetailFailure.MISSING,
            11: DetailFailure.OFFLINE, 12: DetailFailure.EMPTY, 999: DetailFailure.NOT_IN_CATALOG,
        }, failures  # fmt: skip

        # --- 3. El motivo, como texto (así viaja en la señal 'detail_failed' del controlador)
        assert str(DetailFailure.MISSING) == "missing" and DetailFailure("offline") is DetailFailure.OFFLINE
        conn.close()

    print("Autoprueba finalizada correctamente.")
