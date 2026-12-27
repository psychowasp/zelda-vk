from __future__ import annotations

from typing import TYPE_CHECKING

from .sprite import Rect

if TYPE_CHECKING:
    from .stage import Stand


class Tile(Rect):
    # Something solid of the map. `stand` is what the stage has of it: none
    # for the map's edges, which are not drawn.
    __slots__ = ("kind", "stand")

    def __init__(self, x: float, y: float, width: float, height: float,
                 kind: str, stand: Stand | None = None) -> None:
        super().__init__(x, y, width, height)
        self.kind: str = kind
        self.stand: Stand | None = stand

    def show(self, visible: bool) -> None:
        if self.stand is not None:
            self.stand.hidden = not visible
