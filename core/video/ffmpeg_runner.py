"""ffmpeg y ffprobe: buscarlos, preguntar por un vídeo y sacar uno de sus fotogramas.

Este módulo NO depende de Qt ni de la base de datos. Lanza los programas externos ffprobe
(qué es un vídeo: duración, tamaño, si es HDR; o todas sus pistas) y ffmpeg (un fotograma, ya
reducido y en RGB de 8 bits) y devuelve el resultado; no decide qué fotograma se usa ni lo
guarda (eso es del origen de miniaturas, 'core/thumbnails/sources/video_frame_source.py'), ni
qué datos técnicos se guardan (eso es de 'core/metadata/video/technical.py').

Uso (desde un hilo secundario: cada llamada tarda unas décimas de segundo):
    runner = FFmpegRunner()                       # FFmpegNotFoundError si no están
    probe = runner.probe(ruta)                    # VideoProbe, o None si no tiene imagen
    ppm = runner.extract_frame(ruta, 600.0, max_side=2560, tone_map=probe.is_hdr)
    data = runner.probe_streams(ruta)             # el JSON de ffprobe: contenedor y pistas
    side = runner.first_frame_side_data(ruta)     # metadatos del primer fotograma (HDR10+)

Dónde se buscan ('find_ffmpeg_tools'), por orden, como ExifTool ('exiftool_runner.py'):
    1. La carpeta de la variable de entorno FFMPEG_DIR (para probar otra compilación).
    2. La carpeta 'tools/ffmpeg' del proyecto (o de la aplicación empaquetada).
    3. El PATH, solo en macOS y Linux (brew, apt). En Windows, no: un 'ffmpeg.exe' del PATH
       (de otro programa, o uno dejado en la carpeta actual, que Windows también mira) se
       usaría sin saberlo.
Hacen falta los dos, de la misma carpeta. La primera vez en la sesión, su versión y su ruta
van al registro (como ExifTool, AUD 7.4), para saber con cuál se hizo cada cosa.

Cómo se lanzan (lecciones de la auditoría, docs/AUDITORIA.md, «8. Cierre»): con su ruta
completa, sin shell, sin ventana de consola (Windows), sin leer la entrada ('-nostdin' y
stdin cerrado) y con un plazo; si vence, 'subprocess.run' detiene el proceso.

Qué fotograma sale ('extract_frame'):
    - El primero desde el segundo pedido ('-ss' delante de '-i': salto rápido al fotograma
      clave anterior y descodificación hasta el pedido).
    - La pista de vídeo principal ('V:0': no la carátula que algunos MP4 y MKV llevan
      como si fuera vídeo).
    - Girado como se ve (ffmpeg aplica la rotación de los vídeos del móvil).
    - Con píxeles cuadrados: los vídeos de DVD o de la televisión (352 x 288 con
      píxeles de 16:11...) se estiran a su proporción de verdad.
    - Reducido a 'max_side' de lado largo, sin ampliar nunca.
    - En RGB de 8 bits, como PPM (lo abre Pillow; sin compresión, así que sale enseguida).
    - HDR ('tone_map'): un vídeo HDR (PQ o HLG, los 4K y los del iPhone) se pasa a SDR con
      el ajuste de tono ('zscale' + 'tonemap', Hable). Sin él, sale apagado y gris. Hace
      falta una compilación de ffmpeg con 'libzimg' (la «full» de gyan.dev la tiene).

1.1.0 'probe_streams' (todas las pistas) y 'first_frame_side_data' (HDR10+), para los datos
      técnicos de los vídeos (08/12/2026; docs/MOD_VIDEO.md, paso VID 1.1).
1.0.0 Primera versión (07/12/2026; docs/MOD_VIDEO.md, paso VID 4.1).

Prueba rápida (desde la raíz del proyecto; crea vídeos de prueba con el propio ffmpeg en
una carpeta temporal; sin ffmpeg, solo prueba lo que no lo necesita):
    python -m core.video.ffmpeg_runner
"""

