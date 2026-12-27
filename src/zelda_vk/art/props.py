from __future__ import annotations

from math import cos, pi, sin

import skia

from .ink import (
    Form, Points, Shape, Tone, blob, both, box, curves, cut, flat, glow, line,
    moved, oval, poly, union)

LIME: Tone = (0xFFD3EC78, 0xFFA6D452, 0xFF76B040, 0xFF3D6E2A)
LEAF: Tone = (0xFFA6DC72, 0xFF74BE58, 0xFF4D9648, 0xFF2A5E32)
PINE: Tone = (0xFF78C478, 0xFF4A9F60, 0xFF317A54, 0xFF19493B)
BARK: Tone = (0xFFCB8E60, 0xFFA46640, 0xFF78452B, 0xFF44251A)
RUST: Tone = (0xFFF5A970, 0xFFE0824C, 0xFFB45D34, 0xFF6B2F1C)
HEART: Tone = (0xFFFFE2B6, 0xFFF8C48C, 0xFFE09C62, 0xFF8A5230)
SNOW: Tone = (0xFFFFFFFF, 0xFFF3F8FF, 0xFFC4D6F3, 0xFF7B94C4)
CLAY: Tone = (0xFFE6B98F, 0xFFC7936C, 0xFF9C6B50, 0xFF5E3C2E)
SLATE: Tone = (0xFF93B8D0, 0xFF6893B1, 0xFF486E8E, 0xFF2A4560)
SAND: Tone = (0xFFF9E0B2, 0xFFE8C188, 0xFFC69862, 0xFF805A36)
STONE: Tone = (0xFFB9C5AC, 0xFF909E89, 0xFF6A796C, 0xFF3E4A44)
MOSS: Tone = (0xFFAED672, 0xFF82B350, 0xFF5D8E3E, 0xFF3A6230)
PETAL: Tone = (0xFFFFFFFF, 0xFFFFF7EA, 0xFFE9D6C4, 0xFFA08672)
GOLD: Tone = (0xFFFFEBAE, 0xFFF8C652, 0xFFD69430, 0xFF8A5616)
DARK: int = 0xFF2A1D38
SHADOW: int = 0x66101828


def _puffs(x: float, y: float, radius_x: float, radius_y: float, count: int,
           depth: float = 0.1, turn: float = 0.0) -> skia.Path:
    # The outline of a mass of leaves: `count` rounded bumps around an
    # oval, which meet in sharp folds.
    points: list[tuple[float, float]] = []
    for index in range(count * 2):
        angle = turn + pi * index / count
        # No two bumps the same: each a little more or less than the last.
        wobble = 0.03 * sin(index * 2.4 + count)
        reach = 1.0 + depth + wobble if index % 2 == 0 else 1.0 - depth * 0.7
        points.append((x + radius_x * reach * cos(angle),
                       y + radius_y * reach * sin(angle)))
    return blob(points, range(1, count * 2, 2))


def _tier(top: float, bottom: float, half: float, tufts: int) -> skia.Path:
    # One bough of a fir, from its tip down to the tufts it ends in.
    tall = bottom - top
    points: list[tuple[float, float]] = [
        (0.0, top), (half * 0.52, top + tall * 0.52), (half, bottom - 3.0)]
    corners = [0, 2]
    for index in range(1, tufts * 2):
        x = half - 2.0 * half * index / (tufts * 2)
        if index % 2:
            points.append((x, bottom + 4.0))
        else:
            corners.append(len(points))
            points.append((x, bottom - 4.0))
    corners.append(len(points))
    points.append((-half, bottom - 3.0))
    points.append((-half * 0.52, top + tall * 0.52))
    return blob(points, corners)


class PropArt:
    # A kind of thing that stands on the map, drawn with (0, 0) on the
    # ground under the middle of it: `WIDTH` is how much of the ground it
    # is on, `SIZE` how far its picture goes to each side, up, and down.
    WIDTH: float = 128.0
    SIZE: tuple[float, float, float] = (76.0, 152.0, 14.0)

    def __init__(self) -> None:
        self.ground: skia.Paint = glow(SHADOW, 1.0)
        self.parts: list[Shape | Form] = []

    def draw(self, canvas: skia.Canvas) -> None:
        for part in self.parts:
            part.draw(canvas)

    def _shadow(self, canvas: skia.Canvas, width: float, height: float,
                y: float = -2.0) -> None:
        canvas.save()
        canvas.translate(0.0, y)
        canvas.scale(width, height)
        canvas.drawCircle(0.0, 0.0, 1.0, self.ground)
        canvas.restore()


