from __future__ import annotations

from math import cos, sin, tau

import skia

from .ink import (
    Form, Shape, Tone, blob, box, curve, flat, glow, line, oval, poly, white)

# What a monster is doing, as its rig is told.
IDLE: int = 0
MOVE: int = 1
ATTACK: int = 2

DARK: int = 0xFF2A1D38
SHADOW: int = 0x70101828
WHITE: Tone = (0xFFFFFFFF, 0xFFFFFFFF, 0xFFD5DEEA, 0xFF4A5868)
STALK: Tone = (0xFFCBEF86, 0xFF93CE52, 0xFF609C3A, 0xFF2E5A22)
LEAF: Tone = (0xFFA0DE68, 0xFF66B346, 0xFF418635, 0xFF224F20)
ROOT: Tone = (0xFF6FAE4C, 0xFF4B8A3A, 0xFF346A2E, 0xFF1D4420)
COLD: Tone = (0xFFFFFFFF, 0xFFDDF2FF, 0xFFA9D5F2, 0xFF5A8FBE)
HOT: Tone = (0xFFFFD873, 0xFFFF9A3A, 0xFFEA5230, 0xFF9A2A16)
SQUID: Tone = (0xFFFFC683, 0xFFF68C3E, 0xFFCC5628, 0xFF7A2C14)
FUR: Tone = (0xFFF9DC97, 0xFFE2AB5B, 0xFFB87C3B, 0xFF6A4220)
MASK: Tone = (0xFFA97D4C, 0xFF7B5733, 0xFF583A20, 0xFF33200F)
CREAM: Tone = (0xFFFFF8E2, 0xFFFBEAC5, 0xFFE5CA97, 0xFF8A6A3A)


class MonsterArt:
    # A kind of monster, drawn around the middle of the square it stands
    # on. `SPAN` is how far its picture goes from there, `RATE` how many
    # times a second it goes through its movement in each state.
    SPAN: float = 48.0
    RATE: tuple[float, float, float] = (0.8, 2.0, 3.0)

    def __init__(self) -> None:
        self.flash: skia.Paint = white()
        self.ground: skia.Paint = glow(SHADOW, 1.0)

    def draw(self, canvas: skia.Canvas, state: int, phase: float,
             flash: bool) -> None:
        # `phase` is where the movement is, 0 to 1. `flash` draws it white.
        if flash:
            canvas.saveLayer(None, self.flash)
        self.paint(canvas, state, phase)
        if flash:
            canvas.restore()

    def paint(self, canvas: skia.Canvas, state: int, phase: float) -> None:
        pass

    def _shadow(self, canvas: skia.Canvas, y: float, width: float,
                height: float) -> None:
        # What it throws on the ground, soft at its edge.
        canvas.save()
        canvas.translate(0.0, y)
        canvas.scale(width, height)
        canvas.drawCircle(0.0, 0.0, 1.0, self.ground)
        canvas.restore()

    def _put(self, canvas: skia.Canvas, shape: Shape | Form, x: float,
             y: float, turn: float = 0.0, scale_x: float = 1.0,
             scale_y: float = 1.0) -> None:
        canvas.save()
        canvas.translate(x, y)
        if turn:
            canvas.rotate(turn)
        if scale_x != 1.0 or scale_y != 1.0:
            canvas.scale(scale_x, scale_y)
        shape.draw(canvas)
        canvas.restore()


