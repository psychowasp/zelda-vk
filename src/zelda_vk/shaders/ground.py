from pyspirv import *  # type: ignore

# The ground of the map, all the camera shows of it in one pass: the sea
# that moves, the shore, and the land in its kinds. Where each begins is
# read from masks Skia drew once; everything else is worked out here, and
# is as sharp in a window of any size.

QUAD = [float2(0.0, 0.0), float2(1.0, 0.0), float2(1.0, 1.0),
        float2(0.0, 0.0), float2(1.0, 1.0), float2(0.0, 1.0)]

# How fast a mask rises across its edge, for a unit of the world: its edge
# is 6 units soft.
SLOPE = 0.0665
# Half of how wide the line round a kind of ground is, in the mask.
RIM = 0.07
# What a kind of ground that ends where the land does is let out by, so
# that none of what is under it shows along the shore.
GROW = 0.3
# How far the light, from up and to the left, reaches over an edge.
LIGHT = 6.0
# How tall the side of the land is, seen above the water.
BANK = 20.0

SEA = float3(0.31, 0.69, 0.91)
DEEP = float3(0.25, 0.62, 0.88)
SHALLOW = float3(0.50, 0.83, 0.95)
FOAM = float3(0.95, 0.99, 1.0)
GLINT = float3(0.72, 0.92, 0.98)

MEADOW = float3(0.60, 0.79, 0.35)
MEADOW_LIGHT = float3(0.68, 0.85, 0.41)
MEADOW_DARK = float3(0.53, 0.73, 0.31)
MEADOW_BLADE = float3(0.42, 0.63, 0.27)
MEADOW_LINE = float3(0.27, 0.45, 0.20)

EARTH = float3(0.66, 0.46, 0.28)
EARTH_DARK = float3(0.49, 0.32, 0.20)
EARTH_LINE = float3(0.28, 0.17, 0.12)

DIRT = float3(0.82, 0.65, 0.46)
DIRT_LIGHT = float3(0.89, 0.75, 0.56)
DIRT_DARK = float3(0.70, 0.53, 0.36)
DIRT_LINE = float3(0.47, 0.33, 0.21)

SAND = float3(0.96, 0.84, 0.61)
SAND_LIGHT = float3(0.99, 0.91, 0.73)
SAND_DARK = float3(0.89, 0.74, 0.50)
SAND_LINE = float3(0.62, 0.44, 0.25)
SAND_BANK = float3(0.85, 0.61, 0.37)
SAND_BANK_DARK = float3(0.70, 0.45, 0.26)

DUNE = float3(0.95, 0.68, 0.40)
DUNE_LIGHT = float3(0.99, 0.79, 0.52)
DUNE_DARK = float3(0.84, 0.54, 0.30)
DUNE_LINE = float3(0.56, 0.32, 0.16)

SNOW = float3(0.93, 0.96, 1.0)
SNOW_LIGHT = float3(1.0, 1.0, 1.0)
SNOW_DARK = float3(0.79, 0.86, 0.97)
SNOW_LINE = float3(0.48, 0.58, 0.77)

ROCK = float3(0.47, 0.55, 0.52)
ROCK_LIGHT = float3(0.58, 0.66, 0.61)
ROCK_DARK = float3(0.36, 0.43, 0.42)
ROCK_LINE = float3(0.20, 0.26, 0.27)
SLAB = float3(0.74, 0.78, 0.74)

WOOD = float3(0.78, 0.54, 0.32)
WOOD_LIGHT = float3(0.88, 0.66, 0.42)
WOOD_DARK = float3(0.61, 0.39, 0.23)
WOOD_LINE = float3(0.33, 0.19, 0.11)


class Ground:
    view: float4     # left, bottom, width, height of what the camera shows
    world: float4    # width, height of the map; of the masks' width: a panel's share, where the second starts
    wall: float4     # left, bottom, width, height of the cliff
    stairs: float4   # of the stairs up it
    bridge: float4   # of the bridge


class Seen:
    position: float4
    spot: float2     # where on the map, in its units


