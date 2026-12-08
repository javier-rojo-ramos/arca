"""Extractor de metadatos de VÍDEO: ExifTool y, para los datos técnicos, ffprobe.

Une las piezas propias de los vídeos (como 'core/metadata/image/extractor.py'):
    fields.py     la lista de campos de ExifTool (qué etiqueta va a qué columna)  <- aquí se añaden
    rules.py      las reglas especiales (fecha, tamaño con rotación, GPS)
    technical.py  los datos técnicos, de ffprobe (contenedor, códec, HDR, tasas y las pistas)
    este módulo   el extractor, que se registra en 'core/metadata/registry.py'

Todo lo de ExifTool (lotes, sidecars, aislar archivos problemáticos) lo hace 'ExifToolExtractor'.
ExifTool lee la cabecera de MOV, MP4, M4V, MTS/M2TS, AVI, MKV, WMV... sin recorrer el
vídeo entero, así que es rápido aunque el archivo sea grande.

Datos técnicos (VID 1.1): tras ExifTool, ffprobe lee cada vídeo leído, uno a uno (una llamada;
dos en los vídeos PQ, por HDR10+): unas centésimas de segundo cada uno. Van a 'video_details' y
las pistas, a 'video_tracks' ('child_rows': las de cada archivo se sustituyen enteras). Una
fuente por dato: si no está ffprobe, o no entiende un archivo, los datos técnicos quedan vacíos
(«No disponible») y lo dice el registro; lo de ExifTool se guarda igual. El trabajo se puede
cancelar entre un vídeo y otro: los que no se llegan a leer se leen la próxima vez.

Datos del usuario (valoración, marca, color): los vídeos no los llevan dentro; viven en
el archivo de carpeta '.arca.json' (ver core/userdata/), así que 'user_fields' queda vacío.

1.1.0 Los datos técnicos, con ffprobe ('technical.py'), y las pistas en 'video_tracks' (VID 1.1).

Prueba rápida (con un ExifTool y un ffprobe simulados; con ffmpeg, también con un vídeo real):
    python -m core.metadata.video.extractor
"""

__version__ = "1.1.0"
__all__ = ["VideoExtractor"]

# Librerías estándar
import threading
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, ClassVar

# Librerías de terceros
from loguru import logger

# Módulos del proyecto
from core.catalog.media_types import MediaType
from core.metadata.base import ExtractionResult
from core.metadata.exiftool_extractor import ExifToolExtractor
from core.metadata.exiftool_runner import ExifToolRunner
from core.metadata.field_spec import FieldSpec
from core.metadata.video.fields import VIDEO_FIELDS, VIDEO_FIELDS_VERSION
from core.metadata.video.rules import apply_video_rules
from core.metadata.video.technical import (
    TRACKS_TABLE,
    TechnicalData,
    empty_technical,
    needs_frame_data,
    read_technical,
)
from core.video.ffmpeg_runner import FFmpegError, FFmpegNotFoundError, FFmpegRunner


