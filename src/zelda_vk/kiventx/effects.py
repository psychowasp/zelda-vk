from __future__ import annotations

import struct
from random import random
from typing import TYPE_CHECKING, ClassVar, NamedTuple

from kivent_core.systems.gamesystem import GameSystem
from kivy.resources import resource_find
from kivy_vulkan.graphics.vk_instructions import (
    VkDraw, VkRenderContext, VkShader)

if TYPE_CHECKING:
    from kivent_core.systems.gameview import GameView
    from kivy_vulkan.graphics.vk_instructions import ShaderBuffer

# The kinds the shader draws: leaves that burst out, a ring of light on
# the ground, stars that rise, a flame, leaves that whirl inward,
# lightning, a crescent, scratches, smoke, and a burst of rays.
LEAVES: int = 0
RING: int = 1
SPARKLE: int = 2
FLAME: int = 3
STORM: int = 4
BOLT: int = 5
SLASH: int = 6
CLAW: int = 7
PUFF: int = 8
NOVA: int = 9

Color = tuple[float, float, float]


class Look(NamedTuple):
    # How an effect looks: which kind, how wide and tall it is in the
    # world, how far above where it is played its middle is, how many
    # seconds it lasts, and its colour and that of its dark side.
    kind: int
    width: float
    height: float
    rise: float
    time: float
    tint: Color
    shade: Color


NOTHING: Look = Look(LEAVES, 0.0, 0.0, 0.0, 1.0, (0.0, 0.0, 0.0),
                     (0.0, 0.0, 0.0))


class Spark:
    # One effect that plays, or a place for one.
    PACKED: ClassVar[struct.Struct] = struct.Struct("<4f 4f 4f 4f")

    __slots__ = ("look", "seed", "time", "x", "y")

    def __init__(self) -> None:
        self.look: Look = NOTHING
        # What is left of it, in seconds.
        self.time: float = 0.0
        self.x: float = 0.0
        self.y: float = 0.0
        self.seed: float = 0.0

    def pack(self, buffer: ShaderBuffer) -> None:
        look = self.look
        tint = look.tint
        shade = look.shade
        buffer.pack(
            self.PACKED, self.x - look.width / 2,
            self.y + look.rise - look.height / 2, look.width, look.height,
            look.kind, 1.0 - self.time / look.time, self.seed, 0.0,
            tint[0], tint[1], tint[2], 1.0, shade[0], shade[1], shade[2], 1.0)


class Scene:
    # The input of the effects' shader: what the camera shows of the
    # world, then the effects that play.
    HEAD: ClassVar[struct.Struct] = struct.Struct("<4f 48x")

    def __init__(self) -> None:
        self.left: float = 0.0
        self.bottom: float = 0.0
        self.width: float = 1.0
        self.height: float = 1.0
        self.shown: list[Spark] = []

    def packed_size(self) -> None:
        return None

    def pack(self, buffer: ShaderBuffer) -> None:
        buffer.pack(self.HEAD, self.left, self.bottom, self.width, self.height)
        for spark in self.shown:
            spark.pack(buffer)
        if not self.shown:
            # A list of nothing is no list: one that takes up no room.
            buffer.pack(self.HEAD, 0.0, 0.0, 0.0, 0.0)


class Effects(GameSystem):
    # The layer over everything: what plays once and is gone, such as the
    # leaves of cut grass. A shader of PySpirv's draws all that play in one
    # pass. The places for them are made at the start and used again and
    # again, so that playing one makes nothing new.
    COUNT: int = 48

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.looks: dict[str, Look] = {}
        # How many seconds each lasts.
        self.durations: dict[str, float] = {}
        self.pool: list[Spark] = [Spark() for _ in range(self.COUNT)]
        self.scene: Scene = Scene()
        self.shader: VkShader = VkShader(
            resource_find("shaders/sparks.spv"), input=self.scene)
        self.draw: VkDraw = VkDraw(vertices=6, instances=1)
        context = VkRenderContext(shader=self.shader, blend="premultiplied")
        context.add(self.draw)
        self.canvas.add(context)
        self._camera: GameView | None = None
        self._empty: bool = False

    def load(self, looks: dict[str, Look]) -> None:
        # The effects there are to play, by name.
        self.looks = looks
        self.durations = {name: look.time for name, look in looks.items()}

    def play(self, name: str, x: float, y: float) -> None:
        for spark in self.pool:
            if spark.time <= 0.0:
                look = spark.look = self.looks[name]
                spark.time = look.time
                spark.x = x
                spark.y = y
                spark.seed = random()
                return

    def advance(self, dt: float) -> None:
        # The game's time went on: so do the effects.
        for spark in self.pool:
            if spark.time > 0.0:
                spark.time -= dt

    def clear(self) -> None:
        for spark in self.pool:
            spark.time = 0.0

    def _update(self, dt: float) -> None:
        # Once a frame, not in steps of a fixed length.
        self.update(dt)

    def update(self, dt: float) -> None:
        scene = self.scene
        shown = scene.shown
        shown.clear()
        for spark in self.pool:
            if spark.time > 0.0:
                shown.append(spark)
        if not shown:
            if self._empty:
                return
            self._empty = True
        else:
            self._empty = False
            camera = self._camera
            if camera is None:
                camera = self._camera = self.gameworld.system_manager[
                    self.gameview]
            scale = camera.camera_scale
            scene.left = -camera.camera_pos[0]
            scene.bottom = -camera.camera_pos[1]
            scene.width = camera.width * scale
            scene.height = camera.height * scale
        self.draw.instances = max(len(shown), 1)
        self.shader.update()
