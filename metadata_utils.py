from io import BytesIO
from pathlib import Path
from mutagen import File as MutagenFile
from kivy.core.image import Image as CoreImage


def get_track_details(path):
    try:
        audio = MutagenFile(str(path), easy=True)
        tags = audio.tags if audio and audio.tags else {}

        def read_tag(name, fallback):
            value = tags.get(name)
            if isinstance(value, list):
                value = value[0] if value else None
            return str(value) if value else fallback

        return (
            read_tag("title", path.stem),
            read_tag("artist", "Unknown artist"),
            read_tag("album", "Unknown album"),
        )
    except Exception:
        return path.stem, "Unknown artist", "Unknown album"


def get_track_date(path):
    try:
        audio = MutagenFile(str(path), easy=True)
        tags = audio.tags if audio and audio.tags else {}

        value = tags.get("date") or tags.get("originaldate") or tags.get("year")
        if isinstance(value, list):
            value = value[0] if value else None

        return str(value) if value else ""
    except Exception:
        return ""


def get_audio_format_details(path):
    try:
        audio = MutagenFile(str(path))
        if audio is None or not hasattr(audio, "info") or audio.info is None:
            ext = Path(path).suffix.upper().lstrip(".")
            return f"Audio • {ext}"

        info = audio.info
        suffix = Path(path).suffix.lower().lstrip(".")
        sample_rate = getattr(info, "sample_rate", None)
        bitrate = getattr(info, "bitrate", None)
        bits_per_sample = getattr(info, "bits_per_sample", None)
        channels = getattr(info, "channels", None)

        details = []

        if suffix in {"flac", "wav", "alac", "aiff"}:
            is_hires = (
                (sample_rate and sample_rate >= 88200)
                or (bits_per_sample and bits_per_sample >= 24)
            )
            if is_hires:
                details.append("Hi-Res Lossless")
            else:
                details.append("Lossless")
            details.append(suffix.upper())
        elif suffix in {"mp3", "m4a", "aac", "ogg"}:
            if bitrate and bitrate >= 320000:
                details.append("HQ Audio")
            details.append(suffix.upper())
        else:
            details.append(suffix.upper())

        if bits_per_sample:
            details.append(f"{bits_per_sample}-bit")

        if sample_rate:
            khz = sample_rate / 1000
            if khz == int(khz):
                details.append(f"{int(khz)} kHz")
            else:
                details.append(f"{khz:.1f} kHz")

        if bitrate and suffix not in {"flac"}:
            kbps = int(bitrate / 1000)
            details.append(f"{kbps} kbps")

        if channels:
            if channels == 1:
                details.append("Mono")
            elif channels == 2:
                details.append("Stereo")
            else:
                details.append(f"{channels} Ch")

        return " • ".join(details)
    except Exception:
        ext = Path(path).suffix.upper().lstrip(".")
        return f"Audio • {ext}"


def load_cover_texture(path):
    try:
        audio = MutagenFile(str(path))
        if audio is None:
            return None

        if hasattr(audio, "pictures"):
            pictures = audio.pictures
        elif audio.tags and hasattr(audio.tags, "getall"):
            pictures = audio.tags.getall("APIC")
        else:
            pictures = []

        if not pictures:
            return None

        picture = next(
            (item for item in pictures if getattr(item, "type", None) == 3),
            pictures[0],
        )

        extension = "png" if "png" in picture.mime.lower() else "jpg"
        return CoreImage(BytesIO(picture.data), ext=extension).texture
    except Exception:
        return None