class BambooArt(MonsterArt):
    # A bamboo shoot on four short legs, with two leaves it whips about.

    def __init__(self) -> None:
        super().__init__()
        self.leg: Form = Form(box(-2.6, 0, 5.2, 9, 2.6), ROOT, 0.7, 1.2)
        self.stalk: Form = Form(box(-11, -22, 22, 44, 9), STALK, 1.6, 4.2)
        self.ring: Shape = Shape(
            curve([(-10.6, 0), (0, 2.4), (10.6, 0)]), line(1.3, STALK[3]))
        self.ring_light: Shape = Shape(
            curve([(-10.2, 1.5), (0, 3.9), (4.0, 3.4)]), line(0.9, STALK[0]))
        self.rim: Form = Form(oval(0, -20.6, 8.2, 2.8), LEAF, 0.0, 0.0, 0.9)
        self.leaf: Form = Form(
            blob([(0, 0), (9, -4.5), (20, 0), (9, 4.5)], (0, 2)), LEAF, 0.9,
            1.6)
        self.vein: Shape = Shape(
            curve([(2.5, 0), (10, -0.6), (17, 0)]), line(0.7, LEAF[2]))
        self.eye: Form = Form(oval(0, 0, 3.6, 4.2), WHITE, 0.0, 1.0, 0.9)
        self.pupil: Shape = Shape(oval(0, 0.6, 1.7, 2.2), flat(DARK))
        self.glint: Shape = Shape(oval(-0.5, -0.4, 0.7, 0.8), flat(0xFFFFFFFF))
        self.brow: Shape = Shape(
            poly([(-4.6, -2.2), (4.6, 0.6), (4.6, 2.0), (-4.6, -0.6)]),
            flat(STALK[3]))
        self.mouth: Shape = Shape(
            curve([(-3, 1), (0, -0.8), (3, 1)]), line(1.1, STALK[3]))

    def paint(self, canvas: skia.Canvas, state: int, phase: float) -> None:
        swing = sin(phase * tau)
        step = swing if state == MOVE else 0.0
        hop = -3.0 * abs(swing) if state == MOVE else 0.0
        lean = 3.0 * swing if state != ATTACK else 0.0
        spread = (48.0 + 22.0 * abs(swing) if state == ATTACK
                  else 12.0 + 8.0 * swing)
        self._shadow(canvas, 27.0, 17.0, 5.0)
        for side in (-1.0, 1.0):
            self._put(canvas, self.leg, side * 12.0, 17.0 + 2.5 * side * step,
                      side * -24.0)
            self._put(canvas, self.leg, side * 5.5, 19.0 - 2.5 * side * step,
                      side * -8.0)
        canvas.save()
        canvas.translate(0.0, hop)
        canvas.rotate(lean, 0.0, 22.0)
        for side in (-1.0, 1.0):
            canvas.save()
            canvas.translate(side * 9.0, -3.0)
            canvas.scale(side, 1.0)
            canvas.rotate(-spread)
            self.leaf.draw(canvas)
            self.vein.draw(canvas)
            canvas.restore()
            canvas.save()
            canvas.translate(side * 3.0, -21.0)
            canvas.scale(side, 1.0)
            canvas.rotate(-58.0 - 0.3 * spread)
            canvas.scale(0.8, 0.8)
            self.leaf.draw(canvas)
            self.vein.draw(canvas)
            canvas.restore()
        self.stalk.draw(canvas)
        for y in (2.0, 12.0):
            self._put(canvas, self.ring, 0.0, y)
            self._put(canvas, self.ring_light, 0.0, y)
        self.rim.draw(canvas)
        for side in (-1.0, 1.0):
            self._put(canvas, self.eye, side * 4.8, -9.0)
            self._put(canvas, self.pupil, side * 4.4, -9.0)
            self._put(canvas, self.glint, side * 4.4, -9.0)
            self._put(canvas, self.brow, side * 4.8, -13.4, 0.0, -side, 1.0)
        self._put(canvas, self.mouth, 0.0, -3.2,
                  0.0, 1.0, -1.6 if state == ATTACK else 1.0)
        canvas.restore()


class SpiritArt(MonsterArt):
    # A flame that floats: pale while it waits, burning when it comes.
    RATE: tuple[float, float, float] = (0.7, 1.6, 3.0)

    def __init__(self) -> None:
        super().__init__()
        flame = blob([(0, -27), (5.5, -15), (13.5, -2), (13, 11), (0, 19),
                      (-13, 11), (-13.5, -2), (-7, -13)], (0,))
        core = blob([(0, -13), (4, -5), (8, 3), (7, 11), (0, 15), (-7, 11),
                     (-8, 3), (-3.5, -4)])
        self.cold: tuple[Form, Shape, skia.Paint] = (
            Form(flame, COLD, 1.4, 4.0),
            Shape(core, flat(0xFFFFFFFF)),
            glow(0x70BDE6FF, 1.0))
        self.hot: tuple[Form, Shape, skia.Paint] = (
            Form(flame, HOT, 1.4, 4.0),
            Shape(core, flat(0xFFFFEE9C)),
            glow(0x80FFB85A, 1.0))
        self.light: skia.Path = oval(0, 0, 1, 1)
        self.eye: Shape = Shape(box(-1.6, -3.2, 3.2, 6.4, 1.6), flat(DARK))
        self.glare: Shape = Shape(
            poly([(-3.4, -3.4), (3.4, -0.6), (3.4, 3.2), (-3.4, 3.2)]),
            flat(DARK))

    def paint(self, canvas: skia.Canvas, state: int, phase: float) -> None:
        wave = sin(phase * tau)
        flame, core, light = self.cold if state == IDLE else self.hot
        lift = -4.0 + 2.5 * wave
        grow = 1.14 + 0.08 * wave if state == ATTACK else 1.0
        self._shadow(canvas, 27.0, 13.5 - 1.4 * wave, 4.2)
        canvas.save()
        canvas.translate(0.0, lift)
        canvas.save()
        canvas.scale(30.0 * grow, 30.0 * grow)
        canvas.drawPath(self.light, light)
        canvas.restore()
        canvas.scale(grow, grow)
        # The tip leans one way and back: the foot of the flame stays.
        canvas.save()
        canvas.translate(0.0, 19.0)
        canvas.skew(0.16 * wave, 0.0)
        canvas.translate(0.0, -19.0)
        flame.draw(canvas)
        canvas.scale(1.0, 0.92 + 0.1 * cos(phase * 2.0 * tau), )
        core.draw(canvas)
        canvas.restore()
        for side in (-1.0, 1.0):
            if state == IDLE:
                self._put(canvas, self.eye, side * 4.6, 4.0)
            else:
                self._put(canvas, self.glare, side * 5.0, 4.0, 0.0, side, 1.0)
        canvas.restore()