def vertex(vertex_index: int, instance_index: int, ground: Ground) -> Seen:
    corner = QUAD[vertex_index]
    return Seen(float4(corner * 2.0 - 1.0, 0.0, 1.0),
                spot=ground.view.xy + corner * ground.view.zw)


def rand(cell: float2) -> float:
    return fract(sin(dot(cell, float2(127.1, 311.7))) * 43758.5453)


def noise(at: float2) -> float:
    cell = floor(at)
    part = fract(at)
    part = part * part * (3.0 - 2.0 * part)
    return mix(
        mix(rand(cell), rand(cell + float2(1.0, 0.0)), part.x),
        mix(rand(cell + float2(0.0, 1.0)), rand(cell + float2(1.0, 1.0)),
            part.x),
        part.y)


def patches(at: float2) -> float:
    # Wide soft shapes, with smaller ones on their edges.
    return noise(at) * 0.68 + noise(at * 2.7 + 31.0) * 0.32


def first(masks: Texture, ground: Ground, spot: float2) -> float3:
    # Land, how near the shore is, snow.
    at = clamp(spot / ground.world.xy, 0.0, 1.0)
    return masks(float2(at.x * ground.world.z, at.y)).rgb


def second(masks: Texture, ground: Ground, spot: float2) -> float3:
    # Path, sand, dune.
    at = clamp(spot / ground.world.xy, 0.0, 1.0)
    return masks(float2(ground.world.w + at.x * ground.world.z, at.y)).rgb


def edge(value: float, soft: float) -> float:
    # 1 inside a mask, 0 outside it.
    return smoothstep(0.5 - soft, 0.5 + soft, value)


def rim(value: float, soft: float) -> float:
    # 1 on the line round a mask.
    return 1.0 - smoothstep(RIM, RIM + soft * 2.0, abs(value - 0.5))


def within(spot: float2, box: float4, soft: float) -> float:
    # How far inside a box, in units: over `soft` it is 1.
    low = spot - box.xy
    high = box.xy + box.zw - spot
    return smoothstep(
        -soft, soft, min(min(low.x, low.y), min(high.x, high.y)))


def dash(at: float2, start: float2, end: float2) -> float:
    # How far from a stroke.
    along = end - start
    part = clamp(dot(at - start, along) / dot(along, along), 0.0, 1.0)
    return length(at - start - along * part)


def glints(spot: float2, time: float) -> float:
    # Short bright lines on the open water, that drift and come and go.
    size = float2(176.0, 78.0)
    at = spot / size
    at.x += rand(float2(floor(at.y), 7.0)) * 5.0
    cell = floor(at)
    seed = rand(cell)
    local = (fract(at) - 0.5) * size
    local.x -= (rand(cell + 13.7) - 0.5) * 70.0 + sin(time * 0.4 + seed * 9.0) * 7.0
    local.y -= (rand(cell + 71.3) - 0.5) * 34.0
    half = 9.0 + 15.0 * rand(cell + 5.1)
    bend = 2.2 * sin(local.x * 0.24 + seed * 6.3 + time * 1.3)
    far = length(float2(max(abs(local.x) - half, 0.0), local.y - bend))
    shown = smoothstep(0.1, 0.5, sin(time * 0.7 + seed * 40.0))
    return (1.0 - smoothstep(1.3, 2.3, far)) * shown * step(0.3, seed)


def water(spot: float2, time: float, shore: float) -> float3:
    # `shore` is half at the land and falls to nothing 70 units out.
    swell = (0.022 * sin(time * 1.1 + (spot.x + spot.y) * 0.013)
             + 0.03 * (noise(spot * 0.021 + float2(time * 0.13, 0.0)) - 0.5))
    near = shore + swell
    color = mix(SEA, DEEP, smoothstep(
        0.52, 0.55, patches(spot * 0.0035 + float2(0.0, time * 0.012))))
    color = mix(color, GLINT, glints(spot, time) * (1.0 - smoothstep(0.03, 0.09, shore)))
    # The shallows, in two steps.
    color = mix(color, SHALLOW, smoothstep(0.13, 0.16, near) * 0.5)
    color = mix(color, SHALLOW, smoothstep(0.27, 0.30, near))
    # Rings that leave the shore, one after the other.
    for index in range(2):
        phase = fract(time * 0.11 + index * 0.5)
        at = 0.38 - 0.27 * phase
        ring = 1.0 - smoothstep(0.006, 0.014, abs(near - at))
        color = mix(color, FOAM, ring * (1.0 - phase) * 0.8)
    # Foam where it meets the land.
    return mix(color, FOAM, smoothstep(0.405, 0.43, near))


