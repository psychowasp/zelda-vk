from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kivent_core.gameworld import GameWorld
    from kivent_core.systems.animation_sys import AnimationComponent
    from kivent_core.systems.position_systems import PositionComponent2D
    from kivent_core.systems.renderers import RenderComponent

    from .grid import Grid


class Rect:
    __slots__ = ("height", "width", "x", "y")

    def __init__(self, x: float, y: float, width: float, height: float) -> None:
        self.x: float = x
        self.y: float = y
        self.width: float = width
        self.height: float = height

    @property
    def center_x(self) -> float:
        return self.x + self.width / 2

    @property
    def center_y(self) -> float:
        return self.y + self.height / 2

    def overlaps(self, other: Rect) -> bool:
        return (
            self.x < other.x + other.width
            and other.x < self.x + self.width
            and self.y < other.y + other.height
            and other.y < self.y + self.height
        )


class Sprite:
    # An entity of the gameworld: an image at a position, drawn by a
    # renderer (`layer`) and, when it has frames, animated by the animation
    # system (`animator`) that goes with that renderer.
    #
    # It keeps the entity's components, which KivEnt makes once for each
    # slot, so nothing is looked up when the sprite moves.
    __slots__ = ("animation", "entity", "frames", "position", "render", "x",
                 "y")

    def __init__(self, gameworld: GameWorld, x: float, y: float, texture: str,
                 model: str, layer: str, animator: str = "",
                 animation: str = "", visible: bool = True) -> None:
        components: dict[str, object] = {
            "position": (x, y),
            layer: {"texture": texture, "model_key": model, "render": visible},
        }
        order = ["position", layer]
        if animator:
            components[animator] = {"name": animation, "loop": True}
            order.append(animator)
        self.entity: int = gameworld.init_entity(components, order)
        entity = gameworld.entities[self.entity]
        self.position: PositionComponent2D = entity.position
        self.render: RenderComponent = getattr(entity, layer)
        self.frames: AnimationComponent | None = (
            getattr(entity, animator) if animator else None)
        self.animation: str = animation
        self.x: float = x
        self.y: float = y

    def move_to(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        position = self.position
        position.x = x
        position.y = y

    def animate(self, name: str, loop: bool = True,
                restart: bool = False) -> None:
        if name == self.animation and not restart:
            return
        self.animation = name
        frames = self.frames
        if frames is not None:
            frames.animation = name
            frames.loop = loop

    def show(self) -> None:
        self.render.render = True

    def hide(self) -> None:
        self.render.render = False


class Actor(Sprite):
    # A sprite that walks: the solid part of it (`hitbox`) is stopped by
    # what is solid in the grid.
    __slots__ = ("_rise", "half_height", "half_width", "hitbox")

    def __init__(self, gameworld: GameWorld, x: float, y: float, texture: str,
                 model: str, size: tuple[float, float],
                 body: tuple[float, float, float], layer: str,
                 animator: str = "", animation: str = "",
                 visible: bool = True) -> None:
        super().__init__(gameworld, x, y, texture, model, layer, animator,
                         animation, visible)
        width, height = size
        inset, bottom, tall = body
        self.half_width: float = width / 2
        self.half_height: float = height / 2
        # From the bottom of the hitbox up to the middle of the image.
        self._rise: float = height / 2 - bottom
        self.hitbox: Rect = Rect(
            x - width / 2 + inset, y - self._rise, width - 2 * inset, tall)

    def step(self, dx: float, dy: float, grid: Grid) -> None:
        # One axis after the other, so it slides along what it runs into.
        box = self.hitbox
        if dx:
            box.x += dx
            grid.push_x(box, dx)
        if dy:
            box.y += dy
            grid.push_y(box, dy)
        self.move_to(box.x + box.width / 2, box.y + self._rise)

    def touches(self, box: Rect) -> bool:
        # Whether the box is on the image, not only on its solid part.
        return (
            box.x < self.x + self.half_width
            and self.x - self.half_width < box.x + box.width
            and box.y < self.y + self.half_height
            and self.y - self.half_height < box.y + box.height
        )

    def place(self, x: float, y: float) -> None:
        box = self.hitbox
        box.x = x - box.width / 2
        box.y = y - self._rise
        self.move_to(x, y)
