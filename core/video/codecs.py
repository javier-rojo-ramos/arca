"""Los nombres de los formatos de los vídeos: contenedor, códec del vídeo y códec del audio.

Este módulo NO depende de Qt ni de la base de datos: son listas, para que las usen tanto la
interfaz (el inspector) como las colecciones inteligentes y la barra de filtros ('core/' no
importa de la interfaz), como los formatos de las canciones ('core/audio/codecs.py').

Las claves son los nombres de ffprobe, como los guarda 'core/metadata/video/technical.py'
('video_details.container' y 'video_codec'; 'video_tracks.codec' de las pistas de audio). El
nombre es el que ve el usuario: en la sección «Vídeo» del inspector (y el códec, también en
«Metadatos», vista «EXIF», de los vídeos de Imagen) y en los campos del grupo «Vídeo» de
los filtros (VID 3.3). El orden de cada lista es el de sus opciones en los filtros. Los
formatos de los subtítulos y los canales no se filtran: siguen en
'ui_helpers/inspector/video_values.py'.

Uso:
    container_name("matroska")      # 'Matroska (MKV)'; uno que no está, en mayúsculas
    video_codec_name("hevc")        # 'HEVC (H.265)'; uno que no está, tal cual
    audio_codec_name("truehd", "Dolby TrueHD + Dolby Atmos")   # 'TrueHD Atmos'
    CONTAINER_NAMES, VIDEO_CODEC_NAMES, AUDIO_CODEC_NAMES       # las listas

1.0.0 Primera versión (09/12/2026; VID 3.3a): los nombres, antes en
      'ui_helpers/inspector/formatting.py' (el códec del vídeo) y en
      'ui_helpers/inspector/video_values.py' (el contenedor y el códec del audio).

Prueba rápida (desde la raíz del proyecto):
    python -m core.video.codecs
"""

__version__ = "1.0.0"
__all__ = [
    "AUDIO_CODEC_NAMES",
    "CONTAINER_NAMES",
    "VIDEO_CODEC_NAMES",
    "audio_codec_name",
    "container_name",
    "video_codec_name",
]

# Contenedores: 'video_details.container' -> el nombre que se enseña
CONTAINER_NAMES: dict[str, str] = {
    "matroska": "Matroska (MKV)",
    "webm": "WebM",
    "mp4": "MP4",
    "mov": "QuickTime (MOV)",
    "avi": "AVI",
    "mpegts": "MPEG-TS",
    "mpeg": "MPEG-PS",
    "asf": "ASF (WMV)",
    "flv": "Flash (FLV)",
    "ogg": "Ogg",
}

# Códecs del vídeo: 'video_details.video_codec' (desde VID 1.1) -> el nombre conocido
VIDEO_CODEC_NAMES: dict[str, str] = {
    "h264": "H.264",
    "hevc": "HEVC (H.265)",
    "av1": "AV1",
    "vp9": "VP9",
    "vp8": "VP8",
    "mpeg4": "MPEG-4 Visual",
    "mpeg2video": "MPEG-2",
    "mpeg1video": "MPEG-1",
    "vc1": "VC-1",
    "wmv3": "WMV 9",
    "prores": "ProRes",
    "mjpeg": "Motion JPEG",
    "dvvideo": "DV",
}

# Códecs de las pistas de audio: 'video_tracks.codec' -> el nombre (sin la variante, que
# añade 'audio_codec_name')
AUDIO_CODEC_NAMES: dict[str, str] = {
    "ac3": "AC-3",
    "eac3": "E-AC-3",
    "truehd": "TrueHD",
    "dts": "DTS",
    "aac": "AAC",
    "mp3": "MP3",
    "mp2": "MP2",
    "flac": "FLAC",
    "opus": "Opus",
    "vorbis": "Vorbis",
    "alac": "ALAC",
    "wmav2": "WMA",
    "wmapro": "WMA Pro",
}


def container_name(container: str | None) -> str:
    """'matroska' -> 'Matroska (MKV)'; uno que no está en la lista, en mayúsculas."""
    if not container or not container.strip():
        return ""
    key = container.strip().lower()
    return CONTAINER_NAMES.get(key, key.upper())


def video_codec_name(codec: str | None) -> str:
    """El nombre conocido del códec del vídeo ('hevc' -> 'HEVC (H.265)'); si no se conoce,
    tal cual."""
    if not codec:
        return ""
    return VIDEO_CODEC_NAMES.get(codec.strip().lower(), codec.strip())


def audio_codec_name(codec: str | None, profile: str | None = None) -> str:
    """El códec de una pista de audio, con su variante si dice algo: 'AC-3', 'AAC LC',
    'HE-AAC', 'TrueHD Atmos', 'DTS-HD MA'; un PCM, 'PCM'; uno que no está, en mayúsculas."""
    if not codec or not codec.strip():
        return ""
    key = codec.strip().lower()
    name = "PCM" if key.startswith("pcm_") else AUDIO_CODEC_NAMES.get(key, key.upper())
    variant = (profile or "").strip()
    if not variant:
        return name
    if "atmos" in variant.lower():
        return f"{name} Atmos"
    if key == "dts":
        return variant  # ffprobe da el nombre entero: «DTS-HD MA», «DTS-ES»
    if key == "aac":
        return "AAC LC" if variant.upper() == "LC" else variant  # «HE-AAC», «HE-AACv2»
    return name


if __name__ == "__main__":
    # Autoprueba. Ejecutar desde la raíz del proyecto:  python -m core.video.codecs

    # --- El contenedor
    assert container_name("matroska") == "Matroska (MKV)"
    assert container_name("mov") == "QuickTime (MOV)"
    assert container_name("nut") == "NUT" and container_name(None) == ""

    # --- El códec del vídeo (uno que no está, tal cual: así se veía en «Metadatos»)
    assert video_codec_name("hevc") == "HEVC (H.265)" and video_codec_name("xyz") == "xyz"
    assert video_codec_name("mpeg4") == "MPEG-4 Visual" and video_codec_name(" AV1 ") == "AV1"
    assert video_codec_name(None) == "" and video_codec_name("") == ""

    # --- El códec del audio, con su variante
    assert audio_codec_name("ac3") == "AC-3" and audio_codec_name("eac3") == "E-AC-3"
    assert audio_codec_name("aac", "LC") == "AAC LC"
    assert audio_codec_name("aac", "HE-AAC") == "HE-AAC"
    assert audio_codec_name("truehd", "Dolby TrueHD + Dolby Atmos") == "TrueHD Atmos"
    assert audio_codec_name("eac3", "Dolby Digital Plus + Dolby Atmos") == "E-AC-3 Atmos"
    assert audio_codec_name("dts", "DTS-HD MA") == "DTS-HD MA" and audio_codec_name("dts") == "DTS"
    assert audio_codec_name("pcm_s16le") == "PCM" and audio_codec_name("pcm_mulaw") == "PCM"
    assert audio_codec_name("ac3", "algo") == "AC-3" and audio_codec_name("xyz") == "XYZ"
    assert audio_codec_name(None) == "" and audio_codec_name("  ") == ""

    # --- Las listas: las claves, en minúsculas (como las guarda 'technical.py')
    for names in (CONTAINER_NAMES, VIDEO_CODEC_NAMES, AUDIO_CODEC_NAMES):
        assert all(key == key.lower() and key.strip() == key for key in names)
        assert all(name.strip() for name in names.values())
    print("Autoprueba finalizada correctamente.")
