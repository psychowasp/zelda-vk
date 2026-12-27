from __future__ import annotations

import skia

from .ink import Form, Shape, Tone, box, cel, line, oval, poly

STEEL: Tone = (0xFFFFFFFF, 0xFFDCE6EE, 0xFFA3B3C3, 0xFF4A5868)
WOOD: Tone = (0xFFC38F5C, 0xFF9B6B40, 0xFF6F4827, 0xFF3D2412)
GOLD: Tone = (0xFFFFEBAE, 0xFFF5C257, 0xFFCE8C2C, 0xFF7A4A13)
CLOTH: Tone = (0xFFF57074, 0xFFDB454C, 0xFFA92D39, 0xFF5E1420)

Part = Shape | Form


def _blade(path: skia.Path, half: float) -> Shape:
    # Ground to a ridge down its middle: light on the left of it, dark on
    # the right.
    return Shape(path, cel(STEEL[0], STEEL[2], (-half, 0.0), (half, 0.0), 0.5),
                 line(1.0, STEEL[3]))


def _part(path: skia.Path, tone: Tone) -> Form:
    return Form(path, tone, 0.7, 1.1, 1.0)


def _sword() -> list[Part]:
    return [
        _blade(poly([(-3.8, -6), (-3.8, -37), (0, -44), (3.8, -37),
                     (3.8, -6)]), 3.8),
        # The grip is as long as the hand that closes around it: the
        # guard is over the hand, the pommel under it.
        _part(box(-2.2, -4.5, 4.4, 9, 2), CLOTH),
        _part(box(-9, -7.8, 18, 4.4, 2.2), GOLD),
        _part(oval(0, 5.0, 2.7, 2.7), GOLD),
    ]


def _lance() -> list[Part]:
    return [
        _part(box(-1.8, -50, 3.6, 72, 1.8), WOOD),
        _blade(poly([(0, -64), (5.5, -52), (0, -45), (-5.5, -52)]), 5.5),
        _part(poly([(-3.5, -44), (3.5, -44), (2, -37), (0, -40), (-2, -37)]),
              CLOTH),
    ]


def _axe() -> list[Part]:
    blade = skia.Path()
    for side in (-1, 1):
        blade.moveTo(side * 1.5, -33)
        blade.quadTo(side * 9, -38, side * 19, -40)
        blade.quadTo(side * 24, -28, side * 19, -16)
        blade.quadTo(side * 9, -19, side * 1.5, -22)
        blade.close()
    return [
        _part(box(-2.1, -34, 4.2, 44, 2), WOOD),
        Form(blade, STEEL, 1.0, 2.4, 1.0),
        _part(box(-3.2, -35, 6.4, 15, 2), GOLD),
    ]


def _rapier() -> list[Part]:
    guard = skia.Path()
    guard.moveTo(-8, -10)
    guard.quadTo(-9, -3, 0, -3.4)
    guard.quadTo(9, -3, 8, -10)
    guard.quadTo(0, -6.5, -8, -10)
    guard.close()
    return [
        _blade(poly([(-1.8, -7), (-1.2, -40), (0, -46), (1.2, -40),
                     (1.8, -7)]), 1.8),
        _part(box(-1.8, -5, 3.6, 12, 1.8), WOOD),
        _part(guard, GOLD),
        _part(oval(0, 7.4, 2.4, 2.4), GOLD),
    ]


def _sai() -> list[Part]:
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
        Form(prongs, STEEL, 0.7, 1.2, 1.0),
        _blade(poly([(-2, -6), (-1.4, -29), (0, -35), (1.4, -29), (2, -6)]),
               2.0),
        _part(box(-2.2, -6, 4.4, 11, 2), CLOTH),
        _part(oval(0, 6.2, 2.6, 2.6), GOLD),
    ]


class WeaponArt:
    # One weapon, its grip at (0, 0) and its point up. `reach` is how far
    # it goes from the grip; `thrust` says it is pushed, not swung.
    __slots__ = ("name", "parts", "reach", "thrust")

    def __init__(self, name: str) -> None:
        self.name: str = name
        self.parts: list[Part] = _MAKERS[name]()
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
