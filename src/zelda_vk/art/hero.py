from __future__ import annotations

import skia

from .ink import (
    Form, Points, Shape, Tone, blob, both, box, curves, cut, flat, glow,
    grown, line, moved, oval, union, white)
from .weapons import WeaponArt

ROBE: Tone = (0xFF7FADF7, 0xFF4676DE, 0xFF2E50B0, 0xFF1B2D75)
TRIM: Tone = (0xFFFFEBAE, 0xFFF5C257, 0xFFCE8C2C, 0xFF7A4A13)
SKIN: Tone = (0xFFFFECD8, 0xFFFDD6B2, 0xFFEBAF89, 0xFF9C5E40)
HAIR: Tone = (0xFFF3A15E, 0xFFD06A33, 0xFF9E4521, 0xFF5E2613)
SASH: Tone = (0xFFFFA869, 0xFFEE6C33, 0xFFBE4720, 0xFF702612)
BOOT: Tone = (0xFFBB8656, 0xFF8F5F3B, 0xFF653D23, 0xFF3A2113)
DEEP: int = 0xFF172252
EYE: int = 0xFF2A1D38
IRIS: int = 0xFF4F86E0

# The arm that holds the weapon, for each side he is seen from (the side
# is drawn looking left): where its shoulder is, how far it is turned from
# hanging down when it is held straight out ahead, and when a swing starts
# and ends. The weapon is in its hand, and goes where the arm takes it.
SHOULDER: dict[str, tuple[float, float]] = {
    "front": (-10.6, -2.6), "back": (10.6, -2.6), "side": (0.8, -2.6)}
AHEAD: dict[str, float] = {"front": 0.0, "back": 180.0, "side": 90.0}
SWING: dict[str, tuple[float, float]] = {
    "front": (64.0, -64.0), "back": (244.0, 116.0), "side": (168.0, 34.0)}
# The wrist: how far the weapon hangs back behind the arm when a swing
# starts, and how far it is ahead of it at the end.
LAG: float = 34.0
LEAD: float = 22.0
# How long an arm is, from the shoulder to the hand, and its sleeve.
ARM: float = 12.9
CUFF: float = 12.2

# The robe from the front, below its hood: narrow at the shoulders, wide
# at the hem, which waves.
BODY: Points = (
    (-8.0, -9.0), (-10.6, -4.0), (-11.6, 4.0), (-12.6, 12.0), (-14.2, 21.0),
    (-9.5, 22.6), (-4.6, 21.4), (0.0, 22.8), (4.6, 21.4), (9.5, 22.6),
    (14.2, 21.0), (12.6, 12.0), (11.6, 4.0), (10.6, -4.0), (8.0, -9.0))
# Its hood, up, with the point of it standing at the top.
HOOD: Points = (
    (-6.5, -31.0), (-11.3, -25.6), (-12.9, -18.0), (-12.2, -11.0),
    (-9.0, -6.4), (0.0, -4.4), (9.0, -6.4), (12.2, -11.0), (12.9, -18.0),
    (11.3, -25.6), (6.5, -31.0), (2.8, -34.6), (-0.6, -32.8))
# The same from behind, where the point leans the other way.
BACK_HOOD: Points = tuple((-x, y) for x, y in HOOD)
# What the hood leaves open, and the face in it.
OPENING: Points = (
    (0.0, -27.4), (-6.4, -25.2), (-9.4, -19.5), (-8.8, -13.2), (-4.8, -8.6),
    (0.0, -6.0), (4.8, -8.6), (8.8, -13.2), (9.4, -19.5), (6.4, -25.2))
FACE: Points = (
    (0.0, -25.0), (-7.4, -21.6), (-8.6, -15.0), (-6.0, -10.0), (0.0, -8.2),
    (6.0, -10.0), (8.6, -15.0), (7.4, -21.6))
