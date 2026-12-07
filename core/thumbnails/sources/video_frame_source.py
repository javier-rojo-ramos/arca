"""Origen de miniaturas de los vídeos: un fotograma, sacado con ffmpeg.

Este módulo NO depende de Qt. Sirve para todos los vídeos (extensions = None): los
personales de Imagen y las películas y series de Vídeo, mientras su obra no tenga cartel
(el cartel llegará en VID 4.2, como un origen anterior a este; docs/MOD_VIDEO.md §8).

Qué fotograma (decidido con el autor; docs/MOD_VIDEO.md §8):
    - El del 25 % de la duración ('FRAME_POSITION'): pasados los negros, la entradilla y
      los títulos de crédito del principio, y lejos del final. Medido con 53 episodios de
      series del autor: al 10 % salían los créditos en 12 (van tras la entradilla, hacia
      el minuto 5); al 20 %, en 1; al 25 %, en ninguno. Las escenas oscuras no dependen
      del punto. Sin duración conocida, el primero.
    - Si en ese punto no sale ninguno (la duración del archivo engaña), el primero.
    - Un vídeo HDR (PQ o HLG: los 4K y los del iPhone; también películas de 1080p) se pasa
      a SDR con el ajuste de tono; sin él, saldría apagado y gris. Si el ajuste falla (un
      ffmpeg sin 'libzimg'), se saca sin él: mejor gris que sin miniatura.
    - Girado, con píxeles cuadrados y reducido al tamaño mayor que se va a generar:
      'core/video/ffmpeg_runner.py'.
Después se trata como una foto: 'generator.py' hace la escalera de siempre (cuatro
tamaños, sin ampliar nunca).

    - Sin ffmpeg: 'UnsupportedSourceError', con cómo instalarlo (como los HEIC sin
      pillow-heif). Al instalarlo, «Regenerar miniaturas con error» los arregla.
    - Vídeo dañado, sin pista de vídeo o sin ningún fotograma: 'ThumbnailError'.

1.1.0 El fotograma, al 25 % de la duración (antes, el 10 %), 07/12/2026. La autoprueba,
      con 'FRAME_POSITION' (vale para cualquier punto).
1.0.0 Primera versión (07/12/2026; docs/MOD_VIDEO.md, paso VID 4.1).

Prueba rápida (desde la raíz del proyecto; crea vídeos de prueba con ffmpeg en una carpeta
temporal; sin ffmpeg, solo prueba lo que no lo necesita):
    python -m core.thumbnails.sources.video_frame_source
"""

__version__ = "1.1.0"
__all__ = ["FRAME_POSITION", "VideoFrameSource"]

# Librerías estándar
import io
from collections.abc import Sequence
from pathlib import Path
from typing import ClassVar

# Librerías de terceros
from loguru import logger
from PIL import Image

# Módulos del proyecto
from core.catalog.media_types import MediaType
from core.thumbnails.sources.base import (
    LoadedImage,
    ThumbnailError,
    ThumbnailRequest,
    ThumbnailSource,
    UnsupportedSourceError,
)
from core.video.ffmpeg_runner import FFmpegError, FFmpegNotFoundError, FFmpegRunner, VideoProbe

# En qué punto del vídeo se saca el fotograma (fracción de la duración; ver la cabecera).
# Al cambiarlo, las miniaturas que ya hay se quedan: «Regenerar miniaturas» de los vídeos.
FRAME_POSITION = 0.25

# Lo que se añade al nombre del origen ('thumbnail_source') si se aplicó el ajuste de tono
_TONE_MAPPED = ":hdr"


