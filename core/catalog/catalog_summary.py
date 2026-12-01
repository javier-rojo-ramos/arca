"""El resumen del catálogo abierto, para Opciones > Catálogo (CAT 7.1).

Este módulo NO depende de Qt. Tiene dos partes, que la página pide por separado:

    - 'fetch_catalog_summary(conn)': lo que hay en el catálogo, leído de la base de datos
      (como todas las funciones que la tocan, recibe la conexión primero y no hace
      'commit'; la página la lanza con 'execute_async'). Los archivos y lo que ocupan sus
      originales, por biblioteca y por tipo de archivo; cuántos están ausentes; las
      ubicaciones, cuántas están desconectadas y la fecha de la primera que se añadió.
    - 'catalog_disk_usage(catalog_dir)': lo que ocupa la carpeta del catálogo (la base de
      datos, las miniaturas de cada tipo, 'media_assets' y lo demás), recorriéndola con
      'os.scandir'. No toca la base de datos: va en un hilo aparte, no en la cola de la
      base de datos.

Reglas (acordadas con el autor el 30/11/2026 y el 01/12/2026; docs/MOD_CATALOGO.md, «Plan
de CAT 7»):
    - Los AUSENTES siguen en el catálogo: cuentan en los archivos y en el tamaño (el último
      que se conoce) de su biblioteca y del total, y se dicen aparte ('missing'). Los
      archivos de una ubicación desconectada no son ausentes: desconectarla no los marca
      (ver 'availability.py').
    - «Sin clasificar» es la clave None de 'libraries'. Solo están las bibliotecas que tienen
      algo: el orden, los nombres y las que se enseñan aunque tengan 0 los decide la página
      (de 'MODULES' y 'LIBRARY_NAMES'), no este módulo.
    - «Creado» es la fecha de la primera ubicación que sigue en el catálogo
      (MIN de 'storage_locations.created_at'): el catálogo no guarda la suya. Está en UTC
      ('CURRENT_TIMESTAMP'), así que 'created_at' es un 'datetime' con su zona (UTC) y la
      página lo pasa a la hora local con '.astimezone()'. Sin ubicaciones, None.
    - En la carpeta no se siguen los enlaces (ni las uniones de Windows), para no contar
      nada dos veces ni salirse de ella; lo que no se puede leer se salta y se cuenta
      ('unreadable'), sin fallar. 'total' es la carpeta entera.

Uso:
    summary = fetch_catalog_summary(conn)
    image = summary.libraries.get(Library.IMAGE, LibraryTotals())
    image.files, image.size, image.missing, image.media_types     # {"photo": 10352, ...}
    summary.total.files, summary.total.missing
    summary.locations, summary.offline_locations, summary.created_at

    usage = catalog_disk_usage(catalog_dir)
    usage.database, usage.thumbnails["photo"], usage.thumbnails_total, usage.total

1.0.0 Primera versión (01/12/2026; CAT 7.1).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.catalog_summary
"""

__version__ = "1.0.0"
__all__ = [
    "CatalogDiskUsage",
    "CatalogSummary",
    "LibraryTotals",
    "catalog_disk_usage",
    "fetch_catalog_summary",
]

# Librerías estándar
import os
import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

# Módulos del proyecto
from core.catalog.catalog_builder import CatalogBuilder
from core.thumbnails.cache import CACHE_DIRECTORY_NAME

# Los archivos de la base de datos: el catálogo y, mientras está abierto (modo WAL), los
# dos que crea SQLite a su lado
_DATABASE_FILES = frozenset(
    CatalogBuilder.DB_FILENAME + suffix for suffix in ("", "-wal", "-shm")
)
# La carpeta de las imágenes descargadas o extraídas (la crea 'CatalogBuilder', sin
# constante propia)
_ASSETS_DIRECTORY = "media_assets"