FRINGE: Points = (
    (-9.6, -18.4), (-8.8, -22.8), (-5.6, -26.0), (0.0, -27.4), (5.6, -26.0),
    (8.8, -22.8), (9.6, -18.4), (5.2, -21.8), (3.0, -18.2), (0.2, -22.4),
    (-2.6, -18.4), (-4.8, -21.8))
SLEEVE: Points = (
    (0.0, -2.8), (-2.9, -1.2), (-3.6, 4.5), (-5.4, 10.6), (0.0, 12.2),
    (5.4, 10.6), (3.6, 4.5), (2.9, -1.2))
BELT: Points = (
    (-15.0, 5.4), (0.0, 7.0), (15.0, 5.4), (15.0, 9.2), (0.0, 10.8),
    (-15.0, 9.2))
TAIL: Points = ((-1.3, 0.0), (1.3, 0.0), (2.7, 9.6), (0.5, 8.0), (-1.7, 10.2))

# All of it from the side, looking left.
SIDE_BODY: Points = (
    (-5.6, -9.0), (-7.6, -3.0), (-8.6, 6.0), (-11.0, 21.0), (-5.4, 22.5),
    (0.4, 21.6), (6.2, 22.7), (12.8, 21.4), (9.8, 6.0), (8.0, -3.0),
    (5.8, -9.0))
SIDE_HOOD: Points = (
    (-8.8, -29.8), (-5.4, -24.2), (-3.6, -17.6), (-4.8, -11.6), (-8.4, -7.0),
    (0.0, -4.6), (7.6, -6.6), (12.0, -12.0), (13.4, -19.5), (13.2, -25.6),
    (11.4, -30.2), (12.2, -35.0), (7.0, -33.0), (1.0, -33.6), (-4.4, -32.6))
SIDE_FACE: Points = (
    (-3.0, -26.5), (-9.2, -24.8), (-11.4, -20.0), (-11.9, -16.6),
    (-13.5, -14.4), (-12.0, -12.8), (-11.8, -10.8), (-10.2, -8.6),
    (-6.0, -7.6), (-2.0, -10.0), (-1.0, -18.0))
SIDE_FRINGE: Points = (
    (-3.0, -28.0), (-9.6, -26.6), (-12.4, -22.6), (-12.8, -18.6),
    (-10.6, -20.6), (-9.8, -16.8), (-7.6, -20.2), (-5.6, -16.2),
    (-3.6, -19.5), (-2.0, -22.0))
SIDE_BOOT: Points = (
    (-5.4, 1.0), (-3.4, -2.2), (0.8, -3.0), (3.4, -1.4), (3.6, 2.0),
    (-1.0, 2.9), (-5.0, 2.6))


def _ease(t: float) -> float:
    return 1.0 - (1.0 - t) * (1.0 - t)