__version__ = "1.1.0"
__all__ = [
    "DEFAULT_SEARCH_DIRS",
    "FFmpegError",
    "FFmpegNotFoundError",
    "FFmpegRunner",
    "VideoProbe",
    "find_ffmpeg_tools",
    "frame_filters",
]

# Librerías estándar
import json
import os
import shutil
import subprocess
import sys
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Librerías de terceros
from loguru import logger

# Carpeta donde se esperan ffmpeg y ffprobe dentro del proyecto. Al empaquetar con
# PyInstaller, 'tools/ffmpeg' se incluye como datos en la misma posición relativa.
DEFAULT_SEARCH_DIRS: tuple[Path, ...] = (Path(__file__).resolve().parents[2] / "tools" / "ffmpeg",)

# Segundos máximos de cada llamada. Un fotograma tarda de 0,05 a 0,5 s (un 4K AV1 HDR, lo
# más lento medido); el plazo solo corta un archivo que cuelgue al programa.
PROBE_TIMEOUT_SECONDS = 30.0
FRAME_TIMEOUT_SECONDS = 60.0

# Transferencias de color HDR (las de ffprobe): PQ (HDR10, Dolby Vision) y HLG (el iPhone)
HDR_TRANSFERS: frozenset[str] = frozenset({"smpte2084", "arib-std-b67"})

# Ajuste de tono de HDR a SDR: a luz lineal (100 nits de referencia), a los primarios de
# BT.709, la curva de Hable (conserva las luces sin quemarlas) y de vuelta a BT.709
_TONE_MAP = (
    "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
    "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
)

# Lo que se pide a ffprobe de la pista de vídeo principal (ver 'VideoProbe')
_PROBE_ENTRIES = (
    "format=duration:stream=codec_name,width,height,sample_aspect_ratio,"
    "color_transfer,duration:stream_side_data=rotation"
)

# Comandos cuya versión ya se apuntó en el registro (una vez por sesión)
_REPORTED: set[str] = set()
_REPORTED_LOCK = threading.Lock()

# En Windows, evita que aparezca una ventana de consola en cada llamada
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_NOT_FOUND = (
    "No se encontró ffmpeg, el programa que saca los fotogramas de los vídeos: copia "
    "'ffmpeg' y 'ffprobe' en 'tools/ffmpeg' (en macOS y Linux vale también el del "
    "sistema: brew install ffmpeg o sudo apt install ffmpeg)."
)


class FFmpegError(Exception):
    """ffmpeg o ffprobe fallaron, no respondieron a tiempo o devolvieron algo ilegible.

    El mensaje es corto y en español (con la primera línea del error del programa).
    """


class FFmpegNotFoundError(FFmpegError):
    """No están ffmpeg y ffprobe (mensaje listo para mostrar, con cómo instalarlos)."""


@dataclass(frozen=True, slots=True)
class VideoProbe:
    """Lo que dice ffprobe de la pista de vídeo principal de un archivo.

    Attributes:
        codec: Códec de la pista ('hevc', 'av1', 'mpeg4'...).
        width: Ancho guardado, en píxeles (sin girar ni corregir la proporción).
        height: Alto guardado, en píxeles.
        duration: Duración en segundos, o None si el archivo no la dice.
        sample_aspect_ratio: Proporción de cada píxel (1.0 = cuadrado; 16/11 en un
            vídeo de la televisión de 352 x 288).
        rotation: Grados que se gira al verlo (90, -90, 180 en los vídeos del móvil; 0).
        color_transfer: Transferencia de color ('bt709', 'smpte2084'...), o None.
    """

    codec: str
    width: int
    height: int
    duration: float | None
    sample_aspect_ratio: float
    rotation: int
    color_transfer: str | None

    @property
    def is_hdr(self) -> bool:
        """True si es un vídeo HDR (PQ o HLG): su fotograma necesita el ajuste de tono."""
        return self.color_transfer in HDR_TRANSFERS

    @property
    def display_size(self) -> tuple[int, int]:
        """(ancho, alto) como se ve: con píxeles cuadrados y girado."""
        width = round(self.width * self.sample_aspect_ratio)
        if abs(self.rotation) % 180 == 90:
            return self.height, width
        return width, self.height


