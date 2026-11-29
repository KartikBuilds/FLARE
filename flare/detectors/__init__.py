"""FLARE's custom Slither detectors, one module per pattern in research/patterns.md."""

from flare.detectors.absorbing_state import AbsorbingState
from flare.detectors.delegatecall import DelegatecallOnlyExit
from flare.detectors.loop_dos import WithdrawLoopDos
from flare.detectors.stipend import FixedStipendPayout

ALL: list = [FixedStipendPayout, WithdrawLoopDos, DelegatecallOnlyExit, AbsorbingState]
