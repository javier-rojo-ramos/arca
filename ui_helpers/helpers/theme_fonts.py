"""Fuente de la aplicación (Inter) y sus tamaños, en px: un único sitio para todo ello.

Como 'theme_colors.py' con los colores: cada tamaño tiene un NOMBRE según su función
(texto normal, título de una ventana...) y el resto del programa usa esos nombres, nunca
una fuente o un número sueltos ('QFont("Arial", 8)', 'setPointSize(...)').

Por qué Inter y en px (decidido por el autor el 24/11/2026; docs/DECISIONES.md, GEN 21):
    - Con la fuente del sistema, la aplicación se ve distinta en cada uno (Segoe UI en
      Windows, otra en macOS y Linux). Inter va dentro de la aplicación
      ('resources/fonts/', con su licencia OFL).
    - Qt pasa los puntos a píxeles con los ppp lógicos del sistema (96 en Windows y Linux,
      72 en macOS): «9 pt» son 12 px en Windows y 9 px en un Mac. Los px son iguales en
      los tres y siguen escalando con el 125 % o el 150 % de la pantalla.
    - La negrita es la SemiBold (la Bold de Inter queda pesada a 12 px). Se registran la
      Regular, la SemiBold y la cursiva (Italic), así que 'setBold(True)' también da la
      SemiBold. La cursiva va incluida para no depender del sistema: sin ella, cada uno la
      inclinaría a su manera (DirectWrite, Core Text, FreeType).

Cuidado: con la fuente en px, 'font.pointSize()' y 'font.pointSizeF()' devuelven -1. Nada
de 'pointSize() + 2': se pide el tamaño por su nombre.

Las cifras, todas del mismo ancho (decidido por el autor el 01/12/2026; docs/DECISIONES.md):
Inter las tiene proporcionales (a 12 px, el «1» mide 5 px y el «8», 7), y en las listas y los
árboles los números y las fechas se «descuadraban» («2011» medía 25 px y «2025», 29). Inter
trae también las de igual ancho (la opción OpenType 'tnum'), y 'ui_font' las pide siempre:
como la fuente de la aplicación sale de aquí, las heredan todos los widgets, el QSS, el
texto con formato y lo que se dibuja con QPainter (comprobado el 01/12/2026). Es lo que
había antes con Segoe UI, que tiene todas las cifras de 6 px. La página del mapa, con
'font-variant-numeric: tabular-nums' en su CSS.

La negrita se pide SIEMPRE como 600 (la SemiBold), nunca como «bold» (700): con solo la
SemiBold registrada, Windows da la SemiBold, pero FreeType (Linux) la engorda por su cuenta
(comprobado el 24/11/2026; docs/DECISIONES.md). Por eso:
    - en el código, 'ui_font(..., semibold=True)' o 'font.setWeight(SEMIBOLD)', no
      'setBold(True)';
    - en el QSS, 'font-weight: {SEMIBOLD_CSS}', no 'bold';
    - en un texto enriquecido (QLabel con HTML), 'QLabel(rich_text("... <b>...</b> ..."))':
      cambia cada '<b>' por un 'span' de peso 600.

Uso:
    # Al arrancar, antes de crear la ventana (lo hace 'ui_theme.apply_theme()'):
    apply_app_font()

    # Un texto con otro tamaño, o en negrita:
    from ui_helpers.helpers.theme_fonts import FONT_SIZES, ui_font

    title.setFont(ui_font(FONT_SIZES.dialog_title))
    header.setFont(ui_font(FONT_SIZES.settings_header, semibold=True))

Las fuentes de Qt (QFont) no se crean al importar el módulo, porque Qt necesita antes la
aplicación: 'FONT_SIZES' guarda solo números y 'ui_font' crea la fuente al pedirla.

Si faltan los archivos de la fuente, se usa la del sistema (también en px) y se avisa en el
registro: la aplicación funciona igual; solo cambia el aspecto.

Los símbolos que la interfaz escribe dentro de un texto ('UI_SYMBOLS') tienen que estar en
Inter, o el sistema los pondría con otra fuente; la autoprueba lo comprueba. Las marcas que
se dibujan muchas veces (estrellas, marca...) se dibujan con QPainter ('card_marks.py').

1.5.0 Los tamaños de la ficha de la vista individual de Vídeo ('record_*'; VID 8.1a2):
      la página los recibe como variables CSS, como el mapa. La autoprueba revisa
      también la ficha básica ('resources/fichas/basica/').
1.4.1 Comentarios: la negrita a 600, en docs/DECISIONES.md (sus dos trampas salen de
      docs/TRAMPAS.md: lo cuentan esta cabecera, CLAUDE.md y DECISIONES.md).
1.4.0 Las cifras, todas del mismo ancho ('tnum', en 'ui_font' y así en toda la aplicación;
      pedido por el autor el 01/12/2026). La autoprueba lo comprueba, también en el mapa.
1.3.1 Autoprueba: comprueba que no hay ninguna fuente suelta en la interfaz (GEN 21.5).
1.3.0 Los tamaños del mapa ('map_count', 'map_zoom_sign'): la página los recibe como
      variables CSS, como los colores (GEN 21.4).
1.2.1 Comentario: la flecha «▾», la de Fusion (GEN 21.3).
1.2.0 Los tamaños que se fijaban a mano (GEN 21.2): el nombre y la duración de las tarjetas
      (antes, Arial), el nombre del inspector, su extensión y el signo «+» de las barras
      (antes, en el QSS); la negrita, siempre 600: 'SEMIBOLD', 'SEMIBOLD_CSS' y 'rich_text'.
1.1.0 También la cursiva ('Inter-Italic.ttf'): la de los textos de ayuda (<i>), igual en
      todos los sistemas (pedido por el autor).
1.0.0 Primera versión (GEN 21.1, 24/11/2026): Inter Regular y SemiBold; el texto normal, a
      12 px, y los tamaños de los títulos de las ventanas, la cabecera de Opciones, el
      aviso de la vista individual y la insignia al arrastrar.

Prueba rápida (sin ventana):
    python -m ui_helpers.helpers.theme_fonts
"""

