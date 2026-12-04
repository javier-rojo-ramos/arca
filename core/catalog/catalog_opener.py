"""Apertura de un catálogo existente: comprobaciones y migración del esquema.

Este módulo NO depende de Qt: es Python puro, así que se puede probar desde la
consola. Es el paso que hay que dar ANTES de crear el 'CatalogDatabaseManager':

    opened = open_catalog(catalog_directory)    # síncrono: tarda milisegundos
    manager = CatalogDatabaseManager(opened.db_path, lock=opened.lock)  # ya en hilos
    is_same_catalog(carpeta, catalogo_abierto)  # ¿es la carpeta del catálogo abierto?

Por qué es un paso aparte y síncrono: las migraciones del esquema deben aplicarse
UNA sola vez y sin otras conexiones escribiendo. El gestor asíncrono abre varias
conexiones en hilos distintos, así que migrar con él en marcha no sería seguro.

Qué comprueba, en este orden:
    1. Que la carpeta contiene el archivo 'catalogo.db' y no está en una unidad de red
       (un NAS, una carpeta compartida): allí SQLite no puede usar el modo WAL y la base
       de datos se podría dañar (AUD 2.2; al crear, 'CatalogBuilder.check_location').
    2. Que no lo tiene abierto otra instancia del programa: coge su candado
       ('catalog_lock.py', AUD 2.1) antes de tocar nada. El candado es del catálogo
       abierto: lo suelta el gestor de la base de datos al cerrarlo ('shutdown'); si la
       apertura falla, se suelta aquí. Una misma instancia tampoco puede cogerlo dos
       veces: el catálogo abierto no se vuelve a abrir (ver 'is_same_catalog').
    3. Que ese archivo es realmente una base de datos SQLite.
    4. Que es un catálogo nuestro y no un archivo ajeno que casualmente se llama
       igual: una base de datos con tablas pero sin versión de esquema se rechaza,
       en lugar de añadirle nuestras tablas. Un catálogo con versión tiene que llevar
       la marca 'APPLICATION_ID'; sin ella, es de la fase de pruebas anterior a
       consolidar el esquema (05/11/2026, aún como EMC Manager) y se rechaza con un
       mensaje propio: no se puede migrar.
    5. Que no es de una versión más NUEVA de la aplicación (se rechaza sin tocarlo).
    6. Si es de una versión más antigua, aplica las migraciones pendientes. Antes, una
       copia de seguridad en su carpeta 'backups/' ('catalog_backup.py', AUD 2.4): si no
       se puede hacer, no se migra ni se abre (el catálogo no se ha tocado).
    7. Termina o descarta las operaciones con archivos (renombrar, mover) que quedaron a
       medias si la aplicación se cerró ('core/file_ops/moves.reconcile_file_operations').
       Un fallo aquí no impide abrir el catálogo: se apunta en el registro.

Todos los fallos se lanzan como 'CatalogOpenError' (un 'CatalogError'), con un
mensaje en español pensado para mostrarlo tal cual al usuario.

1.5.0 Paso 6: la copia de seguridad antes de migrar (AUD 2.4).
1.4.0 Paso 1: rechaza los catálogos de una unidad de red (AUD 2.2).
1.3.0 Paso 2: el candado del catálogo (AUD 2.1); 'open_catalog' devuelve
      'OpenedCatalog' (la base de datos y el candado). 'is_same_catalog'.
1.2.0 Paso 6: el registro de operaciones con archivos (CAT 4), al abrir.
1.1.0 Rechaza los catálogos sin la marca 'APPLICATION_ID' (los de antes de consolidar el
      esquema en la v1).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.catalog_opener
"""

__version__ = "1.5.0"
__all__ = ["CatalogOpenError", "OpenedCatalog", "is_same_catalog", "open_catalog"]

# Librerías estándar
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

# Librerías de terceros
from loguru import logger

# Módulos del proyecto
from core.catalog.catalog_backup import CatalogBackupError, backup_catalog
from core.catalog.catalog_builder import CatalogBuilder, CatalogError
from core.catalog.catalog_lock import CatalogLock
from core.catalog.catalog_schema import (
    APPLICATION_ID,
    BUSY_TIMEOUT_SECONDS,
    SCHEMA_VERSION,
    SchemaVersionError,
    apply_migrations,
    configure_connection,
)
from core.catalog.media_removal import is_network_path
from core.file_ops.moves import reconcile_file_operations


class CatalogOpenError(CatalogError):
    """No se pudo abrir el catálogo (mensaje listo para mostrar al usuario)."""


