"""El tema de la ficha de Vídeo (VID 8.1): los colores y la letra, como variables CSS.

La ficha es una página HTML (una plantilla Jinja2, 'record_templates.py') que se ve en el
motor web. Como la página del mapa ('ui_helpers/map/web_backend.py'), no lleva ningún color
ni tamaño de letra suelto: usa las variables '--arca-*' que pone el programa, todas del tema
('theme_colors.py' y 'theme_fonts.py'). Así la ficha sigue al tema, como el resto de la
aplicación, y las fichas del usuario pueden usar las mismas.

    record_variables()      las variables: {nombre sin '--arca-': valor en CSS}
    record_head(font_url)   lo que el programa pone en la cabecera de la página (en la
                            plantilla, 'arca.head'): la letra de la aplicación (Inter; la
                            dirección de cada uno de sus archivos la da 'font_url': el
                            esquema propio de la página, desde VID 8.1a3), las variables, las
                            cifras de igual ancho y las barras de desplazamiento

Las variables (V37: un contrato con las fichas del usuario; se pueden añadir, pero no
cambiar de nombre ni quitar):

    bg, panel, raised, hover          fondos: la página (el de la cuadrícula), los paneles,
                                      los botones (y las insignias) y lo que está bajo el ratón
    line                              separadores y bordes finos
    text, text-dim, text-disabled     el texto: normal, secundario y apagado
    accent, text-on-accent, link      el acento, el texto sobre él y los enlaces
    shadow                            las sombras
    star, star-empty                  las estrellas de la valoración, rellenas y vacías
    label-red ... label-purple        las cinco etiquetas de color
    font-family, font-weight-semibold la letra y su negrita (600)
    font-size-title, -in-work, -facts, -text, -section, -badge
                                      los tamaños, en px ('theme_fonts': 'record_*')

Los nombres de los colores, los mismos que en la página del mapa donde coinciden.

1.0.0 Primera versión (12/12/2026; docs/MOD_VIDEO.md, paso VID 8.1a2).

Prueba rápida (sin ventana):
    python -m ui_helpers.record.record_theme
"""

__version__ = "1.0.0"
__all__ = ["css_color", "record_head", "record_variables"]

# Librerías estándar
from collections.abc import Callable

# Librerías de terceros
from markupsafe import Markup

# Módulos del proyecto
from core.catalog.color_labels import COLOR_LABELS
from ui_helpers.helpers.theme_fonts import FONT_FAMILY, FONT_FILES, FONT_SIZES, SEMIBOLD_CSS
from ui_helpers.helpers.ui_theme import CARD_COLORS, COLORS, MARK_COLORS

# Cada archivo de la letra, con el peso y el estilo con que lo declara la página
_FONT_FACES: dict[str, tuple[int, str]] = {
    "Inter-Regular.ttf": (400, "normal"),
    "Inter-SemiBold.ttf": (SEMIBOLD_CSS, "normal"),
    "Inter-Italic.ttf": (400, "italic"),
}
assert set(_FONT_FACES) == set(FONT_FILES)  # no puede desincronizarse

# Los tamaños de la ficha: el nombre de su variable -> el de 'FONT_SIZES' ('record_*')
_FONT_SIZE_NAMES = ("title", "in_work", "facts", "text", "section", "badge")


def css_color(color: str) -> str:
    """Un color del tema en el formato de CSS: Qt escribe los translúcidos '#aarrggbb' y CSS
    los quiere '#rrggbbaa'; los opacos ('#rrggbb') no cambian. Es la de 'web_backend.py',
    que no se importa de allí porque arrastraría el motor web."""
    if len(color) == 9 and color.startswith("#"):
        return f"#{color[3:]}{color[1:3]}"
    return color


def record_variables() -> dict[str, str]:
    """Las variables CSS de la ficha ('--arca-<nombre>'), todas del tema (ver la cabecera)."""
    colors = {
        "bg": CARD_COLORS.grid_bg,  # el fondo de la página: el de la cuadrícula
        "panel": COLORS.bg_panel,
        "raised": COLORS.bg_raised,
        "hover": COLORS.bg_hover,
        "line": COLORS.line,
        "text": COLORS.text,
        "text-dim": COLORS.text_dim,
        "text-disabled": COLORS.text_disabled,
        "accent": COLORS.accent,
        "text-on-accent": COLORS.text_on_accent,
        "link": COLORS.link,
        "shadow": COLORS.shadow,
        "star": MARK_COLORS.star,
        "star-empty": MARK_COLORS.star_empty,
        **{f"label-{name}": getattr(MARK_COLORS, f"label_{name}") for name in COLOR_LABELS},
    }
    variables = {name: css_color(value) for name, value in colors.items()}
    variables["font-family"] = f'"{FONT_FAMILY}", sans-serif'
    variables["font-weight-semibold"] = str(SEMIBOLD_CSS)
    for name in _FONT_SIZE_NAMES:
        variables[f"font-size-{name.replace('_', '-')}"] = f"{getattr(FONT_SIZES, f'record_{name}')}px"
    return variables


