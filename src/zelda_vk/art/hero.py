from __future__ import annotations

from math import sin

import skia

from .ink import (
    Shape, blob, box, cel, cel_round, curve, flat, line, oval, poly, white)
from .weapons import WeaponArt

SKIN: tuple[int, int] = (0xFFFFDDB8, 0xFFE9B189)
HAIR: tuple[int, int] = (0xFFD46C3C, 0xFF9E4529)
TUNIC: tuple[int, int] = (0xFF4F83EA, 0xFF2F58BA)
SCARF: tuple[int, int] = (0xFFFFA03F, 0xFFE0652A)
LEATHER: tuple[int, int] = (0xFF91603C, 0xFF603C25)
STEEL: tuple[int, int] = (0xFFE6EDF2, 0xFFA9B8C5)
WOOD: tuple[int, int] = (0xFFB9824D, 0xFF825630)
CLOTH: int = 0xFFF3E8CB
BELT: int = 0xFF4E3626
GOLD: int = 0xFFF6C660
DARK: int = 0xFF1E1B2E

# The way the weapon points for each facing, in degrees from straight up,
# and where the hand that holds it is.
AIM: dict[str, float] = {"up": 0.0, "right": 90.0, "down": 180.0, "left": 270.0}
HAND: dict[str, tuple[float, float]] = {
    "up": (-9.0, -2.0), "down": (-10.0, 12.0), "left": (-12.0, 7.0),
    "right": (12.0, 7.0)}
# How far a swung weapon turns to each side, and a pushed one goes.
SWING: float = 75.0
PUSH: float = 12.0


def _ease(t: float) -> float:
    return 1.0 - (1.0 - t) * (1.0 - t)


def _tunic(top: float, hem: float) -> skia.Path:
    # Narrow at the shoulders, `top` each way, and wide at the hem.
    path = skia.Path()
    path.moveTo(-top + 3.0, -4.0)
    path.lineTo(top - 3.0, -4.0)
    path.quadTo(top, -4.0, top + 0.4, 0.0)
    path.lineTo(hem, 14.5)
    path.quadTo(hem + 0.3, 18.0, hem - 3.0, 18.0)
    path.lineTo(-hem + 3.0, 18.0)
    path.quadTo(-hem - 0.3, 18.0, -hem, 14.5)
    path.lineTo(-top - 0.4, 0.0)
    path.quadTo(-top, -4.0, -top + 3.0, -4.0)
    path.close()
    return path


def _hair(left: float, sweep_from: float, sweep: float,
          fringe: list[tuple[float, float]]) -> skia.Path:
    # Over the top of the head, then back along `fringe`.
    path = skia.Path()
    path.arcTo(
        skia.Rect.MakeXYWH(left, -29.6, 28.0, 28.0), sweep_from, sweep, True)
    for point in fringe:
        path.lineTo(*point)
    path.close()
    return path


