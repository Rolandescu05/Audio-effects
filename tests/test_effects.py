"""Run from the project folder:  python -m tests.test_effects"""

import time

import numpy as np
from scipy.signal import lfilter

from chain import apply_chain
from dsp import allpass, feedback_comb, simple_delay
from effects import ALL_EFFECTS, Delay, Echo, Pan, PitchShift, Reverb

SR = 44100


def impulse(n=20):
    x = np.zeros(n)
    x[0] = 1.0
    return x


def test_polyphase_equals_direct_lfilter():
    rng = np.random.default_rng(0)
    x = rng.standard_normal(5000)
    d, g = 37, 0.6
    long_a = np.zeros(d + 1); long_a[0] = 1; long_a[d] = -g
    long_b = np.zeros(d + 1); long_b[0] = -g; long_b[d] = 1
    fir_b = np.zeros(d + 1); fir_b[0] = 1; fir_b[d] = g

    assert np.allclose(simple_delay(x, d, g), lfilter(fir_b, [1.0], x))
    assert np.allclose(feedback_comb(x, d, g), lfilter([1.0], long_a, x))
    assert np.allclose(allpass(x, d, g), lfilter(long_b, long_a, x))


def test_delay_impulse_response():
    y = simple_delay(impulse(), 5, 0.5)
    expected = np.zeros(20); expected[0] = 1; expected[5] = 0.5
    assert np.allclose(y, expected)


def test_echo_impulse_response():
    y = feedback_comb(impulse(), 5, 0.5)
    expected = np.zeros(20); expected[[0, 5, 10, 15]] = [1, 0.5, 0.25, 0.125]
    assert np.allclose(y, expected)


def test_allpass_preserves_energy():
    y = allpass(impulse(20000), 50, 0.7)
    assert abs(np.sum(y ** 2) - 1.0) < 1e-6


def test_effects_add_tail_and_keep_channels():
    stereo = np.random.default_rng(1).standard_normal((SR, 2)) * 0.1
    for effect in (Delay(), Echo(), Reverb()):
        out = effect.process(stereo, SR)
        assert out.shape == (SR + effect.tail_samples(SR), 2), effect.name
        assert np.all(np.isfinite(out)), effect.name


def test_reverb_tail_decays():
    x = np.zeros((SR // 10, 1)); x[0] = 1.0
    out = Reverb(rt60=1.0, mix=1.0).process(x, SR)[:, 0]
    early = np.max(np.abs(out[: SR // 10]))
    late = np.max(np.abs(out[-SR // 20:]))
    assert late < early * 0.01


def dominant_frequency(x, sr=SR):
    spectrum = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return np.fft.rfftfreq(len(x), 1 / sr)[np.argmax(spectrum)]


def test_pitch_shift_octave_up_and_down():
    t = np.arange(SR) / SR
    tone = 0.5 * np.sin(2 * np.pi * 440 * t)[:, None]
    up = PitchShift(semitones=12).process(tone, SR)[:, 0]
    down = PitchShift(semitones=-12).process(tone, SR)[:, 0]
    assert abs(len(up) - SR / 2) <= 2 and abs(len(down) - SR * 2) <= 2
    assert abs(dominant_frequency(up) - 880) < 3
    assert abs(dominant_frequency(down) - 220) < 3
    assert PitchShift(semitones=0).process(tone, SR).shape == tone.shape


def test_pan_constant_power_and_balance():
    mono = np.random.default_rng(3).uniform(-1, 1, (1000, 1))
    power = np.sum(mono ** 2)
    for p in (-100, -40, 0, 70, 100):
        out = Pan(pan=p).process(mono, SR)
        assert out.shape == (1000, 2)
        assert np.isclose(np.sum(out ** 2), power)
    left_only = Pan(pan=-100).process(mono, SR)
    assert np.allclose(left_only[:, 1], 0) and np.allclose(left_only[:, 0], mono[:, 0])

    stereo = np.random.default_rng(4).uniform(-1, 1, (1000, 2))
    assert np.allclose(Pan(pan=0).process(stereo, SR), stereo)
    half_right = Pan(pan=50).process(stereo, SR)
    assert np.allclose(half_right[:, 1], stereo[:, 1])
    assert np.allclose(half_right[:, 0], 0.5 * stereo[:, 0])


def test_presets_reference_existing_effects_and_params():
    from presets import PRESETS
    by_name = {cls.name: cls for cls in ALL_EFFECTS}
    for preset in PRESETS.values():
        for effect_name, values in preset.items():
            keys = {p.key for p in by_name[effect_name].params}
            assert set(values) <= keys, (effect_name, values)


def test_chain_no_clipping_and_speed():
    loud = np.random.default_rng(2).uniform(-1, 1, (30 * SR, 2))
    start = time.perf_counter()
    out = apply_chain(loud, SR, [PitchShift(semitones=-5), Delay(), Echo(), Reverb(), Pan(pan=30)])
    elapsed = time.perf_counter() - start
    assert np.max(np.abs(out)) <= 0.99 + 1e-6
    print(f"   full chain on 30 s stereo: {elapsed:.2f} s")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"OK  {name}")
    print("All tests passed.")