class VideoExtractor(ExifToolExtractor):
    """Lee los metadatos de los vídeos con ExifTool y sus datos técnicos con ffprobe."""

    media_type: ClassVar[MediaType] = MediaType.VIDEO
    version: ClassVar[int] = VIDEO_FIELDS_VERSION
    details_table: ClassVar[str | None] = "video_details"
    child_tables: ClassVar[tuple[str, ...]] = (TRACKS_TABLE,)
    fields: ClassVar[tuple[FieldSpec, ...]] = VIDEO_FIELDS

    def __init__(self, runner: ExifToolRunner, ffmpeg: FFmpegRunner | None = None) -> None:
        """Crea el extractor.

        Args:
            runner: Lector de ExifTool ya configurado.
            ffmpeg: Lanzador de ffprobe, para los datos técnicos. Si no se indica, se busca la
                primera vez que hace falta (sin él, quedan vacíos).
        """
        super().__init__(runner)
        self._ffmpeg = ffmpeg
        self._ffmpeg_searched = ffmpeg is not None

    def extract_batch(
        self, paths: Sequence[Path], cancel_event: threading.Event | None = None
    ) -> list[ExtractionResult | Exception | None]:
        """Lee el lote con ExifTool y añade a cada vídeo leído sus datos técnicos (ffprobe).

        Ver 'MetadataExtractor.extract_batch'. Los que fallan con ExifTool siguen con su error.
        """
        results = super().extract_batch(paths, cancel_event)
        outputs: list[ExtractionResult | Exception | None] = []
        for path, result in zip(paths, results, strict=True):
            if not isinstance(result, ExtractionResult):
                outputs.append(result)
            elif cancel_event is not None and cancel_event.is_set():
                outputs.append(None)  # sin sus datos técnicos: se lee entero la próxima vez
            else:
                technical = self._read_technical(path)
                outputs.append(
                    replace(
                        result,
                        details={**result.details, **technical.details},
                        child_rows={TRACKS_TABLE: technical.tracks},
                    )
                )
        return outputs

    def _read_technical(self, path: Path) -> TechnicalData:
        """Los datos técnicos de un vídeo (vacíos si no hay ffprobe o no lo entiende)."""
        ffmpeg = self._ffmpeg_runner()
        if ffmpeg is None:
            return empty_technical()
        try:
            probe = ffmpeg.probe_streams(path)
        except FFmpegError as error:
            logger.warning(f"Datos técnicos vacíos: ffprobe no pudo leer {path} ({error})")
            return empty_technical()
        frame_side_data: list[dict[str, Any]] = []
        if needs_frame_data(probe):
            try:
                frame_side_data = ffmpeg.first_frame_side_data(path)
            except FFmpegError as error:
                # Sin el primer fotograma solo se pierde la marca HDR10+: lo demás vale
                logger.warning(f"ffprobe no pudo leer el primer fotograma de {path} ({error})")
        return read_technical(probe, frame_side_data)

    def _ffmpeg_runner(self) -> FFmpegRunner | None:
        """El lanzador de ffprobe; la primera vez, se busca (si no está, lo dice el registro)."""
        if not self._ffmpeg_searched:
            self._ffmpeg_searched = True
            try:
                self._ffmpeg = FFmpegRunner()
            except FFmpegNotFoundError as error:
                logger.warning(f"Los datos técnicos de los vídeos quedan vacíos. {error}")
        return self._ffmpeg

    def apply_rules(
        self,
        tags: Mapping[str, Any],
        common: dict[str, Any],
        details: dict[str, Any],
        path: Path,
    ) -> None:
        """Reglas especiales de vídeo (ver 'rules.py')."""
        apply_video_rules(tags, common, details, path)