def blades(spot: float2) -> float:
    # A tuft of three blades here and there.
    size = 58.0
    cell = floor(spot / size)
    seed = rand(cell)
    local = (fract(spot / size) - 0.5) * size
    local -= float2(rand(cell + 3.3) - 0.5, rand(cell + 8.1) - 0.5) * 30.0
    far = min(
        dash(local, float2(0.0, 0.0), float2(0.0, 9.0)),
        min(dash(local, float2(-2.5, 0.0), float2(-6.5, 6.5)),
            dash(local, float2(2.5, 0.0), float2(6.5, 6.5))))
    return (1.0 - smoothstep(0.9, 1.7, far)) * step(0.42, seed)


def meadow(spot: float2) -> float3:
    color = mix(MEADOW, MEADOW_DARK, smoothstep(
        0.55, 0.57, patches(spot * 0.0042 + 3.0)))
    color = mix(color, MEADOW_LIGHT, smoothstep(
        0.6, 0.62, patches(spot * 0.0051 + 17.0)))
    return mix(color, MEADOW_BLADE, blades(spot))


def beach(spot: float2) -> float3:
    color = mix(SAND, SAND_LIGHT, smoothstep(
        0.56, 0.58, patches(spot * 0.0048 + 9.0)))
    # Where the wind left ripples.
    wave = spot.y + 8.0 * sin(spot.x * 0.031 + noise(spot * 0.011) * 5.0)
    ripple = 1.0 - smoothstep(0.04, 0.09, abs(fract(wave / 24.0) - 0.5))
    return mix(color, SAND_DARK, ripple * smoothstep(
        0.52, 0.6, noise(spot * 0.0052 + 60.0)))


def snowfield(spot: float2) -> float3:
    color = mix(SNOW, SNOW_DARK, smoothstep(
        0.57, 0.59, patches(spot * 0.0058 + 80.0)) * 0.55)
    # Drifts of deep snow: white, their lower right in shade.
    drift = smoothstep(0.5, 0.52, patches(spot * 0.0034 + 120.0))
    shade = 1.0 - smoothstep(0.5, 0.52, patches(
        (spot + float2(LIGHT, -LIGHT) * 1.4) * 0.0034 + 120.0))
    color = mix(color, SNOW_LIGHT, drift)
    return mix(color, SNOW_DARK, drift * shade)


def trail(spot: float2) -> float3:
    color = mix(DIRT, DIRT_LIGHT, smoothstep(
        0.55, 0.58, patches(spot * 0.011 + 40.0)))
    # Pebbles.
    size = 34.0
    cell = floor(spot / size)
    local = (fract(spot / size) - 0.5) * size
    local -= float2(rand(cell + 1.7) - 0.5, rand(cell + 6.2) - 0.5) * 18.0
    far = length(local * float2(1.0, 1.4))
    stone = (1.0 - smoothstep(2.2, 3.0, far)) * step(0.55, rand(cell))
    return mix(color, DIRT_DARK, stone)