def _trunk(tone: Tone, half: float, top: float, spread: float) -> Form:
    # A trunk that widens into roots on the ground.
    return Form(blob([
        (-half, top), (half, top), (half + 1.0, -16.0), (spread, -5.0),
        (spread * 0.55, -3.0), (spread * 0.3, -7.0), (0.0, -2.0),
        (-spread * 0.3, -7.0), (-spread * 0.55, -3.0), (-spread, -5.0),
        (-half - 1.0, -16.0)], (0, 1, 3, 6, 9)), tone, 2.0, 5.0, 1.6)


def _bark(tone: Tone, lines: tuple[Points, ...]) -> Shape:
    return Shape(curves(*lines), line(1.3, tone[2]))


class Tree(PropArt):
    # A tree with a round crown.

    def __init__(self, leaf: Tone = LIME, bark: Tone = BARK,
                 snow: float = 0.0) -> None:
        super().__init__()
        crown = _puffs(0.0, -86.0, 60.0, 50.0, 9, 0.09, 0.2)
        self.parts = [
            _trunk(bark, 12.0, -44.0, 30.0),
            _bark(bark, (((-5, -36), (-6, -22), (-10, -12)),
                         ((5, -36), (4, -20), (9, -10)))),
            Shape(both(crown, moved(crown, 0.0, 9.0)), flat(0)),
            Form(crown, leaf, 4.0, 15.0, 1.8),
        ]
        # Masses of leaves in it: the ones the light is on, and the ones
        # under them.
        for x, y, radius in ((-22, -104, 21), (16, -112, 17), (-34, -76, 15),
                             (4, -82, 19)):
            mass = _puffs(x, y, radius, radius * 0.8, 6, 0.12, x * 0.1)
            self.parts.append(Shape(
                cut(mass, moved(mass, 2.2, 3.2)), flat(leaf[0])))
            self.parts.append(Shape(
                cut(mass, moved(mass, -3.0, -4.5)), flat(leaf[2])))
        if snow:
            # It lies on the top of the crown, down to where that turns
            # under.
            cap = both(crown, moved(_puffs(0.0, -86.0, 66.0, 50.0, 7, 0.07),
                                    0.0, -100.0 * (1.0 - snow)))
            self.parts.append(Form(cap, SNOW, 3.0, 9.0, 1.6))
            for x, y, radius in ((-20, -100, 22), (20, -106, 18),
                                 (-2, -78, 20)):
                mass = _puffs(x, y, radius, radius * 0.8, 6, 0.12, x * 0.1)
                self.parts.append(Shape(
                    both(cap, cut(mass, moved(mass, -3.0, -4.5))),
                    flat(SNOW[2])))

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 62.0, 13.0)
        super().draw(canvas)


class Oak(PropArt):
    # A tree on spreading roots, its crown in three layers.

    def __init__(self) -> None:
        super().__init__()
        self.parts = [
            _trunk(BARK, 15.0, -52.0, 46.0),
            _bark(BARK, (((-7, -44), (-8, -26), (-18, -11)),
                         ((6, -44), (6, -24), (17, -9)),
                         ((0, -30), (-1, -14)))),
        ]
        for y, radius_x, radius_y, bumps in (
                (-72.0, 62.0, 30.0, 9), (-98.0, 50.0, 27.0, 8),
                (-121.0, 34.0, 22.0, 7)):
            layer = _puffs(0.0, y, radius_x, radius_y, bumps, 0.1, y * 0.05)
            self.parts.append(Form(layer, LEAF, 3.6, 11.0, 1.8))
            self.parts.append(Shape(
                cut(both(layer, moved(layer, 0.0, -radius_y * 0.9)),
                    moved(layer, 3.0, -radius_y * 0.9 + 4.0)), flat(LEAF[0])))

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 64.0, 13.0)
        super().draw(canvas)


