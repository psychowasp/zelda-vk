from __future__ import annotations

from typing import TYPE_CHECKING

from .sprite import Rect

if TYPE_CHECKING:
    from kivent_core.gameworld import GameWorld
    from kivent_core.systems.position_systems import PositionComponent2D

    from .grid import Grid
    from .stage import Picture, Stage, Stand


class Actor:
    # An entity of the gameworld that walks: a position, the picture that
    # shows it there (on the sheet of `stage`), and the solid part of it
    # (`hitbox`), which is stopped by what is solid in the grid.
    __slots__ = ("_rise", "entity", "half_height", "half_width", "hitbox",
                 "position", "stand", "x", "y")

    def __init__(self, gameworld: GameWorld, stage: Stage, x: float,
                 y: float, picture: Picture, size: tuple[float, float],
                 body: tuple[float, float, float]) -> None:
        width, height = size
        inset, bottom, tall = body
        self.half_width: float = width / 2
        self.half_height: float = height / 2
        # From the bottom of the hitbox up to the middle of the picture.
        self._rise: float = height / 2 - bottom
        self.hitbox: Rect = Rect(
            x - width / 2 + inset, y - self._rise, width - 2 * inset, tall)
        stage.sheet.add(picture)
        layer = stage.system_id
        self.entity: int = gameworld.init_entity(
            {"position": (x, y),
             layer: {"picture": picture, "drop": self._rise}},
            ["position", layer])
        entity = gameworld.entities[self.entity]
        self.position: PositionComponent2D = entity.position
        self.stand: Stand = getattr(entity, layer)
        self.x: float = x
        self.y: float = y

    def move_to(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        position = self.position
        position.x = x
        position.y = y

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
        # Whether the box is on the picture, not only on its solid part.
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