@dataclass(frozen=True)
class OpenedCatalog:
    """Un catálogo abierto por 'open_catalog'.

    Attributes:
        db_path: Ruta absoluta a 'catalogo.db', lista para 'CatalogDatabaseManager'.
        lock: Su candado, ya cogido: se le pasa al gestor, que lo suelta al cerrar.
    """

    db_path: Path
    lock: CatalogLock


def open_catalog(catalog_directory: str | Path) -> OpenedCatalog:
    """Comprueba un catálogo existente, coge su candado, lo migra si hace falta y lo
    devuelve abierto.

    Args:
        catalog_directory: Carpeta del catálogo (la que contiene 'catalogo.db').

    Returns:
        La ruta de su base de datos y su candado (ver 'OpenedCatalog').

    Raises:
        CatalogOpenError: Si no existe, está en una unidad de red, lo tiene abierto otra
            instancia del programa, no es un catálogo válido, es de una versión más nueva de la aplicación o falla
            alguna migración (el candado, entonces, ya está suelto).
    """
    catalog_path = Path(catalog_directory).resolve()
    db_path = catalog_path / CatalogBuilder.DB_FILENAME

    # 1. ¿Existe el archivo? (si no, SQLite crearía uno vacío al conectar)
    if not db_path.is_file():
        raise CatalogOpenError(f"No hay ningún catálogo en esta carpeta:\n{catalog_path}")
    #    ¿Y está en un disco de este equipo? (en una unidad de red se podría dañar)
    if is_network_path(catalog_path):
        logger.warning(f"Unidad de red: no se abre el catálogo {catalog_path}")
        raise CatalogOpenError(
            "Este catálogo está en una unidad de red (un NAS o una carpeta compartida), "
            "donde su base de datos se podría dañar. Cópialo a un disco de este equipo y "
            f"ábrelo desde allí.\n\n{catalog_path}"
        )

    # 2. El candado, antes de tocar nada (las migraciones y el paso 7 escriben)
    lock = CatalogLock(catalog_path)
    try:
        acquired = lock.acquire()
    except OSError as exc:
        logger.opt(exception=True).error(f"No se pudo coger el candado del catálogo: {lock.path}")
        raise CatalogOpenError(
            f"No se pudo abrir el catálogo:\n{catalog_path}\n\n({exc})"
        ) from exc
    if not acquired:
        logger.warning(f"El catálogo lo tiene abierto otra instancia: {catalog_path}")
        raise CatalogOpenError(
            f"Este catálogo ya está abierto en otra instancia del programa.\n\n{catalog_path}"
        )

    try:
        _check_and_migrate(catalog_path, db_path)
    except BaseException:
        lock.release()
        raise

    logger.info(f"Catálogo listo: {db_path}")
    return OpenedCatalog(db_path, lock)


def is_same_catalog(catalog_directory: str | Path, other: str | Path) -> bool:
    """True si las dos carpetas son la misma (aunque se escriban distinto: mayúsculas,
    una unidad mapeada...). False si alguna no existe."""
    try:
        return os.path.samefile(catalog_directory, other)
    except OSError:
        return False


def _check_and_migrate(catalog_path: Path, db_path: Path) -> None:
    """Pasos 3 a 7 de 'open_catalog' (con su candado ya cogido).

    Raises:
        CatalogOpenError: Ver 'open_catalog'.
    """
    try:
        with closing(sqlite3.connect(db_path, timeout=BUSY_TIMEOUT_SECONDS)) as conn:
            configure_connection(conn)

            # 3 y 4. ¿Es SQLite y es de los nuestros?
            _check_is_our_catalog(conn, catalog_path)

            # 5 y 6. Versión del esquema: se rechaza la más nueva y se migra la antigua,
            #        con una copia antes
            _backup_before_migrating(conn, catalog_path)
            apply_migrations(conn)

            # 7. Lo que quedó a medias al renombrar o mover archivos
            _finish_file_operations(conn)

    except SchemaVersionError as exc:
        # El texto de la excepción ya está redactado para el usuario
        raise CatalogOpenError(f"{exc}\n\nCatálogo: {catalog_path}") from exc
    except sqlite3.Error as exc:
        # Incluye "file is not a database" (archivo corrupto o que no es SQLite)
        logger.opt(exception=True).error(f"No se pudo abrir el catálogo: {db_path}")
        raise CatalogOpenError(
            f"No se pudo abrir la base de datos del catálogo:\n{catalog_path}\n\n({exc})"
        ) from exc