class Fir(PropArt):
    # A fir, its boughs one over the other. `snow` is how much of each is
    # under snow, 0 to 1.

    def __init__(self, leaf: Tone = PINE, snow: float = 0.0) -> None:
        super().__init__()
        self.parts = [
            _trunk(BARK, 9.0, -40.0, 22.0),
            _bark(BARK, (((-3, -32), (-4, -18), (-7, -10)),
                         ((4, -30), (3, -16)))),
        ]
        for top, bottom, half, tufts in (
                (-96.0, -30.0, 60.0, 5), (-122.0, -62.0, 47.0, 4),
                (-146.0, -94.0, 33.0, 3)):
            bough = _tier(top, bottom, half, tufts)
            self.parts.append(Form(bough, leaf, 3.4, 11.0, 1.8))
            if snow:
                tall = bottom - top
                lying = both(bough, moved(bough, 0.0, -tall * (1.0 - snow)))
                self.parts.append(Form(lying, SNOW, 3.0, 8.0, 1.5))
            else:
                self.parts.append(Shape(curves(
                    ((-half * 0.3, top + 26.0), (-half * 0.42, bottom - 14.0)),
                    ((half * 0.22, top + 30.0), (half * 0.36, bottom - 12.0))),
                    line(1.4, leaf[2])))

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 56.0, 12.0)
        super().draw(canvas)


class Stump(PropArt):
    # What is left of a felled tree.
    SIZE: tuple[float, float, float] = (76.0, 96.0, 14.0)

    def __init__(self) -> None:
        super().__init__()
        top = oval(0.0, -58.0, 40.0, 15.0)
        wood = blob([
            (-40, -58), (40, -58), (42, -26), (60, -8), (38, -4), (22, -10),
            (4, -2), (-18, -9), (-36, -3), (-60, -8), (-43, -26)],
            (0, 1, 3, 6, 9))
        self.parts = [
            Form(union(wood, top), RUST, 2.4, 9.0, 1.8),
            _bark(RUST, (((-24, -42), (-25, -24), (-34, -12)),
                         ((-4, -40), (-3, -18)),
                         ((20, -42), (22, -22), (32, -12)))),
            Form(top, HEART, 0.0, 5.0, 1.6),
            Shape(curves(
                ((-27, -58), (-14, -65.5), (0, -66.5), (14, -65.5),
                 (27, -58), (14, -51), (0, -50), (-14, -51), (-27, -58)),
                ((-13, -58), (0, -62.5), (13, -58), (0, -54), (-13, -58))),
                line(1.3, HEART[2])),
            Shape(oval(0.0, -58.0, 2.4, 1.2), flat(HEART[3])),
        ]

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 62.0, 12.0)
        super().draw(canvas)


class Rock(PropArt):
    # A boulder. `snow` puts a cap of it on top.
    SIZE: tuple[float, float, float] = (76.0, 116.0, 14.0)

    def __init__(self, tone: Tone = CLAY, snow: bool = False,
                 bands: bool = False) -> None:
        super().__init__()
        rock = blob([
            (-52, -6), (-58, -34), (-50, -70), (-26, -96), (12, -102),
            (44, -86), (58, -52), (56, -18), (44, -4), (0, -1)],
            (0, 3, 5, 8))
        self.parts = [Form(rock, tone, 4.5, 16.0, 1.9)]
        if bands:
            # Laid down in layers.
            self.parts.append(Shape(curves(
                ((-56, -44), (-20, -38), (20, -42), (57, -36)),
                ((-52, -20), (-10, -14), (30, -18), (56, -14)),
                ((-44, -72), (-10, -66), (24, -72), (50, -66))),
                line(1.6, tone[2])))
        else:
            self.parts.append(Shape(
                blob([(-40, -66), (-22, -88), (8, -94), (30, -82),
                      (4, -72), (-18, -60)], (1, 3)), flat(tone[0])))
            self.parts.append(Shape(curves(
                ((6, -72), (14, -52), (8, -34)),
                ((14, -52), (30, -44)),
                ((-30, -40), (-24, -22), (-30, -10))), line(1.5, tone[2])))
        if snow:
            cap = both(rock, moved(blob([
                (-64, -40), (-40, -52), (-20, -44), (0, -56), (22, -46),
                (42, -58), (64, -44), (64, -120), (-64, -120)],
                (0, 6, 7, 8)), 0.0, -8.0))
            self.parts.append(Form(cap, SNOW, 4.0, 10.0, 1.6))

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 66.0, 13.0)
        super().draw(canvas)


