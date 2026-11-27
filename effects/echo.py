import math

from dsp import feedback_comb
from effects.base import Effect, Param
from utils import ms_to_samples


class Echo(Effect):
    """Decaying repeats: y[n] = x[n] + g·y[n-D]  (IIR comb, stable for |g| < 1)"""

    name = "Echo"
    params = [
        Param("time_ms", "Delay time (ms)", 50, 1000, 350, 10),
        Param("feedback", "Feedback", 0.0, 0.9, 0.5, 0.05),
    ]

    def tail_samples(self, sr):
        g = self.values["feedback"]
        if g <= 0:
            return 0
        delay = ms_to_samples(self.values["time_ms"], sr)
        repeats = math.ceil(math.log(1e-3) / math.log(g))  # until g^k < -60 dB
        return min(repeats * delay, 15 * sr)

    def process_channel(self, x, sr):
        delay = ms_to_samples(self.values["time_ms"], sr)
        return feedback_comb(x, delay, self.values["feedback"])
