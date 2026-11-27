"""Audio file I/O.

WAV, FLAC, OGG and MP3 go through soundfile. MP4/M4A go through ffmpeg
(system ffmpeg, or the one bundled with imageio-ffmpeg): only the audio track
is read, and exported MP4 files are audio-only (AAC).
"""

import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

SOUNDFILE_EXTENSIONS = (".wav", ".flac", ".ogg", ".mp3")
FFMPEG_EXTENSIONS = (".mp4", ".m4a")
SUPPORTED_EXTENSIONS = SOUNDFILE_EXTENSIONS + FFMPEG_EXTENSIONS

MP3_SAMPLE_RATES = (8000, 11025, 12000, 16000, 22050, 24000, 32000, 44100, 48000)


def _extension(path: str) -> str:
    return os.path.splitext(path)[1].lower()


def _ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise RuntimeError(
            "MP4 files require ffmpeg.\n"
            "Install it with:  pip install imageio-ffmpeg"
        ) from None


def _run_ffmpeg(*args: str) -> None:
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # no console window
    result = subprocess.run(
        [_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args],
        capture_output=True, text=True, creationflags=flags,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{result.stderr.strip()[-500:]}")


def _temp_wav() -> str:
    handle, path = tempfile.mkstemp(suffix=".wav")
    os.close(handle)
    return path


def load_audio(path: str) -> tuple[np.ndarray, int]:
    """Returns (signal, sample_rate); signal is float, shaped (samples, channels)."""
    if _extension(path) in FFMPEG_EXTENSIONS:
        temp = _temp_wav()
        try:
            _run_ffmpeg("-i", path, "-vn", "-acodec", "pcm_s16le", temp)
            return sf.read(temp, dtype="float32", always_2d=True)
        finally:
            os.remove(temp)
    data, sr = sf.read(path, dtype="float32", always_2d=True)
    return data, sr


def save_audio(path: str, signal: np.ndarray, sr: int) -> str:
    """Format is picked from the extension (WAV by default). Returns the final path."""
    ext = _extension(path)
    if ext not in SUPPORTED_EXTENSIONS:
        path, ext = path + ".wav", ".wav"
    signal = np.clip(signal, -1.0, 1.0)

    if ext in (".wav", ".flac"):
        sf.write(path, signal, sr, subtype="PCM_16")
    elif ext == ".mp3":
        if sr not in MP3_SAMPLE_RATES:
            raise ValueError(f"MP3 does not support a {sr} Hz sample rate. Export as WAV, FLAC or MP4 instead.")
        sf.write(path, signal, sr, format="MP3", subtype="MPEG_LAYER_III")
    elif ext in FFMPEG_EXTENSIONS:
        temp = _temp_wav()
        try:
            sf.write(temp, signal, sr, subtype="PCM_16")
            _run_ffmpeg("-i", temp, "-c:a", "aac", "-b:a", "192k", path)
        finally:
            os.remove(temp)
    else:
        sf.write(path, signal, sr)
    return path


def describe(signal: np.ndarray, sr: int) -> str:
    n_samples, n_channels = signal.shape
    channels = "mono" if n_channels == 1 else ("stereo" if n_channels == 2 else f"{n_channels} channels")
    return f"{n_samples / sr:.2f} s  ·  {sr} Hz  ·  {channels}"
