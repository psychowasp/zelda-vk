from __future__ import annotations

from typing import TYPE_CHECKING

import skia

from .ink import Form, Tone, blob, box, flat, star, union

if TYPE_CHECKING:
    from .weapons import WeaponArt

# What the slots of the screen show: each drawn in a square SPAN wide, its
# middle at (0, 0).
SPAN: float = 100.0

EMBER: Tone = (0xFFFF9A62, 0xFFF0552E, 0xFFC2301F, 0xFF6E1512)
BLAZE: Tone = (0xFFFFD27A, 0xFFFFA63A, 0xFFF07A1E, 0xFFB04A10)
GLOW: Tone = (0xFFFFFFE6, 0xFFFFF0A0, 0xFFFFD45A, 0xFFE0A030)
HERB: Tone = (0xFFB6F09A, 0xFF74D46E, 0xFF3FA858, 0xFF1E6238)

# A flame, from its tip round to its foot and back.
FLAME = [(2, -44), (15, -20), (27, 4), (24, 27), (8, 40), (-10, 40),
         (-25, 26), (-27, 3), (-17, -10), (-12, -24), (-3, -20)]


class Icon:
    def draw(self, canvas: skia.Canvas) -> None:
        pass


class WeaponIcon(Icon):
    # A weapon, leant over, as large as the square lets it be.
    __slots__ = ("weapon", )

    def __init__(self, weapon: WeaponArt) -> None:
        self.weapon: WeaponArt = weapon

    def draw(self, canvas: skia.Canvas) -> None:
        weapon = self.weapon
        # From its pommel to its point.
        long = weapon.reach + 9.0
        scale = 112.0 / long
        canvas.save()
        canvas.rotate(42.0)
        canvas.scale(scale, scale)
        canvas.translate(0.0, long / 2.0 - 9.0)
        weapon.draw(canvas)
        canvas.restore()


class FlameIcon(Icon):
    __slots__ = ("parts", )

    def __init__(self) -> None:
        self.parts: list[Form] = [
            Form(_scaled(FLAME, 1.0, 0.0), EMBER, 2.0, 4.0, 2.0),
            Form(_scaled(FLAME, 0.68, 12.0), BLAZE, 1.4, 2.6, 1.2),
            Form(_scaled(FLAME, 0.38, 24.0), GLOW, 0.8, 1.4, 0.8),
        ]

    def draw(self, canvas: skia.Canvas) -> None:
        for part in self.parts:
            part.draw(canvas)


class HealIcon(Icon):
    # A cross of green, and the lights of what it mends.
    __slots__ = ("cross", "lights", "white")

    def __init__(self) -> None:
        self.cross: Form = Form(
            union(box(-12, -34, 24, 68, 8), box(-34, -12, 68, 24, 8)), HERB,
            2.4, 4.4, 2.0)
        lights = skia.Path()
        for x, y, size in ((30, -30, 11.0), (-31, 27, 8.0), (33, 30, 6.0)):
            lights.addPath(star(4, size, size * 0.34), x, y)
        self.lights: skia.Path = lights
        self.white: skia.Paint = flat(0xFFF4FFF0)

    def draw(self, canvas: skia.Canvas) -> None:
        self.cross.draw(canvas)
        canvas.drawPath(self.lights, self.white)


def _scaled(points: list[tuple[int, int]], scale: float,
            down: float) -> skia.Path:
    # The shape smaller, and lower by `down`: the flames of a fire stand
    # one within the other, on the same foot.
    return blob([(x * scale, y * scale + down) for x, y in points], (0, ))


SPELLS: dict[str, type[Icon]] = {"flame": FlameIcon, "heal": HealIcon}
