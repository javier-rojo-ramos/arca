"""Las fichas de Vídeo (VID 8.1): aplicar una plantilla a los datos de un archivo.

Este módulo NO depende de Qt. Una ficha es una carpeta con su 'ficha.html', una plantilla
Jinja2, y, si hace falta, su CSS. La básica viene con el programa
('resources/fichas/basica/'); las del usuario (desde VID 8.1c) estarán en su carpeta de
configuración. 'RecordRenderer' busca las fichas en una lista de carpetas (la primera que
la tenga) y aplica la elegida a los datos de un archivo (el contexto,
'record_context.build_context'):

    renderer = RecordRenderer()                    # solo las del programa
    result = renderer.render(context, "mia")       # RenderResult(html, notice)

Robusta (V36; docs/MOD_VIDEO.md §9):
    - un entorno Jinja2 protegido ('SandboxedEnvironment'): la plantilla solo ve los datos
      que recibe;
    - todo dato se escapa (un título no puede meter HTML) y no existe el filtro 'safe'; lo
      que pone el programa ('arca.head') llega ya como HTML ('Markup');
    - un campo que no existe es un error con su nombre, su archivo y su línea, no un hueco
      (StrictUndefined): «no existe el campo «titel»»;
    - si la ficha elegida falla (por cualquier error: de sintaxis, un campo, una plantilla
      que no se encuentra, una macro que se llama a sí misma sin fin...), se dibuja la
      básica y 'notice' dice por qué («La ficha «mia» tiene un error (mia/ficha.html,
      línea 9: no existe el campo «titel»). Se muestra la ficha básica.»); si fallara la
      básica,
      una página con el error. El error va también al registro.

Una ficha puede heredar de otra ('{% extends "basica/ficha.html" %}') y cambiar solo sus
bloques: el nombre de una plantilla es «carpeta/archivo», con '/'.

Jinja2 vuelve a leer una plantilla cuando su archivo cambia (lo mira al pedirla): al guardar
una ficha, basta con volver a dibujarla (VID 8.1c).

1.0.0 Primera versión (12/12/2026; docs/MOD_VIDEO.md, paso VID 8.1a2).

Prueba rápida (sin ventana):
    python -m ui_helpers.record.record_templates
"""

__version__ = "1.0.0"
__all__ = [
    "BASIC_RECORD",
    "PROGRAM_RECORDS_DIR",
    "RECORD_FILE",
    "RecordRenderer",
    "RenderResult",
]

# Librerías estándar
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Librerías de terceros
from jinja2 import (
    FileSystemLoader,
    StrictUndefined,
    TemplateError,
    TemplateNotFound,
    TemplateSyntaxError,
)
from jinja2.sandbox import SandboxedEnvironment
from loguru import logger
from markupsafe import escape

# Módulos del proyecto
from config import app_paths

# Las fichas que trae el programa (una carpeta por ficha) y el nombre de la básica, la de
# repuesto (reservado: una ficha del usuario no puede llamarse así; VID 8.1c)
PROGRAM_RECORDS_DIR = app_paths.RESOURCES_DIR / "fichas"
BASIC_RECORD = "basica"
# El archivo de cada ficha que se dibuja
RECORD_FILE = "ficha.html"


@dataclass(frozen=True, slots=True)
class RenderResult:
    """Una ficha dibujada.

    Attributes:
        html: La página.
        notice: Vacío si se dibujó la ficha elegida; si no, por qué (para la barra de
            estado): la ficha tiene un error y se muestra la básica, o no se ha podido
            mostrar ninguna.
    """

    html: str
    notice: str = ""


class _Undefined(StrictUndefined):
    """Un campo que no existe es un error con su nombre, no un hueco en la ficha."""

    @property
    def _undefined_message(self) -> str:  # el texto del error (lo usa StrictUndefined)
        if self._undefined_hint:  # el que da Jinja2 (p. ej., un atributo prohibido)
            return self._undefined_hint
        if self._undefined_name is None:
            return "falta un dato"
        return f"no existe el campo «{self._undefined_name}»"


