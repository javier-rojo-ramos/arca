"""Los datos de la ficha de un vídeo (la vista individual del módulo Vídeo; VID 8.1).

Este módulo NO depende de Qt. 'fetch_record_data(conn, media_id)' lee, en una sola llamada
(para lanzarla con 'CatalogDatabaseManager.execute_async'), lo que necesita la ficha de un
archivo:

    - lo mismo que las secciones «Vídeo» y «Ficha» del inspector, de ese archivo:
      'fetch_video_stats' y 'fetch_work_stats' ('core/catalog/video_stats.py');
    - lo del propio archivo: su nombre, su carpeta (completa), su tamaño, su valoración y su
      etiqueta de color.

Los textos los escribe 'ui_helpers/record/record_context.py', con los del inspector.

Lo que todavía no rellena ningún paso (el título original, la sinopsis, los géneros, las
personas, las puntuaciones de la web y el cartel; VID 4.2, VID 6 y VID 7) aún no se lee:
se añadirá aquí cuando lo haya. La ficha ya tiene sus campos, vacíos.

Como el resto de 'core/catalog', recibe la conexión como primer parámetro y no hace commit.

1.0.0 Primera versión (12/12/2026; docs/MOD_VIDEO.md, paso VID 8.1a2).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.video_record
"""

__version__ = "1.0.0"
__all__ = ["RecordData", "fetch_record_data"]

# Librerías estándar
import sqlite3
from dataclasses import dataclass
from pathlib import PurePath

# Módulos del proyecto
from core.catalog.video_stats import VideoStats, WorkStats, fetch_video_stats, fetch_work_stats


@dataclass(frozen=True, slots=True)
class RecordData:
    """Lo que necesita la ficha de un archivo de vídeo.

    Attributes:
        media_id: El archivo.
        file_name: Su nombre, con la extensión.
        folder: Su carpeta, completa (la de su ubicación más la suya dentro de ella). Pura
            ('PurePath'): no se comprueba en el disco.
        file_size: Su tamaño, en bytes.
        rating: Su valoración, de 0 (sin estrellas) a 5.
        color_label: Su etiqueta de color ('red'...; 'core/catalog/color_labels.py'), o None.
        video: Sus datos técnicos y sus pistas, como en la sección «Vídeo» del inspector.
        work: Su obra y lo que es en ella, como en la sección «Ficha» del inspector.
    """

    media_id: int
    file_name: str
    folder: PurePath
    file_size: int
    rating: int
    color_label: str | None
    video: VideoStats
    work: WorkStats


def fetch_record_data(conn: sqlite3.Connection, media_id: int) -> RecordData | None:
    """Los datos de la ficha de un archivo, o None si ya no está en el catálogo."""
    row = conn.execute(
        """SELECT m.file_name, l.absolute_path, m.relative_path, m.file_size, m.rating,
                  m.color_label
             FROM media_items AS m
             JOIN storage_locations AS l ON l.id = m.storage_location_id
            WHERE m.id = ?""",
        (media_id,),
    ).fetchone()
    if row is None:
        return None
    file_name, root, relative, file_size, rating, color_label = row
    # 'relative_path' lleva siempre '/' (también en Windows); PurePath la escribe con el
    # separador del sistema, como la carpeta de la sección «Selección» del inspector
    folder = PurePath(root, *relative.split("/")[:-1])
    return RecordData(
        media_id=media_id,
        file_name=file_name,
        folder=folder,
        file_size=file_size,
        rating=rating,
        color_label=color_label,
        video=fetch_video_stats(conn, [media_id]),
        work=fetch_work_stats(conn, [media_id]),
    )


if __name__ == "__main__":
    # Autoprueba con una base de datos en memoria.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.video_record
    from core.catalog.catalog_schema import apply_migrations, configure_connection

    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', 'D:/Vídeos')")
    for media_id, relative, rating, label in (
        (1, "Películas 4K/El Padrino 1 - 4K HDR.mkv", 4, "red"),
        (2, "suelto.avi", 0, None),
    ):
        db.execute(
            """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                   title, file_extension, media_type, mime_type, file_size, file_mtime_ns,
                   rating, color_label)
               VALUES (?, 1, ?, ?, '', 'mkv', 'video', 'x/x', 3221225472, 1, ?, ?)""",
            (media_id, relative, relative.rsplit("/", 1)[-1], rating, label),
        )
    db.execute("UPDATE media_items SET duration = 10628.0 WHERE id = 1")
    db.execute(
        "INSERT INTO video_details(media_id, container, video_codec) VALUES (1, 'matroska', 'hevc')"
    )
    db.execute("INSERT INTO video_works(id, kind, title, year) VALUES (1, 'movie', 'El padrino', 1972)")
    db.execute("UPDATE video_details SET work_id = 1, edition = '4K HDR' WHERE media_id = 1")

    # --- Un vídeo con obra: lo del archivo y lo mismo que el inspector
    data = fetch_record_data(db, 1)
    assert data is not None
    assert (data.file_name, data.file_size, data.rating, data.color_label) == (
        "El Padrino 1 - 4K HDR.mkv", 3221225472, 4, "red"
    )
    assert data.folder == PurePath("D:/Vídeos", "Películas 4K"), data.folder
    assert data.video == fetch_video_stats(db, [1]) and data.video.duration_s == 10628.0
    assert data.work == fetch_work_stats(db, [1]) and data.work.with_work == 1

    # --- En la raíz de su ubicación, sin obra ni datos técnicos, sin valoración ni color
    loose = fetch_record_data(db, 2)
    assert loose is not None and loose.folder == PurePath("D:/Vídeos")
    assert (loose.rating, loose.color_label, loose.work.with_work) == (0, None, 0)

    # --- Uno que ya no está en el catálogo
    assert fetch_record_data(db, 999) is None
    print("Autoprueba finalizada correctamente.")
