from __future__ import annotations

import struct
from typing import TYPE_CHECKING, ClassVar

from kivent_core.systems.gamesystem import GameSystem
from kivy.resources import resource_find
from kivy_vk_skia import SkiaPyCanvas
from kivy_vulkan.graphics.vk_instructions import (
    VkDraw, VkRenderContext, VkShader)

from .stage import AWAY

if TYPE_CHECKING:
    from kivent_core.systems.gameview import GameView
    from kivy_vulkan.graphics.vk_instructions import ShaderBuffer

    from ..art.terrain import Box, Terrain


class Masks(SkiaPyCanvas):
    # The masks of the ground on a surface of Skia's, drawn once. Where
    # nobody looks: the shader of the ground is what reads them.

    def __init__(self) -> None:
        super().__init__()
        self.terrain: Terrain | None = None

    def show(self, terrain: Terrain) -> None:
        self.terrain = terrain
        self.rect = (
            2.0 * AWAY, AWAY, terrain.sheet_width, terrain.sheet_height)

    def on_first_draw(self) -> None:
        terrain = self.terrain
        if terrain is None:
            return
        width, height = self.surface_size
        canvas = self.canvas
        canvas.resetMatrix()
        canvas.scale(
            width / terrain.sheet_width, height / terrain.sheet_height)
        terrain.draw(canvas)


class Look:
    # The input of the ground's shader: what the camera shows of the map,
    # how large the map is and where its masks are, and where the cliff,
    # its stairs and the bridge stand. All from the bottom of the map up.
    PACKED: ClassVar[struct.Struct] = struct.Struct("<4f 4f 4f 4f 4f")

    __slots__ = ("bottom", "bridge", "height", "left", "stairs", "wall",
                 "width", "world")

    def __init__(self) -> None:
        self.left: float = 0.0
        self.bottom: float = 0.0
        self.width: float = 1.0
        self.height: float = 1.0
        self.world: Box = (1.0, 1.0, 0.5, 0.5)
        self.wall: Box = (0.0, 0.0, 0.0, 0.0)
        self.stairs: Box = (0.0, 0.0, 0.0, 0.0)
        self.bridge: Box = (0.0, 0.0, 0.0, 0.0)

    def packed_size(self) -> int:
        return self.PACKED.size

    def pack(self, buffer: ShaderBuffer) -> None:
        buffer.pack(
            self.PACKED, self.left, self.bottom, self.width, self.height,
            *self.world, *self.wall, *self.stairs, *self.bridge)


class Ground(GameSystem):
    # The layer under everything: the ground of the map. One pass of a
    # PySpirv shader over all the camera shows, which paints the sea, the
    # shore and the land from masks Skia drew once.

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.masks: Masks = Masks()
        self.look: Look = Look()
        self.shader: VkShader = VkShader(
            resource_find("shaders/ground.spv"), input=self.look,
            textures={"masks": self.masks}, animated=True)
        context = VkRenderContext(shader=self.shader, blend="premultiplied")
        context.add(VkDraw(vertices=6))
        self.canvas.add(self.masks)
        self.canvas.add(context)
        self._camera: GameView | None = None

    def show(self, terrain: Terrain) -> None:
        # The ground to paint from now on.
        look = self.look
        height = terrain.height
        look.world = (terrain.width, height, terrain.share, terrain.second)
        look.wall = _raised(terrain.wall, height)
        look.stairs = _raised(terrain.stairs, height)
        look.bridge = _raised(terrain.bridge, height)
        self.masks.show(terrain)
        self.shader.update()

    def _update(self, dt: float) -> None:
        # Once a frame, not in steps of a fixed length.
        self.update(dt)

    def update(self, dt: float) -> None:
        camera = self._camera
        if camera is None:
            camera = self._camera = self.gameworld.system_manager[self.gameview]
        scale = camera.camera_scale
        left = -camera.camera_pos[0]
        bottom = -camera.camera_pos[1]
        width = camera.width * scale
        height = camera.height * scale
        look = self.look
        if (left != look.left or bottom != look.bottom or width != look.width
                or height != look.height):
            look.left = left
            look.bottom = bottom
            look.width = width
            look.height = height
            self.shader.update()


def _raised(box: Box, height: float) -> Box:
    # A box told from the top of the map down, from its bottom up.
    return (box[0], height - box[1] - box[3], box[2], box[3])