class HeroArt:
    # The hero, drawn around the middle of the square he stands on, which
    # is 64 units across: a boy in one long blue robe, its hood up over
    # his head, a sash around it, and whatever weapon he holds. `SPAN` is
    # how far a weapon reaches from the middle.
    SPAN: float = 104.0

    def __init__(self, weapons: tuple[WeaponArt, ...]) -> None:
        self.weapons: tuple[WeaponArt, ...] = weapons
        self.flash: skia.Paint = white()
        self.trail: skia.Paint = line(9.0, 0x90FFFFFF)
        self.trail.setStrokeCap(skia.Paint.kButt_Cap)
        self.trail_core: skia.Paint = line(3.0, 0xE0FFFFFF)
        self.trail_core.setStrokeCap(skia.Paint.kButt_Cap)
        self.arc: skia.Rect = skia.Rect.MakeLTRB(-1, -1, 1, 1)
        self.ground: skia.Paint = glow(0x70101828, 15.0)
        self.spark: skia.Paint = glow(0xFFFFF2B8, 1.0)
        cast = flat(0x5A16215A)
        fold = line(0.8, ROBE[2])

        # What every side of him has.
        sleeve = blob(SLEEVE, (3, 5))
        self.sleeve: Form = Form(sleeve, ROBE, 1.0, 1.7)
        self.cuff: Form = Form(
            cut(sleeve, moved(sleeve, 0.0, -2.0)), TRIM, 0.5, 0.8, 0.7)
        self.hand: Form = Form(oval(0, 0, 2.3, 2.1), SKIN, 0.6, 0.9, 0.9)
        # Closed around what it holds.
        self.fist: Form = Form(box(-3.3, -2.9, 6.6, 5.8, 2.6), SKIN, 0.7, 1.1,
                               0.9)
        self.knuckles: Shape = Shape(
            curves(((-3.0, -0.9), (3.0, -0.9)), ((-3.0, 1.0), (3.0, 1.0))),
            line(0.6, SKIN[2]))
        self.boot: Form = Form(oval(0, 0, 4.3, 3.2), BOOT, 0.9, 1.4)
        self.tail: Form = Form(blob(TAIL, (0, 1, 2, 3, 4)), SASH, 0.6, 1.0, 0.8)
        self.knot: Form = Form(oval(0, 0, 2.4, 2.1), SASH, 0.6, 0.9, 0.8)
        eye = oval(0, 0, 1.9, 2.6)
        self.eye: Shape = Shape(eye, flat(EYE))
        self.iris: Shape = Shape(cut(eye, moved(eye, 0.0, -1.9)), flat(IRIS))
        self.glint: Shape = Shape(
            oval(-0.55, -1.0, 0.8, 0.95), flat(0xFFFFFFFF))
        self.lash: Shape = Shape(
            curves(((-1.9, -1.5), (0.0, -2.75), (1.9, -1.5))),
            line(0.7, EYE))
        self.cheek: Shape = Shape(oval(0, 0, 1.8, 1.1), flat(0x60FF7868))

        # Seen from the front.
        body = blob(BODY, (4, 10))
        hood = blob(HOOD, (11,))
        opening = blob(OPENING, (5,))
        belt = blob(BELT, (0, 2, 3, 5))
        self.robe: Form = Form(union(hood, body), ROBE, 1.3, 2.8)
        self.under: Shape = Shape(
            cut(both(body, moved(hood, 0.6, 2.6)), hood), cast)
        self.hem: Form = Form(
            cut(body, moved(body, 0.0, -2.4)), TRIM, 0.5, 0.9, 0.7)
        self.sash: Form = Form(both(body, belt), SASH, 0.7, 1.5, 0.8)
        self.folds: Shape = Shape(curves(
            ((-5.2, 11.6), (-6.4, 16.5), (-6.2, 20.4)),
            ((4.6, 11.6), (5.8, 16.0), (5.6, 20.2)),
            ((-0.4, 11.8), (-0.9, 15.0)),
            ((-8.4, 0.0), (-7.8, 4.6)), ((8.0, 1.0), (7.5, 5.0))), fold)
        self.edge: Form = Form(
            both(body, box(-0.75, -5.0, 1.5, 28.0)), TRIM, 0.4, 0.5, 0.6)
        self.rim: Form = Form(
            cut(blob(grown(OPENING, (0.0, -17.4), 1.11), (5,)), opening),
            TRIM, 0.4, 0.5, 0.6)
        self.inside: Shape = Shape(opening, flat(DEEP))
        self.face: Form = Form(
            both(blob(FACE), opening), SKIN, 0.0, 1.4, 0.0)
        self.fringe: Form = Form(
            both(blob(FRINGE, (0, 6, 8, 10)), opening), HAIR, 1.0, 0.0, 0.8)
        self.shaded: Shape = Shape(
            cut(opening, moved(opening, 1.0, 3.2)), flat(0x4418164A))
        self.mouth: Shape = Shape(
            curves(((-1.6, -10.5), (0.0, -9.7), (1.6, -10.5))),
            line(0.8, SKIN[3]))
        self.clasp: Form = Form(oval(0, -5.4, 2.0, 2.0), TRIM, 0.5, 0.7, 0.7)
        self.gem: Shape = Shape(oval(0, -5.4, 0.9, 0.9), flat(0xFFE5484D))

        # Seen from behind.
        back = blob(BACK_HOOD, (11,))
        self.back: Form = Form(union(back, body), ROBE, 1.3, 2.8)
        self.back_under: Shape = Shape(
            cut(both(body, moved(back, 0.6, 2.6)), back), cast)
        self.back_folds: Shape = Shape(curves(
            ((-1.6, -31.0), (0.5, -19.0), (0.0, -6.4)),
            ((-7.6, -24.0), (-9.0, -17.0), (-8.0, -10.6)),
            ((7.6, -24.0), (9.0, -17.0), (8.0, -10.6)),
            ((-5.2, 11.6), (-6.4, 16.5), (-6.2, 20.4)),
            ((4.6, 11.6), (5.8, 16.0), (5.6, 20.2)),
            ((0.0, 11.8), (0.5, 16.0), (0.2, 20.6)),
            ((-6.0, -1.0), (-5.2, 5.4)), ((6.0, -1.0), (5.2, 5.4))), fold)

        # Seen from the side, looking left.
        body = blob(SIDE_BODY, (3, 7))
        hood = blob(SIDE_HOOD, (0, 4, 11))
        face = blob(SIDE_FACE)
        self.side: Form = Form(union(hood, body), ROBE, 1.3, 2.8)
        self.side_under: Shape = Shape(
            cut(both(body, moved(hood, 0.6, 2.6)), hood), cast)
        self.side_hem: Form = Form(
            cut(body, moved(body, 0.0, -2.4)), TRIM, 0.5, 0.9, 0.7)
        self.side_sash: Form = Form(both(body, belt), SASH, 0.7, 1.5, 0.8)
        self.side_folds: Shape = Shape(curves(
            ((-4.4, 11.6), (-5.8, 16.5), (-5.6, 20.6)),
            ((5.0, 11.6), (7.4, 16.0), (8.0, 20.4)),
            ((6.0, -5.0), (9.4, -9.0), (11.6, -14.0))), fold)
        self.side_rim: Form = Form(
            both(cut(hood, moved(hood, 1.5, 0.0)),
                 box(-14.0, -29.9, 12.0, 23.6)), TRIM, 0.4, 0.0, 0.6)
        self.side_face: Form = Form(face, SKIN, 0.0, 0.0, 0.9)
        self.side_fringe: Form = Form(
            blob(SIDE_FRINGE, (3, 5, 7)), HAIR, 1.0, 0.0, 0.8)
        self.side_shaded: Shape = Shape(
            cut(both(face, moved(hood, -2.6, 1.6)), hood), flat(0x4418164A))
        self.side_mouth: Shape = Shape(
            curves(((-11.6, -10.7), (-10.1, -10.1))), line(0.8, SKIN[3]))
        self.side_boot: Form = Form(blob(SIDE_BOOT), BOOT, 0.9, 1.3)

    def draw(self, canvas: skia.Canvas, facing: str, stride: float,
             strike: float, weapon: int, flash: bool) -> None:
        # `stride` is where the walk is in its swing, -1 to 1, and 0 when
        # standing. `strike` is how far an attack or a spell has got, 0 to
        # 1, and below 0 when there is none; `weapon` is which one is
        # held, below 0 for none. `flash` draws it all white.
        if flash:
            canvas.saveLayer(None, self.flash)
        canvas.save()
        canvas.translate(0.0, 27.4)
        canvas.scale(1.0, 0.3)
        canvas.drawCircle(0.0, 0.0, 15.0, self.ground)
        canvas.restore()
        canvas.save()
        if facing == "right":
            canvas.scale(-1.0, 1.0)
        if facing in ("left", "right"):
            self._side(canvas, stride, strike, weapon)
        elif facing == "up":
            self._back(canvas, stride, strike, weapon)
        else:
            self._front(canvas, stride, strike, weapon)
        canvas.restore()
        if flash:
            canvas.restore()

    def _put(self, canvas: skia.Canvas, shape: Shape | Form, x: float,
             y: float, turn: float = 0.0) -> None:
        canvas.save()
        canvas.translate(x, y)
        if turn:
            canvas.rotate(turn)
        shape.draw(canvas)
        canvas.restore()

    def _arm(self, canvas: skia.Canvas, x: float, y: float,
             turn: float) -> None:
        # An arm that hangs from the shoulder at (x, y).
        canvas.save()
        canvas.translate(x, y)
        canvas.rotate(turn)
        canvas.translate(0.0, ARM)
        self.hand.draw(canvas)
        canvas.translate(0.0, -ARM)
        self.sleeve.draw(canvas)
        self.cuff.draw(canvas)
        canvas.restore()

    def _wield(self, canvas: skia.Canvas, view: str, strike: float,
               index: int) -> None:
        # The arm that strikes, and what its hand holds. A weapon that is
        # swung goes round with the arm, from the shoulder; one that is
        # pushed goes out with it; with none, a spell lights the hand.
        weapon = self.weapons[index] if index >= 0 else None
        went = _ease(min(strike * 1.6, 1.0))
        reach = ARM
        wrist = 0.0
        canvas.save()
        canvas.translate(*SHOULDER[view])
        if weapon is None or weapon.thrust:
            # Drawn back to the body, then out.
            turn = AHEAD[view]
            reach = ARM * (0.6 + 0.55 * went)
        else:
            start, end = SWING[view]
            way = 1.0 if start > end else -1.0
            turn = start + (end - start) * went
            wrist = way * (LAG - (LAG + LEAD) * went)
            if strike < 0.75:
                # What the blade has gone through, from where it started.
                radius = ARM + weapon.reach * 0.84
                first = start + way * LAG * 0.8 + 90.0
                now = turn + wrist * 0.8 + 90.0
                self.arc.setLTRB(-radius, -radius, radius, radius)
                canvas.drawArc(self.arc, first, now - first, False, self.trail)
                canvas.drawArc(
                    self.arc, now, max(min(first - now, 40.0), -40.0), False,
                    self.trail_core)
        canvas.rotate(turn)
        if weapon is not None:
            # Its grip is where the hand is; it points on from the arm.
            canvas.save()
            canvas.translate(0.0, reach)
            canvas.rotate(180.0 + wrist)
            weapon.draw(canvas)
            canvas.restore()
        canvas.save()
        canvas.scale(1.0, (reach - 1.6) / CUFF)
        self.sleeve.draw(canvas)
        self.cuff.draw(canvas)
        canvas.restore()
        canvas.translate(0.0, reach)
        if weapon is None:
            canvas.save()
            glow = 5.0 + 7.0 * went
            canvas.scale(glow, glow)
            canvas.drawCircle(0.0, 0.0, 1.0, self.spark)
            canvas.restore()
            self.hand.draw(canvas)
        else:
            # Closed around the grip, over it.
            canvas.rotate(wrist)
            self.fist.draw(canvas)
            self.knuckles.draw(canvas)
        canvas.restore()

    def _sway(self, canvas: skia.Canvas, stride: float) -> None:
        # A walk rocks him a little, about his middle, and lifts him.
        canvas.translate(0.0, -1.0 * abs(stride))
        canvas.translate(0.0, -2.0)
        canvas.skew(0.045 * stride, 0.0)
        canvas.translate(0.0, 2.0)

    def _tails(self, canvas: skia.Canvas, x: float, y: float,
               stride: float) -> None:
        self._put(canvas, self.tail, x - 0.6, y, 10.0 + 13.0 * stride)
        self._put(canvas, self.tail, x + 0.6, y, -12.0 + 9.0 * stride)
        self._put(canvas, self.knot, x, y)

    def _eye(self, canvas: skia.Canvas, x: float, y: float,
             side: float) -> None:
        # `side` is 1 for his left eye, which is on the right, and -1 for
        # the other; the light is in the same place in the two of them.
        canvas.save()
        canvas.translate(x, y)
        canvas.save()
        canvas.scale(side, 1.0)
        self.eye.draw(canvas)
        self.iris.draw(canvas)
        self.lash.draw(canvas)
        canvas.restore()
        self.glint.draw(canvas)
        canvas.restore()

    def _feet(self, canvas: skia.Canvas, stride: float) -> None:
        for side in (-1.0, 1.0):
            self._put(canvas, self.boot, side * 5.2,
                      24.5 + 2.2 * stride * side)

    def _front(self, canvas: skia.Canvas, stride: float, strike: float,
               weapon: int) -> None:
        armed = strike >= 0.0
        self._feet(canvas, -stride)
        canvas.save()
        self._sway(canvas, stride)
        self.robe.draw(canvas)
        self.under.draw(canvas)
        self.folds.draw(canvas)
        self.edge.draw(canvas)
        self.hem.draw(canvas)
        self.sash.draw(canvas)
        self._tails(canvas, 6.4, 8.2, stride)
        if not armed:
            self._arm(canvas, -10.6, -2.6, 10.0 + 9.0 * stride)
        self._arm(canvas, 10.6, -2.6, -10.0 + 9.0 * stride)
        self.inside.draw(canvas)
        self.face.draw(canvas)
        self.fringe.draw(canvas)
        self.shaded.draw(canvas)
        self._eye(canvas, -4.2, -14.0, -1.0)
        self._eye(canvas, 4.2, -14.0, 1.0)
        self._put(canvas, self.cheek, -6.3, -11.0)
        self._put(canvas, self.cheek, 6.3, -11.0)
        self.mouth.draw(canvas)
        self.rim.draw(canvas)
        self.clasp.draw(canvas)
        self.gem.draw(canvas)
        if armed:
            # Out ahead of him, which is nearer than he is.
            self._wield(canvas, "front", strike, weapon)
        canvas.restore()

    def _back(self, canvas: skia.Canvas, stride: float, strike: float,
              weapon: int) -> None:
        armed = strike >= 0.0
        self._feet(canvas, stride)
        canvas.save()
        self._sway(canvas, -stride)
        if armed:
            # Out ahead of him, which is behind what is seen of him.
            self._wield(canvas, "back", strike, weapon)
        self.back.draw(canvas)
        self.back_under.draw(canvas)
        self.back_folds.draw(canvas)
        self.hem.draw(canvas)
        self.sash.draw(canvas)
        self._tails(canvas, -6.4, 8.2, -stride)
        self._arm(canvas, -10.6, -2.6, 10.0 - 9.0 * stride)
        if not armed:
            self._arm(canvas, 10.6, -2.6, -10.0 - 9.0 * stride)
        canvas.restore()

    def _side(self, canvas: skia.Canvas, stride: float, strike: float,
              weapon: int) -> None:
        for side in (1.0, -1.0):
            reach = 5.6 * stride * side
            lift = 2.0 * max(-stride * side, 0.0)
            self._put(canvas, self.side_boot, reach - 0.6, 24.6 - lift)
        canvas.save()
        canvas.translate(0.0, -1.0 * abs(stride))
        self.side_face.draw(canvas)
        self.side_fringe.draw(canvas)
        self.side.draw(canvas)
        self.side_shaded.draw(canvas)
        self.side_rim.draw(canvas)
        self._eye(canvas, -8.8, -15.2, -1.0)
        self._put(canvas, self.cheek, -6.6, -12.0)
        self.side_mouth.draw(canvas)
        self.side_under.draw(canvas)
        self.side_folds.draw(canvas)
        self.side_hem.draw(canvas)
        self.side_sash.draw(canvas)
        self._tails(canvas, 1.2, 8.4, stride)
        if strike >= 0.0:
            self._wield(canvas, "side", strike, weapon)
        else:
            self._arm(canvas, 0.8, -2.6, 4.0 - 26.0 * stride)
        canvas.restore()