@dataclass(frozen=True, slots=True)
class LibraryTotals:
    """Los archivos de una biblioteca (o de todo el catálogo).

    Attributes:
        files: Cuántos hay, ausentes incluidos.
        size: Lo que ocupan sus originales, en bytes (de los ausentes, el último tamaño
            conocido).
        missing: Cuántos están ausentes.
        media_types: Cuántos hay de cada tipo de archivo ('MediaType': «photo», «video»...),
            ausentes incluidos; solo los tipos que tienen alguno.
    """

    files: int = 0
    size: int = 0
    missing: int = 0
    media_types: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CatalogSummary:
    """Lo que hay en el catálogo (ver el docstring del archivo).

    Attributes:
        libraries: Los archivos de cada biblioteca ('Library'; None, «Sin clasificar»);
            solo las que tienen alguno.
        total: Los de todo el catálogo.
        locations: Cuántas ubicaciones hay.
        offline_locations: Cuántas están desconectadas.
        created_at: Cuándo se añadió la primera ubicación que sigue en el catálogo, en UTC
            (con su zona); None sin ubicaciones.
    """

    libraries: dict[str | None, LibraryTotals] = field(default_factory=dict)
    total: LibraryTotals = field(default_factory=LibraryTotals)
    locations: int = 0
    offline_locations: int = 0
    created_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class CatalogDiskUsage:
    """Lo que ocupa la carpeta del catálogo, en bytes (ver el docstring del archivo).

    Attributes:
        database: La base de datos (con sus archivos '-wal' y '-shm', si están).
        thumbnails: Las miniaturas, por carpeta de 'cache/' (la de cada tipo de archivo:
            «photo», «audio»...); todas las que hay, también las vacías.
        assets: 'media_assets' (carteles, carátulas y fondos descargados o extraídos).
        other: Lo demás de la carpeta ('export', archivos sueltos...).
        unreadable: Cuántas carpetas o archivos no se pudieron leer (no cuentan en nada).
    """

    database: int = 0
    thumbnails: dict[str, int] = field(default_factory=dict)
    assets: int = 0
    other: int = 0
    unreadable: int = 0

    @property
    def thumbnails_total(self) -> int:
        """Lo que ocupan todas las miniaturas."""
        return sum(self.thumbnails.values())

    @property
    def total(self) -> int:
        """Lo que ocupa la carpeta entera."""
        return self.database + self.thumbnails_total + self.assets + self.other


def fetch_catalog_summary(conn: sqlite3.Connection) -> CatalogSummary:
    """Lo que hay en el catálogo (ver el docstring del archivo). Solo lee.

    Args:
        conn: Conexión sqlite3.

    Returns:
        El resumen; con el catálogo vacío, todo a 0 y sin fecha.
    """
    # Una sola pasada por 'media_items' (unos 10 ms con 15 000 archivos, medido el
    # 30/11/2026): por biblioteca y tipo de archivo, que se suman después
    groups: dict[str | None, list[tuple[str, int, int, int]]] = {}
    for library, media_type, files, size, missing in conn.execute(
        """SELECT library, media_type, COUNT(*), COALESCE(SUM(file_size), 0),
                  COALESCE(SUM(is_missing), 0)
             FROM media_items
            GROUP BY library, media_type"""
    ):
        groups.setdefault(library, []).append((media_type, int(files), int(size), int(missing)))
    libraries = {library: _totals(rows) for library, rows in groups.items()}
    total = _totals([row for rows in groups.values() for row in rows])

    locations, offline, first_added = conn.execute(
        """SELECT COUNT(*), COALESCE(SUM(is_online = 0), 0), MIN(created_at)
             FROM storage_locations"""
    ).fetchone()
    return CatalogSummary(
        libraries=libraries,
        total=total,
        locations=int(locations),
        offline_locations=int(offline),
        created_at=_utc_datetime(first_added),
    )


def _totals(rows: list[tuple[str, int, int, int]]) -> LibraryTotals:
    """Suma las filas (tipo de archivo, archivos, tamaño, ausentes) de una biblioteca, o de
    todas para el total."""
    media_types: dict[str, int] = {}
    for media_type, files, _size, _missing in rows:
        media_types[media_type] = media_types.get(media_type, 0) + files
    return LibraryTotals(
        files=sum(row[1] for row in rows),
        size=sum(row[2] for row in rows),
        missing=sum(row[3] for row in rows),
        media_types=media_types,
    )