def _backup_before_migrating(conn: sqlite3.Connection, catalog_path: Path) -> None:
    """Paso 6: una copia del catálogo en su carpeta 'backups/', si se va a migrar (AUD 2.4).

    Una migración que falla se deshace sola, pero una que «sale bien» y hace algo mal no
    tiene vuelta atrás. No se copia un catálogo vacío (versión 0: aún no tiene nada) ni
    uno más nuevo (lo rechaza 'apply_migrations').

    Raises:
        CatalogOpenError: Si no se puede hacer: no se migra ni se abre.
    """
    version: int = conn.execute("PRAGMA user_version;").fetchone()[0]
    if not 0 < version < SCHEMA_VERSION:
        return
    try:
        backup_catalog(conn, catalog_path, version)
    except CatalogBackupError as exc:
        raise CatalogOpenError(
            "No se pudo hacer la copia de seguridad del catálogo antes de actualizarlo; "
            f"no se ha tocado.\n\n{catalog_path}\n\n({exc})"
        ) from exc


def _finish_file_operations(conn: sqlite3.Connection) -> None:
    """Termina o descarta las operaciones con archivos que quedaron a medias.

    Nunca impide abrir el catálogo: si falla, se apunta y se sigue (las notas se quedan
    para la próxima vez).
    """
    try:
        outcome = reconcile_file_operations(conn)
    except Exception:  # noqa: BLE001 - abrir el catálogo es más importante
        if conn.in_transaction:
            conn.rollback()
        logger.opt(exception=True).error("No se pudo revisar el registro de operaciones")
        return
    if outcome.completed or outcome.discarded or outcome.kept:
        logger.info(
            f"Registro de operaciones al abrir: {outcome.completed} terminadas, "
            f"{outcome.discarded} descartadas, {outcome.kept} para otra vez"
        )


def _check_is_our_catalog(conn: sqlite3.Connection, catalog_path: Path) -> None:
    """Rechaza una base de datos que no es un catálogo de esta aplicación.

    Un catálogo nuestro siempre tiene 'user_version' >= 1 y la marca 'APPLICATION_ID'.
    Si 'user_version' vale 0, solo es aceptable que la base de datos esté completamente
    vacía; si ya tiene tablas, es un archivo ajeno y migrarlo le añadiría nuestras tablas.
    """
    user_version: int = conn.execute("PRAGMA user_version;").fetchone()[0]
    if user_version != 0:
        application_id: int = conn.execute("PRAGMA application_id;").fetchone()[0]
        if application_id == APPLICATION_ID:
            return
        if application_id == 0:
            # Con versión pero sin marca: un catálogo de la fase de pruebas, creado antes
            # de consolidar las migraciones. Su esquema no se puede migrar al actual.
            raise CatalogOpenError(
                "Este catálogo es de una versión de pruebas anterior de la aplicación "
                "y ya no se puede abrir:\n"
                f"{catalog_path}\n\n"
                "Crea un catálogo nuevo y vuelve a añadir las carpetas: la valoración, "
                "la marca, el color y las palabras clave de las fotos se recuperan de "
                "sus archivos."
            )
        raise CatalogOpenError(
            "El archivo 'catalogo.db' de esta carpeta no parece un catálogo de "
            f"esta aplicación:\n{catalog_path}"
        )

    # La consulta también falla con sqlite3.DatabaseError si el archivo no es SQLite
    has_tables = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' LIMIT 1"
    ).fetchone()
    if has_tables is not None:
        raise CatalogOpenError(
            "El archivo 'catalogo.db' de esta carpeta no parece un catálogo de "
            f"esta aplicación:\n{catalog_path}"
        )