class VideoFrameSource(ThumbnailSource):
    """Un fotograma del vídeo, sacado con ffmpeg (ver el docstring del archivo)."""

    name: ClassVar[str] = "video_frame"
    media_type: ClassVar[MediaType] = MediaType.VIDEO
    extensions: ClassVar[frozenset[str] | None] = None  # cualquier vídeo

    def __init__(
        self, runner: FFmpegRunner | None = None, *, search_dirs: Sequence[Path] | None = None
    ) -> None:
        """Crea el origen.

        Args:
            runner: Lanzador de ffmpeg ya preparado. Si no se indica, se buscan ffmpeg y
                ffprobe; si no están, el origen queda sin usar ('is_available' da False y
                cada vídeo, el aviso de cómo instalarlo).
            search_dirs: Dónde buscarlos si no se da 'runner' (por defecto, donde siempre:
                'tools/ffmpeg'...; ver 'core/video/ffmpeg_runner.py').
        """
        self._missing = ""
        if runner is None:
            try:
                runner = FFmpegRunner(search_dirs=search_dirs)
            except FFmpegNotFoundError as error:
                self._missing = str(error)
        self._runner = runner

    def is_available(self) -> bool:
        """True si ffmpeg y ffprobe están."""
        return self._runner is not None

    def load(self, request: ThumbnailRequest, target_side: int) -> LoadedImage:
        """El fotograma del vídeo, ya derecho (ver 'ThumbnailSource.load')."""
        if not request.path.is_file():
            raise FileNotFoundError(str(request.path))
        if self._runner is None:
            raise UnsupportedSourceError(self._missing)

        try:
            probe = self._runner.probe(request.path)
        except FFmpegError as error:
            raise ThumbnailError(f"No se pudo leer el vídeo ({error})") from error
        if probe is None:
            raise ThumbnailError("El archivo no tiene ninguna pista de vídeo")

        seconds = probe.duration * FRAME_POSITION if probe.duration else 0.0
        data, tone_mapped = self._frame(request.path, seconds, target_side, probe)
        if data is None and seconds > 0:  # la duración engaña: el primer fotograma
            data, tone_mapped = self._frame(request.path, 0.0, target_side, probe)
        if data is None:
            raise ThumbnailError("No se pudo sacar ningún fotograma del vídeo")

        try:
            image = Image.open(io.BytesIO(data))
            image.load()
        except (OSError, ValueError) as error:
            raise ThumbnailError(f"ffmpeg devolvió una imagen ilegible ({error})") from error
        return LoadedImage(
            image=image,
            source_name=self.name + (_TONE_MAPPED if tone_mapped else ""),
            original_size=probe.display_size,
        )

    def _frame(
        self, path: Path, seconds: float, target_side: int, probe: VideoProbe
    ) -> tuple[bytes | None, bool]:
        """(el fotograma o None, si lleva el ajuste de tono). ThumbnailError si ffmpeg falla."""
        assert self._runner is not None  # comprobado en 'load'
        if probe.is_hdr:
            try:
                data = self._runner.extract_frame(
                    path, seconds, max_side=target_side, tone_map=True
                )
                return data, True
            except FFmpegError as error:
                # Un ffmpeg sin 'libzimg', p. ej.: mejor el fotograma gris que ninguno
                logger.warning(f"{path.name}: sin ajuste de tono del HDR ({error})")
        try:
            return self._runner.extract_frame(path, seconds, max_side=target_side), False
        except FFmpegError as error:
            raise ThumbnailError(f"No se pudo sacar un fotograma del vídeo ({error})") from error