def _utc_datetime(text: str | None) -> datetime | None:
    """Una fecha de SQLite ('YYYY-MM-DD HH:MM:SS', de 'CURRENT_TIMESTAMP': UTC) como
    'datetime' con su zona; None si no hay o no se entiende."""
    if not text:
        return None
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    # 'CURRENT_TIMESTAMP' no escribe la zona: es UTC
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def catalog_disk_usage(catalog_dir: str | Path) -> CatalogDiskUsage:
    """Lo que ocupa la carpeta del catálogo (ver el docstring del archivo). Solo lee.

    Args:
        catalog_dir: La carpeta del catálogo (la que contiene 'catalogo.db').

    Returns:
        Lo que ocupa cada parte; si la carpeta no se puede leer, todo a 0 y
        'unreadable' = 1.
    """
    entries = _list_dir(os.fspath(catalog_dir))
    if entries is None:
        return CatalogDiskUsage(unreadable=1)
    database = assets = other = unreadable = 0
    thumbnails: dict[str, int] = {}
    for entry in entries:
        if entry.name == CACHE_DIRECTORY_NAME and _is_folder(entry):
            # Las miniaturas, por la carpeta de cada tipo; lo suelto en 'cache/', aparte
            children = _list_dir(entry.path)
            if children is None:
                unreadable += 1
                continue
            for child in children:
                size, bad = _measure(child)
                unreadable += bad
                if _is_folder(child):
                    thumbnails[child.name] = size
                else:
                    other += size
            continue
        size, bad = _measure(entry)
        unreadable += bad
        if entry.name in _DATABASE_FILES:
            database += size
        elif entry.name == _ASSETS_DIRECTORY:
            assets += size
        else:
            other += size
    return CatalogDiskUsage(
        database=database,
        thumbnails=thumbnails,
        assets=assets,
        other=other,
        unreadable=unreadable,
    )


def _list_dir(path: str) -> list[os.DirEntry[str]] | None:
    """Lo que hay en una carpeta, o None si no se puede leer."""
    try:
        with os.scandir(path) as entries:
            return list(entries)
    except OSError:
        return None


def _is_folder(entry: os.DirEntry[str]) -> bool:
    """Si es una carpeta de verdad (no un enlace ni una unión de Windows)."""
    try:
        return entry.is_dir(follow_symlinks=False) and not entry.is_junction()
    except OSError:
        return False


def _measure(entry: os.DirEntry[str]) -> tuple[int, int]:
    """Lo que ocupa una entrada (un archivo, o una carpeta con todo lo de dentro) y cuántas
    cosas no se pudieron leer. Los enlaces y las uniones ni se siguen ni cuentan.

    Con una pila en lugar de recursión: el árbol de la caché tiene varios niveles
    ('cache/photo/480/12/...') y así no hay límite de profundidad.
    """
    size = unreadable = 0
    pending = [entry]
    while pending:
        current = pending.pop()
        try:
            if current.is_symlink() or current.is_junction():
                continue
            if not current.is_dir(follow_symlinks=False):
                # En Windows, el tamaño viene ya con la lista de la carpeta (sin otra
                # llamada al sistema por archivo)
                size += current.stat(follow_symlinks=False).st_size
                continue
        except OSError:
            unreadable += 1
            continue
        children = _list_dir(current.path)
        if children is None:
            unreadable += 1
        else:
            pending.extend(children)
    return size, unreadable


