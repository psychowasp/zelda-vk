from __future__ import annotations

from math import cos, pi, sin

import skia

from .ink import Shape, blob, box, cel, cel_round, curve, flat, line, oval, poly
from .weapons import WeaponArt

SKIN: tuple[int, int] = (0xFFF8D2A8, 0xFFDFA878)
HAIR: tuple[int, int] = (0xFF444A72, 0xFF2B2E4C)
TUNIC: tuple[int, int] = (0xFF46A0B4, 0xFF2E7088)
BAND: tuple[int, int] = (0xFFE84E50, 0xFFB7303C)
BOOT: tuple[int, int] = (0xFF8A5C3A, 0xFF5C3A24)
BELT: int = 0xFF4E3626
CREAM: int = 0xFFF6E9C8
GOLD: int = 0xFFF6C660

# The way the weapon points for each facing, in degrees from straight up,
# and where the hand that holds it is.
AIM: dict[str, float] = {"up": 0.0, "right": 90.0, "down": 180.0, "left": 270.0}
HAND: dict[str, tuple[float, float]] = {
    "up": (8.0, -4.0), "down": (-8.0, 15.0), "left": (-13.0, 10.0),
    "right": (13.0, 10.0)}
# How far a swung weapon turns to each side, and a pushed one goes.
SWING: float = 75.0
PUSH: float = 12.0


def _ease(t: float) -> float:
    return 1.0 - (1.0 - t) * (1.0 - t)


