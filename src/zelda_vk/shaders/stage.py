from pyspirv import *  # type: ignore

# Everything that stands on the map, drawn in one go: each is a rectangle of
# the world that shows a rectangle of the sheet Skia drew the pictures on.
# The first of the list is not one of them: it is what the camera shows and
# how large the sheet is.

QUAD = [float2(0.0, 0.0), float2(1.0, 0.0), float2(1.0, 1.0),
        float2(0.0, 0.0), float2(1.0, 1.0), float2(0.0, 1.0)]


class Stand:
    place: float4   # left, bottom, width, height, in units of the world
    cell: float4    # left, top, width, height of its picture, 0 to 1


class Seen:
    position: float4
    at: float2


def vertex(vertex_index: int, instance_index: int, resolution: float2,
           stands: list[Stand]) -> Seen:
    view = stands[0].place
    sheet = stands[0].cell.xy
    stand = stands[instance_index + 1]
    corner = QUAD[vertex_index]
    # Pixels to a unit. The sheet has as many: put on whole pixels, a pixel
    # of the sheet is a pixel of the screen, and the picture is as sharp as
    # Skia drew it.
    scale = resolution / view.zw
    spot = (floor((stand.place.xy - view.xy) * scale + 0.5)
            + corner * stand.place.zw * scale)
    texel = (floor(stand.cell.xy * sheet + 0.5)
             + float2(corner.x, 1.0 - corner.y) * stand.cell.zw * sheet)
    return Seen(float4(spot / resolution * 2.0 - 1.0, 0.0, 1.0),
                at=float2(texel.x / sheet.x, 1.0 - texel.y / sheet.y))


def fragment(at: float2, pictures: Texture) -> float4:
    return pictures(at)