__version__ = "1.5.0"
__all__ = [
    "FONTS_DIR",
    "FONT_FAMILY",
    "FONT_FILES",
    "FONT_SIZES",
    "SEMIBOLD",
    "SEMIBOLD_CSS",
    "UI_SYMBOLS",
    "FontSizes",
    "apply_app_font",
    "load_fonts",
    "register_fonts",
    "rich_text",
    "ui_font",
]

# Librerías estándar
from dataclasses import dataclass
from pathlib import Path

# Librerías de terceros
from loguru import logger

# Librerías de terceros (Qt)
from qtpy.QtGui import QFont, QFontDatabase
from qtpy.QtWidgets import QApplication

# Módulos del proyecto
from config import app_paths

# Dónde están los archivos de la fuente (se leen del disco, como el icono de la aplicación)
FONTS_DIR = app_paths.RESOURCES_DIR / "fonts"
FONT_FAMILY = "Inter"
FONT_FILES = ("Inter-Regular.ttf", "Inter-SemiBold.ttf", "Inter-Italic.ttf")

# Los símbolos que la interfaz escribe como caracteres, dentro de un texto. Al usar uno
# nuevo, se añade aquí: la autoprueba comprueba que Inter lo tiene. La flecha «▾» no está
# en Inter: la de los botones con menú la dibuja Fusion, puesta por el QSS (GEN 21.3)
UI_SYMBOLS = "«»©·×–—•…›→↑↓−≤≥★☆⚠"

# La negrita: la SemiBold, pedida siempre por su peso (600), nunca como «bold» (700; ver la
# cabecera). 'SEMIBOLD' para el código ('font.setWeight') y 'SEMIBOLD_CSS' para el QSS y el
# HTML ('font-weight')
SEMIBOLD = QFont.Weight.DemiBold
SEMIBOLD_CSS = 600

# La opción OpenType de las cifras de igual ancho («tabular figures»; ver la cabecera)
_TABULAR_FIGURES = "tnum"