def find_ffmpeg_tools(search_dirs: Sequence[Path | str] = ()) -> tuple[Path, Path] | None:
    """Localiza ffmpeg y ffprobe (los dos de la misma carpeta).

    Args:
        search_dirs: Carpetas donde buscarlos, después de la de FFMPEG_DIR y antes del
            PATH (que en Windows no se mira: ver la cabecera).

    Returns:
        (ffmpeg, ffprobe), con su ruta completa, o None si no están.
    """
    suffix = ".exe" if sys.platform == "win32" else ""
    folders: list[Path] = []
    from_environment = os.environ.get("FFMPEG_DIR")
    if from_environment:
        folders.append(Path(from_environment))
    folders += [Path(folder) for folder in search_dirs]
    if sys.platform != "win32":  # en Windows, el PATH no (ver la cabecera)
        from_path = shutil.which("ffmpeg")
        if from_path:
            folders.append(Path(from_path).parent)

    for folder in folders:
        ffmpeg = folder / f"ffmpeg{suffix}"
        ffprobe = folder / f"ffprobe{suffix}"
        if ffmpeg.is_file() and ffprobe.is_file():
            return ffmpeg.resolve(), ffprobe.resolve()
    return None


def frame_filters(max_side: int, tone_map: bool) -> str:
    """La cadena de filtros de 'extract_frame' (ver «Qué fotograma sale» en la cabecera).

    Args:
        max_side: Lado largo máximo del fotograma; nunca se amplía.
        tone_map: True para pasar un vídeo HDR a SDR.
    """
    filters = [_TONE_MAP] if tone_map else []
    filters += [
        "scale='trunc(iw*sar/2)*2':ih",  # píxeles cuadrados (no hace nada si ya lo son)
        "setsar=1",
        f"scale='min({max_side},iw)':'min({max_side},ih)':force_original_aspect_ratio=decrease",
        "format=rgb24",
    ]
    return ",".join(filters)