class HeroArt:
    # The hero, drawn around the middle of the square he stands on, which
    # is 64 units across: a wanderer in a blue tunic with a long scarf, a
    # round shield and whatever weapon he holds. `SPAN` is how far a weapon
    # reaches from the middle.
    SPAN: float = 104.0

    def __init__(self, weapons: tuple[WeaponArt, ...]) -> None:
        self.weapons: tuple[WeaponArt, ...] = weapons
        edge = line()
        thin = line(1.4)
        skin = cel_round(SKIN[0], SKIN[1], (-3.0, -18.0), 16.0, 0.78)
        hair = cel_round(HAIR[0], HAIR[1], (-4.0, -22.0), 15.0, 0.62)
        tunic = cel(TUNIC[0], TUNIC[1], (-9.0, -4.0), (9.0, 18.0), 0.52)
        leather = cel(LEATHER[0], LEATHER[1], (0.0, -3.0), (0.0, 3.0), 0.45)
        scarf = cel(SCARF[0], SCARF[1], (0.0, -3.0), (0.0, 3.0), 0.5)

        self.flash: skia.Paint = white()
        self.trail: skia.Paint = line(9.0, 0x90FFFFFF)
        self.trail.setStrokeCap(skia.Paint.kButt_Cap)
        self.trail_core: skia.Paint = line(3.0, 0xE0FFFFFF)
        self.trail_core.setStrokeCap(skia.Paint.kButt_Cap)
        self.arc: skia.Rect = skia.Rect.MakeLTRB(-1, -1, 1, 1)

        self.shadow: Shape = Shape(oval(0, 27.5, 14, 4.2), flat(0x40101828))
        self.leg: Shape = Shape(box(-2.7, 0, 5.4, 8, 2), flat(CLOTH), edge)
        self.boot: Shape = Shape(oval(0, 0, 4.9, 3.5), leather, edge)
        self.sleeve: Shape = Shape(
            box(-2.9, -1, 5.8, 10, 2.9), flat(CLOTH), edge)
        self.glove: Shape = Shape(oval(0, 0, 3.2, 3.2), leather, thin)
        self.tail: Shape = Shape(
            poly([(0, -2.6), (15, -4.4), (12.5, -0.4), (16, 3.8), (0, 2.6)]),
            scarf, thin)
        self.knot: Shape = Shape(oval(0, 0, 3.0, 2.8), flat(SCARF[1]), thin)
        self.shield: Shape = Shape(
            oval(0, 0, 8.6, 8.6),
            cel_round(STEEL[0], STEEL[1], (-2.5, -2.5), 9.5, 0.66), edge)
        self.shield_rim: Shape = Shape(
            oval(0, 0, 6.6, 6.6), line(1.6, WOOD[1]))
        self.shield_mark: Shape = Shape(
            poly([(0, -4.4), (2.9, 0), (0, 4.4), (-2.9, 0)]),
            flat(SCARF[0]), thin)
        self.ear: Shape = Shape(oval(0, 0, 2.7, 3.0), flat(SKIN[1]), edge)
        self.tuft: Shape = Shape(
            poly([(-4.5, -27.5), (-1, -34), (2, -29), (6.5, -32.5),
                  (8, -26)]), flat(HAIR[0]), edge)
        self.eye: Shape = Shape(oval(0, 0, 1.9, 3.1), flat(DARK))
        self.glint: Shape = Shape(oval(0.5, -1.3, 0.8, 0.9), flat(0xFFFFFFFF))
        self.cheek: Shape = Shape(oval(0, 0, 2.3, 1.4), flat(0x66F08878))

        # Seen from the front and from the back.
        self.tunic: Shape = Shape(_tunic(9.4, 11.8), tunic, edge)
        self.hem: Shape = Shape(
            poly([(-11.2, 12.6), (11.2, 12.6), (11.5, 15.0), (-11.5, 15.0)]),
            flat(CLOTH))
        self.belt: Shape = Shape(box(-10.6, 5.4, 21.2, 3.2, 1), flat(BELT))
        self.buckle: Shape = Shape(
            box(-2.2, 4.8, 4.4, 4.4, 1.2), flat(GOLD), thin)
        self.wrap: Shape = Shape(oval(0, -3.6, 9.4, 3.6), scarf, edge)
        self.face: Shape = Shape(oval(0, -15.6, 12.6, 12.6), skin, edge)
        self.front_hair: Shape = Shape(_hair(-14.0, 168.0, 204.0, [
            (12.0, -13.5), (9.0, -18.5), (5.5, -13.0), (1.0, -19.5),
            (-4.0, -13.5), (-8.0, -18.5), (-11.0, -13.0)]), hair, edge)
        self.back_hair: Shape = Shape(_hair(-14.0, 150.0, 240.0, [
            (10.5, -5.5), (7.0, -2.0), (3.5, -5.5), (0.0, -1.5), (-3.5, -5.5),
            (-7.0, -2.0), (-10.5, -5.5)]), hair, edge)
        self.mouth: Shape = Shape(
            curve([(-1.6, -7.2), (0, -6.4), (1.6, -7.2)]), thin)
        self.strap: Shape = Shape(
            poly([(-9.6, -1), (-6.6, -3.6), (10.6, 9), (10.4, 12.6)]),
            flat(BELT))

        # Seen from the side, looking left.
        self.side_tunic: Shape = Shape(_tunic(6.8, 9.2), tunic, edge)
        self.side_hem: Shape = Shape(
            poly([(-8.6, 12.6), (8.6, 12.6), (8.9, 15.0), (-8.9, 15.0)]),
            flat(CLOTH))
        self.side_belt: Shape = Shape(box(-8.0, 5.4, 16, 3.2, 1), flat(BELT))
        self.side_wrap: Shape = Shape(oval(0, -3.6, 7.4, 3.4), scarf, edge)
        self.nose: Shape = Shape(oval(-13.2, -12.4, 1.7, 1.5), flat(SKIN[0]), thin)
        self.side_face: Shape = Shape(oval(-1, -15.6, 12.6, 12.6), skin, edge)
        self.side_hair: Shape = Shape(_hair(-15.0, 205.0, 228.0, [
            (4.5, -7.5), (6.5, -12.0), (2.5, -14.0), (0.5, -9.5),
            (-3.5, -15.0), (-7.0, -13.0), (-9.5, -18.5), (-12.5, -15.5)]),
            hair, edge)
        self.side_mouth: Shape = Shape(
            curve([(-11.4, -7.4), (-9.8, -6.8), (-8.6, -7.4)]), thin)

    def draw(self, canvas: skia.Canvas, facing: str, stride: float,
             strike: float, weapon: int, flash: bool) -> None:
        # `stride` is where the walk is in its swing, -1 to 1, and 0 when
        # standing. `strike` is how far an attack or a spell has got, 0 to
        # 1, and below 0 when there is none; `weapon` is which one is
        # held, below 0 for none. `flash` draws it all white.
        if flash:
            canvas.saveLayer(None, self.flash)
        self.shadow.draw(canvas)
        armed = strike >= 0.0
        if armed and facing == "up":
            self._weapon(canvas, facing, strike, weapon)
        canvas.save()
        if facing == "right":
            canvas.scale(-1.0, 1.0)
        if facing in ("left", "right"):
            self._side(canvas, stride, armed)
        elif facing == "up":
            self._back(canvas, stride, armed)
        else:
            self._front(canvas, stride, armed)
        canvas.restore()
        if armed and facing != "up":
            self._weapon(canvas, facing, strike, weapon)
        if flash:
            canvas.restore()

    def _put(self, canvas: skia.Canvas, shape: Shape, x: float, y: float,
             turn: float = 0.0) -> None:
        canvas.save()
        canvas.translate(x, y)
        if turn:
            canvas.rotate(turn)
        shape.draw(canvas)
        canvas.restore()

    def _arm(self, canvas: skia.Canvas, x: float, y: float,
             turn: float, shield: bool = False) -> None:
        canvas.save()
        canvas.translate(x, y)
        canvas.rotate(turn)
        self.sleeve.draw(canvas)
        canvas.translate(0.0, 9.6)
        self.glove.draw(canvas)
        if shield:
            canvas.rotate(-turn)
            self._shield(canvas)
        canvas.restore()

    def _shield(self, canvas: skia.Canvas) -> None:
        self.shield.draw(canvas)
        self.shield_rim.draw(canvas)
        self.shield_mark.draw(canvas)

    def _tails(self, canvas: skia.Canvas, x: float, y: float, turn: float,
               stride: float) -> None:
        self._put(canvas, self.tail, x, y, turn + 13.0 - 12.0 * stride)
        self._put(canvas, self.tail, x, y, turn - 13.0 + 10.0 * stride)

    def _legs(self, canvas: skia.Canvas, stride: float) -> None:
        for side in (-1.0, 1.0):
            step = 2.4 * stride * side
            self._put(canvas, self.leg, side * 5.0, 15.0 + step)
            self._put(canvas, self.boot, side * 5.0, 24.2 + step)

    def _front(self, canvas: skia.Canvas, stride: float, armed: bool) -> None:
        self._legs(canvas, -stride)
        canvas.save()
        canvas.translate(0.0, -1.1 * abs(stride))
        self._tails(canvas, 7.0, -3.0, 14.0, stride)
        self._arm(canvas, -10.4, -1.5, 9.0 + (60.0 if armed else 22.0 * stride))
        self.tunic.draw(canvas)
        self.hem.draw(canvas)
        self.belt.draw(canvas)
        self.buckle.draw(canvas)
        self._arm(canvas, 10.4, -1.5, -9.0 + 16.0 * stride, True)
        self.wrap.draw(canvas)
        self._put(canvas, self.knot, 7.0, -3.2)
        self._put(canvas, self.ear, -12.2, -13.6)
        self._put(canvas, self.ear, 12.2, -13.6)
        self.tuft.draw(canvas)
        self.face.draw(canvas)
        self.front_hair.draw(canvas)
        for side in (-1.0, 1.0):
            self._put(canvas, self.eye, side * 4.7, -11.6)
            self._put(canvas, self.glint, side * 4.7, -11.6)
            self._put(canvas, self.cheek, side * 8.2, -8.2)
        self.mouth.draw(canvas)
        canvas.restore()

    def _back(self, canvas: skia.Canvas, stride: float, armed: bool) -> None:
        self._legs(canvas, stride)
        canvas.save()
        canvas.translate(0.0, -1.1 * abs(stride))
        self._arm(canvas, -10.4, -1.5, 9.0 - (150.0 if armed else 22.0 * stride))
        self._arm(canvas, 10.4, -1.5, -9.0 - 22.0 * stride)
        self.tunic.draw(canvas)
        self.hem.draw(canvas)
        self.belt.draw(canvas)
        self.strap.draw(canvas)
        canvas.save()
        canvas.translate(1.5, 6.5)
        canvas.scale(1.2, 1.2)
        self._shield(canvas)
        canvas.restore()
        self._tails(canvas, -5.0, -3.0, 112.0, stride)
        self.wrap.draw(canvas)
        self._put(canvas, self.knot, -5.0, -2.6)
        self._put(canvas, self.ear, -12.2, -13.6)
        self._put(canvas, self.ear, 12.2, -13.6)
        self.tuft.draw(canvas)
        self.back_hair.draw(canvas)
        canvas.restore()

    def _side(self, canvas: skia.Canvas, stride: float, armed: bool) -> None:
        for side in (1.0, -1.0):
            reach = 5.6 * stride * side
            lift = 2.0 * max(-stride * side, 0.0)
            self._put(canvas, self.leg, reach * 0.6, 15.0 - lift)
            self._put(canvas, self.boot, reach - 0.8, 24.2 - lift)
        canvas.save()
        canvas.translate(0.0, -1.1 * abs(stride))
        self._tails(canvas, 6.0, -3.2, 2.0, stride)
        self.side_tunic.draw(canvas)
        self.side_hem.draw(canvas)
        self.side_belt.draw(canvas)
        self.side_wrap.draw(canvas)
        self._put(canvas, self.knot, 6.0, -3.2)
        self.nose.draw(canvas)
        self.side_face.draw(canvas)
        self._put(canvas, self.ear, 2.6, -13.4)
        self.tuft.draw(canvas)
        self.side_hair.draw(canvas)
        self._put(canvas, self.eye, -7.6, -11.6)
        self._put(canvas, self.glint, -8.4, -11.6)
        self._put(canvas, self.cheek, -4.6, -8.2)
        self.side_mouth.draw(canvas)
        self._arm(canvas, 0.6, -1.0,
                  62.0 if armed else -30.0 * stride, not armed)
        canvas.restore()

    def _weapon(self, canvas: skia.Canvas, facing: str, strike: float,
                index: int) -> None:
        if index < 0:
            # A spell: nothing is held.
            return
        weapon = self.weapons[index]
        went = _ease(min(strike * 1.6, 1.0))
        x, y = HAND[facing]
        canvas.save()
        canvas.translate(x, y)
        canvas.rotate(AIM[facing])
        if weapon.thrust:
            canvas.translate(0.0, PUSH - 2.0 * PUSH * went)
        else:
            turn = -SWING + 2.0 * SWING * went
            if strike < 0.75:
                # What the blade has gone through, from where it started.
                radius = weapon.reach * 0.86
                self.arc.setLTRB(-radius, -radius, radius, radius)
                canvas.drawArc(
                    self.arc, -90.0 - SWING, turn + SWING, False, self.trail)
                canvas.drawArc(
                    self.arc, -90.0 + turn, -min(turn + SWING, 40.0), False,
                    self.trail_core)
            canvas.rotate(turn)
        weapon.draw(canvas)
        self.glove.draw(canvas)
        canvas.restore()
