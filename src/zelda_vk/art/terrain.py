from __future__ import annotations

from math import sin

import skia

from .ink import blob

# The ground of the map: what the terrain layer says of each half of a
# tile, made into smooth shapes. Skia draws them once, as masks; the
# shader of the ground paints the land, the shore and the water from them.

WATER: str = "0"
GRASS: str = "1"
PATH: str = "2"
SAND: str = "3"
DUNE: str = "4"
SNOW: str = "5"
CLIFF: str = "6"
WOOD: str = "7"
STEPS: str = "8"
LAND: str = GRASS + PATH + SAND + DUNE + SNOW + CLIFF + STEPS

Loop = list[tuple[float, float]]
Box = tuple[float, float, float, float]

# How far the bridge reaches onto the land at its ends.
REST: float = 24.0


def loops(rows: list[list[str]], kinds: str) -> list[Loop]:
    # Around every patch of the kinds: the middles of the sides of its
    # cells that face another kind, one after the other, the patch on the
    # right hand. A hole in a patch goes round the other way.
    height = len(rows)
    width = len(rows[0])
    inside = [[cell in kinds for cell in row] for row in rows]
    # From the corner a side starts at, to the ones such sides end at.
    sides: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for y in range(height):
        row = inside[y]
        for x in range(width):
            if not row[x]:
                continue
            if y == 0 or not inside[y - 1][x]:
                sides.setdefault((x, y), []).append((x + 1, y))
            if x == width - 1 or not row[x + 1]:
                sides.setdefault((x + 1, y), []).append((x + 1, y + 1))
            if y == height - 1 or not inside[y + 1][x]:
                sides.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if x == 0 or not row[x - 1]:
                sides.setdefault((x, y + 1), []).append((x, y))
    found: list[Loop] = []
    while sides:
        first = start = next(iter(sides))
        end = _take(sides, start, 0)
        loop: Loop = []
        while True:
            loop.append(((start[0] + end[0]) / 2, (start[1] + end[1]) / 2))
            if end == first:
                break
            ends = sides[end]
            index = 0
            if len(ends) > 1:
                # Two patches meet at this corner: on round the same one,
                # with a turn to the right.
                index = ends.index((end[0] - (end[1] - start[1]),
                                    end[1] + (end[0] - start[0])))
            start, end = end, _take(sides, end, index)
        found.append(loop)
    return found


def _take(sides: dict[tuple[int, int], list[tuple[int, int]]],
          start: tuple[int, int], index: int) -> tuple[int, int]:
    ends = sides[start]
    end = ends.pop(index)
    if not ends:
        del sides[start]
    return end


def eased(loop: Loop, size: float, wobble: float) -> Loop:
    # The loop in units of the world: its steps worn down, and its line
    # uneven as a shore is. The same place is moved the same way whichever
    # loop it is on, so two that share a border still do.
    points = loop
    for _ in range(2):
        count = len(points)
        points = [
            ((points[index - 1][0] + 2.0 * points[index][0]
              + points[(index + 1) % count][0]) / 4.0,
             (points[index - 1][1] + 2.0 * points[index][1]
              + points[(index + 1) % count][1]) / 4.0)
            for index in range(count)]
    worn: Loop = []
    for x, y in points:
        x *= size
        y *= size
        worn.append((x + wobble * sin(x * 0.071 + y * 0.113),
                     y + wobble * sin(x * 0.093 - y * 0.057 + 1.7)))
    return worn


def region(rows: list[list[str]], kinds: str, size: float,
           wobble: float = 5.0) -> skia.Path:
    # Every patch of the kinds as one shape, in units of the world from
    # the top of the map down.
    path = skia.Path()
    for loop in loops(rows, kinds):
        path.addPath(blob(eased(loop, size, wobble)))
    return path


def bounds(rows: list[list[str]], kinds: str, size: float) -> Box:
    # The left, top, width and height of what holds every cell of the
    # kinds.
    left = top = 1 << 30
    right = bottom = -1
    for y, row in enumerate(rows):
        for x, cell in enumerate(row):
            if cell in kinds:
                left = min(left, x)
                right = max(right, x)
                top = min(top, y)
                bottom = max(bottom, y)
    return (left * size, top * size, (right + 1 - left) * size,
            (bottom + 1 - top) * size)


def _mask(color: int, blur: float) -> skia.Paint:
    # Adds to one colour of the masks, with an edge `blur` units soft.
    return skia.Paint(
        Color=color, AntiAlias=True, BlendMode=skia.BlendMode.kPlus,
        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))


class Terrain:
    # The masks of the ground, two panels side by side. In the first: red
    # is land, green the same with an edge so soft that it tells how far
    # the shore is, blue is snow and the cliff it lies on. In the second:
    # red is path, green sand, blue the dunes on it. A unit of the masks
    # is SHRINK units of the world.
    SHRINK: float = 4.0
    GAP: float = 8.0
    # How soft the edge of a mask is, in units of the world. The shader
    # knows these.
    EDGE: float = 6.0
    SHORE: float = 30.0

    def __init__(self, rows: list[list[str]], size: float) -> None:
        self.width: float = len(rows[0]) * size
        self.height: float = len(rows) * size
        self.panel_width: float = self.width / self.SHRINK
        self.sheet_width: float = 2.0 * self.panel_width + self.GAP
        self.sheet_height: float = self.height / self.SHRINK
        # Of the sheet's width: what a panel takes, and where the second
        # one starts.
        self.share: float = self.panel_width / self.sheet_width
        self.second: float = (self.panel_width + self.GAP) / self.sheet_width
        # What was built on the ground: from the top of the map down.
        self.wall: Box = bounds(rows, CLIFF + STEPS, size)
        self.stairs: Box = bounds(rows, STEPS, size)
        left, top, width, height = bounds(rows, WOOD, size)
        self.bridge: Box = (left, top - REST, width, height + 2.0 * REST)

        land = region(rows, LAND, size)
        red, green, blue = 0xFFFF0000, 0xFF00FF00, 0xFF0000FF
        edge = self.EDGE
        self.panels: tuple[tuple[tuple[skia.Path, skia.Paint], ...], ...] = (
            ((land, _mask(red, edge)),
             (land, _mask(green, self.SHORE)),
             (region(rows, SNOW + CLIFF + STEPS, size),
              _mask(blue, edge))),
            ((region(rows, PATH, size), _mask(red, edge)),
             (region(rows, SAND + DUNE, size), _mask(green, edge)),
             (region(rows, DUNE, size), _mask(blue, edge))))
        self._panel: skia.Rect = skia.Rect.MakeWH(
            self.panel_width, self.sheet_height)

    def draw(self, canvas: skia.Canvas) -> None:
        # Onto a canvas whose units are those of the sheet.
        canvas.clear(0xFF000000)
        shrink = 1.0 / self.SHRINK
        for index, layers in enumerate(self.panels):
            canvas.save()
            canvas.translate(index * (self.panel_width + self.GAP), 0.0)
            canvas.clipRect(self._panel)
            canvas.scale(shrink, shrink)
            for path, paint in layers:
                canvas.drawPath(path, paint)
            canvas.restore()
