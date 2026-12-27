from __future__ import annotations

from typing import TYPE_CHECKING

from .kiventx.skia import Rig

if TYPE_CHECKING:
    import skia

    from .art.hero import HeroArt
    from .art.monsters import MonsterArt


class HeroRig(Rig):
    # The hero as the game has him now: drawn again when `pose()` is given
    # another one, and not otherwise.

    def __init__(self, art: HeroArt, x: float, y: float) -> None:
        super().__init__(art.SPAN, x, y)
        self.art: HeroArt = art
        self.facing: str = "down"
        self.stride: int = 0
        self.strike: int = -1
        self.weapon: int = 0
        self.flash: bool = False

    def pose(self, facing: str, stride: float, strike: float, weapon: int,
             flash: bool) -> None:
        # In steps the eye does not see: standing still, or holding a
        # weapon out, is one pose and one drawing.
        stride_step = round(stride * 24.0)
        strike_step = round(strike * 40.0) if strike >= 0.0 else -1
        if (facing != self.facing or stride_step != self.stride
                or strike_step != self.strike or weapon != self.weapon
                or flash != self.flash):
            self.facing = facing
            self.stride = stride_step
            self.strike = strike_step
            self.weapon = weapon
            self.flash = flash
            self.redraw()

    def paint(self, canvas: skia.Canvas) -> None:
        self.art.draw(
            canvas, self.facing, self.stride / 24.0,
            self.strike / 40.0 if self.strike >= 0 else -1.0, self.weapon,
            self.flash)


class MonsterRig(Rig):
    # A monster as the game has it now. The art is its kind's, shared by
    # all of the kind.

    def __init__(self, art: MonsterArt, x: float, y: float) -> None:
        super().__init__(art.SPAN, x, y)
        self.art: MonsterArt = art
        self.state: int = 0
        self.phase: int = 0
        self.flash: bool = False

    def pose(self, state: int, phase: float, flash: bool) -> None:
        phase_step = int(phase * 20.0)
        if (state != self.state or phase_step != self.phase
                or flash != self.flash):
            self.state = state
            self.phase = phase_step
            self.flash = flash
            self.redraw()

    def paint(self, canvas: skia.Canvas) -> None:
        self.art.draw(canvas, self.state, self.phase / 20.0, self.flash)
