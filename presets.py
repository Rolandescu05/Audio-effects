"""Presets: {effect name: {param: value}}. Effects not listed are turned off."""

PRESETS = {
    "Chipmunk": {
        "Pitch shift": {"semitones": 10},
    },
    "Deep voice": {
        "Pitch shift": {"semitones": -7},
        "Reverb": {"rt60": 0.8, "room_size": 0.7, "mix": 0.15},
    },
    "Alien": {
        "Pitch shift": {"semitones": 4},
        "Echo": {"time_ms": 120, "feedback": 0.4},
        "Reverb": {"rt60": 2.0, "room_size": 1.5, "mix": 0.3},
    },
}