if __name__ == "__main__":
    # Autoprueba. Sin ffmpeg: el aviso de cómo instalarlo y un lanzador simulado (con la
    # misma firma que el de verdad) para el fotograma sin duración, el HDR que falla y el
    # que no sale en su punto. Con ffmpeg: vídeos de prueba creados en una carpeta temporal.
    # Ejecutar desde la raíz del proyecto:  python -m core.thumbnails.sources.video_frame_source
    import subprocess
    import tempfile
    from typing import Any

    from core.video.ffmpeg_runner import _CREATE_NO_WINDOW

    def ppm(size: tuple[int, int]) -> bytes:
        """Una imagen PPM (como la que da ffmpeg) del tamaño pedido."""
        buffer = io.BytesIO()
        Image.new("RGB", size, (200, 30, 30)).save(buffer, format="PPM")
        return buffer.getvalue()

    class FakeRunner(FFmpegRunner):
        """Lanzador simulado: dice lo que le manden y apunta lo que se le pide."""

        def __init__(self, probe: VideoProbe | None, *, hdr_fails: bool = False,
                     empty_after: float | None = None) -> None:  # fmt: skip
            self._probe = probe
            self._hdr_fails = hdr_fails
            self._empty_after = empty_after
            self.calls: list[tuple[float, bool]] = []

        def probe(self, path: Path) -> VideoProbe | None:
            return self._probe

        def extract_frame(
            self, path: Path, seconds: float, *, max_side: int, tone_map: bool = False
        ) -> bytes | None:
            self.calls.append((seconds, tone_map))
            if tone_map and self._hdr_fails:
                raise FFmpegError("ffmpeg: No such filter: 'zscale'")
            if self._empty_after is not None and seconds > self._empty_after:
                return None
            return ppm((64, 36))

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        video = folder / "clip.mp4"
        video.write_bytes(b"x")  # al simulado le basta con que exista
        request = ThumbnailRequest(1, MediaType.VIDEO, video)

        def probe_of(duration: float | None, transfer: str | None = None) -> VideoProbe:
            return VideoProbe("hevc", 64, 36, duration, 1.0, 0, transfer)

        # ---- 1. Sin ffmpeg: no es culpa del archivo; el aviso dice cómo instalarlo ----
        missing = VideoFrameSource(search_dirs=[folder / "no_existe"])
        if missing.is_available():  # FFMPEG_DIR, o el del PATH en macOS y Linux
            print("1. (Hay un ffmpeg fuera de 'tools/ffmpeg': no se prueba su falta.)")
        else:
            try:
                missing.load(request, 2560)
                raise AssertionError("sin ffmpeg debería fallar")
            except UnsupportedSourceError as error:
                assert "tools/ffmpeg" in str(error)
            try:
                missing.load(ThumbnailRequest(2, MediaType.VIDEO, folder / "no.mp4"), 2560)
                raise AssertionError("un archivo que no existe debería dar FileNotFoundError")
            except FileNotFoundError:
                pass
            print("1. Sin ffmpeg: 'UnsupportedSourceError' con cómo instalarlo")

        # ---- 2. Qué fotograma ----
        at = 120.0 * FRAME_POSITION  # el punto de un vídeo de 2 minutos
        fake = FakeRunner(probe_of(120.0))
        loaded = VideoFrameSource(fake).load(request, 2560)
        assert fake.calls == [(at, False)] and loaded.image.size == (64, 36)
        assert (loaded.source_name, loaded.original_size) == ("video_frame", (64, 36))
        fake = FakeRunner(probe_of(None))
        VideoFrameSource(fake).load(request, 2560)
        assert fake.calls == [(0.0, False)]  # sin duración, el primero
        fake = FakeRunner(probe_of(120.0), empty_after=5.0)
        VideoFrameSource(fake).load(request, 2560)
        assert fake.calls == [(at, False), (0.0, False)]  # en su punto no hay: el primero
        fake = FakeRunner(probe_of(120.0, "smpte2084"))
        assert VideoFrameSource(fake).load(request, 2560).source_name == "video_frame:hdr"
        assert fake.calls == [(at, True)]
        fake = FakeRunner(probe_of(120.0, "arib-std-b67"), hdr_fails=True)
        assert VideoFrameSource(fake).load(request, 2560).source_name == "video_frame"
        assert fake.calls == [(at, True), (at, False)]  # sin ajuste, mejor que nada
        for broken in (FakeRunner(None), FakeRunner(probe_of(10.0), empty_after=-1.0)):
            try:
                VideoFrameSource(broken).load(request, 2560)
                raise AssertionError("debería fallar")
            except UnsupportedSourceError as error:
                raise AssertionError("no es falta de ffmpeg") from error
            except ThumbnailError as error:
                assert "pista de vídeo" in str(error) or "ningún fotograma" in str(error)
        print(
            f"2. El {FRAME_POSITION * 100:.0f} %; sin duración o sin fotograma ahí, el primero; "
            "HDR con ajuste de tono"
        )

    # ---- 3. Con ffmpeg de verdad ----
    try:
        runner = FFmpegRunner()
    except FFmpegNotFoundError:
        runner = None
        print("3. (Sin ffmpeg: no se prueban vídeos de verdad. Cópialo en 'tools/ffmpeg'.)")
    if runner is not None:
        from core.thumbnails.cache import ThumbnailCache
        from core.thumbnails.generator import generate_thumbnails
        from core.thumbnails.registry import SourceRegistry
        from core.thumbnails.sizes import ThumbnailSize

        def make(target: Path, *options: str, size: str = "640x360") -> Path:
            """Crea un vídeo de prueba de 4 s con la imagen de prueba de ffmpeg."""
            subprocess.run(  # comando fijo, sin shell
                [str(runner.ffmpeg), "-v", "error", "-y", "-f", "lavfi",
                 "-i", f"testsrc2=size={size}:rate=10", "-t", "4", *options, str(target)],
                check=True, capture_output=True, creationflags=_CREATE_NO_WINDOW,
            )  # fmt: skip
            return target

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            normal = make(folder / "normal.mp4", "-c:v", "mpeg4")
            hdr = make(
                folder / "hdr.mkv",
                "-vf", "format=yuv420p10le,setparams=color_trc=smpte2084:"
                "color_primaries=bt2020:colorspace=bt2020nc",
                "-c:v", "ffv1",
            )  # fmt: skip
            broken = folder / "rota.mp4"
            broken.write_bytes(b"esto no es un video" * 50)

            registry = SourceRegistry()
            registry.register(VideoFrameSource(runner))
            cache = ThumbnailCache(folder / "Catalogo")

            def generate(media_id: int, path: Path) -> Any:
                return generate_thumbnails(
                    ThumbnailRequest(media_id, MediaType.VIDEO, path), cache, registry
                )

            result = generate(1, normal)
            assert result.source_name == "video_frame" and result.source_size == (640, 360)
            sides = {thumb.size: max(thumb.width, thumb.height) for thumb in result.thumbnails}
            assert sides[ThumbnailSize.THUMBNAIL] == 160 and sides[ThumbnailSize.FULLSCREEN] == 640
            assert cache.path_for("video", 1, ThumbnailSize.MEDIUM).is_file()
            result = generate(2, hdr)
            assert result.source_name == "video_frame:hdr", result.source_name
            try:
                generate(3, broken)
                raise AssertionError("un vídeo dañado debería fallar")
            except UnsupportedSourceError as error:
                raise AssertionError("no es falta de ffmpeg") from error
            except ThumbnailError as error:
                assert str(error).startswith("No se pudo leer el vídeo"), error
        print("3. Con ffmpeg: los cuatro tamaños en la caché de vídeo, el HDR y un vídeo dañado")

    print("Autoprueba finalizada correctamente.")
