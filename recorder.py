"""Microphone recording and playback (sounddevice)."""

import numpy as np

try:
    import sounddevice as sd
    _IMPORT_ERROR = None
except Exception as exc:  # library or PortAudio missing
    sd = None
    _IMPORT_ERROR = exc

RECORD_SAMPLE_RATE = 44100


def is_available() -> bool:
    return sd is not None


def unavailable_reason() -> str:
    return f"sounddevice is not available: {_IMPORT_ERROR}"


def start_recording(duration_s: float, sr: int = RECORD_SAMPLE_RATE) -> np.ndarray:
    """Starts a mono recording and returns immediately; call finish_recording() before using it."""
    frames = int(duration_s * sr)
    return sd.rec(frames, samplerate=sr, channels=1, dtype="float32")


def finish_recording() -> None:
    sd.wait()


def play(signal: np.ndarray, sr: int) -> None:
    sd.stop()
    sd.play(signal, sr)


def stop() -> None:
    if sd is not None:
        sd.stop()
