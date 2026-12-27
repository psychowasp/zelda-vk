from __future__ import annotations

from typing import TYPE_CHECKING

from .sprite import Rect

if TYPE_CHECKING:
    from kivent_core.systems.renderers import RenderComponent


class Tile(Rect):
    # Something solid of the map. `parts` are the render components of the
    # entities that draw it: none for the map's edges, which are not drawn.
    __slots__ = ("kind", "parts")

    def __init__(self, x: float, y: float, width: float, height: float,
                 kind: str, parts: tuple[RenderComponent, ...] = ()) -> None:
        super().__init__(x, y, width, height)
        self.kind: str = kind
        self.parts: tuple[RenderComponent, ...] = parts

    def show(self, visible: bool) -> None:
        for part in self.parts:
            part.render = visible
