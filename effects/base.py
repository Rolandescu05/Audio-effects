"""Base class for all audio effects."""

from dataclasses import dataclass

import numpy as np

from utils import ensure_2d


@dataclass
class Param:
    key: str
    label: str
    minimum: float
    maximum: float
    default: float
    resolution: float


class Effect:
    """Subclasses define `name`, `params`, `process_channel()` and optionally `tail_samples()`.

    The base class handles multiple channels, the tail (echoes ringing out
    after the input ends) and the dry/wet mix.
    """

    name = "Effect"
    params: list[Param] = []

    def __init__(self, **values):
        self.values = {p.key: p.default for p in self.params}
        self.values.update(values)

    def set(self, key: str, value: float) -> None:
        self.values[key] = float(value)

    def tail_samples(self, sr: int) -> int:
        return 0

    def process_channel(self, x: np.ndarray, sr: int) -> np.ndarray:
        raise NotImplementedError

    def process(self, signal: np.ndarray, sr: int) -> np.ndarray:
        signal = ensure_2d(signal)
        n_channels = signal.shape[1]

        tail = np.zeros((self.tail_samples(sr), n_channels))
        dry = np.vstack([signal, tail])
        wet = np.column_stack(
            [self.process_channel(dry[:, ch], sr) for ch in range(n_channels)]
        )

        if "mix" in self.values:
            mix = self.values["mix"]
            return (1.0 - mix) * dry + mix * wet
        return wet
