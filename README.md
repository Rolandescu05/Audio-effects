# Audio Effects: Pitch shift, Delay, Echo, Reverb, Pan

A Python desktop app (Tkinter) that applies audio effects to a file or a
microphone recording and exports the result.

## Install and run

```bash
pip install -r requirements.txt
python main.py
```

On Linux, install Tkinter and PortAudio separately
(`sudo apt install python3-tk libportaudio2`).

Tests: `python -m tests.test_effects`

## Usage

1. **Source**: load a file (WAV, FLAC, OGG, MP3, or the audio track of an MP4) or record from the microphone.
2. **Effects**: turn effects on and adjust them, or pick a preset (Chipmunk, Deep voice, Alien).
   Active effects run in series: Pitch shift → Delay → Echo → Reverb → Pan.
3. **Playback & export**: compare original and processed audio, then export as WAV, MP3, MP4 (audio only), FLAC or OGG.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | entry point |
| `gui.py`, `theme.py` | user interface and dark theme |
| `audio_io.py` | file I/O (`soundfile`; MP4 via ffmpeg from `imageio-ffmpeg`) |
| `recorder.py` | microphone recording and playback (`sounddevice`) |
| `dsp.py` | delay-line filters: FIR delay, feedback comb, all-pass |
| `effects/` | the effects and their shared base class |
| `presets.py` | effect presets |
| `chain.py` | runs effects in series and prevents clipping |
| `tests/test_effects.py` | impulse responses, spectra, stability, speed |
| `samples/test_sound.wav` | test sound |

## Equations

D = delay in samples (time_ms · sr / 1000).

| Effect | Difference equation | Transfer function |
|---|---|---|
| Delay | y[n] = x[n] + g·x[n−D] | 1 + g·z^−D |
| Echo | y[n] = x[n] + g·y[n−D] | 1 / (1 − g·z^−D), stable for \|g\| < 1 |
| All-pass | y[n] = −g·x[n] + x[n−D] + g·y[n−D] | (−g + z^−D) / (1 − g·z^−D) |

- **Reverb (Schroeder)**: 4 parallel combs (29.7 / 37.1 / 41.1 / 43.7 ms) followed by
  2 all-pass filters (5 ms, 1.7 ms). Comb gain: g = 10^(−3·D / (RT60·sr)).
- **Pitch shift**: r = 2^(s/12); the signal is resampled to N/r samples.
- **Pan**: mono uses constant power (L = x·cos θ, R = x·sin θ, θ = (p/100 + 1)·π/4);
  stereo uses balance.

Filters in z^−D are computed with a polyphase reshape (D columns, first-order
filter per column), which gives the same result as `lfilter` in O(N).
