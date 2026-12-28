from pyspirv import *  # type: ignore

# The effects of the game: what flies up, burns, strikes and goes up in
# smoke. Each is one square that knows its kind, how far through it is,
# and two colours; all that are in sight are drawn in one pass, and what
# they show is worked out here.

QUAD = [float2(0.0, 0.0), float2(1.0, 0.0), float2(1.0, 1.0),
        float2(0.0, 0.0), float2(1.0, 1.0), float2(0.0, 1.0)]

# The line round a shape, where a square is 2 tall.
LINE = 0.024
# How far the light, from up and to the left, is cut off by a shape.
CUT = float2(0.075, -0.075)
WHITE = float3(1.0, 1.0, 1.0)
CORE = float3(1.0, 0.95, 0.62)
TURN = 6.2832


class Spark:
    place: float4    # left, bottom, width, height, in units of the world
    look: float4     # its kind, how far through it is, a number of its own
    tint: float4     # its colour
    shade: float4    # the colour of its dark side


class Seen:
    position: float4
    local: float2    # from its middle: 1 is its top
    look: float4
    tint: float3
    shade: float3
    soft: float      # a pixel


def vertex(vertex_index: int, instance_index: int, resolution: float2,
           sparks: list[Spark]) -> Seen:
    view = sparks[0].place
    spark = sparks[instance_index + 1]
    corner = QUAD[vertex_index]
    scale = resolution / view.zw
    spot = (spark.place.xy - view.xy + corner * spark.place.zw) * scale
    tall = max(spark.place.w, 0.001)
    return Seen(
        float4(spot / resolution * 2.0 - 1.0, 0.0, 1.0),
        local=(corner * 2.0 - 1.0) * float2(spark.place.z / tall, 1.0),
        look=spark.look, tint=spark.tint.rgb, shade=spark.shade.rgb,
        soft=2.0 / (tall * scale.y))


def rand(seed: float) -> float:
    return fract(sin(seed * 127.1) * 43758.5453)


def ease(part: float) -> float:
    # Fast at first, then slower.
    return 1.0 - (1.0 - part) * (1.0 - part)


def fill(far: float, soft: float) -> float:
    # 1 inside a shape, from how far outside it a place is.
    return 1.0 - smoothstep(-soft, soft, far)


def over(under: float4, color: float3, cover: float) -> float4:
    return under * (1.0 - cover) + float4(color * cover, cover)


def inked(under: float4, far: float, color: float3, line: float3,
          soft: float) -> float4:
    # A shape in its colour, lined in another.
    lined = over(under, line, fill(far - LINE, soft))
    return over(lined, color, fill(far, soft))


def turned(at: float2, angle: float) -> float2:
    c = cos(angle)
    s = sin(angle)
    return float2(at.x * c + at.y * s, at.y * c - at.x * s)


def dash(at: float2, start: float2, end: float2) -> float:
    # How far from a stroke.
    along = end - start
    part = clamp(dot(at - start, along) / dot(along, along), 0.0, 1.0)
    return length(at - start - along * part)


def leaf(at: float2) -> float:
    # How far outside a leaf that lies along x, a quarter long.
    return max(length(at - float2(0.0, 0.144)),
               length(at + float2(0.0, 0.144))) - 0.194


def glint(at: float2, size: float) -> float:
    # How far outside a star of four points.
    part = abs(at) / size
    reach = sqrt(part.x) + sqrt(part.y)
    return (reach * reach - 1.0) * size * 0.3


def leaves(local: float2, age: float, seed: float, tint: float3,
           shade: float3, soft: float, storm: float) -> float4:
    # Leaves that burst out and fall; in a storm, that whirl inward.
    drawn = float4(0.0)
    gone = 1.0 - smoothstep(0.62, 1.0, age)
    for index in range(7):
        own = rand(seed * 13.0 + index * 1.7)
        angle = seed * TURN + index * 0.898 + own
        reach = (0.12 + 0.6 * ease(age)) * (0.5 + 0.5 * own)
        middle = (float2(cos(angle), sin(angle)) * reach
                  + float2(0.0, 0.25 - 0.6 * age * age))
        whirl = angle + age * 5.5
        middle = mix(middle, float2(cos(whirl), sin(whirl)) * (
            0.78 - 0.5 * age), storm)
        size = max((1.25 + 0.7 * own) * gone * (1.0 + 0.2 * storm), 0.001)
        at = turned(local - middle, angle + age * (own - 0.5) * 16.0) / size
        far = leaf(at) * size
        # Its lower half in shade, and a rib between the halves.
        tone = mix(tint, shade, step(at.y, 0.0) * 0.75)
        tone = mix(tone, shade * 0.7, 1.0 - smoothstep(
            0.004, 0.004 + soft / size, abs(at.y)))
        drawn = inked(drawn, far, tone, shade * 0.5, soft)
    return drawn


