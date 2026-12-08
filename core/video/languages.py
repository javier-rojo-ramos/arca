"""Idiomas de las pistas de los vídeos: el código de dos letras que se guarda.

Este módulo NO depende de Qt ni de la base de datos: es una tabla y una función.

El idioma de cada pista de audio y de subtítulos (tabla 'video_tracks') se GUARDA con el código
de dos letras de ISO 639-1 ('es', 'en'), como en el listado del autor (decidido el 08/12/2026,
VID 1.1): así se filtra igual venga de donde venga. Los archivos lo traen de varias formas:

    - MKV y MP4: el código de tres letras de ISO 639-2 ('spa', 'eng'; en algunos idiomas hay
      dos, el bibliográfico y el terminológico: 'fre' y 'fra', 'ger' y 'deu').
    - MKV modernos: también la etiqueta IETF ('es', 'es-ES', 'pt-BR', 'zh-Hans').
    - 'und' (sin decir), 'zxx' (sin contenido hablado) y 'mis' (sin código): sin idioma.

Lo que no está en la tabla se guarda tal cual (en minúsculas): un código de tres letras raro
sigue siendo un dato. El nombre en español («Español», «Inglés») se pone al mostrarlo (VID 3.1).

Uso:
    normalize_language("spa")     # 'es'
    normalize_language("es-ES")   # 'es'
    normalize_language("und")     # None

Añadir un idioma: una línea en '_ISO_639_2' (con sus dos códigos de tres letras, si los tiene).

1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 1.1).

Prueba rápida (desde la raíz del proyecto):
    python -m core.video.languages
"""

__version__ = "1.0.0"
__all__ = ["normalize_language"]

# Códigos que dicen que la pista no tiene idioma (ISO 639-2): sin decir, sin contenido
# hablado y sin código
_NO_LANGUAGE: frozenset[str] = frozenset({"und", "zxx", "mis"})

# ISO 639-2 -> ISO 639-1, de los idiomas habituales (con los dos códigos de tres letras
# cuando los hay: el bibliográfico primero)
# fmt: off
_ISO_639_2: dict[str, str] = {
    "spa": "es", "eng": "en", "fre": "fr", "fra": "fr", "ger": "de", "deu": "de",
    "ita": "it", "por": "pt", "cat": "ca", "baq": "eu", "eus": "eu", "glg": "gl",
    "jpn": "ja", "chi": "zh", "zho": "zh", "kor": "ko", "rus": "ru", "dut": "nl", "nld": "nl",
    "swe": "sv", "nor": "no", "nob": "nb", "nno": "nn", "dan": "da", "fin": "fi", "ice": "is",
    "isl": "is", "pol": "pl", "cze": "cs", "ces": "cs", "slo": "sk", "slk": "sk", "slv": "sl",
    "hun": "hu", "rum": "ro", "ron": "ro", "bul": "bg", "hrv": "hr", "srp": "sr", "bos": "bs",
    "mac": "mk", "mkd": "mk", "alb": "sq", "sqi": "sq", "gre": "el", "ell": "el", "tur": "tr",
    "ukr": "uk", "bel": "be", "est": "et", "lav": "lv", "lit": "lt", "gle": "ga", "wel": "cy",
    "cym": "cy", "ltz": "lb", "mlt": "mt", "lat": "la", "epo": "eo", "ara": "ar", "heb": "he",
    "per": "fa", "fas": "fa", "kur": "ku", "pus": "ps", "urd": "ur", "hin": "hi", "ben": "bn",
    "pan": "pa", "guj": "gu", "mar": "mr", "tam": "ta", "tel": "te", "kan": "kn", "mal": "ml",
    "sin": "si", "nep": "ne", "tha": "th", "vie": "vi", "khm": "km", "lao": "lo", "bur": "my",
    "mya": "my", "ind": "id", "may": "ms", "msa": "ms", "tgl": "tl", "mon": "mn", "kaz": "kk",
    "uzb": "uz", "aze": "az", "arm": "hy", "hye": "hy", "geo": "ka", "kat": "ka", "amh": "am",
    "swa": "sw", "zul": "zu", "afr": "af", "yid": "yi",
}
# fmt: on


def normalize_language(code: object) -> str | None:
    """El código de dos letras de un idioma, como se guarda (ver la cabecera).

    Args:
        code: Lo que trae el archivo: 'spa', 'es', 'es-ES', 'SPA'...

    Returns:
        El código de ISO 639-1 ('es'); lo que no está en la tabla, tal cual en minúsculas;
        None si no dice ningún idioma ('und', vacío).
    """
    if code is None:
        return None
    # Solo cuenta la primera parte de una etiqueta IETF ('pt-BR' -> 'pt')
    primary = str(code).strip().lower().replace("_", "-").partition("-")[0]
    if not primary or not primary.isalpha() or primary in _NO_LANGUAGE:
        return None
    if len(primary) == 3:
        return _ISO_639_2.get(primary, primary)
    return primary


if __name__ == "__main__":
    # Autoprueba. Ejecutar desde la raíz del proyecto:  python -m core.video.languages

    # Los de la muestra del autor (ffprobe) y las otras formas de escribirlos
    assert normalize_language("spa") == "es" and normalize_language("eng") == "en"
    assert normalize_language("SPA") == "es" and normalize_language(" eng ") == "en"
    assert normalize_language("es") == "es" and normalize_language("ES") == "es"
    assert normalize_language("es-ES") == "es" and normalize_language("pt-BR") == "pt"
    assert normalize_language("zh_Hans") == "zh" and normalize_language("es-419") == "es"
    # Los dos códigos de tres letras de un mismo idioma dan el mismo
    assert normalize_language("fre") == normalize_language("fra") == "fr"
    assert normalize_language("ger") == normalize_language("deu") == "de"
    # Sin idioma
    for empty in (None, "", "  ", "und", "UND", "zxx", "mis", "123"):
        assert normalize_language(empty) is None, empty
    # Lo que no está en la tabla, tal cual (en minúsculas)
    assert normalize_language("AST") == "ast" and normalize_language("mul") == "mul"
    # Cada código de la tabla tiene tres letras y da uno de dos
    assert all(len(key) == 3 and len(value) == 2 for key, value in _ISO_639_2.items())
    print(f"{len(_ISO_639_2)} códigos de tres letras; 'spa' -> 'es', 'und' -> sin idioma.")
    print("Autoprueba finalizada correctamente.")
