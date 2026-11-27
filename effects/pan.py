import numpy as np

from effects.base import Effect, Param
from utils import ensure_2d


class Pan(Effect):
    """Left/right position, p in [-100, 100]. Output is always stereo.

    Mono:   constant power, θ = (p/100 + 1)·π/4,  L = x·cos θ,  R = x·sin θ
    Stereo: balance, the far channel is attenuated linearly.
    """

    name = "Pan"
    params = [
        Param("pan", "Pan (left −100 · right +100)", -100, 100, 0, 5),
    ]

    def process(self, signal, sr):
        signal = ensure_2d(signal)
        p = self.values["pan"] / 100.0

        if signal.shape[1] == 1:
            theta = (p + 1.0) * np.pi / 4
            x = signal[:, 0]
            return np.column_stack([x * np.cos(theta), x * np.sin(theta)])

        left, right = signal[:, 0], signal[:, 1]
        return np.column_stack([left * min(1.0, 1.0 - p), right * min(1.0, 1.0 + p)])