if __name__ == "__main__":
    # Autoprueba con un ExifTool SIMULADO que devuelve las etiquetas de un vídeo de iPhone y un
    # ffprobe simulado (con la firma de 'FFmpegRunner'); con ffmpeg, también con un vídeo real.
    # Ejecutar desde la raíz del proyecto:  python -m core.metadata.video.extractor
    import json
    import os
    import subprocess
    import sys
    import tempfile

    FAKE_EXIFTOOL = r'''
import json, os, sys
args = sys.argv[1:]
if "-ver" in args:
    print("13.59"); sys.exit(0)
files = open(args[args.index("-@") + 1], encoding="utf-8").read().splitlines()
tags = json.load(open(os.environ["FAKE_TAGS"], encoding="utf-8"))
out = [{"SourceFile": f, **tags} for f in files]
sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
'''
    IPHONE_TAGS = {
        "Keys:CreationDate": "2024:06:01 12:00:00+02:00",
        "Keys:Make": "Apple",
        "Keys:Model": "iPhone 15 Pro",
        "QuickTime:Duration": 12.5,
        "Composite:ImageSize": "1920 1080",
        "Composite:Rotation": 90,
        "Composite:GPSLatitude": 43.3,
        "Composite:GPSLongitude": -3.2,
    }
    # Lo que diría ffprobe del mismo vídeo: MOV, HEVC de 10 bits en HLG y su audio
    IPHONE_PROBE = {
        "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "bit_rate": "15000000",
                   "tags": {"major_brand": "qt  "}},
        "streams": [
            {"codec_type": "video", "codec_name": "hevc", "pix_fmt": "yuv420p10le",
             "avg_frame_rate": "30/1", "color_transfer": "arib-std-b67", "bit_rate": "14800000"},
            {"codec_type": "audio", "codec_name": "aac", "profile": "LC", "channels": 2,
             "sample_rate": "44100", "bit_rate": "160000", "tags": {"language": "und"},
             "disposition": {"default": 1}},
        ],
    }  # fmt: skip

    class FakeFFmpeg(FFmpegRunner):
        """ffprobe simulado, con la firma de 'FFmpegRunner': responde con 'IPHONE_PROBE' y
        falla con los archivos que se llaman «rota»."""

        def __init__(self, cancel: threading.Event | None = None) -> None:
            # Sin buscar los programas (no se lanzan): solo se apunta qué se pregunta
            self.probed: list[str] = []
            self._cancel = cancel

        def probe_streams(self, path: Path) -> dict[str, Any]:
            self.probed.append(path.name)
            if self._cancel is not None:
                self._cancel.set()  # como si se pulsara «Cancelar» mientras lee este
            if path.stem == "rota":
                raise FFmpegError("ffprobe: Invalid data found when processing input")
            return IPHONE_PROBE

        def first_frame_side_data(self, path: Path) -> list[dict[str, Any]]:
            raise AssertionError("un vídeo HLG no necesita su primer fotograma")

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        fake = base / "fake_exiftool.py"
        fake.write_text(FAKE_EXIFTOOL, encoding="utf-8")
        (base / "tags.json").write_text(json.dumps(IPHONE_TAGS), encoding="utf-8")
        os.environ["FAKE_TAGS"] = str(base / "tags.json")
        exiftool = ExifToolRunner(command=[sys.executable, str(fake)])
        fake_ffmpeg = FakeFFmpeg()
        extractor = VideoExtractor(exiftool, fake_ffmpeg)

        clips = [base / "IMG_0001.MOV", base / "IMG_0002.MOV", base / "rota.MOV"]
        for clip in clips:
            clip.write_bytes(b"x")

        # 1. Lo de ExifTool y, de ffprobe, los datos técnicos y las pistas
        results = extractor.extract_batch(clips)
        assert all(isinstance(result, ExtractionResult) for result in results), results
        result = results[0]
        assert result.common["content_created_at"] == "2024-06-01 12:00:00"
        assert (result.common["width"], result.common["height"]) == (1080, 1920)
        assert result.details["camera_model"] == "iPhone 15 Pro"
        assert result.common["has_xmp_sidecar"] == 0 and result.user_data == {}
        assert extractor.media_type == MediaType.VIDEO and extractor.details_table == "video_details"
        assert extractor.child_tables == ("video_tracks",)
        assert {key: result.details[key] for key in ("container", "video_codec", "frame_rate",
                                                     "bit_depth", "hdr", "video_bitrate")} == {
            "container": "mov", "video_codec": "hevc", "frame_rate": 30.0, "bit_depth": 10,
            "hdr": "HLG", "video_bitrate": 14800000,
        }  # fmt: skip
        [track] = result.child_rows["video_tracks"]
        assert (track["kind"], track["codec"], track["language"], track["channels"]) == (
            "audio", "aac", None, 2,
        )  # fmt: skip
        assert fake_ffmpeg.probed == ["IMG_0001.MOV", "IMG_0002.MOV", "rota.MOV"]
        # ffprobe no entiende uno: sus datos técnicos, vacíos y sin pistas; lo de ExifTool, igual
        broken = results[2]
        assert broken.details["video_codec"] is None and broken.details["container"] is None
        assert broken.child_rows == {"video_tracks": []}
        assert broken.details["camera_model"] == "iPhone 15 Pro"
        print("1. ExifTool y ffprobe juntos; si ffprobe no lo entiende, sin datos técnicos")

        # 2. «Cancelar» mientras lee el primero: el segundo queda sin leer (se lee después)
        cancel = threading.Event()
        results = VideoExtractor(exiftool, FakeFFmpeg(cancel)).extract_batch(clips[:2], cancel)
        assert isinstance(results[0], ExtractionResult) and results[1] is None, results
        print("2. Cancelar entre un vídeo y otro: el que queda, sin leer")

        # 3. Sin ffprobe: se busca una sola vez y los datos técnicos quedan vacíos; lo de
        #    ExifTool se guarda igual. Se sustituye la clase en este módulo, con la misma
        #    llamada que hace el extractor (sin argumentos)
        searches: list[int] = []

        def missing_ffmpeg() -> FFmpegRunner:
            searches.append(1)
            raise FFmpegNotFoundError("No se encontró ffmpeg (prueba)")

        real_class = globals()["FFmpegRunner"]
        globals()["FFmpegRunner"] = missing_ffmpeg
        try:
            without = VideoExtractor(exiftool)
            without.extract_batch(clips[:1])
            results = without.extract_batch(clips[:1])
        finally:
            globals()["FFmpegRunner"] = real_class
        assert searches == [1], searches
        assert results[0].details["video_codec"] is None
        assert results[0].child_rows == {"video_tracks": []}
        assert results[0].details["camera_model"] == "iPhone 15 Pro"
        print("3. Sin ffprobe: datos técnicos vacíos; lo demás, igual")

        # 4. Con ffmpeg de verdad (si está): un MKV con audio en español y un subtítulo forzado
        try:
            real_ffmpeg = FFmpegRunner()
        except FFmpegNotFoundError:
            print("4. (Sin ffmpeg: no se prueba con un vídeo real. Cópialo en 'tools/ffmpeg'.)")
        else:
            subtitles = base / "subs.srt"
            subtitles.write_text("1\n00:00:00,000 --> 00:00:01,000\nHola\n", encoding="utf-8")
            movie = base / "Película (2020).mkv"
            subprocess.run(  # comando fijo, sin shell
                [str(real_ffmpeg.ffmpeg), "-v", "error", "-y",
                 "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=10",
                 "-f", "lavfi", "-i", "sine=duration=1", "-i", str(subtitles), "-t", "1",
                 "-map", "0:v", "-map", "1:a", "-map", "2:s",
                 "-c:v", "mpeg4", "-c:a", "aac", "-c:s", "srt",
                 "-metadata:s:a:0", "language=spa", "-metadata:s:s:0", "language=spa",
                 "-metadata:s:s:0", "title=Forzados", "-disposition:s:0", "forced",
                 str(movie)],
                check=True, capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )  # fmt: skip
            [result] = VideoExtractor(exiftool, real_ffmpeg).extract_batch([movie])
            assert isinstance(result, ExtractionResult), result
            assert (result.details["container"], result.details["video_codec"]) == (
                "matroska", "mpeg4",
            ), result.details  # fmt: skip
            assert result.details["frame_rate"] == 10.0 and result.details["hdr"] is None
            tracks = [(t["kind"], t["position"], t["language"], t["codec"], t["is_forced"],
                       t["title"]) for t in result.child_rows["video_tracks"]]  # fmt: skip
            assert tracks == [
                ("audio", 1, "es", "aac", 0, None),
                ("subtitle", 1, "es", "subrip", 1, "Forzados"),
            ], tracks
            print("4. Con ffmpeg: un MKV real, con su audio y su subtítulo forzado")
    print("Autoprueba finalizada correctamente.")