@dataclass(frozen=True)
class FontSizes:
    """Tamaños de la fuente, en px, por su función.

    Attributes:
        base: El texto normal de toda la aplicación.
        dialog_title: El título de las ventanas «Cambiar nombre», «Nueva carpeta» y
            «Eliminar» (antes, 3 puntos más que el normal: 12 pt, 16 px).
        settings_header: La cabecera de cada página de Opciones (antes, 1,3 veces el
            normal: 15,6 px).
        notice: El aviso de archivo no disponible de la vista individual (antes, un punto
            más que el normal: 13,3 px).
        drag_badge: El número de la insignia al arrastrar varias tarjetas (antes, el 85 %
            del normal: 10,2 px).
        card_name: El nombre y la extensión en la banda de la tarjeta (antes, Arial 8 pt).
        card_duration: La duración de vídeos y canciones sobre la imagen de la tarjeta, en
            SemiBold (antes, Arial 7 pt en negrita).
        inspector_name: El nombre del archivo arriba del inspector, en SemiBold.
        inspector_extension: La extensión del inspector, en su recuadro.
        sidebar_add_sign: El signo «+» de las cabeceras de «Carpetas» y «Colecciones» (solo
            se ve si falta su icono).
        map_count: En el mapa, el número de fotos de un grupo, en SemiBold.
        map_zoom_sign: En el mapa, el «+» y el «−» de los botones del zoom, en SemiBold
            (el tamaño que les daba Leaflet).
        record_title: En la ficha de Vídeo (VID 8.1), el título de la obra, en SemiBold.
        record_in_work: En la ficha, lo que es el archivo en la obra («S01E01 · Pilot»),
            debajo del título, en SemiBold.
        record_facts: En la ficha, la línea de la obra (tipo · año · duración).
        record_text: En la ficha, el texto normal (la sinopsis, las filas, el reparto).
        record_section: En la ficha, los títulos de los apartados («VÍDEO», «REPARTO»), en
            SemiBold y mayúsculas.
        record_badge: En la ficha, las insignias (la resolución, las puntuaciones), en
            SemiBold.
    """

    base: int
    dialog_title: int
    settings_header: int
    notice: int
    drag_badge: int
    card_name: int
    card_duration: int
    inspector_name: int
    inspector_extension: int
    sidebar_add_sign: int
    map_count: int
    map_zoom_sign: int
    record_title: int
    record_in_work: int
    record_facts: int
    record_text: int
    record_section: int
    record_badge: int


FONT_SIZES = FontSizes(
    base=12,
    dialog_title=16,
    settings_header=16,
    notice=13,
    drag_badge=10,
    card_name=11,
    card_duration=10,
    inspector_name=13,
    inspector_extension=10,
    sidebar_add_sign=15,
    map_count=11,
    map_zoom_sign=22,
    record_title=28,
    record_in_work=17,
    record_facts=14,
    record_text=13,
    record_section=11,
    record_badge=10,
)

# Si Inter está registrada: None mientras no se ha intentado (ver 'load_fonts')
_loaded: bool | None = None


def register_fonts(fonts_dir: Path) -> bool:
    """Registra en Qt los archivos de la fuente de 'fonts_dir'.

    Returns:
        True si se registraron todos y Qt conoce la familia; False si falta alguno (se
        avisa en el registro de cuál).
    """
    complete = True
    for file_name in FONT_FILES:
        path = fonts_dir / file_name
        if not path.is_file():
            logger.warning(f"Falta el archivo de la fuente de la aplicación: {path}")
            complete = False
            continue
        if QFontDatabase.addApplicationFont(str(path)) == -1:
            logger.warning(f"Qt no ha podido cargar la fuente de la aplicación: {path}")
            complete = False
    return complete and FONT_FAMILY in QFontDatabase.families()


def load_fonts() -> bool:
    """Registra Inter una sola vez (las siguientes, devuelve lo de la primera).

    Returns:
        True si Inter está disponible; False si no (se usará la fuente del sistema).
    """
    global _loaded
    if _loaded is None:
        _loaded = register_fonts(FONTS_DIR)
        if _loaded:
            logger.info(f"Fuente de la aplicación: {FONT_FAMILY}, {FONT_SIZES.base} px.")
        else:
            logger.warning("Sin la fuente de la aplicación: se usa la del sistema.")
    return _loaded


def ui_font(size: int, *, semibold: bool = False) -> QFont:
    """La fuente de la aplicación, de 'size' px (en SemiBold si se pide), con las cifras
    del mismo ancho.

    Sin Inter, la familia del sistema (la que tenía la aplicación al arrancar), también en
    px. Necesita la aplicación de Qt ya creada.
    """
    family = FONT_FAMILY if load_fonts() else _system_family()
    font = QFont(family)
    font.setPixelSize(size)
    if semibold:
        font.setWeight(SEMIBOLD)
    # Las cifras de igual ancho (ver la cabecera). Una fuente que no la tenga la ignora
    font.setFeature(QFont.Tag(_TABULAR_FIGURES), 1)
    return font


