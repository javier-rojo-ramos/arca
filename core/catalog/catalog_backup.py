"""Copias de seguridad del catálogo ('catalogo.db'), en la carpeta 'backups/' del catálogo.

Este módulo no depende de Qt. Hoy lo usa 'open_catalog' antes de migrar un catálogo de
una versión anterior (AUD 2.4); más adelante, las copias de 'CAT 7'. Uso:

    path = backup_catalog(conn, catalog_directory, schema_version)  # ya completa
    list_backups(catalog_directory)  # las copias, de la más antigua a la más nueva

Cómo es una copia (decidido por el autor el 04/12/2026):
    - En '<catálogo>/backups/', con el nombre 'catalogo_2026-12-04_1032_v7.db': la fecha y
      la hora (locales) primero, para que se ordenen solas por el nombre; 'v7', la versión
      del esquema que tiene la copia ('PRAGMA user_version'; antes de migrar, la de antes).
      Si ya hay una con ese nombre (dos en el mismo minuto), '..._v7_2.db'.
    - Es un catálogo completo: para volver a ella, con la aplicación cerrada, se borran
      'catalogo.db-wal' y 'catalogo.db-shm' si están (si no, SQLite los aplicaría a la
      copia y la dañaría) y se copia como 'catalogo.db'. Las miniaturas no se copian: se
      regeneran.
    - Se guardan las 10 más recientes ('MAX_BACKUPS'): al hacer otra, se borran las más
      antiguas. Solo se borran archivos con ese nombre exacto (y los temporales que dejara
      una copia interrumpida); nada más de la carpeta se toca.

Cómo se hace: con la API de copia de SQLite (una copia coherente, aunque el catálogo esté
abierto), a un temporal de la misma carpeta que se comprueba ('PRAGMA quick_check' y su
versión) y después se renombra: una copia a medias nunca parece una copia. Con el catálogo
del autor (12 MB, 15 306 archivos), unas décimas de segundo.

1.0.0 Primera versión (AUD 2.4): la copia antes de migrar.

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.catalog_backup
"""

__version__ = "1.0.0"
__all__ = [
    "BACKUPS_DIRECTORY",
    "MAX_BACKUPS",
    "CatalogBackupError",
    "backup_catalog",
    "list_backups",
]

# Librerías estándar
import os
import re
import sqlite3
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

# Librerías de terceros
from loguru import logger

# Carpeta de las copias, dentro de la del catálogo
BACKUPS_DIRECTORY = "backups"

# Cuántas copias se guardan (las más recientes)
MAX_BACKUPS = 10

# 'catalogo_2026-12-04_1032_v7.db' (y '..._v7_2.db' si coinciden en el minuto); con
# '.tmp' al final, el temporal de una copia que no terminó
_BACKUP_NAME = re.compile(
    r"^catalogo_(\d{4}-\d{2}-\d{2}_\d{4})_v(\d+)(?:_(\d+))?\.db(\.tmp)?$"
)
_TEMP_SUFFIX = ".tmp"


class CatalogBackupError(Exception):
    """No se pudo hacer la copia del catálogo (el motivo, en el texto)."""


def backup_catalog(
    conn: sqlite3.Connection,
    catalog_directory: str | Path,
    schema_version: int,
    *,
    now: datetime | None = None,
    keep: int = MAX_BACKUPS,
) -> Path:
    """Copia el catálogo en su carpeta 'backups/' y deja solo las 'keep' más recientes.

    Args:
        conn: Conexión al catálogo ('catalogo.db'). Solo se lee; no hace 'commit'.
        catalog_directory: Carpeta del catálogo.
        schema_version: Versión del esquema del catálogo (va en el nombre de la copia).
        now: Fecha y hora de la copia (las autopruebas); por defecto, ahora.
        keep: Cuántas copias se guardan.

    Returns:
        La ruta de la copia, ya completa y comprobada.

    Raises:
        CatalogBackupError: Si no se pudo hacer (sin espacio, sin permiso...). No queda
            ningún temporal.
    """
    started = time.perf_counter()
    folder = Path(catalog_directory) / BACKUPS_DIRECTORY
    temp: Path | None = None
    try:
        folder.mkdir(exist_ok=True)
        target = _free_name(folder, now or datetime.now(), schema_version)
        temp = target.with_name(target.name + _TEMP_SUFFIX)
        temp.unlink(missing_ok=True)
        _copy_to(conn, temp)
        _check_copy(temp, schema_version)
        os.replace(temp, target)
    except (OSError, sqlite3.Error, CatalogBackupError) as exc:
        if temp is not None:
            _remove_quietly(temp)
        logger.opt(exception=True).error(f"No se pudo hacer la copia del catálogo en {folder}")
        if isinstance(exc, CatalogBackupError):
            raise
        raise CatalogBackupError(str(exc)) from exc

    elapsed_ms = (time.perf_counter() - started) * 1000
    logger.info(f"Copia del catálogo: {target} ({elapsed_ms:.0f} ms)")
    _prune(folder, keep)
    return target