class SquidArt(MonsterArt):
    # A squid that walks on its arms.
    RATE: tuple[float, float, float] = (0.7, 1.8, 3.2)

    def __init__(self) -> None:
        super().__init__()
        self.arm: Form = Form(
            blob([(-3.6, 0), (3.6, 0), (3.0, 9), (4.4, 17), (1.2, 21),
                  (-1.6, 16), (-3.0, 9)]), SQUID, 0.8, 1.5)
        self.fin: Form = Form(
            blob([(0, 0), (12, -9), (9, 5)], (1,)), SQUID, 0.8, 1.4)
        self.mantle: Form = Form(
            blob([(0, -28), (10, -22), (15, -8), (15, 5), (8, 11), (-8, 11),
                  (-15, 5), (-15, -8), (-10, -22)]), SQUID, 1.6, 4.4)
        self.spot: Shape = Shape(oval(0, 0, 2.6, 2.0), flat(0xFFFFD9A6))
        self.eye: Form = Form(oval(0, 0, 4.4, 5.0), WHITE, 0.0, 1.2, 0.9)
        self.pupil: Shape = Shape(box(-1.2, -3.0, 2.4, 6.0, 1.2), flat(DARK))
        self.brow: Shape = Shape(
            poly([(-5.4, -2.6), (5.4, 0.8), (5.4, 2.4), (-5.4, -0.8)]),
            flat(SQUID[3]))

    def paint(self, canvas: skia.Canvas, state: int, phase: float) -> None:
        wave = sin(phase * tau)
        other = cos(phase * tau)
        flare = 26.0 if state == ATTACK else 0.0
        squash = 0.04 * wave if state != ATTACK else 0.1 * abs(wave)
        hop = -2.5 * abs(wave) if state == MOVE else 0.0
        self._shadow(canvas, 27.0, 19.0, 5.4)
        canvas.save()
        canvas.translate(0.0, hop)
        for index, x in enumerate((-10.5, -3.6, 3.6, 10.5)):
            side = -1.0 if x < 0 else 1.0
            sway = wave if index % 2 else other
            self._put(canvas, self.arm, x, 7.0,
                      -side * (flare * (1.4 if abs(x) > 5 else 0.5))
                      + 12.0 * sway)
        canvas.translate(0.0, 11.0)
        canvas.scale(1.0 + squash, 1.0 - squash)
        canvas.translate(0.0, -11.0)
        for side in (-1.0, 1.0):
            self._put(canvas, self.fin, side * 9.0, -19.0, 0.0, side, 1.0)
        self.mantle.draw(canvas)
        self._put(canvas, self.spot, -5.0, -20.0)
        self._put(canvas, self.spot, 4.0, -22.5, 0.0, 0.7, 0.7)
        self._put(canvas, self.spot, 9.0, -15.0, 0.0, 0.6, 0.6)
        for side in (-1.0, 1.0):
            self._put(canvas, self.eye, side * 6.2, -4.0)
            self._put(canvas, self.pupil, side * 6.2, -4.0)
            self._put(canvas, self.brow, side * 6.2, -9.6, 0.0, -side, 1.0)
        canvas.restore()


