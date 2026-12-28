from __future__ import annotations

from collections.abc import Sequence
from math import cos, pi, sin

import skia

# How everything of the game is drawn: shapes made once, each in the tones
# of what it is made of, lit from up and to the left, and lined thinly in
# its own dark.

INK: int = 0xFF1E1B2E
Points = Sequence[tuple[float, float]]


def flat(color: int) -> skia.Paint:
    return skia.Paint(Color=color, AntiAlias=True)


def line(width: float = 2.2, color: int = INK) -> skia.Paint:
    return skia.Paint(
        Color=color, AntiAlias=True, Style=skia.Paint.kStroke_Style,
        StrokeWidth=width, StrokeJoin=skia.Paint.kRound_Join,
        StrokeCap=skia.Paint.kRound_Cap)


def cel(light: int, dark: int, start: tuple[float, float],
        end: tuple[float, float], at: float = 0.55) -> skia.Paint:
    # Light from `start`, dark towards `end`, the edge between them `at` of
    # the way.
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(*start), skia.Point(*end)], [light, light, dark, dark],
        [0.0, at, at + 0.02, 1.0]))


def cel_round(light: int, dark: int, center: tuple[float, float],
              radius: float, at: float = 0.7) -> skia.Paint:
    # Light around `center`, dark from `at` of `radius` on.
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(*center), radius, [light, light, dark, dark],
        [0.0, at, at + 0.02, 1.0]))


def glow(color: int, radius: float) -> skia.Paint:
    # A light that fades out, around (0, 0).
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(0.0, 0.0), radius, [color, color & 0x00FFFFFF]))


def white() -> skia.Paint:
    # For a layer: what is drawn in it comes out white, in its own shape.
    return skia.Paint(ColorFilter=skia.ColorFilters.Blend(
        0xFFFFFFFF, skia.BlendMode.kSrcATop))


def oval(x: float, y: float, radius_x: float, radius_y: float) -> skia.Path:
    path = skia.Path()
    path.addOval(skia.Rect.MakeLTRB(
        x - radius_x, y - radius_y, x + radius_x, y + radius_y))
    return path


def box(x: float, y: float, width: float, height: float,
        radius: float = 0.0) -> skia.Path:
    path = skia.Path()
    path.addRoundRect(
        skia.Rect.MakeXYWH(x, y, width, height), radius, radius)
    return path


def poly(points: Points) -> skia.Path:
    path = skia.Path()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    path.close()
    return path


def blob(points: Points, corners: Sequence[int] = ()) -> skia.Path:
    # A closed curve through the points; it turns sharply at those of
    # `corners`.
    count = len(points)
    path = skia.Path()
    path.moveTo(*points[0])
    for index in range(count):
        before = points[index - 1]
        start = points[index]
        end = points[(index + 1) % count]
        after = points[(index + 2) % count]
        out = 0.0 if index in corners else 1.0 / 6.0
        back = 0.0 if (index + 1) % count in corners else 1.0 / 6.0
        path.cubicTo(
            start[0] + (end[0] - before[0]) * out,
            start[1] + (end[1] - before[1]) * out,
            end[0] - (after[0] - start[0]) * back,
            end[1] - (after[1] - start[1]) * back,
            end[0], end[1])
    path.close()
    return path


def curve(points: Points, path: skia.Path | None = None) -> skia.Path:
    # An open curve through the points, added to `path` when there is one.
    last = len(points) - 1
    if path is None:
        path = skia.Path()
    path.moveTo(*points[0])
    for index in range(last):
        before = points[max(index - 1, 0)]
        start = points[index]
        end = points[index + 1]
        after = points[min(index + 2, last)]
        path.cubicTo(
            start[0] + (end[0] - before[0]) / 6,
            start[1] + (end[1] - before[1]) / 6,
            end[0] - (after[0] - start[0]) / 6,
            end[1] - (after[1] - start[1]) / 6,
            end[0], end[1])
    return path


def curves(*lines: Points) -> skia.Path:
    # Several open curves in one path.
    path = skia.Path()
    for points in lines:
        curve(points, path)
    return path


def star(points: int, outer: float, inner: float) -> skia.Path:
    path = skia.Path()
    for index in range(points * 2):
        radius = outer if index % 2 == 0 else inner
        angle = pi * index / points - pi / 2
        if index:
            path.lineTo(radius * cos(angle), radius * sin(angle))
        else:
            path.moveTo(radius * cos(angle), radius * sin(angle))
    path.close()
    return path


def grown(points: Points, center: tuple[float, float],
          by: float) -> list[tuple[float, float]]:
    # The points, `by` times as far from `center`.
    return [(center[0] + (x - center[0]) * by,
             center[1] + (y - center[1]) * by) for x, y in points]


def moved(path: skia.Path, dx: float, dy: float) -> skia.Path:
    copy = skia.Path(path)
    copy.offset(dx, dy)
    return copy


def cut(path: skia.Path, away: skia.Path) -> skia.Path:
    # What of `path` is not in `away`.
    return skia.Op(path, away, skia.PathOp.kDifference_PathOp)


def both(path: skia.Path, other: skia.Path) -> skia.Path:
    # What is in the two of them.
    return skia.Op(path, other, skia.PathOp.kIntersect_PathOp)


def union(path: skia.Path, other: skia.Path) -> skia.Path:
    # What is in either of them, as one shape.
    return skia.Op(path, other, skia.PathOp.kUnion_PathOp)


class Shape:
    # A path with what fills it and what lines it.
    __slots__ = ("fill", "outline", "path")

    def __init__(self, path: skia.Path, fill: skia.Paint,
                 outline: skia.Paint | None = None) -> None:
        self.path: skia.Path = path
        self.fill: skia.Paint = fill
        self.outline: skia.Paint | None = outline

    def draw(self, canvas: skia.Canvas) -> None:
        canvas.drawPath(self.path, self.fill)
        if self.outline is not None:
            canvas.drawPath(self.path, self.outline)


def stroke(points: Points, width: float, color: int) -> Shape:
    # A line through the points, for a fold or a strand.
    return Shape(curve(points), line(width, color))


# The colours of one material: where the light falls on it, what it is,
# where it is turned away from the light, and the line around it.
Tone = tuple[int, int, int, int]


class Form:
    # A shape with a body to it: lit along the edge that faces the light,
    # `lit` wide, dark on the side that is turned away from it, `shade`
    # wide, and lined `width` thick in its own dark. The lit and the dark
    # part are cut out of the shape once, when it is made.
    __slots__ = ("base", "dark", "dark_path", "light", "light_path",
                 "outline", "path")

    def __init__(self, path: skia.Path, tone: Tone, lit: float = 1.2,
                 shade: float = 2.2, width: float = 1.1) -> None:
        self.path: skia.Path = path
        self.base: skia.Paint = flat(tone[1])
        self.light: skia.Paint = flat(tone[0])
        self.dark: skia.Paint = flat(tone[2])
        self.light_path: skia.Path | None = (
            cut(path, moved(path, lit * 0.8, lit)) if lit else None)
        self.dark_path: skia.Path | None = (
            cut(path, moved(path, -shade, -shade * 0.7)) if shade else None)
        self.outline: skia.Paint | None = (
            line(width, tone[3]) if width else None)

    def draw(self, canvas: skia.Canvas) -> None:
        canvas.drawPath(self.path, self.base)
        if self.dark_path is not None:
            canvas.drawPath(self.dark_path, self.dark)
        if self.light_path is not None:
            canvas.drawPath(self.light_path, self.light)
        if self.outline is not None:
            canvas.drawPath(self.path, self.outline)
