"""La imagen de una carátula, preparada para guardarla dentro de una canción (MUS 9.2a).

Este módulo NO depende de Qt ni de la base de datos: recibe los bytes de una imagen (de un
archivo, del portapapeles, de otra canción) y devuelve los que se guardan en la etiqueta.
Lo usa quien cambia la carátula (MUS 9.3), antes de llamar al motor de escritura
('tag_writer.write_tags', con 'write_base.CoverEdit').

    cover = cover_from_file(Path("portada.webp"))   # o prepare_cover(bytes)
    prepare_cover(CopiedCover(datos))                # copiada de una canción: tal cual
    cover.data, cover.mime                           # lo que se guarda: JPEG o PNG
    cover.width, cover.height, cover.converted       # su tamaño; si se ha convertido
    image_geometry(cover.data)                       # (ancho, alto, bits, colores)
    is_image(Path("portada.webp"))                  # ¿es una imagen? (rápido)
    image_size(Path("portada.webp"))                # (1500, 1000), también rápido
    is_roughly_square((1500, 1000))                  # False: avisar antes de usarla

REGLAS (acordadas con el autor el 29/11/2026; docs/MOD_MUSICA.md §6, M4):
    - Como mucho 'MAX_COVER_SIDE' (1 200 px de lado), el tamaño «Vista previa» de las
      miniaturas: el de la carátula del inspector, que así sale en la caché a su medida.
    - TAL CUAL (los mismos bytes, sin recomprimir) un JPEG en color o en grises, o un PNG de
      8 bits, que no pasen de ese tamaño y que se vean derechos (un JPEG con giro EXIF no:
      los reproductores no lo giran).
    - Lo demás (otro formato: WebP, BMP, GIF, TIFF...; un JPEG en CMYK o girado; un PNG de 16
      bits; o más grande), CONVERTIDO a JPEG de calidad 'JPEG_QUALITY': derecho, en sRGB
      (con su perfil de color convertido), reducido a 1 200 px como mucho, sin metadatos
      (EXIF, XMP) y normal, no progresivo (lo leen todos los reproductores, también los de
      los coches). La transparencia, sobre blanco. De una imagen animada, el primer
      fotograma.
    - Una carátula COPIADA de otra canción en la aplicación («Copiar carátula»: sus bytes,
      marcados con 'CopiedCover'; acordado con el autor el 29/11/2026): si es un JPEG o un
      PNG, TAL CUAL, sea cual sea su tamaño, su color o su giro (ya es la carátula de un
      archivo: así, pegada en el resto de un álbum, todo él queda con la misma, con la misma
      huella). De otro formato (GIF, BMP, WebP), como las demás.
    Las funciones de color y tamaño son las de las miniaturas ('core/thumbnails/imaging.py').

Lo que no es una imagen (o está dañada) es 'CoverImageError'.

1.4.0 'CopiedCover': una carátula copiada de otra canción en la aplicación se guarda
      tal cual si es JPEG o PNG, aunque pase de 1 200 px (MUS 9.4).
1.3.0 'image_size' (el tamaño, de la cabecera) e 'is_roughly_square' (más de un 10 % de
      diferencia entre los lados: se avisa antes de usarla; acordado con el autor el
      29/11/2026).
1.2.0 'is_image': si unos bytes o un archivo son una imagen, mirando solo su cabecera
      (rápido: para avisar antes de lanzar el trabajo; MUS 9.3b).
1.1.0 'image_geometry': el ancho, el alto, los bits por píxel y los colores de una
      imagen, lo que pide un bloque PICTURE de FLAC (MUS 9.2b).
1.0.0 Primera versión (29/11/2026; docs/MOD_MUSICA.md, paso MUS 9.2a).

Prueba rápida (desde la raíz del proyecto; sin archivos):
    python -m core.audio.cover_image
"""

__version__ = "1.4.0"
__all__ = [
    "JPEG_QUALITY",
    "MAX_COVER_FILE_BYTES",
    "MAX_COVER_SIDE",
    "SQUARE_TOLERANCE",
    "CopiedCover",
    "CoverImage",
    "CoverImageError",
    "cover_from_file",
    "image_geometry",
    "image_size",
    "is_image",
    "is_roughly_square",
    "prepare_cover",
]