class HeroArt:
    # The hero, drawn around the middle of the square it stands on: 64 units
    # across. `SPAN` is how far a weapon reaches from there.
    SPAN: float = 104.0

    def __init__(self, weapons: tuple[WeaponArt, ...]) -> None:
        self.weapons: tuple[WeaponArt, ...] = weapons
        edge = line()
        thin = line(1.4)
        skin = cel_round(SKIN[0], SKIN[1], (-3.0, -15.0), 19.0, 0.78)
        hair = cel_round(HAIR[0], HAIR[1], (-4.0, -19.0), 17.0, 0.6)
        tunic = cel(TUNIC[0], TUNIC[1], (-9.0, 2.0), (9.0, 22.0), 0.55)
        boot = cel(BOOT[0], BOOT[1], (0.0, -3.0), (0.0, 3.0), 0.5)
        band = flat(BAND[0])
        dark_band = flat(BAND[1])

        self.shadow: Shape = Shape(oval(0, 27.5, 15, 4.6), flat(0x40101828))
        self.foot: Shape = Shape(oval(0, 0, 5.2, 3.7), boot, edge)
        self.sleeve: Shape = Shape(box(-3.1, -1, 6.2, 12, 3.1), tunic, edge)
        self.hand: Shape = Shape(
            oval(0, 0, 3.1, 3.1), flat(SKIN[0]), thin)
        self.ear: Shape = Shape(oval(0, 0, 3.0, 3.2), flat(SKIN[1]), edge)
        self.knot: Shape = Shape(oval(0, 0, 2.7, 2.7), band, thin)
        self.tail: Shape = Shape(
            poly([(0, -1.6), (11, -3.2), (9, 0), (11.5, 3.0), (0, 1.6)]),
            dark_band, thin)
        self.flash: skia.Paint = skia.Paint(
            ColorFilter=skia.ColorFilters.Blend(
                0xFFFFFFFF, skia.BlendMode.kSrcATop))
        self.trail: skia.Paint = line(9.0, 0x90FFFFFF)
        self.trail.setStrokeCap(skia.Paint.kButt_Cap)
        self.trail_core: skia.Paint = line(3.0, 0xE0FFFFFF)
        self.trail_core.setStrokeCap(skia.Paint.kButt_Cap)
        self.reach: skia.Rect = skia.Rect.MakeLTRB(-1, -1, 1, 1)

        # Seen from the front and from the back.
        self.torso: Shape = Shape(box(-10, 1, 20, 21.5, 7), tunic, edge)
        self.belt: Shape = Shape(box(-10, 13.4, 20, 3.6, 1), flat(BELT))
        self.buckle: Shape = Shape(
            box(-2.3, 12.9, 4.6, 4.6, 1.2), flat(GOLD), thin)
        self.collar: Shape = Shape(
            poly([(-5, 2), (0, 8), (5, 2)]), flat(CREAM), thin)
        self.strap: Shape = Shape(
            poly([(-10, 4), (-6.5, 2), (10, 17), (10, 21)]), flat(BELT))
        self.face: Shape = Shape(oval(0, -11, 14.6, 14.6), skin, edge)
        front_hair = skia.Path()
        front_hair.arcTo(
            skia.Rect.MakeLTRB(-15.8, -27.4, 15.8, 4.2), 172, 196, True)
        for point in ((11.5, -12), (8.5, -8), (4.5, -13), (1, -8.5),
                      (-3, -13.5), (-6.5, -8.5), (-10, -13), (-12.5, -9)):
            front_hair.lineTo(*point)
        front_hair.close()
        self.front_hair: Shape = Shape(front_hair, hair, edge)
        back_hair = skia.Path()
        back_hair.arcTo(
            skia.Rect.MakeLTRB(-15.8, -27.4, 15.8, 4.2), 160, 220, True)
        for point in ((12.5, -1), (9, 4), (5, 0.5), (1.5, 5.5), (-2, 1),
                      (-6, 5), (-9.5, 0.5), (-12.5, -1)):
            back_hair.lineTo(*point)
        back_hair.close()
        self.back_hair: Shape = Shape(back_hair, hair, edge)
        self.front_band: Shape = Shape(
            _band([(-15.4, -17.5), (0, -15.2), (15.4, -17.5)]), band, thin)
        self.eye: Shape = Shape(box(-1.5, -2.9, 3.0, 5.8, 1.5), flat(0xFF1E1B2E))
        self.glint: Shape = Shape(oval(0.3, -1.6, 0.9, 0.9), flat(0xFFFFFFFF))
        self.cheek: Shape = Shape(oval(0, 0, 2.7, 1.6), flat(0x70F08878))
        self.mouth: Shape = Shape(
            curve([(-1.8, 0.4), (0, 1.3), (1.8, 0.4)]), thin)

        # Seen from the side, looking left.
        self.side_torso: Shape = Shape(box(-7.5, 1, 15, 21.5, 6.5), tunic, edge)
        self.side_belt: Shape = Shape(box(-7.5, 13.4, 15, 3.6, 1), flat(BELT))
        self.side_face: Shape = Shape(oval(-1, -11, 14.6, 14.6), skin, edge)
        side_hair = skia.Path()
        side_hair.arcTo(
            skia.Rect.MakeLTRB(-16.8, -27.4, 14.8, 4.2), 200, 222, True)
        for point in ((5, -2.5), (8, -8), (3, -10.5), (0.5, -5.5), (-3.5, -11),
                      (-7.5, -9), (-10, -13.5), (-13.5, -11)):
            side_hair.lineTo(*point)
        side_hair.close()
        self.side_hair: Shape = Shape(side_hair, hair, edge)
        self.side_band: Shape = Shape(
            _band([(-16.2, -17.2), (-1, -18.4), (14.2, -15.5)]), band, thin)
        self.side_mouth: Shape = Shape(
            curve([(-12.5, 0.3), (-10.5, 0.9), (-9, 0.3)]), thin)

    def draw(self, canvas: skia.Canvas, facing: str, stride: float,
             strike: float, weapon: int, flash: bool) -> None:
        # `stride` is where the walk is in its swing, -1 to 1, and 0 when
        # standing. `strike` is how far an attack has got, 0 to 1, and
        # below 0 when there is none. `flash` draws it all white.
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
            self._back(canvas, stride)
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
             turn: float) -> None:
        canvas.save()
        canvas.translate(x, y)
        canvas.rotate(turn)
        self.sleeve.draw(canvas)
        canvas.translate(0.0, 11.5)
        self.hand.draw(canvas)
        canvas.restore()

    def _tails(self, canvas: skia.Canvas, x: float, y: float, turn: float,
               stride: float) -> None:
        self._put(canvas, self.tail, x, y, turn - 14.0 + 10.0 * stride)
        self._put(canvas, self.tail, x, y, turn + 16.0 - 12.0 * stride)

    def _front(self, canvas: skia.Canvas, stride: float, armed: bool) -> None:
        bob = -1.2 * abs(stride)
        self._put(canvas, self.foot, -5.6, 25.0 + 2.4 * stride)
        self._put(canvas, self.foot, 5.6, 25.0 - 2.4 * stride)
        canvas.save()
        canvas.translate(0.0, bob)
        self._arm(canvas, -11.0, 4.5, 10.0 + 22.0 * stride)
        self._arm(canvas, 11.0, 4.5, -10.0 + 22.0 * stride)
        self.torso.draw(canvas)
        self.belt.draw(canvas)
        self.buckle.draw(canvas)
        self.collar.draw(canvas)
        self._tails(canvas, 13.0, -17.0, 8.0, stride)
        self._put(canvas, self.ear, -14.2, -7.0)
        self._put(canvas, self.ear, 14.2, -7.0)
        self.face.draw(canvas)
        self.front_hair.draw(canvas)
        self.front_band.draw(canvas)
        for side in (-1.0, 1.0):
            self._put(canvas, self.eye, side * 5.3, -4.6)
            self._put(canvas, self.glint, side * 5.3, -4.6)
            self._put(canvas, self.cheek, side * 9.4, -0.6)
        self.mouth.draw(canvas)
        canvas.restore()

    def _back(self, canvas: skia.Canvas, stride: float) -> None:
        bob = -1.2 * abs(stride)
        self._put(canvas, self.foot, -5.6, 25.0 - 2.4 * stride)
        self._put(canvas, self.foot, 5.6, 25.0 + 2.4 * stride)
        canvas.save()
        canvas.translate(0.0, bob)
        self._arm(canvas, -11.0, 4.5, 10.0 - 22.0 * stride)
        self._arm(canvas, 11.0, 4.5, -10.0 - 22.0 * stride)
        self.torso.draw(canvas)
        self.strap.draw(canvas)
        self.belt.draw(canvas)
        self._put(canvas, self.ear, -14.2, -7.0)
        self._put(canvas, self.ear, 14.2, -7.0)
        self.back_hair.draw(canvas)
        self.front_band.draw(canvas)
        self._tails(canvas, 0.0, -15.0, 90.0, stride)
        self._put(canvas, self.knot, 0.0, -15.2)
        canvas.restore()

    def _side(self, canvas: skia.Canvas, stride: float, armed: bool) -> None:
        bob = -1.2 * abs(stride)
        self._put(canvas, self.foot, 1.5 - 6.0 * stride,
                  25.0 - 2.0 * max(-stride, 0.0))
        self._put(canvas, self.foot, -1.5 + 6.0 * stride,
                  25.0 - 2.0 * max(stride, 0.0))
        canvas.save()
        canvas.translate(0.0, bob)
        self.side_torso.draw(canvas)
        self.side_belt.draw(canvas)
        self._arm(canvas, 0.5, 4.5, 70.0 if armed else -32.0 * stride)
        self._tails(canvas, 14.0, -15.5, 0.0, stride)
        self.side_face.draw(canvas)
        self._put(canvas, self.ear, 3.5, -6.5)
        self.side_hair.draw(canvas)
        self.side_band.draw(canvas)
        self._put(canvas, self.knot, 14.2, -15.5)
        self._put(canvas, self.eye, -9.4, -4.6)
        self._put(canvas, self.glint, -9.9, -4.6)
        self._put(canvas, self.cheek, -5.6, -0.6)
        self.side_mouth.draw(canvas)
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
                self.reach.setLTRB(-radius, -radius, radius, radius)
                canvas.drawArc(
                    self.reach, -90.0 - SWING, turn + SWING, False, self.trail)
                canvas.drawArc(
                    self.reach, -90.0 + turn, -min(turn + SWING, 40.0), False,
                    self.trail_core)
            canvas.rotate(turn)
        weapon.draw(canvas)
        self.hand.draw(canvas)
        canvas.restore()


def _band(points: list[tuple[float, float]]) -> skia.Path:
    # A ribbon along the points, 4 units wide.
    upper = [(x, y - 2.0) for x, y in points]
    lower = [(x, y + 2.0) for x, y in reversed(points)]
    path = curve(upper)
    path.lineTo(*lower[0])
    for index in range(len(lower) - 1):
        start = lower[index]
        end = lower[index + 1]
        path.quadTo((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.0,
                    end[0], end[1])
    path.close()
    return path