if __name__ == "__main__":
    # Autoprueba con catálogos reales en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.catalog_opener
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)

        # 1. Un catálogo recién creado se abre: la ruta del .db y su candado, cogido
        db_path = CatalogBuilder(base / "Bueno").build()
        opened = open_catalog(base / "Bueno")
        assert opened.db_path == db_path and opened.lock.is_held
        assert not (base / "Bueno" / "backups").exists(), "sin migrar, sin copia"
        print("Catálogo válido: abierto")

        # 2. Con el candado cogido (otra instancia), no se abre; suelto, se puede abrir
        #    otra vez (las migraciones no se repiten)
        try:
            open_catalog(base / "Bueno")
        except CatalogOpenError as error:
            assert str(error).startswith(
                "Este catálogo ya está abierto en otra instancia del programa."
            ), error
            print("Abierto en otra instancia:", str(error).splitlines()[0])
        else:
            raise AssertionError("Debería rechazar un catálogo con el candado cogido")
        opened.lock.release()
        reopened = open_catalog(base / "Bueno")
        assert reopened.db_path == db_path
        reopened.lock.release()

        # 2b. ¿La carpeta del catálogo abierto? Escrita de otra forma, también
        assert is_same_catalog(base / "Bueno", base / "Bueno" / ".." / "Bueno")
        if os.name == "nt":  # en Windows, sin distinguir mayúsculas
            assert is_same_catalog(base / "Bueno", str(base / "Bueno").upper())
        assert not is_same_catalog(base / "Bueno", base / "No existe")

        # 3. Carpeta sin catálogo (y NO se crea un .db vacío ni el candado por el camino)
        (base / "Vacia").mkdir()
        try:
            open_catalog(base / "Vacia")
        except CatalogOpenError as error:
            print("Sin catálogo:", str(error).splitlines()[0])
        else:
            raise AssertionError("Debería rechazar una carpeta sin catálogo")
        assert not any((base / "Vacia").iterdir())

        # 3b. Un catálogo en una unidad de red no se abre, ni se coge su candado (simulada:
        #     en la prueba no hay ninguna; el sustituto, con la firma del real)
        def pretend_network(path: str | Path) -> bool:
            return True

        real_is_network_path = is_network_path
        is_network_path = pretend_network
        try:
            open_catalog(base / "Bueno")
        except CatalogOpenError as error:
            assert str(error).startswith("Este catálogo está en una unidad de red"), error
            print("Unidad de red:", str(error).splitlines()[0][:50], "...")
        else:
            raise AssertionError("Debería rechazar un catálogo de una unidad de red")
        finally:
            is_network_path = real_is_network_path
        free = CatalogLock(base / "Bueno")
        assert free.acquire(), "el candado debía quedar suelto"
        free.release()

        # 4. Archivo que no es SQLite (y el candado queda suelto)
        (base / "Corrupto").mkdir()
        (base / "Corrupto" / CatalogBuilder.DB_FILENAME).write_bytes(b"esto no es sqlite" * 100)
        try:
            open_catalog(base / "Corrupto")
        except CatalogOpenError as error:
            print("Archivo corrupto:", str(error).splitlines()[0])
        else:
            raise AssertionError("Debería rechazar un archivo que no es SQLite")
        free = CatalogLock(base / "Corrupto")
        assert free.acquire(), "el candado debía quedar suelto tras el fallo"
        free.release()

        # 5. Base de datos ajena (tiene tablas, pero ninguna versión de esquema)
        (base / "Ajeno").mkdir()
        foreign = base / "Ajeno" / CatalogBuilder.DB_FILENAME
        with closing(sqlite3.connect(foreign)) as conn:
            conn.execute("CREATE TABLE otra_app(x)")
            conn.commit()
        try:
            open_catalog(base / "Ajeno")
        except CatalogOpenError as error:
            print("Base de datos ajena:", str(error).splitlines()[0])
        else:
            raise AssertionError("Debería rechazar una base de datos ajena")
        with closing(sqlite3.connect(foreign)) as conn:
            tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        assert tables == ["otra_app"]  # no se le ha añadido nada

        # 6. Catálogo de una versión más nueva de la aplicación: se rechaza sin tocarlo
        newer = CatalogBuilder(base / "Nuevo").build()
        with closing(sqlite3.connect(newer)) as conn:
            conn.execute("PRAGMA user_version = 99;")
            conn.commit()
        try:
            open_catalog(base / "Nuevo")
        except CatalogOpenError as error:
            print("Versión más nueva:", str(error).splitlines()[0])
        else:
            raise AssertionError("Debería rechazar un catálogo de una versión más nueva")
        with closing(sqlite3.connect(newer)) as conn:
            assert conn.execute("PRAGMA user_version").fetchone()[0] == 99

        # 6b. Catálogo de la fase de pruebas (versión, pero sin la marca) y base de datos
        #     de otra aplicación con su propia marca: se rechazan sin tocarlos
        for name, app_id, expected in (("Antiguo", 0, "versión de pruebas"),
                                       ("OtraApp", 1234, "no parece un catálogo")):
            path = CatalogBuilder(base / name).build()
            with closing(sqlite3.connect(path)) as conn:
                conn.execute(f"PRAGMA application_id = {app_id};")
                conn.execute("PRAGMA user_version = 17;")
                conn.commit()
            try:
                open_catalog(base / name)
            except CatalogOpenError as error:
                assert expected in str(error), error
                print(f"{name}:", str(error).splitlines()[0])
            else:
                raise AssertionError(f"debería rechazar el catálogo {name}")
            with closing(sqlite3.connect(path)) as conn:
                assert conn.execute("PRAGMA user_version").fetchone()[0] == 17

        # 7. Un catálogo con la versión anterior se migra al abrirlo, con una copia antes
        #    (simulado: se añade una migración falsa a la lista, así el catálogo queda
        #    "antiguo"; la versión, también en este módulo, que la importa)
        from core.catalog import catalog_schema

        no_copy_db = CatalogBuilder(base / "SinCopia").build()  # antes de cambiar la lista
        original_migrations = catalog_schema.MIGRATIONS
        old_version = len(original_migrations)
        try:
            catalog_schema.MIGRATIONS = (
                *original_migrations,
                "ALTER TABLE media_items ADD COLUMN bit_depth INTEGER;",
            )
            catalog_schema.SCHEMA_VERSION = len(catalog_schema.MIGRATIONS)
            SCHEMA_VERSION = catalog_schema.SCHEMA_VERSION

            # 7a. Si la copia no se puede hacer ('backups' es un archivo), no se migra ni
            #     se abre, y el candado queda suelto
            (base / "SinCopia" / "backups").write_text("no es una carpeta", encoding="utf-8")
            try:
                open_catalog(base / "SinCopia")
            except CatalogOpenError as error:
                assert str(error).startswith(
                    "No se pudo hacer la copia de seguridad del catálogo antes de actualizarlo"
                ), error
                print("Sin copia:", str(error).splitlines()[0])
            else:
                raise AssertionError("Sin copia, no debía migrar ni abrir el catálogo")
            with closing(sqlite3.connect(no_copy_db)) as conn:
                assert conn.execute("PRAGMA user_version").fetchone()[0] == old_version
            free = CatalogLock(base / "SinCopia")
            assert free.acquire(), "el candado debía quedar suelto tras el fallo"
            free.release()

            # 7b. Con la copia: en 'backups/', con la versión de antes y sin la columna nueva
            open_catalog(base / "Bueno").lock.release()
            with closing(sqlite3.connect(db_path)) as conn:
                columns = [row[1] for row in conn.execute("PRAGMA table_info(media_items)")]
                assert "bit_depth" in columns
                assert conn.execute("PRAGMA user_version").fetchone()[0] == old_version + 1
            copies = list((base / "Bueno" / "backups").iterdir())
            assert len(copies) == 1 and copies[0].name.endswith(f"_v{old_version}.db"), copies
            with closing(sqlite3.connect(copies[0])) as conn:
                assert conn.execute("PRAGMA user_version").fetchone()[0] == old_version
                columns = [row[1] for row in conn.execute("PRAGMA table_info(media_items)")]
                assert "bit_depth" not in columns
            print(f"Migración al abrir: v{old_version} -> v{old_version + 1}, con la copia",
                  copies[0].name)
        finally:
            catalog_schema.MIGRATIONS = original_migrations
            catalog_schema.SCHEMA_VERSION = len(original_migrations)
            SCHEMA_VERSION = catalog_schema.SCHEMA_VERSION

        # 8. Al abrir, se termina lo que quedó a medias al renombrar (el archivo ya tiene su
        #    nombre nuevo en el disco y el catálogo aún no lo sabía)
        photos = base / "Fotos"
        photos.mkdir()
        (photos / "Hecho.jpg").write_bytes(b"x")
        half = CatalogBuilder(base / "Medias").build()
        with closing(sqlite3.connect(half)) as conn:
            conn.execute(
                "INSERT INTO storage_locations(id, name, absolute_path) VALUES (1, 'F', ?)",
                (str(photos),),
            )
            conn.execute(
                """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                       media_type, mime_type, file_size, file_mtime_ns, title)
                   VALUES (1, 1, 'Antes.jpg', 'Antes.jpg', 'photo', 'x', 1, 0, 'Antes')"""
            )
            conn.execute(
                """INSERT INTO file_operations(batch_id, kind, media_id, source_location_id,
                       source_path, target_location_id, target_path)
                   VALUES (1, 'file', 1, 1, 'Antes.jpg', 1, 'Hecho.jpg')"""
            )
            conn.commit()
        open_catalog(base / "Medias").lock.release()
        with closing(sqlite3.connect(half)) as conn:
            row = conn.execute("SELECT relative_path, title FROM media_items").fetchone()
            assert row == ("Hecho.jpg", "Hecho"), row
            assert conn.execute("SELECT COUNT(*) FROM file_operations").fetchone()[0] == 0
        print("Al abrir: terminado un renombrado que quedó a medias")

    print("Autoprueba finalizada correctamente.")