def cliff(spot: float2, wall: float4, soft: float) -> float3:
    local = spot - wall.xy
    # Columns of rock, none quite straight.
    lean = local.x + 9.0 * noise(float2(local.x * 0.021, local.y * 0.013))
    column = floor(lean / 30.0)
    seed = rand(float2(column, 2.0))
    color = mix(ROCK, ROCK_LIGHT, step(0.62, seed))
    color = mix(color, ROCK_DARK, step(seed, 0.28))
    crack = abs(fract(lean / 30.0) - 0.5)
    color = mix(color, ROCK_LINE, smoothstep(0.45, 0.48, crack))
    # A ledge across each.
    ledge = abs(local.y - wall.w * (0.22 + 0.5 * rand(float2(column, 9.0))))
    color = mix(color, ROCK_LINE, 1.0 - smoothstep(0.8, 1.7, ledge))
    # Darker towards its foot, where grass stands before it.
    color = mix(color, ROCK_DARK, (1.0 - smoothstep(0.0, 46.0, local.y)) * 0.6)
    tuft = local.y - 4.0 - 7.0 * abs(sin(local.x * 0.19)) * rand(
        float2(floor(local.x * 0.19 / 3.1416), 4.0))
    color = mix(color, MEADOW_DARK, 1.0 - smoothstep(-soft, soft, tuft))
    # The snow that hangs over its top, and the shade under that.
    hang = wall.w - local.y - 10.0 - 5.0 * sin(local.x * 0.11) - 3.0 * sin(
        local.x * 0.047 + 1.0)
    color = mix(color, ROCK_LINE, (1.0 - smoothstep(0.0, 13.0, hang)) * 0.55)
    color = mix(color, SNOW_LINE, 1.0 - smoothstep(1.2, 1.2 + soft * 2.0, abs(hang)))
    return mix(color, snowfield(spot), 1.0 - smoothstep(-soft, soft, hang))


def flight(spot: float2, stairs: float4, soft: float) -> float3:
    # The stairs: each step shows its front, and its top above that.
    local = spot - stairs.xy
    rise = stairs.w / 8.0
    part = fract(local.y / rise)
    color = mix(ROCK, SLAB, smoothstep(0.4, 0.4 + soft / rise * 2.0, part))
    color = mix(color, ROCK_LINE, 1.0 - smoothstep(0.03, 0.03 + soft / rise * 2.0, min(part, 1.0 - part)))
    # Snow on the upper ones.
    color = mix(color, SNOW, smoothstep(0.4, 0.44, part) * smoothstep(
        0.55, 1.0, local.y / stairs.w) * 0.8)
    side = min(local.x, stairs.z - local.x)
    color = mix(color, ROCK_DARK, 1.0 - smoothstep(10.0 - soft, 10.0 + soft, side))
    return mix(color, ROCK_LINE, 1.0 - smoothstep(1.0, 1.0 + soft * 2.0, abs(side - 10.0)))


def planks(spot: float2, bridge: float4, soft: float) -> float3:
    local = spot - bridge.xy
    board = local.y / 22.0
    seed = rand(float2(floor(board), 5.0))
    color = mix(WOOD, WOOD_LIGHT, step(0.6, seed))
    color = mix(color, WOOD_DARK, step(seed, 0.22))
    # The grain of each board, and the gap to the next.
    grain = abs(fract(board) - 0.3 - 0.4 * rand(float2(floor(board), floor(
        local.x / 46.0 + seed * 7.0))))
    color = mix(color, WOOD_DARK, (1.0 - smoothstep(0.02, 0.05, grain)) * 0.5)
    color = mix(color, WOOD_LINE, smoothstep(
        0.44, 0.44 + soft / 22.0 * 2.0, abs(fract(board) - 0.5)))
    # A beam along each side.
    side = min(local.x, bridge.z - local.x)
    beam = 1.0 - smoothstep(12.0 - soft, 12.0 + soft, side)
    color = mix(color, WOOD_DARK, beam)
    color = mix(color, WOOD_LIGHT, beam * (1.0 - smoothstep(
        2.0, 2.0 + soft, abs(side - 5.0))))
    color = mix(color, WOOD_LINE, 1.0 - smoothstep(
        1.0, 1.0 + soft * 2.0, abs(side - 12.0)))
    return mix(color, WOOD_LINE, 1.0 - smoothstep(1.2, 1.2 + soft * 2.0, side))