def list_backups(catalog_directory: str | Path) -> list[Path]:
    """Las copias del catálogo, de la más antigua a la más nueva (por su nombre).

    Sin la carpeta 'backups/' (aún no se ha hecho ninguna), una lista vacía.
    """
    folder = Path(catalog_directory) / BACKUPS_DIRECTORY
    try:
        names = [entry.name for entry in os.scandir(folder) if entry.is_file()]
    except FileNotFoundError:
        return []
    backups = []
    for name in names:
        match = _BACKUP_NAME.match(name)
        if match and not match.group(4):  # sin los temporales
            backups.append((match.group(1), int(match.group(3) or 1), folder / name))
    return [path for *_key, path in sorted(backups)]


def _free_name(folder: Path, when: datetime, schema_version: int) -> Path:
    """El nombre de la copia; si ya existe (dos en el mismo minuto), con '_2', '_3'..."""
    stem = f"catalogo_{when:%Y-%m-%d_%H%M}_v{schema_version}"
    candidate = folder / f"{stem}.db"
    counter = 1
    while candidate.exists():
        counter += 1
        candidate = folder / f"{stem}_{counter}.db"
    return candidate


def _copy_to(conn: sqlite3.Connection, temp: Path) -> None:
    """Copia la base de datos de 'conn' en 'temp' con la API de copia de SQLite."""
    with closing(sqlite3.connect(temp)) as target:
        # La copia se confirma con su sincronización completa: llega al disco antes de
        # renombrarla (FULL es lo normal en este modo; se pide por si acaso)
        target.execute("PRAGMA synchronous = FULL;")
        conn.backup(target)


def _check_copy(temp: Path, schema_version: int) -> None:
    """Comprueba que la copia se lee entera y tiene la versión esperada.

    Raises:
        CatalogBackupError: Si no cuadra.
    """
    with closing(sqlite3.connect(temp)) as copy:
        result = copy.execute("PRAGMA quick_check;").fetchone()[0]
        version = copy.execute("PRAGMA user_version;").fetchone()[0]
    if result != "ok" or version != schema_version:
        raise CatalogBackupError(
            f"la copia no ha salido bien (comprobación: {result}; versión: {version})"
        )


def _prune(folder: Path, keep: int) -> None:
    """Borra las copias más antiguas (deja 'keep') y los temporales de copias que no
    terminaron. Nunca falla: si no puede borrar algo, lo apunta y sigue."""
    stale = []
    try:
        stale = [
            entry.name for entry in os.scandir(folder)
            if entry.is_file() and (match := _BACKUP_NAME.match(entry.name)) and match.group(4)
        ]
    except OSError:
        logger.opt(exception=True).warning(f"No se pudo leer la carpeta de copias: {folder}")
    backups = list_backups(folder.parent)
    old = backups[: max(len(backups) - keep, 0)]
    for path in [*old, *(folder / name for name in stale)]:
        try:
            path.unlink()
            logger.info(f"Copia antigua del catálogo borrada: {path.name}")
        except OSError:
            logger.opt(exception=True).warning(f"No se pudo borrar la copia: {path}")


def _remove_quietly(path: Path) -> None:
    """Borra el temporal de una copia que falló (sin ocultar el error original)."""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning(f"No se pudo borrar el temporal de la copia: {path}")


