from __future__ import annotations

import skia

from .ink import Shape, box, cel, flat, line, oval, poly

STEEL: tuple[int, int] = (0xFFEAF1F5, 0xFFA7B6C3)
WOOD: tuple[int, int] = (0xFFA87445, 0xFF75502D)
GOLD: tuple[int, int] = (0xFFF6C660, 0xFFCB8B2E)
CLOTH: tuple[int, int] = (0xFFE2474B, 0xFFB12E3A)


def _split(tones: tuple[int, int], half: float) -> skia.Paint:
    # Light on the left of the middle line, dark on the right.
    return cel(tones[0], tones[1], (-half, 0.0), (half, 0.0), 0.5)


def _sword(edge: skia.Paint) -> list[Shape]:
    return [
        Shape(poly([(-4, -8), (-4, -37), (0, -44), (4, -37), (4, -8)]),
              _split(STEEL, 4), edge),
        Shape(box(-2.4, -7, 4.8, 10, 2), _split(CLOTH, 2.4), edge),
        Shape(box(-9, -10, 18, 4.4, 2), _split(GOLD, 9), edge),
        Shape(oval(0, 4.5, 3, 3), _split(GOLD, 3), edge),
    ]


def _lance(edge: skia.Paint) -> list[Shape]:
    return [
        Shape(box(-1.9, -50, 3.8, 58, 1.8), _split(WOOD, 1.9), edge),
        Shape(poly([(0, -64), (5.5, -52), (0, -45), (-5.5, -52)]),
              _split(STEEL, 5.5), edge),
        Shape(poly([(-3.5, -44), (3.5, -44), (2, -37), (0, -40), (-2, -37)]),
              _split(CLOTH, 3.5), edge),
    ]


def _axe(edge: skia.Paint) -> list[Shape]:
    blade = skia.Path()
    for side in (-1, 1):
        blade.moveTo(side * 1.5, -33)
        blade.quadTo(side * 9, -38, side * 19, -40)
        blade.quadTo(side * 24, -28, side * 19, -16)
        blade.quadTo(side * 9, -19, side * 1.5, -22)
        blade.close()
    return [
        Shape(box(-2.2, -34, 4.4, 42, 2), _split(WOOD, 2.2), edge),
        Shape(blade, _split(STEEL, 19), edge),
        Shape(box(-3.2, -35, 6.4, 15, 2), _split(GOLD, 3.2), edge),
    ]


def _rapier(edge: skia.Paint) -> list[Shape]:
    guard = skia.Path()
    guard.moveTo(-8, -9)
    guard.quadTo(-9, 2, 0, 3)
    guard.quadTo(9, 2, 8, -9)
    guard.quadTo(0, -5, -8, -9)
    guard.close()
    return [
        Shape(poly([(-1.8, -7), (-1.2, -40), (0, -46), (1.2, -40), (1.8, -7)]),
              _split(STEEL, 1.8), edge),
        Shape(guard, _split(GOLD, 8), edge),
        Shape(box(-1.8, -3, 3.6, 10, 1.8), _split(WOOD, 1.8), edge),
    ]


def _sai(edge: skia.Paint) -> list[Shape]:
    prongs = skia.Path()
    for side in (-1, 1):
        prongs.moveTo(side * 1.5, -6)
        prongs.lineTo(side * 9.5, -8)
        prongs.lineTo(side * 8.5, -24)
        prongs.lineTo(side * 5.8, -21)
        prongs.lineTo(side * 6.2, -11)
        prongs.lineTo(side * 1.5, -10)
        prongs.close()
    return [
        Shape(prongs, _split(STEEL, 9.5), edge),
        Shape(poly([(-2, -6), (-1.4, -29), (0, -35), (1.4, -29), (2, -6)]),
              _split(STEEL, 2), edge),
        Shape(box(-2.2, -7, 4.4, 12, 2), _split(CLOTH, 2.2), edge),
        Shape(oval(0, 6, 2.6, 2.6), _split(GOLD, 2.6), edge),
    ]


class WeaponArt:
    # One weapon, its grip at (0, 0) and its point up. `reach` is how far
    # it goes from the grip; `thrust` says it is pushed, not swung.
    __slots__ = ("name", "parts", "reach", "thrust")

    def __init__(self, name: str) -> None:
        edge = line(1.8)
        self.name: str = name
        self.parts: list[Shape] = _MAKERS[name](edge)
        self.reach: float = _REACH[name]
        self.thrust: bool = name in _THRUST

    def draw(self, canvas: skia.Canvas) -> None:
        for part in self.parts:
            part.draw(canvas)


_MAKERS = {
    "sword": _sword, "lance": _lance, "axe": _axe, "rapier": _rapier,
    "sai": _sai,
}
_REACH: dict[str, float] = {
    "sword": 44.0, "lance": 64.0, "axe": 40.0, "rapier": 46.0, "sai": 35.0}
_THRUST: frozenset[str] = frozenset(("lance", "rapier", "sai"))