def ring(local: float2, age: float, seed: float, tint: float3,
         shade: float3, soft: float) -> float4:
    # A circle of light that widens on the ground, and motes that rise.
    flat = float2(local.x, local.y * 2.1 + 0.5)
    far = length(flat)
    reach = 0.22 + 0.62 * ease(age)
    thick = 0.085 * (1.0 - age) + 0.012
    fade = 1.0 - age * age
    wide = soft * 2.1
    drawn = over(float4(0.0), tint, fill(far - reach, wide) * 0.3 * (1.0 - age))
    drawn = over(drawn, shade, fill(abs(far - reach) - thick - LINE, wide) * fade)
    drawn = over(drawn, tint, fill(abs(far - reach) - thick, wide) * fade)
    for index in range(6):
        own = rand(seed * 5.0 + index * 2.9)
        middle = float2((rand(own * 9.1) - 0.5) * 1.5,
                        -0.35 + age * (0.5 + 0.8 * own))
        drawn = over(drawn, mix(tint, WHITE, 0.5), fill(
            length(local - middle) - 0.05 * (1.0 - age), soft))
    return drawn


def sparkle(local: float2, age: float, seed: float, tint: float3,
            shade: float3, soft: float) -> float4:
    # Stars that rise, each a little after the last.
    drawn = float4(0.0)
    for index in range(6):
        own = rand(seed * 5.0 + index * 2.3)
        life = clamp((age - own * 0.35) / 0.65, 0.0, 1.0)
        middle = float2((rand(own * 9.1) - 0.5) * 1.3,
                        -0.8 + 1.5 * life * (0.6 + 0.4 * own))
        size = max((0.2 + 0.18 * own) * sin(life * 3.1416), 0.001)
        far = glint(local - middle, size)
        drawn = inked(drawn, far, tint, shade, soft)
        drawn = over(drawn, WHITE, fill(far + size * 0.16, soft))
    return drawn


def blaze(at: float2, scale: float, time: float) -> float:
    # How far outside a flame that stands at the foot of the square.
    up = (at.y + 0.85) / (1.75 * scale)
    part = clamp(up, 0.0, 1.0)
    sway = 0.14 * sin(up * 5.0 - time) * part * scale
    wide = 1.3 * scale * sqrt(part) * (1.0 - part)
    return max(abs(at.x - sway) - wide, max(-up, up - 1.0) * scale)


def flame(local: float2, age: float, seed: float, tint: float3,
          shade: float3, soft: float) -> float4:
    size = max(smoothstep(0.0, 0.14, age) * (1.0 - smoothstep(0.72, 1.0, age))
               * (0.93 + 0.07 * sin(age * 47.0 + seed * 9.0)), 0.001)
    flicker = age * 26.0 + seed * TURN
    drawn = inked(float4(0.0), blaze(local, size, flicker), shade,
                  shade * 0.55, soft)
    drawn = over(drawn, tint, fill(
        blaze(local, size * 0.72, flicker + 1.3), soft))
    drawn = over(drawn, CORE, fill(
        blaze(local, size * 0.42, flicker + 2.1), soft))
    # Embers.
    for index in range(4):
        own = rand(seed * 3.0 + index * 4.1)
        life = fract(age * 1.6 + own)
        middle = float2((own - 0.5) * 0.9 + 0.1 * sin(life * 9.0 + own * 5.0),
                        -0.3 + 1.2 * life)
        drawn = over(drawn, mix(tint, CORE, own), fill(
            length(local - middle) - 0.045 * (1.0 - life) * size, soft))
    return drawn


def bolt(local: float2, age: float, seed: float, tint: float3,
         shade: float3, soft: float) -> float4:
    # Lightning from the top of the square to a place near its foot, which
    # jumps a few times before it goes.
    foot = float2(0.0, -0.72)
    jolt = floor(age * 7.0)
    far = 10.0
    last = float2((rand(seed + jolt) - 0.5) * 0.3, 1.0)
    for index in range(1, 6):
        step_down = float(index) / 5.0
        sideways = (rand(seed * 3.0 + jolt * 7.0 + float(index)) - 0.5) * 0.52
        here = float2(sideways * (1.0 - step(4.5, float(index))),
                      1.0 - 1.72 * step_down)
        far = min(far, dash(local, last, here))
        last = here
    shown = 1.0 - smoothstep(0.5, 1.0, age)
    drawn = over(float4(0.0), shade, fill(far - 0.075 - LINE, soft) * shown)
    drawn = over(drawn, tint, fill(far - 0.075, soft) * shown)
    drawn = over(drawn, WHITE, fill(far - 0.03, soft) * shown)
    # Where it strikes: a ring on the ground and a star.
    flat = float2(local.x, (local.y - foot.y) * 2.2)
    reach = 0.1 + 0.36 * ease(age)
    burst = abs(length(flat) - reach) - 0.045 * (1.0 - age)
    drawn = over(drawn, tint, fill(burst, soft * 2.2) * (1.0 - age))
    star = glint(local - foot, max(0.34 * (1.0 - age), 0.001))
    drawn = inked(drawn, star, WHITE, tint, soft)
    return drawn