# Librerías estándar
import io
from dataclasses import dataclass
from pathlib import Path

# Librerías de terceros
from PIL import Image, UnidentifiedImageError

# Módulos del proyecto
from core.thumbnails.imaging import (
    apply_orientation,
    read_orientation,
    resize_to_long_side,
    to_srgb,
    to_working_mode,
)

# Lado mayor de una carátula (px): el tamaño «Vista previa» de las miniaturas (M4)
MAX_COVER_SIDE = 1200
# Calidad del JPEG de una carátula convertida
JPEG_QUALITY = 90
# Una carátula es «cuadrada» si su lado mayor no pasa del menor en más de esto (un 10 %:
# las escaneadas se pasan unos píxeles; una 3:2, un 50 %). Acordado con el autor el
# 29/11/2026: con sus 289 carátulas distintas, 8 se pasan del 10 %
SQUARE_TOLERANCE = 1.10
# Un archivo más grande no se intenta abrir como carátula (bytes)
MAX_COVER_FILE_BYTES = 100 * 1024 * 1024

# Los formatos que se guardan tal cual, con su tipo MIME, y en qué modos de color
_KEPT_MIME: dict[str, str] = {"JPEG": "image/jpeg", "PNG": "image/png"}
_KEPT_MODES: dict[str, tuple[str, ...]] = {
    "JPEG": ("RGB", "L"),  # no CMYK: muchos reproductores lo enseñan con los colores mal
    "PNG": ("RGB", "RGBA", "L", "LA", "P"),  # de 8 bits
}
# Bits por píxel de cada modo de color (un bloque PICTURE de FLAC los pide)
_DEPTHS: dict[str, int] = {
    "1": 1, "L": 8, "P": 8, "LA": 16, "I;16": 16, "RGB": 24, "RGBA": 32, "CMYK": 32,
}  # fmt: skip
# Fondo de la transparencia al convertir a JPEG
_BACKGROUND: tuple[int, int, int] = (255, 255, 255)


class CopiedCover(bytes):
    """Los bytes de una carátula copiada de otra canción en la aplicación («Copiar
    carátula»): 'prepare_cover' la deja tal cual si es JPEG o PNG (ver las reglas). Son
    bytes como los demás: lo que no la conoce la trata como una imagen cualquiera."""

    __slots__ = ()


class CoverImageError(Exception):
    """No es una imagen que se pueda usar como carátula (o está dañada)."""


@dataclass(frozen=True, slots=True)
class CoverImage:
    """Una carátula lista para guardar (ver el docstring del archivo).

    Attributes:
        data: Los bytes de la imagen.
        mime: Su tipo: «image/jpeg» o «image/png».
        width, height: Su tamaño, en píxeles.
        converted: True si se ha convertido (False: los bytes de partida, tal cual).
    """

    data: bytes
    mime: str
    width: int
    height: int
    converted: bool


def prepare_cover(data: bytes) -> CoverImage:
    """La carátula que se guarda a partir de los bytes de una imagen (ver las reglas).

    Raises:
        CoverImageError: Si no es una imagen o no se puede leer.
    """
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()  # la lee entera: una imagen dañada falla aquí, no al guardarla
            image_format = image.format or ""
            orientation = read_orientation(image) if image_format == "JPEG" else 1
            width, height = image.size
            # Copiada de una canción: ya es una carátula; tal cual (ver las reglas)
            copied = isinstance(data, CopiedCover) and image_format in _KEPT_MIME
            kept = copied or (
                image_format in _KEPT_MIME
                and image.mode in _KEPT_MODES[image_format]
                and max(width, height) <= MAX_COVER_SIDE
                and orientation == 1
            )
            if kept:
                return CoverImage(bytes(data), _KEPT_MIME[image_format], width, height, False)
            return _converted(image, orientation)
    except (UnidentifiedImageError, Image.DecompressionBombError) as error:
        raise CoverImageError("No es una imagen que se pueda usar como carátula") from error
    except (OSError, ValueError, SyntaxError, EOFError) as error:
        raise CoverImageError(f"La imagen no se puede leer: {error}") from error


