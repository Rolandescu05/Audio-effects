import numpy as np

from dsp import allpass, feedback_comb
from effects.base import Effect, Param
from utils import ms_to_samples, rms

COMB_DELAYS_MS = [29.7, 37.1, 41.1, 43.7]
ALLPASS_STAGES = [(5.0, 0.7), (1.7, 0.7)]  # (delay ms, gain)


class Reverb(Effect):
    """Schroeder reverb: 4 parallel combs + 2 series all-pass filters.

        x ──┬─ comb 29.7 ms ─┐
            ├─ comb 37.1 ms ─┤
            ├─ comb 41.1 ms ─┼─(avg)─ all-pass 5 ms ─ all-pass 1.7 ms ── wet
            └─ comb 43.7 ms ─┘

    Comb gain from RT60:  g = 10^(-3·D / (RT60·sr))
    """

    name = "Reverb"
    params = [
        Param("rt60", "Reverb time (s)", 0.2, 5.0, 1.5, 0.1),
        Param("room_size", "Room size", 0.5, 2.0, 1.0, 0.1),
        Param("mix", "Dry / Wet", 0.0, 1.0, 0.35, 0.05),
    ]

    def tail_samples(self, sr):
        return int(self.values["rt60"] * sr)

    def process_channel(self, x, sr):
        rt60 = self.values["rt60"]
        room_size = self.values["room_size"]

        wet = np.zeros_like(x)
        for delay_ms in COMB_DELAYS_MS:
            delay = ms_to_samples(delay_ms * room_size, sr)
            gain = 10 ** (-3 * delay / (rt60 * sr))
            wet += feedback_comb(x, delay, gain)
        wet /= len(COMB_DELAYS_MS)

        for delay_ms, gain in ALLPASS_STAGES:
            wet = allpass(wet, ms_to_samples(delay_ms, sr), gain)

        # Match the dry level so Dry/Wet changes the balance, not the volume.
        wet_rms = rms(wet)
        if wet_rms > 0:
            wet *= rms(x) / wet_rms
        return wet