def slash(local: float2, age: float, seed: float, tint: float3,
          shade: float3, soft: float) -> float4:
    # A crescent that sweeps round.
    swept = max(3.7 * ease(min(age * 2.2, 1.0)), 0.001)
    angle = mod(atan2(local.y, local.x) - seed * TURN, TURN)
    along = angle / swept
    gone = smoothstep(0.45, 1.0, age)
    thick = 0.17 * sin(clamp(along, 0.0, 1.0) * 3.1416) * (1.0 - gone)
    far = abs(length(local) - 0.66) - thick + 0.006 + gone * LINE * 1.5
    far = mix(far, 1.0, step(1.0, along))
    drawn = inked(float4(0.0), far, tint, shade, soft)
    return over(drawn, WHITE, fill(far + thick * 0.55, soft))


def claw(local: float2, age: float, seed: float, tint: float3,
         shade: float3, soft: float) -> float4:
    # Three scratches, drawn from one end to the other.
    drawn = float4(0.0)
    at = turned(local, 0.95 + (seed - 0.5) * 0.5)
    reach = ease(min(age * 2.6, 1.0))
    shown = 1.0 - smoothstep(0.55, 1.0, age)
    for index in range(3):
        offset = (float(index) - 1.0) * 0.36
        half = 0.78 - 0.16 * abs(float(index) - 1.0)
        along = (at.x + half) / (2.0 * half)
        thick = 0.085 * sin(clamp(along, 0.0, 1.0) * 3.1416) * shown
        far = abs(at.y - offset) - thick + 0.006 + (1.0 - shown) * LINE * 1.5
        far = mix(far, 1.0, step(reach, along))
        far = mix(far, 1.0, step(along, 0.0))
        drawn = inked(drawn, far, tint, shade, soft)
    return drawn


def cloud(at: float2, age: float, seed: float) -> float:
    # How far outside a puff of smoke: balls that part and dwindle.
    grown = ease(min(age * 1.5, 1.0))
    gone = 1.0 - smoothstep(0.45, 1.0, age)
    far = length(at) - 0.3 * gone
    for index in range(6):
        own = rand(seed * 7.0 + index * 3.1)
        angle = index * 1.047 + seed * TURN + own
        middle = (float2(cos(angle), sin(angle) * 0.8) * (0.16 + 0.44 * grown)
                  + float2(0.0, 0.18 * age))
        far = min(far, length(at - middle) - (0.2 + 0.12 * own) * gone)
    return far


def puff(local: float2, age: float, seed: float, tint: float3,
         shade: float3, soft: float) -> float4:
    far = cloud(local, age, seed)
    # Its lower right is what its upper left keeps the light from.
    tone = mix(tint, shade, smoothstep(
        -soft, soft, cloud(local + CUT, age, seed)))
    return inked(float4(0.0), far, tone, shade * 0.6, soft)


def nova(local: float2, age: float, seed: float, tint: float3,
         shade: float3, soft: float) -> float4:
    # A flash, a ring that widens, and rays that fly from it.
    far = length(local)
    reach = 0.16 + 0.56 * ease(age)
    drawn = over(float4(0.0), WHITE, fill(
        far - 0.45 * (1.0 - age * 2.6), soft) * 0.85)
    for index in range(8):
        angle = index * 0.7854 + seed * TURN
        way = float2(cos(angle), sin(angle))
        ray = dash(local, way * (reach + 0.07),
                   way * (reach + 0.07 + 0.3 * (1.0 - age)))
        drawn = inked(drawn, ray - 0.04 * (1.0 - age) + 0.004, tint, shade,
                      soft)
    band = abs(far - reach) - 0.1 * (1.0 - age) + 0.004
    return inked(drawn, band, tint, shade, soft)


def fragment(local: float2, look: float4, tint: float3, shade: float3,
             soft: float) -> float4:
    kind = int(look.x + 0.5)
    age = look.y
    seed = look.z
    drawn = float4(0.0)
    match kind:
        case 0:
            drawn = leaves(local, age, seed, tint, shade, soft, 0.0)
        case 1:
            drawn = ring(local, age, seed, tint, shade, soft)
        case 2:
            drawn = sparkle(local, age, seed, tint, shade, soft)
        case 3:
            drawn = flame(local, age, seed, tint, shade, soft)
        case 4:
            drawn = leaves(local, age, seed, tint, shade, soft, 1.0)
        case 5:
            drawn = bolt(local, age, seed, tint, shade, soft)
        case 6:
            drawn = slash(local, age, seed, tint, shade, soft)
        case 7:
            drawn = claw(local, age, seed, tint, shade, soft)
        case 8:
            drawn = puff(local, age, seed, tint, shade, soft)
        case _:
            drawn = nova(local, age, seed, tint, shade, soft)
    return drawn