class FFmpegRunner:
    """Lanza ffprobe y ffmpeg con su ruta completa y un plazo (ver la cabecera)."""

    def __init__(
        self,
        tools: tuple[Path, Path] | None = None,
        *,
        search_dirs: Sequence[Path | str] | None = None,
        probe_timeout: float = PROBE_TIMEOUT_SECONDS,
        frame_timeout: float = FRAME_TIMEOUT_SECONDS,
    ) -> None:
        """Prepara el lanzador (comprueba que los programas están, pero aún no los ejecuta).

        Args:
            tools: (ffmpeg, ffprobe). Si no se indica, se buscan con 'find_ffmpeg_tools'.
            search_dirs: Carpetas donde buscarlos (por defecto, 'tools/ffmpeg').
            probe_timeout: Segundos máximos de cada llamada a ffprobe.
            frame_timeout: Segundos máximos de cada llamada a ffmpeg.

        Raises:
            FFmpegNotFoundError: Si no se encuentran.
        """
        folders = DEFAULT_SEARCH_DIRS if search_dirs is None else search_dirs
        found = tools or find_ffmpeg_tools(folders)
        if not found:
            raise FFmpegNotFoundError(_NOT_FOUND)
        self.ffmpeg, self.ffprobe = found
        self._probe_timeout = probe_timeout
        self._frame_timeout = frame_timeout

    def probe(self, path: Path) -> VideoProbe | None:
        """Pregunta a ffprobe por la pista de vídeo principal de un archivo.

        Returns:
            Un 'VideoProbe', o None si el archivo no tiene ninguna pista de vídeo.

        Raises:
            FFmpegError: Si ffprobe no lo entiende (archivo dañado...) o no responde.
        """
        self._report_version()
        output = self._run(
            [
                str(self.ffprobe), "-v", "error", "-select_streams", "V:0",
                "-show_entries", _PROBE_ENTRIES, "-of", "json", str(path),
            ],
            self._probe_timeout,
        )  # fmt: skip
        try:
            data = json.loads(output.decode("utf-8"))
        except ValueError as exc:
            raise FFmpegError("ffprobe devolvió algo que no se entiende") from exc
        return _parse_probe(data)

    def probe_streams(self, path: Path) -> dict[str, Any]:
        """Todo lo que dice ffprobe de un archivo: el contenedor y cada una de sus pistas.

        Para los datos técnicos ('core/metadata/video/technical.py' lo convierte en lo que se
        guarda). Solo lee las cabeceras: unas centésimas de segundo, aunque el vídeo sea grande.

        Returns:
            La salida JSON de ffprobe con '-show_format -show_streams' ('format' y 'streams').

        Raises:
            FFmpegError: Si ffprobe no lo entiende (archivo dañado...) o no responde.
        """
        self._report_version()
        output = self._run(
            [
                str(self.ffprobe), "-v", "error", "-show_format", "-show_streams",
                "-of", "json", str(path),
            ],
            self._probe_timeout,
        )  # fmt: skip
        return _json_object(output)

    def first_frame_side_data(self, path: Path) -> list[dict[str, Any]]:
        """Los metadatos del primer fotograma de la pista de vídeo principal.

        HDR10+ va en cada fotograma, no en la pista: es lo único que se busca aquí. Lee el
        primer fotograma ('-read_intervals %+#1'), así que tarda algo más que 'probe_streams'.

        Returns:
            Su 'side_data_list' (vacía si no lleva ninguno o no tiene vídeo).

        Raises:
            FFmpegError: Si ffprobe no lo entiende (archivo dañado...) o no responde.
        """
        self._report_version()
        output = self._run(
            [
                str(self.ffprobe), "-v", "error", "-select_streams", "V:0",
                "-read_intervals", "%+#1", "-show_frames",
                "-show_entries", "frame=side_data_list", "-of", "json", str(path),
            ],
            self._probe_timeout,
        )  # fmt: skip
        frames = _json_object(output).get("frames")
        if not isinstance(frames, list) or not frames or not isinstance(frames[0], dict):
            return []
        side_data = frames[0].get("side_data_list")
        return [item for item in side_data if isinstance(item, dict)] if isinstance(side_data, list) else []

    def extract_frame(
        self, path: Path, seconds: float, *, max_side: int, tone_map: bool = False
    ) -> bytes | None:
        """Saca un fotograma, reducido y en RGB de 8 bits (ver la cabecera).

        Args:
            path: El vídeo.
            seconds: Desde qué segundo (el primer fotograma desde ahí).
            max_side: Lado largo máximo; nunca se amplía.
            tone_map: True para pasar un vídeo HDR a SDR (ver 'VideoProbe.is_hdr').

        Returns:
            La imagen en formato PPM, o None si desde ese segundo no hay ningún fotograma
            (se ha pedido uno más allá del final).

        Raises:
            FFmpegError: Si ffmpeg falla (archivo dañado, falta un filtro...) o no responde.
        """
        output = self._run(
            [
                str(self.ffmpeg), "-v", "error", "-nostdin",
                "-ss", f"{max(0.0, seconds):.3f}", "-i", str(path),
                "-map", "0:V:0", "-frames:v", "1", "-an", "-sn", "-dn",
                "-vf", frame_filters(max_side, tone_map),
                "-f", "image2pipe", "-c:v", "ppm", "pipe:1",
            ],
            self._frame_timeout,
        )  # fmt: skip
        return output or None

    def _run(self, args: list[str], timeout: float) -> bytes:
        """Ejecuta un programa y devuelve su salida; FFmpegError si falla o no responde."""
        name = Path(args[0]).stem
        try:
            completed = subprocess.run(  # comando fijo, sin shell
                args,
                capture_output=True,
                stdin=subprocess.DEVNULL,
                timeout=timeout,
                creationflags=_CREATE_NO_WINDOW,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise FFmpegError(f"{name} no ha respondido en {timeout:.0f} s") from exc
        except OSError as exc:
            raise FFmpegError(f"No se pudo ejecutar {name}: {exc}") from exc
        if completed.returncode != 0:
            raise FFmpegError(f"{name}: {_first_line(completed.stderr) or completed.returncode}")
        return completed.stdout

    def _report_version(self) -> None:
        """La primera vez en la sesión, apunta en el registro la versión y la ruta."""
        key = str(self.ffprobe)
        with _REPORTED_LOCK:
            if key in _REPORTED:
                return
            _REPORTED.add(key)
        try:
            version = _first_line(self._run([str(self.ffprobe), "-version"], self._probe_timeout))
        except FFmpegError as error:
            version = f"(sin versión: {error})"
        logger.info(f"ffmpeg y ffprobe: {version.partition(' Copyright')[0]}; {self.ffprobe.parent}")


def _first_line(output: bytes) -> str:
    """La primera línea con texto de la salida de un programa."""
    text = output.decode("utf-8", errors="replace")
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


def _json_object(output: bytes) -> dict[str, Any]:
    """La salida JSON de ffprobe como diccionario; FFmpegError si no se entiende."""
    try:
        data = json.loads(output.decode("utf-8"))
    except ValueError as exc:
        raise FFmpegError("ffprobe devolvió algo que no se entiende") from exc
    if not isinstance(data, dict):
        raise FFmpegError("ffprobe devolvió algo que no se entiende")
    return data


def _parse_probe(data: dict[str, Any]) -> VideoProbe | None:
    """Convierte la salida JSON de ffprobe en un 'VideoProbe' (None si no hay pista de vídeo)."""
    streams = data.get("streams") or []
    if not streams:
        return None
    stream = streams[0]
    width, height = int(stream.get("width") or 0), int(stream.get("height") or 0)
    if width <= 0 or height <= 0:
        return None

    duration = None
    for value in (data.get("format", {}).get("duration"), stream.get("duration")):
        try:
            duration = float(value)
        except (TypeError, ValueError):
            continue
        if duration > 0:
            break
        duration = None

    # «16:11»; «0:1» o «N/A» si no lo dice (cuadrado)
    sample_aspect_ratio = 1.0
    numerator, _, denominator = str(stream.get("sample_aspect_ratio") or "").partition(":")
    if numerator.isdigit() and denominator.isdigit() and int(numerator) and int(denominator):
        sample_aspect_ratio = int(numerator) / int(denominator)

    rotation = 0
    for side_data in stream.get("side_data_list") or []:
        if "rotation" in side_data:
            rotation = round(float(side_data["rotation"]))
            break

    return VideoProbe(
        codec=str(stream.get("codec_name") or ""),
        width=width,
        height=height,
        duration=duration,
        sample_aspect_ratio=sample_aspect_ratio,
        rotation=rotation,
        color_transfer=stream.get("color_transfer") or None,
    )


if __name__ == "__main__":
    # Autoprueba. Lo que no necesita ffmpeg se prueba siempre; con ffmpeg (el de
    # 'tools/ffmpeg' o el de FFMPEG_DIR), se crean vídeos de prueba en una carpeta temporal
    # y se sacan sus fotogramas.
    # Ejecutar desde la raíz del proyecto:  python -m core.video.ffmpeg_runner
    import io
    import tempfile

    from PIL import Image

    # ---- 1. La salida de ffprobe ----
    probe = _parse_probe(
        {
            "streams": [
                {
                    "codec_name": "hevc", "width": 1920, "height": 1080,
                    "sample_aspect_ratio": "1:1", "color_transfer": "arib-std-b67",
                    "side_data_list": [{"rotation": -90}],
                }
            ],
            "format": {"duration": "10.5"},
        }
    )  # fmt: skip
    assert probe == VideoProbe("hevc", 1920, 1080, 10.5, 1.0, -90, "arib-std-b67"), probe
    assert probe.is_hdr and probe.display_size == (1080, 1920)
    tv = _parse_probe(
        {"streams": [{"codec_name": "mpeg4", "width": 352, "height": 288,
                      "sample_aspect_ratio": "16:11", "duration": "6845.0"}], "format": {}}
    )  # fmt: skip
    assert tv is not None and tv.duration == 6845.0 and tv.display_size == (512, 288)
    assert not tv.is_hdr and tv.color_transfer is None and tv.rotation == 0
    bare = _parse_probe({"streams": [{"width": 640, "height": 480,
                                      "sample_aspect_ratio": "0:1"}], "format": {"duration": "N/A"}})  # fmt: skip
    assert bare is not None and bare.duration is None and bare.sample_aspect_ratio == 1.0
    assert _parse_probe({"streams": [], "format": {"duration": "3"}}) is None  # sin imagen
    print("1. La salida de ffprobe: duración, proporción, rotación y HDR")

    # ---- 2. Los filtros ----
    assert frame_filters(2560, False).endswith("force_original_aspect_ratio=decrease,format=rgb24")
    assert frame_filters(2560, True).startswith("zscale=t=linear")
    assert "zscale" not in frame_filters(480, False) and "'min(480,iw)'" in frame_filters(480, False)
    print("2. Los filtros: el ajuste de tono solo en HDR; reducir sin ampliar")

    # ---- 3. Dónde se buscan ----
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        suffix = ".exe" if sys.platform == "win32" else ""
        saved = os.environ.pop("FFMPEG_DIR", None)
        try:
            assert find_ffmpeg_tools([folder]) is None or sys.platform != "win32"
            (folder / f"ffmpeg{suffix}").write_bytes(b"")
            assert find_ffmpeg_tools([folder]) is None or sys.platform != "win32"  # falta ffprobe
            (folder / f"ffprobe{suffix}").write_bytes(b"")
            assert find_ffmpeg_tools([folder]) == (
                (folder / f"ffmpeg{suffix}").resolve(), (folder / f"ffprobe{suffix}").resolve()
            )  # fmt: skip
            os.environ["FFMPEG_DIR"] = str(folder)  # la variable va primero
            assert find_ffmpeg_tools([Path(tmp) / "otra"])[0].parent == folder.resolve()
        finally:
            os.environ.pop("FFMPEG_DIR", None)
            if saved is not None:
                os.environ["FFMPEG_DIR"] = saved
        try:
            FFmpegRunner(search_dirs=[folder / "no_existe"])
            assert sys.platform != "win32", "sin ffmpeg debería fallar"
        except FFmpegNotFoundError as error:
            assert "tools/ffmpeg" in str(error)
    print("3. Dónde se buscan: FFMPEG_DIR, después 'tools/ffmpeg'; hacen falta los dos")

    # ---- 4. Con ffmpeg de verdad ----
    try:
        runner = FFmpegRunner()
    except FFmpegNotFoundError:
        runner = None
        print("4. (Sin ffmpeg: no se prueban los vídeos. Cópialo en 'tools/ffmpeg'.)")
    if runner is not None:

        def make(name: str, *options: str) -> Path:
            """Crea un vídeo de prueba de 2 s con la imagen de prueba de ffmpeg."""
            target = folder / name
            subprocess.run(  # comando fijo, sin shell
                [str(runner.ffmpeg), "-v", "error", "-y", "-f", "lavfi",
                 "-i", "testsrc2=size=320x180:rate=10", "-t", "2", *options, str(target)],
                check=True, capture_output=True, creationflags=_CREATE_NO_WINDOW,
            )  # fmt: skip
            return target

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "Películas con acentos"  # rutas con acentos (Windows)
            folder.mkdir()
            sdr = make("normal.mp4", "-c:v", "mpeg4")
            hdr = make(
                "hdr.mkv",
                "-vf", "format=yuv420p10le,setparams=color_trc=smpte2084:"
                "color_primaries=bt2020:colorspace=bt2020nc",
                "-c:v", "ffv1",
            )  # fmt: skip
            tv_file = make("tele.mp4", "-vf", "scale=352:288,setsar=16/11", "-c:v", "mpeg4")
            rotated = folder / "movil.mp4"
            subprocess.run(  # el mismo vídeo, marcado para verse girado (como el del móvil)
                [str(runner.ffmpeg), "-v", "error", "-y", "-display_rotation", "90",
                 "-i", str(sdr), "-c", "copy", str(rotated)],
                check=True, capture_output=True, creationflags=_CREATE_NO_WINDOW,
            )  # fmt: skip
            broken = folder / "rota.mp4"
            broken.write_bytes(b"esto no es un video" * 50)

            def frame_size(path: Path, **options: Any) -> tuple[int, int]:
                data = runner.extract_frame(path, 1.0, **options)
                assert data is not None and data.startswith(b"P6"), path.name
                with Image.open(io.BytesIO(data)) as image:
                    assert image.mode == "RGB"
                    return image.size

            info = runner.probe(sdr)
            assert info is not None and (info.width, info.height, info.duration) == (320, 180, 2.0)
            assert not info.is_hdr
            assert frame_size(sdr, max_side=2560) == (320, 180)  # sin ampliar
            assert frame_size(sdr, max_side=160) == (160, 90)
            info = runner.probe(hdr)
            assert info is not None and info.is_hdr, info
            assert frame_size(hdr, max_side=2560, tone_map=True) == (320, 180)
            info = runner.probe(tv_file)
            assert info is not None and info.display_size == (512, 288), info
            assert frame_size(tv_file, max_side=2560) == (512, 288)  # píxeles cuadrados
            info = runner.probe(rotated)
            assert info is not None and abs(info.rotation) == 90 and info.display_size == (180, 320)
            assert frame_size(rotated, max_side=2560) == (180, 320)  # de pie
            assert runner.extract_frame(sdr, 50.0, max_side=160) is None  # más allá del final

            # Todas las pistas: un MKV con audio en español y un subtítulo forzado
            subtitles = folder / "subs.srt"
            subtitles.write_text("1\n00:00:00,000 --> 00:00:01,000\nHola\n", encoding="utf-8")
            movie = folder / "película.mkv"
            subprocess.run(  # comando fijo, sin shell
                [str(runner.ffmpeg), "-v", "error", "-y", "-i", str(sdr),
                 "-f", "lavfi", "-i", "sine=duration=2", "-i", str(subtitles),
                 "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:v", "copy", "-c:a", "aac",
                 "-c:s", "srt", "-metadata:s:a:0", "language=spa",
                 "-metadata:s:s:0", "title=Forzados", "-disposition:s:0", "forced",
                 str(movie)],
                check=True, capture_output=True, creationflags=_CREATE_NO_WINDOW,
            )  # fmt: skip
            streams = runner.probe_streams(movie)
            assert streams["format"]["format_name"].startswith("matroska"), streams["format"]
            kinds = [item["codec_type"] for item in streams["streams"]]
            assert kinds == ["video", "audio", "subtitle"], kinds
            audio_stream, subtitle_stream = streams["streams"][1:]
            assert audio_stream["codec_name"] == "aac" and audio_stream["tags"]["language"] == "spa"
            assert subtitle_stream["disposition"]["forced"] == 1
            assert subtitle_stream["tags"]["title"] == "Forzados"
            # Los metadatos del primer fotograma: una lista (vacía, en un vídeo sin HDR10+)
            assert runner.first_frame_side_data(movie) == []
            assert isinstance(runner.first_frame_side_data(hdr), list)
            for bad in (broken, folder / "no_existe.mp4"):
                for ask in (runner.probe, runner.probe_streams, runner.first_frame_side_data):
                    try:
                        ask(bad)
                        raise AssertionError(f"{bad.name}: debería fallar")
                    except FFmpegError as error:
                        assert str(error).startswith("ffprobe: "), error
            slow = FFmpegRunner((runner.ffmpeg, runner.ffprobe), frame_timeout=0.001)
            try:
                slow.extract_frame(sdr, 0.0, max_side=160)
                raise AssertionError("debería vencer el plazo")
            except FFmpegError as error:
                assert "no ha respondido" in str(error), error
        print(
            "4. Con ffmpeg: tamaño, HDR con ajuste de tono, píxeles de la tele, vídeo girado, "
            "más allá del final, todas las pistas, archivo dañado y plazo"
        )

    print("Autoprueba finalizada correctamente.")
