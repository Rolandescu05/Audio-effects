"""Shared helpers."""

import numpy as np


def ms_to_samples(ms: float, sr: int) -> int:
    return max(1, int(round(ms * sr / 1000.0)))


def ensure_2d(signal: np.ndarray) -> np.ndarray:
    """Returns the signal shaped (samples, channels), even if it is mono."""
    signal = np.asarray(signal, dtype=np.float64)
    if signal.ndim == 1:
        signal = signal[:, np.newaxis]
    return signal


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0


def prevent_clipping(signal: np.ndarray, peak: float = 0.99) -> np.ndarray:
    """Scales the signal down so its peak is `peak` if it would exceed [-1, 1]."""
    max_abs = float(np.max(np.abs(signal))) if signal.size else 0.0
    if max_abs > peak:
        return signal * (peak / max_abs)
    return signal
