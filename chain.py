"""Applies several effects in series."""

import numpy as np

from utils import ensure_2d, prevent_clipping


def apply_chain(signal: np.ndarray, sr: int, effects: list) -> np.ndarray:
    out = ensure_2d(signal)
    for effect in effects:
        out = effect.process(out, sr)
    return prevent_clipping(out).astype(np.float32)
