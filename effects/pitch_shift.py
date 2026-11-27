from fractions import Fraction

from scipy.signal import resample_poly

from effects.base import Effect, Param


class PitchShift(Effect):
    """Pitch shift by resampling: r = 2^(s/12), N samples -> N/r samples.

    Like a tape played faster or slower: duration changes with pitch.
    """

    name = "Pitch shift"
    params = [
        Param("semitones", "Semitones", -12, 12, 0, 1),
    ]

    def process_channel(self, x, sr):
        semitones = self.values["semitones"]
        if semitones == 0:
            return x
        ratio = 2 ** (semitones / 12)
        fraction = Fraction(1 / ratio).limit_denominator(200)
        return resample_poly(x, fraction.numerator, fraction.denominator)