def rich_text(html: str) -> str:
    """El HTML de una etiqueta con su negrita en SemiBold: cada '<b>' pasa a ser un 'span'
    de peso 600 (un '<b>' pide 700, que FreeType engorda: ver la cabecera).

    Ejemplo: QLabel(rich_text("<b>Capas propias</b>")).
    """
    return html.replace("<b>", f'<span style="font-weight:{SEMIBOLD_CSS}">').replace(
        "</b>", "</span>"
    )


def apply_app_font() -> QFont:
    """Pone la fuente de la aplicación (el texto normal) a todos los widgets.

    Llamar una vez al arrancar, antes de crear la ventana (lo hace 'apply_theme').
    'QApplication.setFont' sin nombre de clase sustituye también las fuentes propias que
    el sistema da a algunas clases (menús, textos emergentes, barra de estado).

    Returns:
        La fuente puesta.
    """
    if QApplication.instance() is None:
        raise RuntimeError("apply_app_font() requiere un QApplication ya creado.")
    font = ui_font(FONT_SIZES.base)
    QApplication.setFont(font)
    return font


# Familia de la fuente del sistema, apuntada la primera vez que se pide (antes de cambiar
# la de la aplicación)
_system_family_name: str | None = None


def _system_family() -> str:
    global _system_family_name
    if _system_family_name is None:
        _system_family_name = QApplication.font().family()
    return _system_family_name


