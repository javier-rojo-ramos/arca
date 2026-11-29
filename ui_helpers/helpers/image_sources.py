"""De dónde sale la imagen que suelta o pega el usuario: un archivo o los bytes de una imagen.

Para cambiar la carátula (MUS 9.3b): lo que se arrastra sobre ella, lo que hay en el
portapapeles o lo que se elige con «Añadir carátula…». No prepara la imagen (lo hace el
trabajo, en su hilo: 'core/catalog/cover_changes.change_covers_from_image'); solo dice de
dónde sale:

    image_from_mime(mime)      # Path (un archivo de imagen), bytes (una imagen) o None
    clipboard_image()          # lo mismo, del portapapeles
    copy_cover(datos)          # «Copiar carátula»: al portapapeles (MUS 9.4)

    - UNA CARÁTULA COPIADA EN LA APLICACIÓN («Copiar carátula», 'copy_cover'): sus bytes
      TAL CUAL, los de su archivo ('ARCA_COVER_MIME'): al pegarla, con la marca
      'cover_image.CopiedCover', y 'prepare_cover' la deja tal cual (aunque pase de 1 200
      px): en otras canciones, la misma imagen, con la misma huella (un álbum queda con una
      sola carátula). Va también como imagen, para pegarla en otros programas.
    - ARCHIVOS (lo que se arrastra o se copia en el Explorador): el primero que sea una
      imagen ('cover_image.is_image', que solo mira su cabecera): su ruta (se lee en el
      trabajo). Los que no son imágenes (una canción, un texto) no cuentan.
    - UNA IMAGEN (la que copia un navegador o un editor): sus bytes en PNG (sin pérdida:
      'prepare_cover' la deja así si no pasa de 1 200 px, o la pasa a JPEG).
    - Si no hay ninguna de las dos: None (p. ej. «Pegar carátula», en gris).

'IMAGE_FILE_FILTER': el filtro de la ventana de «Añadir carátula…».

1.1.1 Una carátula copiada en la aplicación, al pegarla, con la marca 'CopiedCover':
      se pone tal cual, aunque pase de 1 200 px.
1.1.0 «Copiar carátula» ('copy_cover', 'ARCA_COVER_MIME'): pegada en la aplicación, la
      imagen exacta (MUS 9.4).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 9.3b).

Prueba rápida (sin ventana; necesita PySide6):
    python -m ui_helpers.helpers.image_sources
"""

__version__ = "1.1.1"
__all__ = [
    "ARCA_COVER_MIME",
    "IMAGE_FILE_FILTER",
    "clipboard_image",
    "copy_cover",
    "image_from_mime",
]

# Librerías estándar
from pathlib import Path

# Librerías de terceros (Qt)
from qtpy.QtCore import QBuffer, QByteArray, QIODevice, QMimeData
from qtpy.QtGui import QGuiApplication, QImage

# Módulos del proyecto
from core.audio.cover_image import CopiedCover, is_image

# El tipo propio de una carátula copiada en la aplicación (sus bytes, tal cual)
ARCA_COVER_MIME = "application/x-arca-cover"

# El filtro de la ventana de «Añadir carátula…» (lo que Pillow sabe abrir y es habitual)
IMAGE_FILE_FILTER = (
    "Imágenes (*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tif *.tiff);;Todos los archivos (*)"
)


def image_from_mime(mime: QMimeData | None) -> Path | bytes | None:
    """La imagen de lo que se suelta o se pega (ver el docstring del archivo)."""
    if mime is None:
        return None
    if mime.hasFormat(ARCA_COVER_MIME):
        data = bytes(mime.data(ARCA_COVER_MIME).data())
        if data:
            return CopiedCover(data)  # una carátula copiada en la aplicación: tal cual
    if mime.hasUrls():
        for url in mime.urls():
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                if path.is_file() and is_image(path):
                    return path
    if mime.hasImage():
        image = mime.imageData()
        if isinstance(image, QImage) and not image.isNull():
            return _png_bytes(image)
    return None


def clipboard_image() -> Path | bytes | None:
    """La imagen del portapapeles ('image_from_mime'), o None si no hay ninguna."""
    return image_from_mime(QGuiApplication.clipboard().mimeData())


def copy_cover(data: bytes) -> bool:
    """«Copiar carátula»: la imagen al portapapeles, con sus bytes tal cual (para pegarla
    en la aplicación) y como imagen (para otros programas). False si no es una imagen."""
    image = QImage()
    if not image.loadFromData(data):
        return False
    mime = QMimeData()
    mime.setData(ARCA_COVER_MIME, QByteArray(data))
    mime.setImageData(image)
    QGuiApplication.clipboard().setMimeData(mime)
    return True


def _png_bytes(image: QImage) -> bytes | None:
    """Los bytes de una imagen en PNG (None si no se puede)."""
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    saved = image.save(buffer, "PNG")
    buffer.close()
    return bytes(data.data()) if saved else None


if __name__ == "__main__":
    # Autoprueba sin ventana (plataforma 'offscreen' de Qt; no toca el portapapeles).
    # Ejecutar desde la raíz del proyecto:  python -m ui_helpers.helpers.image_sources
    import os
    import sys
    import tempfile

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtCore import QUrl
    from qtpy.QtGui import QColor
    from qtpy.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory(prefix="arca_image_sources_") as folder:
        root = Path(folder)
        picture = QImage(40, 30, QImage.Format.Format_RGB32)
        picture.fill(QColor(200, 30, 30))
        image_path = root / "portada.png"
        assert picture.save(str(image_path), "PNG")
        song = root / "cancion.mp3"
        song.write_bytes(b"\xff\xfb\x90\x00" + bytes(100))

        # 1. Archivos: el primero que es una imagen (la canción no cuenta)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(song)), QUrl.fromLocalFile(str(image_path))])
        assert image_from_mime(mime) == image_path
        only_song = QMimeData()
        only_song.setUrls([QUrl.fromLocalFile(str(song))])
        assert image_from_mime(only_song) is None
        # 2. Una imagen: sus bytes en PNG
        with_image = QMimeData()
        with_image.setImageData(picture)
        data = image_from_mime(with_image)
        assert isinstance(data, bytes) and data.startswith(b"\x89PNG")
        loaded = QImage()
        assert loaded.loadFromData(data) and (loaded.width(), loaded.height()) == (40, 30)
        # 3. Nada: texto, vacío o None
        text = QMimeData()
        text.setText("hola")
        assert image_from_mime(text) is None and image_from_mime(QMimeData()) is None
        assert image_from_mime(None) is None
        # 4. Una carátula copiada en la aplicación: pegada, sus bytes tal cual (no en PNG)
        jpeg = QByteArray()
        jpeg_buffer = QBuffer(jpeg)
        jpeg_buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        picture.save(jpeg_buffer, "JPEG")
        jpeg_buffer.close()
        original = bytes(jpeg.data())
        assert copy_cover(original)
        pasted = clipboard_image()  # el portapapeles de 'offscreen', no el del sistema
        assert pasted == original and isinstance(pasted, CopiedCover)
        assert QGuiApplication.clipboard().mimeData().hasImage()  # y como imagen
        assert not copy_cover(b"no es una imagen")
        QGuiApplication.clipboard().clear()
    print("Autoprueba finalizada correctamente.")