if __name__ == "__main__":
    # Autoprueba con un catálogo de verdad en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.catalog_backup
    import tempfile

    from core.catalog.catalog_builder import CatalogBuilder
    from core.catalog.catalog_schema import SCHEMA_VERSION, configure_connection

    with tempfile.TemporaryDirectory() as tmp:
        catalog_dir = Path(tmp) / "Catálogo"
        db_path = CatalogBuilder(catalog_dir).build()
        backups_dir = catalog_dir / BACKUPS_DIRECTORY
        assert list_backups(catalog_dir) == []  # sin la carpeta: ninguna

        with closing(sqlite3.connect(db_path)) as conn:
            configure_connection(conn)
            conn.execute(
                "INSERT INTO storage_locations(id, name, absolute_path) VALUES (1, 'F', 'C:/F')"
            )
            conn.commit()

            # 1. Una copia: su nombre, su contenido, su versión y su marca; sin temporales
            #    ni archivos del modo WAL a su lado
            moment = datetime(2026, 12, 4, 10, 32)
            first = backup_catalog(conn, catalog_dir, SCHEMA_VERSION, now=moment)
            assert first.name == f"catalogo_2026-12-04_1032_v{SCHEMA_VERSION}.db", first.name
            with closing(sqlite3.connect(first)) as copy:
                assert copy.execute("SELECT name FROM storage_locations").fetchall() == [("F",)]
                assert copy.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
                assert copy.execute("PRAGMA application_id").fetchone()[0] != 0
            assert sorted(p.name for p in backups_dir.iterdir()) == [first.name]
            print("Copia:", first.name)

            # 2. Otra en el mismo minuto: no pisa la primera
            second = backup_catalog(conn, catalog_dir, SCHEMA_VERSION, now=moment)
            assert second.name == f"catalogo_2026-12-04_1032_v{SCHEMA_VERSION}_2.db", second.name
            assert list_backups(catalog_dir) == [first, second]
            print("En el mismo minuto:", second.name)

            # 3. Se guardan las más recientes; lo que no es una copia no se toca, y el
            #    temporal de una copia interrumpida se borra
            for day in range(1, 13):  # doce copias antiguas, de noviembre
                (backups_dir / f"catalogo_2026-11-{day:02d}_0900_v6.db").write_bytes(b"x")
            (backups_dir / "notas.txt").write_text("del usuario", encoding="utf-8")
            (backups_dir / "catalogo_mio.db").write_bytes(b"x")
            (backups_dir / "catalogo_2026-11-30_2359_v6.db.tmp").write_bytes(b"x")
            newest = backup_catalog(
                conn, catalog_dir, SCHEMA_VERSION, now=datetime(2026, 12, 5, 8, 0), keep=10
            )
            # 15 copias: se borran las 5 más antiguas (del 1 al 5 de noviembre)
            kept = list_backups(catalog_dir)
            november = [backups_dir / f"catalogo_2026-11-{d:02d}_0900_v6.db" for d in range(6, 13)]
            assert kept == [*november, first, second, newest], kept
            others = sorted(p.name for p in backups_dir.iterdir() if p not in kept)
            assert others == ["catalogo_mio.db", "notas.txt"], others
            print("Guardadas las 10 más recientes; lo demás de la carpeta, intacto")

        # 4. Si no se puede hacer (aquí, 'backups' es un archivo), avisa y no deja nada
        other_dir = Path(tmp) / "Otro"
        other_db = CatalogBuilder(other_dir).build()
        (other_dir / BACKUPS_DIRECTORY).write_text("no es una carpeta", encoding="utf-8")
        with closing(sqlite3.connect(other_db)) as conn:
            try:
                backup_catalog(conn, other_dir, SCHEMA_VERSION)
            except CatalogBackupError as error:
                print("Sin poder hacerla:", error)
            else:
                raise AssertionError("Debería fallar si no se puede crear la carpeta")
        assert sorted(p.name for p in other_dir.iterdir() if p.is_file()) == [
            "backups", "catalogo.db"
        ]

    print("Autoprueba finalizada correctamente.")