if __name__ == "__main__":
    # Autoprueba con un catálogo de prueba en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.catalog_summary
    import sys
    import tempfile

    from loguru import logger

    from core.catalog.catalog_schema import configure_connection

    logger.remove()  # solo el resultado de la prueba (no el registro de 'CatalogBuilder')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        catalog_dir = Path(tmp) / "Catalogo"
        db_path = CatalogBuilder(catalog_dir).build()

        # 1. Catálogo vacío: todo a 0, sin bibliotecas ni fecha
        db = sqlite3.connect(db_path)
        configure_connection(db)
        empty = fetch_catalog_summary(db)
        assert empty == CatalogSummary(), empty
        assert empty.total == LibraryTotals() and empty.created_at is None

        # 2. Dos ubicaciones (una desconectada) y archivos de cada biblioteca
        db.execute(
            """INSERT INTO storage_locations(name, absolute_path, is_online, created_at)
               VALUES ('Fotos', '/fotos', 1, '2026-11-20 08:00:00'),
                      ('Externo', '/externo', 0, '2026-11-18 23:30:00')"""
        )  # fmt: skip

        def add(name: str, media_type: str, library: str | None, size: int,
                missing: int = 0, location: int = 1) -> None:
            """Crea un archivo con su tipo, su biblioteca, su tamaño y si está ausente."""
            db.execute(
                """INSERT INTO media_items(storage_location_id, relative_path, file_name,
                       media_type, mime_type, file_size, file_mtime_ns, title, library,
                       is_missing)
                   VALUES (?, ?, ?, ?, 'x', ?, 0, 't', ?, ?)""",
                (location, name, name, media_type, size, library, missing),
            )  # fmt: skip

        add("a.jpg", "photo", "image", 1_000)
        add("b.jpg", "photo", "image", 2_000, missing=1)  # ausente: cuenta igual
        add("c.mov", "video", "image", 30_000)
        add("d.mkv", "video", "video", 500_000, location=2)  # desconectada: no es ausente
        add("e.mp3", "audio", "audio", 4_000)
        add("f.gpx", "track", "tracks", 10)
        add("g.mp4", "video", None, 7_000)  # sin clasificar
        db.commit()

        summary = fetch_catalog_summary(db)
        image = summary.libraries["image"]
        assert image == LibraryTotals(3, 33_000, 1, {"photo": 2, "video": 1}), image
        assert summary.libraries["video"] == LibraryTotals(1, 500_000, 0, {"video": 1})
        assert summary.libraries["audio"].files == 1 and summary.libraries["tracks"].size == 10
        assert summary.libraries[None] == LibraryTotals(1, 7_000, 0, {"video": 1})
        assert "ebook" not in summary.libraries  # sin nada, no está (la página la pone a 0)
        assert summary.total == LibraryTotals(
            7, 544_010, 1, {"photo": 2, "video": 3, "audio": 1, "track": 1}
        ), summary.total
        assert (summary.locations, summary.offline_locations) == (2, 1)

        # 3. «Creado»: la primera ubicación, en UTC con su zona (la página la pasa a local)
        assert summary.created_at == datetime(2026, 11, 18, 23, 30, tzinfo=UTC)
        assert summary.created_at.astimezone().tzinfo is not None
        assert _utc_datetime(None) is None and _utc_datetime("ayer") is None
        zoned = _utc_datetime("2026-11-18 23:30:00+01:00")
        assert zoned == datetime(2026, 11, 18, 22, 30, tzinfo=UTC) and zoned.tzinfo is UTC
        db.close()

        # 4. La carpeta: la base de datos, las miniaturas por tipo, 'media_assets' y lo demás
        def write(relative: str, size: int) -> None:
            """Crea un archivo de ese tamaño dentro de la carpeta del catálogo."""
            path = catalog_dir / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x" * size)

        write("cache/photo/160/0/1.jpg", 100)
        write("cache/photo/480/0/1.jpg", 400)
        write("cache/audio/160/0/5.jpg", 50)
        write("cache/suelto.tmp", 7)  # suelto en 'cache/': no es de ningún tipo
        write("media_assets/covers/3.jpg", 30)
        write("export/lista.csv", 3)
        write("notas.txt", 2)
        database = sum(
            (catalog_dir / name).stat().st_size
            for name in _DATABASE_FILES
            if (catalog_dir / name).exists()
        )
        assert database > 0

        usage = catalog_disk_usage(catalog_dir)
        assert usage.database == database, (usage.database, database)
        assert usage.thumbnails["photo"] == 500 and usage.thumbnails["audio"] == 50
        assert usage.thumbnails["video"] == 0  # las vacías que crea el catálogo, también
        assert usage.thumbnails_total == 550 and usage.assets == 30
        assert usage.other == 7 + 3 + 2 and usage.unreadable == 0
        assert usage.total == database + 550 + 30 + 12

        # 5. Un enlace a una carpeta (fuera del catálogo) no se sigue ni cuenta. Crear uno
        #    puede no estar permitido: en Windows, sin el modo de desarrollador, se prueba
        #    con una unión; si nada se puede, se salta esta parte
        outside = Path(tmp) / "fuera"
        outside.mkdir()
        (outside / "grande.bin").write_bytes(b"x" * 10_000)
        link = catalog_dir / "cache" / "photo" / "enlace"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError:
            if sys.platform == "win32":
                import _winapi

                _winapi.CreateJunction(str(outside), str(link))
        if link.exists():
            assert catalog_disk_usage(catalog_dir) == usage
        else:
            print("  (sin enlaces en este sistema: no se prueba que no se sigan)")

        # 6. Una carpeta que no se puede leer: todo a 0, sin fallar
        assert catalog_disk_usage(Path(tmp) / "no-existe") == CatalogDiskUsage(unreadable=1)

    print("Autoprueba finalizada correctamente.")
