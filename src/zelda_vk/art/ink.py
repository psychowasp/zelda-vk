from __future__ import annotations

from collections.abc import Sequence

import skia

# How everything of the game is drawn: shapes made once, filled with two
# tones that meet at a hard edge, and lined with one dark colour.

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


def blob(points: Points) -> skia.Path:
    # A closed curve through the points.
    count = len(points)
    path = skia.Path()
    path.moveTo(*points[0])
    for index in range(count):
        before = points[index - 1]
        start = points[index]
        end = points[(index + 1) % count]
        after = points[(index + 2) % count]
        path.cubicTo(
            start[0] + (end[0] - before[0]) / 6,
            start[1] + (end[1] - before[1]) / 6,
            end[0] - (after[0] - start[0]) / 6,
            end[1] - (after[1] - start[1]) / 6,
            end[0], end[1])
    path.close()
    return path


def curve(points: Points) -> skia.Path:
    # An open curve through the points.
    last = len(points) - 1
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