if __name__ == "__main__":
    # Autoprueba SIN ventana (plataforma 'offscreen'). Desde la raíz del proyecto:
    #     python -m ui_helpers.helpers.theme_fonts
    import os
    import sys
    import tempfile

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtGui import QFontInfo, QRawFont

    test_app = QApplication(sys.argv)

    # 1. Sin los archivos: no se registra nada (y se avisa)
    with tempfile.TemporaryDirectory() as empty_dir:
        assert register_fonts(Path(empty_dir)) is False
    print("1. Sin los archivos de la fuente: False")

    # 2. Los de la aplicación: Inter, con la Regular, la SemiBold y la cursiva
    assert load_fonts() is True
    assert load_fonts() is True  # la segunda vez, lo mismo (sin volver a registrar)
    styles = set(QFontDatabase.styles(FONT_FAMILY))
    assert {"Regular", "SemiBold", "Italic"} <= styles, styles
    print(f"2. Inter registrada: {sorted(styles)}")

    # 3. 'ui_font': en px (pointSize, -1), Inter, y la SemiBold al pedirla o con setBold
    normal = ui_font(FONT_SIZES.base)
    assert normal.pixelSize() == 12 and normal.pointSize() == -1, normal
    assert QFontInfo(normal).family() == FONT_FAMILY, QFontInfo(normal).family()
    assert QFontInfo(normal).styleName() == "Regular", QFontInfo(normal).styleName()
    semibold = ui_font(FONT_SIZES.dialog_title, semibold=True)
    assert semibold.pixelSize() == 16 and QFontInfo(semibold).styleName() == "SemiBold"
    bold = ui_font(FONT_SIZES.base)
    bold.setBold(True)  # 700: Qt elige la más cercana de las registradas
    assert QFontInfo(bold).styleName() == "SemiBold", QFontInfo(bold).styleName()
    italic = ui_font(FONT_SIZES.base)
    italic.setItalic(True)  # la de verdad, no la Regular inclinada por el sistema
    assert QFontInfo(italic).styleName() == "Italic", QFontInfo(italic).styleName()
    print("3. ui_font: 12 px (pointSize -1), Regular; SemiBold al pedirla y con setBold; "
          "la cursiva, la de Inter")

    # 4. La de la aplicación
    applied = apply_app_font()
    assert QApplication.font().family() == FONT_FAMILY and QApplication.font().pixelSize() == 12
    assert applied.pixelSize() == FONT_SIZES.base
    print("4. apply_app_font: la aplicación, en Inter 12 px")

    # 5. Los símbolos que se escriben como texto están en Inter; la flecha «▾», no (se dibuja)
    raw = QRawFont.fromFont(normal)
    missing = [symbol for symbol in UI_SYMBOLS if not raw.supportsCharacter(ord(symbol))]
    assert not missing, f"Inter no tiene: {missing}"
    assert not raw.supportsCharacter(ord("▾"))
    print(f"5. Inter tiene los {len(UI_SYMBOLS)} símbolos de la interfaz (y no la flecha ▾)")

    # 6. Tamaños: enteros positivos (setPixelSize no admite decimales)
    for name, value in vars(FONT_SIZES).items():
        assert isinstance(value, int) and value > 0, (name, value)
    print("6. Tamaños: enteros positivos")

    # 7. La negrita del HTML, en SemiBold: '<b>' pasa a un 'span' de peso 600 (y lo demás,
    # tal cual)
    converted = rich_text("<b>RAW</b> (CR2...): en un archivo <i>.xmp</i>, <b>junto</b>")
    assert converted == (
        '<span style="font-weight:600">RAW</span> (CR2...): en un archivo <i>.xmp</i>, '
        '<span style="font-weight:600">junto</span>'
    ), converted
    assert rich_text("sin negrita") == "sin negrita"
    assert SEMIBOLD.value == SEMIBOLD_CSS == 600
    print("7. rich_text: la negrita del HTML, en SemiBold (600)")

    # 8. Ninguna fuente suelta en la interfaz (la regla de CLAUDE.md): ni una fuente por su
    # nombre ('QFont("Arial", ...)'), ni puntos, ni la negrita de 700 ('setBold'), ni tamaños
    # o negritas fijos en un QSS, en la página del mapa o en la ficha básica de Vídeo (allí
    # van por sus variables)
    import re

    root = Path(__file__).resolve().parents[2]
    loose = re.compile(
        r"QFont\(\s*[\"']|\.setPointSizeF?\(|\.setBold\(|QFont\.Weight\.Bold\b"
        r"|font-weight:\s*(bold|\d)|font-size:\s*\d|fontWeight\s*=\s*[\"']bold"
    )
    files = [
        *(root / "ui_helpers").rglob("*.py"),
        *(root / "controllers").rglob("*.py"),
        root / "resources" / "map" / "arca_map.css",
        root / "resources" / "map" / "arca_map.js",
        root / "resources" / "fichas" / "basica" / "ficha.html",
        root / "resources" / "fichas" / "basica" / "ficha.css",
    ]

    def checked_lines(path: Path) -> list[str]:
        """Las líneas del archivo, con los '@font-face' del CSS en blanco (sus pesos
        describen los archivos de la fuente: son los únicos que valen ahí)."""
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"@font-face\s*\{.*?\}", lambda m: "\n" * m.group(0).count("\n"),
                      text, flags=re.DOTALL)
        return text.splitlines()

    found = [
        f"{path.relative_to(root)}:{number}: {line.strip()}"
        for path in files
        if path.resolve() != Path(__file__).resolve()  # este archivo los nombra al explicarlos
        for number, line in enumerate(checked_lines(path), 1)
        if loose.search(line)
    ]
    assert not found, "Fuentes sueltas (usar 'theme_fonts'):\n" + "\n".join(found)
    print(f"8. Ninguna fuente suelta en los {len(files)} archivos de la interfaz")

    # 9. Las cifras, todas del mismo ancho: en 'ui_font' (normal, SemiBold y cursiva), en la
    #    de la aplicación y en lo que la hereda (una etiqueta con tamaño y peso en el QSS);
    #    y la página del mapa, con lo mismo en su CSS
    from qtpy.QtGui import QFontMetrics
    from qtpy.QtWidgets import QLabel

    def digit_widths(font: QFont) -> set[int]:
        metrics = QFontMetrics(font)
        return {metrics.horizontalAdvance(digit) for digit in "0123456789"}

    italic_digits = ui_font(FONT_SIZES.base)
    italic_digits.setItalic(True)
    styled = QLabel("2025")
    styled.setObjectName("styled")
    test_app.setStyleSheet(f"QLabel#styled {{ font-size: 15px; font-weight: {SEMIBOLD_CSS}; }}")
    styled.ensurePolished()
    for name, font in (
        ("normal", ui_font(FONT_SIZES.base)),
        ("SemiBold", ui_font(FONT_SIZES.card_duration, semibold=True)),
        ("cursiva", italic_digits),
        ("la de la aplicación", QApplication.font()),
        ("con QSS", styled.font()),
    ):
        assert len(digit_widths(font)) == 1, (name, digit_widths(font))
    assert QFontMetrics(styled.font()).horizontalAdvance("2025") == QFontMetrics(
        styled.font()
    ).horizontalAdvance("2011")
    test_app.setStyleSheet("")
    map_css = (root / "resources" / "map" / "arca_map.css").read_text(encoding="utf-8")
    assert re.search(r"\.leaflet-container\s*\{[^}]*font-variant-numeric:\s*tabular-nums", map_css)
    print("9. Las cifras, del mismo ancho: en ui_font, en la aplicación, con QSS y en el mapa")

    print("Autoprueba finalizada correctamente.")