class Pillar(PropArt):
    # A pillar of cut stone, on a foot and under a head. `moss` grows on
    # an old one.
    WIDTH: float = 64.0
    SIZE: tuple[float, float, float] = (44.0, 136.0, 12.0)

    def __init__(self, tone: Tone = SAND, moss: bool = False) -> None:
        super().__init__()
        shaft = box(-19.0, -108.0, 38.0, 100.0, 3.0)
        self.parts = [
            Form(box(-27.0, -16.0, 54.0, 14.0, 4.0), tone, 2.0, 5.0, 1.6),
            Form(shaft, tone, 3.0, 9.0, 1.6),
            Shape(curves(((-7, -100), (-7, -18)), ((6, -100), (6, -18))),
                  line(1.4, tone[2])),
            Shape(curves(((-5.2, -100), (-5.2, -18))), line(1.0, tone[0])),
            Form(box(-27.0, -124.0, 54.0, 20.0, 4.0), tone, 2.4, 6.0, 1.6),
            Shape(curves(((-22, -112), (22, -112))), line(1.4, tone[2])),
        ]
        if moss:
            for path in (
                    both(shaft, _puffs(-16.0, -84.0, 13.0, 15.0, 5, 0.14)),
                    both(shaft, _puffs(14.0, -40.0, 12.0, 13.0, 5, 0.14, 1.0)),
                    _puffs(-14.0, -122.0, 14.0, 6.0, 5, 0.12)):
                self.parts.append(Form(path, MOSS, 1.4, 3.0, 1.2))
            self.parts.append(Shape(curves(
                ((2, -90), (6, -78), (2, -66)), ((-10, -52), (-13, -40))),
                line(1.3, tone[3])))

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 34.0, 9.0)
        super().draw(canvas)


class Lantern(PropArt):
    # A lantern of stone, with a light in it.
    WIDTH: float = 64.0
    SIZE: tuple[float, float, float] = (44.0, 136.0, 12.0)

    def __init__(self) -> None:
        super().__init__()
        roof = blob([(0, -124), (30, -92), (22, -88), (-22, -88), (-30, -92)],
                    (0, 1, 4))
        self.light: skia.Paint = glow(0xB0FFD98A, 1.0)
        self.parts = [
            Form(box(-24.0, -14.0, 48.0, 12.0, 4.0), STONE, 2.0, 5.0, 1.6),
            Form(box(-8.0, -62.0, 16.0, 50.0, 3.0), STONE, 2.0, 5.0, 1.6),
            Form(box(-21.0, -92.0, 42.0, 32.0, 4.0), STONE, 2.4, 7.0, 1.6),
            Shape(box(-10.0, -86.0, 20.0, 20.0, 3.0), flat(STONE[3])),
            Shape(box(-8.0, -84.0, 16.0, 17.0, 2.0), flat(0xFFFFD27A)),
            Shape(blob([(0, -82), (4, -74), (0, -69), (-4, -74)], (0,)),
                  flat(0xFFFFF4C8)),
            Form(roof, STONE, 2.6, 7.0, 1.6),
            Form(oval(0.0, -126.0, 5.0, 5.0), STONE, 1.4, 2.4, 1.4),
            Form(_puffs(-12.0, -106.0, 12.0, 6.0, 5, 0.14), MOSS, 1.4, 3.0,
                 1.2),
        ]

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 34.0, 9.0)
        super().draw(canvas)
        canvas.save()
        canvas.translate(0.0, -76.0)
        canvas.scale(26.0, 26.0)
        canvas.drawCircle(0.0, 0.0, 1.0, self.light)
        canvas.restore()