def fragment(spot: float2, time: float, resolution: float2, masks: Texture,
             ground: Ground) -> float4:
    # Units of the world in a pixel, and what that is across a mask's edge.
    unit = ground.view.z / resolution.x
    soft = SLOPE * unit * 0.75
    lit = float2(-LIGHT, LIGHT)

    here = first(masks, ground, spot)
    color = water(spot, time, here.g)

    # The side of the land, under its southern edges.
    above = first(masks, ground, spot + float2(0.0, BANK))
    middle = first(masks, ground, spot + float2(0.0, BANK * 0.45))
    sandy = edge(
        second(masks, ground, spot + float2(0.0, BANK)).g + GROW, soft)
    snowy = edge(above.b + GROW, soft)
    upper = edge(middle.r, soft)
    side = mix(mix(EARTH_DARK, EARTH, upper),
               mix(SAND_BANK_DARK, SAND_BANK, upper), sandy)
    side = mix(side, mix(ROCK_DARK, ROCK, upper), snowy)
    side = mix(side, mix(EARTH_LINE, ROCK_LINE, snowy), rim(above.r, soft))
    color = mix(color, side, edge(above.r, soft))

    land = edge(here.r, soft)
    if here.r > 0.02:
        soil = second(masks, ground, spot)
        toward = first(masks, ground, spot + lit)
        soil_toward = second(masks, ground, spot + lit)
        soil_away = second(masks, ground, spot - lit)

        top = meadow(spot)
        line = MEADOW_LINE
        light = MEADOW_LIGHT
        # Sand, and the dunes that rise from it.
        sand = edge(soil.g + GROW, soft)
        top = mix(top, beach(spot), sand)
        line = mix(line, SAND_LINE, sand)
        light = mix(light, SAND_LIGHT, sand)
        dune = edge(soil.b, soft)
        top = mix(top, SAND_DARK, edge(soil_toward.b, soft) * (1.0 - dune) * 0.8)
        raised = mix(DUNE, DUNE_LIGHT, 1.0 - edge(soil_toward.b, soft))
        raised = mix(raised, DUNE_DARK, 1.0 - edge(soil_away.b, soft))
        top = mix(top, raised, dune)
        top = mix(top, DUNE_LINE, rim(soil.b, soft))
        # Snow, down to where the cliff hides its end.
        snow = edge(here.b + GROW, soft) * step(
            ground.wall.y + ground.wall.w * 0.5, spot.y)
        top = mix(top, snowfield(spot), snow)
        line = mix(line, SNOW_LINE, snow)
        light = mix(light, SNOW_LIGHT, snow)
        # The path, worn into the meadow: its upper left in shade.
        path = edge(soil.r, soft)
        worn = mix(trail(spot), DIRT_DARK, 1.0 - edge(soil_toward.r, soft))
        worn = mix(worn, DIRT_LIGHT, (1.0 - edge(soil_away.r, soft)) * 0.7)
        top = mix(top, worn, path)
        top = mix(top, DIRT_LINE, rim(soil.r, soft))
        # The edge of the land that faces the light.
        top = mix(top, light, 1.0 - edge(toward.r, soft))
        top = mix(top, line, rim(here.r, soft))
        color = mix(color, top, land)

    # What was built: the cliff with its stairs, and the bridge.
    reach = unit * 0.75
    # The cliff ends where the land does, and the snow lies over its top.
    walled = within(
        spot, ground.wall + float4(-8.0, 0.0, 16.0, 10.0), reach) * land
    if walled > 0.0:
        rock = cliff(spot, ground.wall, reach)
        stepped = within(spot, ground.stairs, reach)
        if stepped > 0.0:
            rock = mix(rock, flight(spot, ground.stairs, reach), stepped)
        color = mix(color, rock, walled)
    shadow = within(spot - float2(9.0, -9.0), ground.bridge, reach)
    color = mix(color, color * float3(0.62, 0.7, 0.82), shadow * 0.7)
    crossed = within(spot, ground.bridge, reach)
    if crossed > 0.0:
        color = mix(color, planks(spot, ground.bridge, reach), crossed)
    return float4(color, 1.0)
