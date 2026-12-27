from __future__ import annotations

from typing import TYPE_CHECKING

from .sprite import Sprite

if TYPE_CHECKING:
    from kivent_core.gameworld import GameWorld

    from .atlas import Atlas


class Effect(Sprite):
    # `time` is what is left of its animation, in seconds.
    __slots__ = ("time", )


class Effects:
    # Animations that play once, such as the leaves of cut grass. The
    # entities are made at the start and used again and again, so that
    # playing one makes nothing new.

    def __init__(self, gameworld: GameWorld, atlas: Atlas, layer: str,
                 animator: str, count: int) -> None:
        self.durations: dict[str, float] = atlas.durations
        name = next(iter(atlas.first_frames))
        self.pool: list[Effect] = []
        for _ in range(count):
            effect = Effect(
                gameworld, 0.0, 0.0, atlas.name, atlas.first_frames[name],
                layer, animator, name, visible=False)
            effect.time = 0.0
            self.pool.append(effect)

    def play(self, name: str, x: float, y: float) -> None:
        for effect in self.pool:
            if effect.time <= 0.0:
                effect.time = self.durations[name]
                effect.move_to(x, y)
                effect.animate(name, loop=False, restart=True)
                effect.show()
                return

    def update(self, dt: float) -> None:
        for effect in self.pool:
            if effect.time > 0.0:
                effect.time -= dt
                if effect.time <= 0.0:
                    effect.hide()

    def clear(self) -> None:
        for effect in self.pool:
            effect.time = 0.0
            effect.hide()
