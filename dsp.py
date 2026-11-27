"""Delay-line filters used by all effects.

    Simple delay (FIR):   y[n] = x[n] + g·x[n-D]            H(z) = 1 + g·z^-D
    Feedback comb (IIR):  y[n] = x[n] + g·y[n-D]            H(z) = 1 / (1 - g·z^-D)
    All-pass (IIR):       y[n] = -g·x[n] + x[n-D] + g·y[n-D] H(z) = (-g + z^-D) / (1 - g·z^-D)

All of them have the form H(z^D). Instead of passing lfilter long coefficient
arrays full of zeros, the signal is reshaped into D columns (polyphase
decomposition) and the first-order filter runs on each column: same result, O(N).
"""

import numpy as np
from scipy.signal import lfilter


def filter_z_delay(b, a, x: np.ndarray, delay: int) -> np.ndarray:
    """Applies H(z^D), where H(z) = B(z)/A(z)."""
    delay = max(1, int(delay))
    n = len(x)
    n_rows = -(-n // delay)  # ceiling division

    # Column p holds x[p], x[p+D], x[p+2D], ...
    padded = np.zeros(n_rows * delay, dtype=np.float64)
    padded[:n] = x
    phases = padded.reshape(n_rows, delay)

    y = lfilter(b, a, phases, axis=0)
    return y.reshape(-1)[:n]


def simple_delay(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    """y[n] = x[n] + g·x[n-D]"""
    return filter_z_delay([1.0, gain], [1.0], x, delay)


def feedback_comb(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    """y[n] = x[n] + g·y[n-D]"""
    return filter_z_delay([1.0], [1.0, -gain], x, delay)


def allpass(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    """y[n] = -g·x[n] + x[n-D] + g·y[n-D]"""
    return filter_z_delay([-gain, 1.0], [1.0, -gain], x, delay)