class RaccoonArt(MonsterArt):
    # The big one: a raccoon as tall as three of the others, with a ringed
    # tail and claws.
    SPAN: float = 140.0
    RATE: tuple[float, float, float] = (0.5, 1.2, 2.2)

    def __init__(self) -> None:
        super().__init__()
        thin = line(1.6, FUR[3])
        self.tail: Form = Form(
            blob([(0, 0), (30, -14), (64, -44), (82, -88), (70, -124),
                  (44, -120), (40, -84), (22, -50), (-6, -26)]), FUR, 3.6,
            9.0, 2.6)
        self.rings: skia.Path = skia.Path()
        for y in (-34, -62, -92, -116):
            self.rings.addRect(skia.Rect.MakeXYWH(-20, y, 120, 13))
        self.ring_paint: skia.Paint = flat(0xD07B5733)
        self.body: Form = Form(
            blob([(0, -34), (46, -24), (70, 22), (66, 72), (34, 98),
                  (-34, 98), (-66, 72), (-70, 22), (-46, -24)]), FUR, 4.5,
            14.0, 2.6)
        self.belly: Form = Form(oval(0, 50, 40, 38), CREAM, 0.0, 7.0, 0.0)
        self.foot: Form = Form(oval(0, 0, 24, 12), MASK, 2.4, 4.0, 2.6)
        self.arm: Form = Form(
            blob([(-13, 0), (13, 0), (16, 34), (8, 52), (-8, 52),
                  (-16, 34)]), FUR, 3.0, 5.0, 2.6)
        self.claws: Shape = Shape(
            poly([(-10, 50), (-7, 64), (-3, 52), (0, 66), (3, 52), (7, 64),
                  (10, 50)]), flat(0xFFFFFFFF), line(1.6, WHITE[3]))
        self.ear: Form = Form(
            blob([(-14, 4), (0, -22), (14, 4)], (1,)), MASK, 2.4, 3.6, 2.6)
        self.head: Form = Form(
            blob([(0, -50), (38, -44), (56, -14), (44, 14), (0, 24),
                  (-44, 14), (-56, -14), (-38, -44)]), FUR, 4.5, 11.0, 2.6)
        self.mask: Form = Form(
            blob([(0, -22), (26, -28), (50, -12), (32, 2), (0, -4),
                  (-32, 2), (-50, -12), (-26, -28)]), MASK, 0.0, 4.0, 0.0)
        self.snout: Form = Form(oval(0, 8, 20, 14), CREAM, 2.0, 4.0, 1.6)
        self.nose: Shape = Shape(oval(0, 1, 6.5, 4.5), flat(DARK))
        self.nose_light: Shape = Shape(
            oval(-2, -0.6, 2.2, 1.2), flat(0x80FFFFFF))
        self.fang: Shape = Shape(
            poly([(-3, 0), (3, 0), (0, 8)]), flat(0xFFFFFFFF),
            line(1.2, WHITE[3]))
        self.eye: Shape = Shape(oval(0, 0, 6.5, 5.5), flat(0xFFFFE9A0), thin)
        self.pupil: Shape = Shape(oval(0, 0, 2.4, 4.4), flat(DARK))
        self.brow: Shape = Shape(
            poly([(-10, -4), (10, 2), (10, 6), (-10, 0)]), flat(MASK[3]))

    def paint(self, canvas: skia.Canvas, state: int, phase: float) -> None:
        wave = sin(phase * tau)
        breathe = 0.025 * wave
        sway = 5.0 * wave if state == MOVE else 0.0
        raised = 1.0 if state == ATTACK else 0.0
        self._shadow(canvas, 100.0, 92.0, 18.0)
        # The tail, ringed: the rings are cut to its shape.
        canvas.save()
        canvas.translate(40.0, 78.0)
        canvas.rotate(6.0 * wave + 10.0 * raised)
        self.tail.draw(canvas)
        canvas.save()
        canvas.clipPath(self.tail.path, True)
        canvas.drawPath(self.rings, self.ring_paint)
        canvas.restore()
        canvas.drawPath(self.tail.path, self.tail.outline)
        canvas.restore()
        for side in (-1.0, 1.0):
            self._put(canvas, self.foot, side * 36.0,
                      98.0 - (6.0 * max(side * wave, 0.0)
                              if state == MOVE else 0.0))
        canvas.save()
        canvas.rotate(sway * 0.5, 0.0, 98.0)
        canvas.translate(0.0, 98.0)
        canvas.scale(1.0 + breathe, 1.0 - breathe)
        canvas.translate(0.0, -98.0)
        self.body.draw(canvas)
        self.belly.draw(canvas)
        for side in (-1.0, 1.0):
            canvas.save()
            canvas.translate(side * 60.0, -2.0)
            canvas.scale(side, 1.0)
            canvas.rotate(-18.0 - raised * (96.0 + 26.0 * wave) - 0.8 * sway)
            self.claws.draw(canvas)
            self.arm.draw(canvas)
            canvas.restore()
        canvas.translate(0.0, -34.0 + 2.0 * wave)
        for side in (-1.0, 1.0):
            self._put(canvas, self.ear, side * 36.0, -42.0, side * 16.0)
        self.head.draw(canvas)
        self.mask.draw(canvas)
        self.snout.draw(canvas)
        self.nose.draw(canvas)
        self.nose_light.draw(canvas)
        for side in (-1.0, 1.0):
            self._put(canvas, self.fang, side * 8.0, 14.0)
            self._put(canvas, self.eye, side * 22.0, -14.0)
            self._put(canvas, self.pupil, side * 22.0, -14.0)
            if state != IDLE:
                self._put(canvas, self.brow, side * 22.0, -22.0, 0.0, -side,
                          1.0)
        canvas.restore()


KINDS: dict[str, type[MonsterArt]] = {
    "bamboo": BambooArt, "spirit": SpiritArt, "squid": SquidArt,
    "raccoon": RaccoonArt}