class Sitter(PropArt):
    # Someone of stone who sits on a block, hands in the lap.
    SIZE: tuple[float, float, float] = (76.0, 128.0, 14.0)

    def __init__(self, tone: Tone = SAND) -> None:
        super().__init__()
        self.parts = [
            Form(box(-58.0, -30.0, 116.0, 28.0, 5.0), tone, 3.0, 8.0, 1.8),
            Shape(curves(((-50, -16), (50, -16))), line(1.5, tone[2])),
            # Legs crossed, the body, the arms down to the lap, the head.
            Form(blob([(-46, -30), (-44, -46), (-20, -54), (20, -54),
                       (44, -46), (46, -30)], (0, 5)), tone, 3.0, 8.0, 1.8),
            Form(blob([(-26, -50), (-30, -78), (-18, -92), (18, -92),
                       (30, -78), (26, -50)], (0, 5)), tone, 3.0, 9.0, 1.8),
            Shape(curves(((-30, -76), (-34, -58), (-14, -47), (0, -46),
                          (14, -47), (34, -58), (30, -76))),
                  line(1.6, tone[2])),
            Form(oval(0.0, -46.0, 9.0, 5.0), tone, 1.4, 2.6, 1.4),
            Form(oval(0.0, -104.0, 17.0, 16.0), tone, 3.0, 7.0, 1.8),
            Shape(curves(((-9, -104), (-5, -102), (-2, -104)),
                         ((2, -104), (5, -102), (9, -104)),
                         ((-4, -96), (0, -94.5), (4, -96))),
                  line(1.5, tone[3])),
            Form(oval(0.0, -121.0, 6.0, 4.0), tone, 1.2, 2.2, 1.4),
        ]

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 66.0, 12.0)
        super().draw(canvas)


class Sentinel(PropArt):
    # A guard of stone in a helmet, behind a round shield, a sword at his
    # side, moss on him.
    SIZE: tuple[float, float, float] = (76.0, 134.0, 14.0)

    def __init__(self) -> None:
        super().__init__()
        helmet = blob([(-26, -78), (-28, -106), (-14, -124), (14, -124),
                       (28, -106), (26, -78)], (0, 5))
        self.parts = [
            Form(box(-50.0, -22.0, 100.0, 20.0, 5.0), STONE, 3.0, 8.0, 1.8),
            Form(blob([(-40, -20), (-44, -60), (-30, -84), (30, -84),
                       (44, -60), (40, -20)], (0, 5)), STONE, 3.4, 10.0, 1.8),
            Form(helmet, STONE, 3.0, 8.0, 1.8),
            Shape(box(-19.0, -104.0, 38.0, 9.0, 4.0), flat(STONE[3])),
            Shape(oval(-8.0, -99.5, 2.6, 2.6), flat(0xFFE8F3D0)),
            Shape(oval(8.0, -99.5, 2.6, 2.6), flat(0xFFE8F3D0)),
            Shape(curves(((0, -124), (0, -106))), line(1.6, STONE[2])),
            Form(oval(-22.0, -48.0, 27.0, 29.0), STONE, 3.4, 9.0, 1.8),
            Shape(oval(-22.0, -48.0, 19.0, 21.0), line(1.6, STONE[2])),
            Form(oval(-22.0, -48.0, 6.0, 6.5), STONE, 1.6, 3.0, 1.4),
            # A sword, held upright at his other side.
            Form(poly([(33, -62), (33, -124), (39, -138), (45, -124),
                       (45, -62)]), STONE, 1.6, 3.0, 1.5),
            Shape(curves(((39, -132), (39, -66))), line(1.3, STONE[2])),
            Form(box(36.0, -58.0, 6.0, 24.0, 3.0), STONE, 1.4, 2.4, 1.4),
            Form(box(26.0, -65.0, 26.0, 8.0, 3.5), STONE, 1.6, 3.0, 1.5),
            Form(oval(39.0, -32.0, 5.0, 5.0), STONE, 1.4, 2.4, 1.4),
            Form(_puffs(22.0, -80.0, 16.0, 8.0, 6, 0.14), MOSS, 1.4, 3.2, 1.2),
            Form(_puffs(-34.0, -20.0, 15.0, 7.0, 6, 0.14, 0.6), MOSS, 1.4, 3.2,
                 1.2),
        ]

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 62.0, 12.0)
        super().draw(canvas)