def record_head(font_url: Callable[[str], str]) -> Markup:
    """El '<style>' que el programa pone en la cabecera de la ficha ('arca.head').

    Args:
        font_url: Da la dirección con la que la página carga un archivo de la letra (su
            nombre, de 'FONT_FILES'): el esquema propio de la página o, en las capturas,
            'file:///...'.

    Returns:
        El HTML, ya marcado como tal ('Markup'): la plantilla lo pone sin escaparlo.
    """
    faces = "".join(
        f'@font-face {{ font-family: "{FONT_FAMILY}"; src: url("{font_url(file_name)}"); '
        f"font-weight: {weight}; font-style: {style}; }}\n"
        for file_name, (weight, style) in _FONT_FACES.items()
    )
    variables = "".join(f"  --arca-{name}: {value};\n" for name, value in record_variables().items())
    return Markup(
        "<style>\n"
        + faces
        # Solo hay un tema, el oscuro: los controles del motor web (las casillas, el
        # desplegable de «Todo el reparto»), en oscuro también
        + ":root {\n  color-scheme: dark;\n"
        + variables
        + "}\n"
        # Ni negritas ni cursivas inventadas por el motor (están las de Inter) y las cifras,
        # todas del mismo ancho, como en la aplicación ('theme_fonts')
        "body { font-synthesis: none; font-variant-numeric: tabular-nums; }\n"
        # Las barras de desplazamiento, como las de la aplicación: estrechas y del tema
        "::-webkit-scrollbar { width: 12px; height: 12px; }\n"
        "::-webkit-scrollbar-track { background: var(--arca-bg); }\n"
        "::-webkit-scrollbar-thumb { background: var(--arca-hover); "
        "border: 3px solid var(--arca-bg); border-radius: 6px; }\n"
        "</style>"
    )


if __name__ == "__main__":
    # Autoprueba (sin ventana). Ejecutar desde la raíz del proyecto:
    #   python -m ui_helpers.record.record_theme
    import re

    from config import app_paths

    # --- Los colores, en CSS: los translúcidos de Qt, al revés
    assert css_color("#c8ffffff") == "#ffffffc8" and css_color("#161616") == "#161616"
    variables = record_variables()
    for name, value in variables.items():
        assert re.fullmatch(r"[a-z]+(-[a-z]+)*", name), name
        assert value, name
    colors = {name: value for name, value in variables.items() if not name.startswith("font-")}
    for name, value in colors.items():
        assert re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", value.lower()), (name, value)
    assert {f"label-{name}" for name in COLOR_LABELS} <= set(variables)
    assert variables["font-size-title"] == f"{FONT_SIZES.record_title}px"
    assert variables["font-weight-semibold"] == "600"
    print(f"1. {len(variables)} variables, {len(colors)} de ellas colores del tema")

    # --- La cabecera: los tres archivos de la letra, todas las variables, las cifras
    head = record_head(lambda name: f"arca-record://app/fonts/{name}")
    assert isinstance(head, Markup) and head.startswith("<style>") and head.endswith("</style>")
    for file_name in FONT_FILES:
        assert f'url("arca-record://app/fonts/{file_name}")' in head, file_name
    for name, value in variables.items():
        assert f"--arca-{name}: {value};" in head, name
    assert "font-variant-numeric: tabular-nums" in head and "font-synthesis: none" in head
    assert f"font-weight: {SEMIBOLD_CSS}; font-style: normal" in head
    print("2. La cabecera: la letra, las variables, las cifras y las barras")

    # --- La ficha básica: solo usa variables que existen y ningún color suelto (los nombres
    # de las fuentes y sus tamaños los revisa la autoprueba de 'theme_fonts')
    basic = app_paths.RESOURCES_DIR / "fichas" / "basica"
    files = sorted(basic.glob("*.*"))
    assert {path.name for path in files} >= {"ficha.html", "ficha.css"}, files
    used: set[str] = set()
    # Un color escrito: '#abc' (no una entidad '&#8230;'), 'rgb(...)', 'hsl(...)' o por
    # su nombre (dentro de un valor CSS o de un atributo de SVG)
    loose_patterns = (
        re.compile(r"(?<![&\w])#[0-9a-fA-F]{3,8}\b"),
        re.compile(r"\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(", re.IGNORECASE),
        re.compile(
            r"(?<![\w-])(white|black|red|green|blue|yellow|orange|purple|gr[ae]y|silver|"
            r"maroon|navy|teal|olive|lime|aqua|fuchsia|pink|brown|gold)(?![\w-])",
            re.IGNORECASE,
        ),
    )
    for path in files:
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r"var\(\s*--arca-([a-z0-9-]+)", text))
        # Los colores, en los valores del CSS (sin las variables) y en los atributos de SVG;
        # en la plantilla, nada de 'style="..."' (el aspecto, en su CSS)
        if path.suffix == ".css":
            values = re.findall(r":\s*([^;{}]+)", re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL))
        else:
            assert not re.search(r"\sstyle\s*=", text), f"{path.name}: un 'style=' en la plantilla"
            values = re.findall(r'\s(?:fill|stroke|color)\s*=\s*"([^"]*)"', text)
        for value in values:
            value = re.sub(r"var\([^)]*\)", "", value)
            for pattern in loose_patterns:
                assert not pattern.search(value), f"{path.name}: color suelto en «{value.strip()}»"
    missing = sorted(used - set(variables))
    assert not missing, f"La básica usa variables que no existen: {missing}"
    print(f"3. La ficha básica usa {len(used)} variables, todas existen; ningún color suelto")
    print("Autoprueba finalizada correctamente.")
