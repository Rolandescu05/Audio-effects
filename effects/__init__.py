from effects.base import Effect, Param
from effects.delay import Delay
from effects.echo import Echo
from effects.pan import Pan
from effects.pitch_shift import PitchShift
from effects.reverb import Reverb

# Order in which the effects are applied.
ALL_EFFECTS = [PitchShift, Delay, Echo, Reverb, Pan]