class Frog(PropArt):
    # A fat frog of stone, eyes shut.
    SIZE: tuple[float, float, float] = (76.0, 112.0, 14.0)

    def __init__(self) -> None:
        super().__init__()
        body = blob([(-54, -8), (-60, -40), (-44, -72), (-22, -80),
                     (22, -80), (44, -72), (60, -40), (54, -8), (0, -3)],
                    (0, 7))
        self.parts = [
            Form(oval(-30.0, -84.0, 17.0, 15.0), STONE, 2.6, 6.0, 1.8),
            Form(oval(30.0, -84.0, 17.0, 15.0), STONE, 2.6, 6.0, 1.8),
            Form(body, STONE, 4.0, 13.0, 1.9),
            Shape(both(body, oval(0.0, -18.0, 40.0, 26.0)), flat(STONE[0])),
            Shape(curves(
                ((-40, -86), (-30, -80), (-20, -86)),
                ((20, -86), (30, -80), (40, -86)),
                ((-46, -52), (-22, -44), (0, -46), (22, -44), (46, -52)),
                ((-5, -62), (-3, -60)), ((3, -60), (5, -62))),
                line(2.0, STONE[3])),
            Form(blob([(-62, -6), (-56, -24), (-36, -22), (-28, -5)], (0, 3)),
                 STONE, 2.4, 5.0, 1.8),
            Form(blob([(62, -6), (56, -24), (36, -22), (28, -5)], (0, 3)),
                 STONE, 2.4, 5.0, 1.8),
            Form(_puffs(-26.0, -96.0, 15.0, 6.0, 6, 0.14), MOSS, 1.4, 3.0,
                 1.2),
            Form(_puffs(44.0, -30.0, 12.0, 8.0, 5, 0.14, 0.8), MOSS, 1.4, 3.0,
                 1.2),
        ]

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 66.0, 12.0)
        super().draw(canvas)


def _blade(lean: float, tall: float, wide: float) -> skia.Path:
    # A leaf of grass from the ground at (0, 0), its tip `lean` to the side.
    return blob([
        (-wide, 0.0), (-wide * 0.9 + lean * 0.35, -tall * 0.55),
        (lean, -tall), (wide * 0.9 + lean * 0.45, -tall * 0.5), (wide, 0.0)],
        (0, 2, 4))


class Tuft(PropArt):
    # Grass that can be cut: a tuft of long leaves.
    WIDTH: float = 64.0
    SIZE: tuple[float, float, float] = (36.0, 60.0, 10.0)

    def __init__(self, tone: Tone = LEAF) -> None:
        super().__init__()
        # From the ones behind to the ones in front.
        for x, lean, tall, wide in (
                (-13, -15, 36, 6.5), (13, 15, 37, 6.5), (-5, -7, 47, 6.5),
                (6, 8, 45, 6.5), (-19, -24, 22, 6.0), (19, 24, 23, 6.0),
                (0, 0, 33, 7.0)):
            blade = moved(_blade(lean, tall, wide), x, -5.0)
            self.parts.append(Form(blade, tone, 1.6, 3.4, 1.4))
            self.parts.append(Shape(curves(
                ((x, -9.0), (x + lean * 0.5, -5.0 - tall * 0.52),
                 (x + lean * 0.94, -5.0 - tall * 0.9))), line(1.0, tone[2])))

    def draw(self, canvas: skia.Canvas) -> None:
        self._shadow(canvas, 27.0, 7.0, -5.0)
        super().draw(canvas)


class Flower(Tuft):
    # Grass with a flower in it.

    def __init__(self) -> None:
        super().__init__(LEAF)
        self.parts = self.parts[:8]
        petal = blob([(0, -2), (6.5, -11), (0, -19), (-6.5, -11)], (0,))
        self.petal: Form = Form(petal, PETAL, 1.0, 2.6, 1.2)
        self.eye: Form = Form(oval(0, 0, 6.0, 5.6), GOLD, 1.4, 2.6, 1.2)

    def draw(self, canvas: skia.Canvas) -> None:
        super().draw(canvas)
        canvas.save()
        canvas.translate(0.0, -40.0)
        for index in range(6):
            canvas.save()
            canvas.rotate(index * 60.0 + 30.0)
            self.petal.draw(canvas)
            canvas.restore()
        self.eye.draw(canvas)
        canvas.restore()


# What the numbers of the object layer of the map stand for.
def objects() -> dict[str, PropArt]:
    return {
        "1": Stump(), "2": Tree(LIME), "3": Fir(PINE), "4": Oak(),
        "5": Fir(PINE, 0.45), "6": Fir(PINE, 0.8), "7": Tree(LEAF, BARK, 0.7),
        "8": Rock(CLAY, bands=True), "9": Rock(SLATE),
        "10": Rock(SLATE, snow=True), "12": Pillar(SAND), "13": Lantern(),
        "14": Pillar(STONE, moss=True), "15": Sitter(), "19": Sentinel(),
        "20": Frog(),
    }


# And those of the grass layer.
def grass() -> dict[str, PropArt]:
    return {"8": Tuft(PINE), "9": Tuft(LEAF), "10": Flower()}