class RecordRenderer:
    """Aplica las fichas (plantillas Jinja2) a los datos de un archivo; ver la cabecera."""

    def __init__(self, search_paths: Sequence[Path] = (PROGRAM_RECORDS_DIR,)) -> None:
        """
        Args:
            search_paths: Las carpetas donde están las fichas, por orden: se usa la
                primera que tenga la pedida. La del programa tiene que estar (la básica).
        """
        self._search_paths = tuple(Path(path) for path in search_paths)
        self._env = SandboxedEnvironment(
            loader=FileSystemLoader([str(path) for path in self._search_paths], encoding="utf-8"),
            autoescape=True,  # todo dato se escapa: un título no puede meter HTML
            undefined=_Undefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        del self._env.filters["safe"]  # y la plantilla no puede convertir un dato en HTML

    def render(self, context: Mapping[str, Any], record: str = BASIC_RECORD) -> RenderResult:
        """Dibuja la ficha 'record' (el nombre de su carpeta) con los datos de 'context'.

        Nunca lanza una excepción: si la ficha falla, la básica con el aviso; si falla la
        básica, una página con el error (ver la cabecera).
        """
        try:
            return RenderResult(self._render(record, context))
        except Exception as exc:  # noqa: BLE001 - cualquier error de la ficha: la básica
            detail = self._error_detail(exc)
        if record != BASIC_RECORD:
            logger.warning(f"La ficha «{record}» tiene un error ({detail}).")
            notice = (
                f"La ficha «{record}» tiene un error ({detail}). Se muestra la ficha básica."
            )
            try:
                return RenderResult(self._render(BASIC_RECORD, context), notice)
            except Exception as exc:  # noqa: BLE001 - la básica, también (no debería)
                detail = self._error_detail(exc)
        logger.error(f"No se ha podido mostrar la ficha básica ({detail}).")
        return RenderResult(
            _error_page(context, detail), f"No se ha podido mostrar la ficha ({detail})."
        )

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _render(self, record: str, context: Mapping[str, Any]) -> str:
        return self._env.get_template(f"{record}/{RECORD_FILE}").render(context)

    def _error_detail(self, exc: BaseException) -> str:
        """«mia/ficha.html, línea 9: no existe el campo «titel»»: dónde y qué (sin el
        dónde si no se sabe)."""
        where = self._error_location(exc)
        message = _error_message(exc)
        return f"{where}: {message}" if where else message

    def _error_location(self, exc: BaseException) -> str:
        """El archivo y la línea de la plantilla que falla («mia/ficha.html, línea 9»)."""
        if isinstance(exc, TemplateSyntaxError):
            name = exc.name or (self._template_name(exc.filename) if exc.filename else "")
            return f"{name}, línea {exc.lineno}" if name else f"línea {exc.lineno}"
        # Jinja2 rehace la pila del error con las líneas de las plantillas: la última que
        # es de una plantilla (de una de las carpetas de las fichas) es donde falló
        where = ""
        traceback = exc.__traceback__
        while traceback is not None:
            name = self._template_name(traceback.tb_frame.f_code.co_filename)
            if name:
                where = f"{name}, línea {traceback.tb_lineno}"
            traceback = traceback.tb_next
        return where

    def _template_name(self, filename: str) -> str:
        """El nombre de una plantilla («mia/ficha.html») por su archivo; vacío si no es de
        ninguna de las carpetas de las fichas."""
        path = Path(filename)
        for root in self._search_paths:
            if path.is_relative_to(root):
                return path.relative_to(root).as_posix()
        return ""


def _error_message(exc: BaseException) -> str:
    """Qué ha fallado, en una línea. Los mensajes de Jinja2, en inglés y sin su punto final
    (el aviso lo pone entre paréntesis)."""
    if isinstance(exc, TemplateNotFound):  # también 'TemplatesNotFound'
        return f"no se encuentra «{exc.name}»"
    if isinstance(exc, TemplateError):
        return (exc.message or type(exc).__name__).rstrip(".")
    if isinstance(exc, RecursionError):
        return "una plantilla se llama a sí misma sin fin"
    return f"{type(exc).__name__}: {exc}"


def _error_page(context: Mapping[str, Any], detail: str) -> str:
    """La página cuando no se puede dibujar ninguna ficha: el aviso y el error, con la letra y
    los colores del tema si el contexto los trae."""
    arca = context.get("arca")
    head = arca.get("head", "") if isinstance(arca, Mapping) else ""
    return (
        '<!DOCTYPE html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
        f"{head}\n"
        "<style>\n"
        "body { margin: 28px 32px; background: var(--arca-bg); color: var(--arca-text); "
        "font-family: var(--arca-font-family); font-size: var(--arca-font-size-text); }\n"
        ".detail { color: var(--arca-text-dim); }\n"
        "</style>\n</head>\n<body>\n"
        "<p>No se ha podido mostrar la ficha.</p>\n"
        f'<p class="detail">{escape(detail)}</p>\n'
        "</body>\n</html>\n"
    )


if __name__ == "__main__":
    # Autoprueba (sin ventana). Ejecutar desde la raíz del proyecto:
    #   python -m ui_helpers.record.record_templates
    import sys
    import tempfile

    from markupsafe import Markup

    logger.remove()  # los avisos de las fichas con errores, a propósito: no se enseñan
    logger.add(sys.stderr, level="CRITICAL")

    def person(name: str, character: str = "") -> dict[str, Any]:
        return {"name": name, "character": character, "photo": None}

    def context(**work: Any) -> dict[str, Any]:
        """Un contexto completo (todos los campos), con lo de la obra que se dé."""
        return {
            "work": {
                "title": "El padrino", "kind": "Película", "year": "1972",
                "original_title": "", "overview": "", "genres": [], "directors": [],
                "writers": [], "cast": [], "ratings": [], "poster": None, **work,
            },
            "file": {
                "in_work": "4K HDR", "episode": "", "part": "", "edition": "4K HDR",
                "duration": "2 h 57 min", "frame": {"url": "arca-record://frame/1"},
                "rating": 4, "color": {"key": "red", "name": "Roja"},
                "rows": [{"label": "Nombre", "value": "El Padrino 1 - 4K HDR.mkv",
                          "tooltip": ""}],
            },
            "video": {
                "rows": [{"label": "Contenedor", "value": "Matroska (MKV)", "tooltip": ""}],
                "badge": {"text": "4K", "tooltip": "Ultra HD (2160p)"},
            },
            "audio": [{"label": "Audio 1", "value": "Inglés · AC-3 5.1", "tooltip": ""}],
            "subtitles": [],
            "arca": {"head": Markup("<style>:root { --arca-bg: #161616; }</style>")},
        }  # fmt: skip

    renderer = RecordRenderer()

    # --- 1. La básica, con los datos de hoy: lo que hay sale; lo que no, no
    result = renderer.render(context())
    html = result.html
    assert result.notice == "" and html.lstrip().startswith("<!DOCTYPE html>"), html[:80]
    for text in ("<h1>El padrino</h1>", "4K HDR", "Película · 1972 · 2 h 57 min",
                 'title="Ultra HD (2160p)">4K</span>', "Matroska (MKV)", "Inglés · AC-3 5.1",
                 "El Padrino 1 - 4K HDR.mkv", 'src="arca-record://frame/1"',
                 "★★★★<span", "label-red", ">Roja<", "--arca-bg: #161616"):  # fmt: skip
        assert text in html, text
    # (las palabras sueltas salen en los comentarios del CSS, que va dentro de la página)
    for absent in ("<h2>Reparto</h2>", "<h2>Subtítulos</h2>", ">Dirección<", ">Guion<",
                   'class="overview"', 'class="poster"', 'class="original"',
                   'class="rating"'):  # fmt: skip
        assert absent not in html, absent
    print("1. La básica, con los datos de hoy: sale lo que hay")

    # --- 2. Con todo: el cartel (no el fotograma), la sinopsis, los créditos, las
    # puntuaciones y, del reparto, los 6 primeros y «Todo el reparto (8)» con el resto
    cast = [person(f"Actor {n}", f"Personaje {n}") for n in range(1, 9)]
    full = context(
        original_title="The Godfather", overview="Nueva York, 1945.",
        genres=["Crimen", "Drama"], directors=[person("Francis Ford Coppola")],
        writers=[person("Mario Puzo"), person("Francis Ford Coppola")], cast=cast,
        ratings=[{"label": "IMDb", "value": "9,2", "tooltip": "2.034.567 votos"}],
        poster={"url": "arca-record://poster/1"},
    )  # fmt: skip
    html = renderer.render(full).html
    assert 'class="poster" src="arca-record://poster/1"' in html and 'class="frame"' not in html
    assert "Película · 1972 · 2 h 57 min · Crimen, Drama" in html
    # De los géneros, los 3 primeros (algunas webs dan muchos)
    many = renderer.render(context(genres=["Crimen", "Drama", "Suspense", "Historia", "Bélica"]))
    assert "2 h 57 min · Crimen, Drama, Suspense\n" in many.html and "Historia" not in many.html
    assert '<p class="original">The Godfather</p>' in html
    assert ">Dirección</span>Francis Ford Coppola<" in html
    assert ">Guion</span>Mario Puzo, Francis Ford Coppola<" in html
    assert '<span class="source">IMDb</span>9,2' in html and 'title="2.034.567 votos"' in html
    first, _, rest = html.partition("<details")
    assert first.count('class="name"') == 6 and "Actor 6" in first and "Actor 7" not in first
    assert "Todo el reparto (8)" in rest and rest.count('class="name"') == 2
    assert html.count('class="photo silhouette"') == 8  # sin foto, la silueta
    with_photo = renderer.render(
        context(cast=[{"name": "A", "character": "", "photo": {"url": "arca-record://p/1"}}])
    ).html
    assert 'class="photo" src="arca-record://p/1"' in with_photo and "<details" not in with_photo
    print("2. Con todo: el cartel, los créditos, las puntuaciones, 3 géneros y «Todo el reparto (8)»")

    # --- 3. Los datos se escapan y no hay 'safe'
    html = renderer.render(context(title='<script>alert("x")</script> & co')).html
    assert "<script>" not in html and "&lt;script&gt;alert(&#34;x&#34;)&lt;/script&gt; &amp; co" in html
    assert "safe" not in renderer._env.filters
    print("3. Los datos, escapados; sin el filtro 'safe'")

    with tempfile.TemporaryDirectory() as folder:
        user = Path(folder)

        def write(record: str, text: str) -> None:
            (user / record).mkdir(exist_ok=True)
            (user / record / RECORD_FILE).write_text(text, encoding="utf-8")

        both = RecordRenderer([user, PROGRAM_RECORDS_DIR])

        # --- 4. Una ficha que hereda de la básica cambia solo su bloque (y usa su macro)
        write("propia", '{% extends "basica/ficha.html" %}\n'
                        "{% block title %}<h1>{{ work.title }} ({{ work.year }})</h1>{% endblock %}\n"
                        '{% block cast %}<ul>{% for p in work.cast %}{{ person_item(p) }}'
                        "{% endfor %}</ul>{% endblock %}\n")  # fmt: skip
        result = both.render(context(cast=cast[:1]), "propia")
        assert result.notice == "", result.notice
        assert "<h1>El padrino (1972)</h1>" in result.html and "Matroska (MKV)" in result.html
        assert 'class="name">Actor 1<' in result.html
        print("4. Una ficha que hereda de la básica cambia solo su bloque")

        # --- 5. Un campo que no existe: la básica, con el aviso (archivo, línea y campo)
        write("con_error", "<html>\n<body>\n<h1>{{ work.titel }}</h1>\n</body>\n</html>\n")
        result = both.render(context(), "con_error")
        assert "<h1>El padrino</h1>" in result.html, "se ve la básica"
        assert result.notice == (
            "La ficha «con_error» tiene un error (con_error/ficha.html, línea 3: no existe el "
            "campo «titel»). Se muestra la ficha básica."
        ), result.notice
        # En un '{% if %}' también (un nombre mal escrito no es un «no hay dato»)
        write("con_error_if", "{% if work.posterr %}x{% endif %}")
        notice = both.render(context(), "con_error_if").notice
        assert "línea 1: no existe el campo «posterr»" in notice, notice
        # Y en una ficha que hereda: la línea de su bloque
        write("hereda", '{% extends "basica/ficha.html" %}\n\n'
                        "{% block title %}{{ file.durasion }}{% endblock %}\n")  # fmt: skip
        notice = both.render(context(), "hereda").notice
        assert "(hereda/ficha.html, línea 3: no existe el campo «durasion»)" in notice, notice
        print("5. Un campo que no existe: la básica, con el archivo, la línea y el campo")

        # --- 6. Un error de sintaxis, una plantilla que no existe, una macro sin fin, algo
        # que la plantilla no puede tocar y un error de Python
        write("sintaxis", "<p>\n{% if work.title %}\n</p>\n")
        notice = both.render(context(), "sintaxis").notice
        assert notice.startswith("La ficha «sintaxis» tiene un error (sintaxis/ficha.html, línea"), notice
        assert "no_existe" not in [p.name for p in user.iterdir()]
        notice = both.render(context(), "no_existe").notice
        assert "no se encuentra «no_existe/ficha.html»" in notice, notice
        write("sin_fin", "{% macro m() %}{{ m() }}{% endmacro %}{{ m() }}")
        notice = both.render(context(), "sin_fin").notice
        assert "una plantilla se llama a sí misma sin fin" in notice, notice
        write("prohibido", "{{ work.title.__class__.__mro__ }}")
        result = both.render(context(), "prohibido")
        assert "<h1>El padrino</h1>" in result.html and "tiene un error" in result.notice
        write("division", "{{ 1 // 0 }}")
        notice = both.render(context(), "division").notice
        assert "(division/ficha.html, línea 1: ZeroDivisionError:" in notice, notice
        write("filtro", "{{ work.title | safe }}")
        notice = both.render(context(), "filtro").notice
        assert "(filtro/ficha.html, línea 1: No filter named 'safe'). Se muestra" in notice, notice
        assert notice.endswith(". Se muestra la ficha básica."), notice
        print("6. Sintaxis, sin plantilla, sin fin, prohibido y de Python: la básica, con el aviso")

        # --- 7. Si falla también la básica (un contexto sin un campo): la página del error
        broken = context()
        del broken["video"]
        result = both.render(broken, "con_error")
        assert result.notice.startswith("No se ha podido mostrar la ficha (basica/ficha.html, línea")
        assert "no existe el campo «video»" in result.notice, result.notice
        assert "No se ha podido mostrar la ficha." in result.html
        assert "--arca-bg: #161616" in result.html  # con el tema
        assert RecordRenderer().render({}).html.count("No se ha podido") == 1  # sin nada
        print("7. Si falla la básica: una página con el error")

        # --- 8. Al cambiar el archivo de una ficha, se vuelve a leer (al guardar, VID 8.1c)
        import os
        import time

        write("cambia", "uno")
        assert both.render(context(), "cambia").html == "uno"
        write("cambia", "dos")
        later = time.time() + 5  # la hora del archivo, otra (en Windows es de grano grueso)
        os.utime(user / "cambia" / RECORD_FILE, (later, later))
        assert both.render(context(), "cambia").html == "dos"
        print("8. Una ficha cambiada se vuelve a leer")

    print("Autoprueba finalizada correctamente.")
