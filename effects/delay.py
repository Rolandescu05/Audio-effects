from dsp import simple_delay
from effects.base import Effect, Param
from utils import ms_to_samples


class Delay(Effect):
    """Single repeat: y[n] = x[n] + g·x[n-D]  (FIR)"""

    name = "Delay"
    params = [
        Param("time_ms", "Delay time (ms)", 10, 1000, 300, 10),
        Param("gain", "Repeat level", 0.0, 1.0, 0.6, 0.05),
    ]

    def tail_samples(self, sr):
        return ms_to_samples(self.values["time_ms"], sr)

    def process_channel(self, x, sr):
        delay = ms_to_samples(self.values["time_ms"], sr)
        return simple_delay(x, delay, self.values["gain"])