def cover_from_file(path: Path) -> CoverImage:
    """La carátula que se guarda a partir de un archivo de imagen ('prepare_cover').

    Raises:
        CoverImageError: Si no existe, es demasiado grande, no es una imagen o no se puede
            leer.
    """
    try:
        if path.stat().st_size > MAX_COVER_FILE_BYTES:
            raise CoverImageError(f"«{path.name}» es demasiado grande para ser una carátula")
        data = path.read_bytes()
    except OSError as error:
        raise CoverImageError(f"No se ha podido leer «{path.name}»: {error}") from error
    return prepare_cover(data)


def image_geometry(data: bytes) -> tuple[int, int, int, int]:
    """El ancho, el alto, los bits por píxel y los colores de la paleta (0 si no tiene) de
    una imagen: lo que pide un bloque PICTURE de FLAC. Ceros si no se puede leer (el bloque
    los admite: no son la imagen, solo una ayuda para quien la lee)."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            width, height = image.size
            colors = len(image.getpalette() or ()) // 3 if image.mode == "P" else 0
            return width, height, _DEPTHS.get(image.mode, 24), colors
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        return 0, 0, 0, 0


def image_size(source: bytes | Path) -> tuple[int, int] | None:
    """El ancho y el alto de una imagen (sus bytes o su archivo), mirando solo su cabecera
    (rápido); None si no es una imagen. Tal como está guardada: un giro EXIF no cambia lo
    alargada que es."""
    try:
        if isinstance(source, Path):
            if source.stat().st_size > MAX_COVER_FILE_BYTES:
                return None
            with Image.open(source) as image:
                return image.size
        with Image.open(io.BytesIO(source)) as image:
            return image.size
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, SyntaxError):
        return None


def is_roughly_square(size: tuple[int, int]) -> bool:
    """True si una imagen de ese tamaño es cuadrada, con 'SQUARE_TOLERANCE' de margen."""
    width, height = size
    if width <= 0 or height <= 0:
        return True  # sin tamaño no se avisa
    return max(width, height) / min(width, height) <= SQUARE_TOLERANCE


def is_image(source: bytes | Path) -> bool:
    """True si unos bytes o un archivo son una imagen que Pillow sabe abrir. Solo mira la
    cabecera (no la lee entera): es rápido, para avisar en el momento de lo que no es una
    imagen; 'prepare_cover' la lee entera después (y puede fallar si está dañada)."""
    try:
        if isinstance(source, Path):
            if source.stat().st_size > MAX_COVER_FILE_BYTES:
                return False
            with Image.open(source):
                return True
        with Image.open(io.BytesIO(source)):
            return True
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, SyntaxError):
        return False


def _converted(image: Image.Image, orientation: int) -> CoverImage:
    """La imagen convertida a JPEG (ver las reglas del docstring del archivo)."""
    icc_profile = image.info.get("icc_profile")
    if getattr(image, "n_frames", 1) > 1:
        image.seek(0)  # de una animada, el primer fotograma
    picture = to_working_mode(apply_orientation(image, orientation))
    if picture.mode == "RGBA":
        # La transparencia, sobre blanco (las miniaturas la ponen sobre gris: allí es el
        # fondo de la cuadrícula; aquí, una imagen que se guarda en el archivo)
        flattened = Image.new("RGB", picture.size, _BACKGROUND)
        flattened.paste(picture, mask=picture.getchannel("A"))
        picture = flattened
    picture = resize_to_long_side(to_srgb(picture, icc_profile), MAX_COVER_SIDE)
    output = io.BytesIO()
    # Sin 'exif' ni 'icc_profile': sin metadatos y en sRGB, que es lo que se supone sin perfil
    picture.save(output, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=False)
    return CoverImage(output.getvalue(), "image/jpeg", picture.width, picture.height, True)


if __name__ == "__main__":
    # Autoprueba con imágenes hechas en memoria (no toca el disco salvo una temporal).
    # Ejecutar desde la raíz del proyecto:  python -m core.audio.cover_image
    import tempfile

    def encoded(image: Image.Image, image_format: str, **options: object) -> bytes:
        buffer = io.BytesIO()
        image.save(buffer, image_format, **options)
        return buffer.getvalue()

    def opened(cover: CoverImage) -> Image.Image:
        image = Image.open(io.BytesIO(cover.data))
        image.load()
        return image

    # --- Tal cual: un JPEG o un PNG pequeños, derechos (los mismos bytes)
    small_jpeg = encoded(Image.new("RGB", (600, 600), (200, 30, 30)), "JPEG", quality=95)
    cover = prepare_cover(small_jpeg)
    assert cover == CoverImage(small_jpeg, "image/jpeg", 600, 600, False), cover
    gray_jpeg = encoded(Image.new("L", (300, 300), 128), "JPEG")
    assert prepare_cover(gray_jpeg).data == gray_jpeg
    exact = encoded(Image.new("RGB", (1200, 800)), "JPEG")
    assert not prepare_cover(exact).converted  # justo el máximo
    for mode in ("RGB", "RGBA", "P"):
        png = encoded(Image.new(mode, (500, 400)), "PNG")
        cover = prepare_cover(png)
        assert cover == CoverImage(png, "image/png", 500, 400, False), (mode, cover)
    print("1. Tal cual: JPEG y PNG pequeños y derechos")

    # --- Convertidos a JPEG: más grandes (reducidos a 1 200), otros formatos, CMYK, girados
    big = prepare_cover(encoded(Image.new("RGB", (2400, 1600), (0, 90, 200)), "JPEG"))
    assert big.converted and big.mime == "image/jpeg" and (big.width, big.height) == (1200, 800)
    assert opened(big).format == "JPEG" and opened(big).size == (1200, 800)
    assert not opened(big).info.get("progressive")  # JPEG normal, no progresivo
    tall_png = prepare_cover(encoded(Image.new("RGB", (900, 1800)), "PNG"))
    assert tall_png.mime == "image/jpeg" and (tall_png.width, tall_png.height) == (600, 1200)
    for image_format in ("WEBP", "BMP", "GIF", "TIFF"):
        other = prepare_cover(encoded(Image.new("RGB", (400, 300), (10, 200, 10)), image_format))
        assert other.converted and other.mime == "image/jpeg", image_format
        assert (other.width, other.height) == (400, 300), image_format  # no se amplía
    cmyk = prepare_cover(encoded(Image.new("CMYK", (300, 300), (0, 255, 255, 0)), "JPEG"))
    assert cmyk.converted and opened(cmyk).mode == "RGB"
    r, g, b = opened(cmyk).getpixel((150, 150))
    assert r > 200 and g < 60 and b < 60, (r, g, b)  # el rojo de CMYK, rojo en RGB
    exif = Image.Exif()
    exif[0x0112] = 6  # girada 90° (como las fotos del móvil)
    rotated = prepare_cover(encoded(Image.new("RGB", (800, 400)), "JPEG", exif=exif.tobytes()))
    assert rotated.converted and (rotated.width, rotated.height) == (400, 800)
    assert 0x0112 not in opened(rotated).getexif()  # sin EXIF: ya derecha
    deep = Image.new("I;16", (200, 200))
    assert prepare_cover(encoded(deep, "PNG")).converted  # un PNG de 16 bits
    print("2. Convertidos: grandes, otros formatos, CMYK, girados, 16 bits")

    # --- La transparencia, sobre blanco; de una animada, el primer fotograma
    clear = Image.new("RGBA", (1600, 1600), (0, 0, 0, 0))
    clear.paste((255, 0, 0, 255), (0, 0, 800, 1600))
    flat = opened(prepare_cover(encoded(clear, "PNG")))
    assert flat.size == (1200, 1200) and flat.mode == "RGB"
    assert min(flat.getpixel((1100, 600))) > 245  # lo transparente, blanco
    assert flat.getpixel((100, 600))[0] > 240  # lo opaco, igual
    frames = [Image.new("RGB", (100, 100), color) for color in ((0, 0, 255), (255, 255, 0))]
    gif = encoded(frames[0], "GIF", save_all=True, append_images=frames[1:])
    first = opened(prepare_cover(gif)).getpixel((50, 50))
    assert first[2] > 200 and first[0] < 60, first  # el azul del primero, no el amarillo
    print("3. Transparencia sobre blanco y el primer fotograma de una animada")

    # --- Lo que no es una imagen
    for bad in (b"", b"no es una imagen", small_jpeg[: len(small_jpeg) // 3]):
        try:
            prepare_cover(bad)
            raise AssertionError(f"debía fallar: {bad[:20]!r}")
        except CoverImageError:
            pass
    # --- Desde un archivo
    with tempfile.TemporaryDirectory(prefix="arca_cover_image_") as folder:
        path = Path(folder) / "portada.jpg"
        path.write_bytes(small_jpeg)
        assert cover_from_file(path).data == small_jpeg
        try:
            cover_from_file(Path(folder) / "no_existe.jpg")
            raise AssertionError("debía fallar: no existe")
        except CoverImageError:
            pass
    print("4. Lo que no es una imagen, y desde un archivo")

    # --- Su tamaño y profundidad (para el bloque PICTURE de FLAC)
    assert image_geometry(small_jpeg) == (600, 600, 24, 0)
    assert image_geometry(encoded(Image.new("RGBA", (40, 30)), "PNG")) == (40, 30, 32, 0)
    paletted = Image.new("P", (10, 10))
    paletted.putpalette([0, 0, 0, 255, 255, 255])
    assert image_geometry(encoded(paletted, "PNG"))[2:] == (8, 2)
    assert image_geometry(b"no es una imagen") == (0, 0, 0, 0)
    print("5. Su tamaño y profundidad")

    # --- ¿Es una imagen? (solo la cabecera)
    assert is_image(small_jpeg) and is_image(encoded(Image.new("RGB", (5, 5)), "WEBP"))
    assert not is_image(b"no es una imagen") and not is_image(b"")
    with tempfile.TemporaryDirectory(prefix="arca_cover_image_") as folder:
        image_path, text_path = Path(folder) / "a.png", Path(folder) / "a.txt"
        image_path.write_bytes(encoded(Image.new("RGB", (5, 5)), "PNG"))
        text_path.write_text("hola")
        assert is_image(image_path) and not is_image(text_path)
        assert not is_image(Path(folder) / "no_existe.png")
    print("6. ¿Es una imagen?")

    # --- Su tamaño (la cabecera) y si es cuadrada, con un 10 % de margen
    assert image_size(small_jpeg) == (600, 600) and image_size(b"nada") is None
    assert image_size(encoded(Image.new("RGB", (1500, 1000)), "PNG")) == (1500, 1000)
    assert is_roughly_square((600, 600)) and is_roughly_square((1200, 1100))  # 9 %
    assert is_roughly_square((1000, 1100)) and not is_roughly_square((1200, 1080))  # 11 %
    assert not is_roughly_square((1500, 1000)) and not is_roughly_square((1000, 1500))
    assert is_roughly_square((0, 0))
    print("7. Su tamaño y si es cuadrada")

    # --- Copiada de una canción: un JPEG o un PNG, tal cual (grande, CMYK o girado); lo
    #     demás, como siempre
    large = encoded(Image.new("RGB", (2400, 1600), (0, 90, 200)), "JPEG")
    copied = prepare_cover(CopiedCover(large))
    assert copied == CoverImage(large, "image/jpeg", 2400, 1600, False), copied
    assert type(copied.data) is bytes  # lo que se guarda, bytes sin la marca
    assert prepare_cover(large).converted  # sin la marca, reducida
    cmyk_jpeg = encoded(Image.new("CMYK", (300, 300)), "JPEG")
    assert prepare_cover(CopiedCover(cmyk_jpeg)).data == cmyk_jpeg
    big_png = encoded(Image.new("RGB", (1600, 1600)), "PNG")
    assert prepare_cover(CopiedCover(big_png)).mime == "image/png"
    webp = prepare_cover(CopiedCover(encoded(Image.new("RGB", (400, 400)), "WEBP")))
    assert webp.converted and webp.mime == "image/jpeg"
    assert is_image(CopiedCover(large)) and image_size(CopiedCover(large)) == (2400, 1600)
    print("8. Copiada de una canción: tal cual")
    print("Autoprueba finalizada correctamente.")
