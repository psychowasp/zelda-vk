from __future__ import annotations

from math import hypot
from typing import TYPE_CHECKING

from .kiventx.sprite import Actor, Sprite
from .settings import BLINK_TIME, MONSTER_HURT, MONSTER_POSE

if TYPE_CHECKING:
    from .level import Level
    from .settings import MonsterKind

# A monster is two entities, one in the renderer drawn before the player
# and one (`twin`) in the renderer drawn after. It shows the first while it
# stands behind the player and the second while it stands in front. KivEnt
# can't have one entity with the same model in two renderers.


class Monster(Actor):
    __slots__ = ("alive", "attack_name", "cooldown", "front", "health",
                 "home_x", "home_y", "hurt_time", "idle_name", "kind", "level",
                 "move_name", "pose", "push_x", "push_y", "twin", "visible")

    def __init__(self, level: Level, kind: MonsterKind, x: float,
                 y: float) -> None:
        self.idle_name: str = f"{kind.name}_idle"
        self.move_name: str = f"{kind.name}_move"
        self.attack_name: str = f"{kind.name}_attack"
        model = level.world.first_frames[self.idle_name]
        region = level.world.regions[model]
        super().__init__(
            level.gameworld, x, y, level.world.name, model,
            (region.width, region.height), kind.body, "monsters_back",
            "anim_back", self.idle_name)
        self.twin: Sprite = Sprite(
            level.gameworld, x, y, level.world.name, model, "monsters_front",
            "anim_front", self.idle_name, visible=False)
        self.level: Level = level
        self.kind: MonsterKind = kind
        self.home_x: float = x
        self.home_y: float = y
        self.front: bool = False
        self.visible: bool = False
        self.reset()

    def reset(self) -> None:
        self.health: float = self.kind.health
        self.alive: bool = True
        # Seconds left of its attack pose, until it may attack again, and
        # of being thrown back after a hit.
        self.pose: float = 0.0
        self.cooldown: float = 0.0
        self.hurt_time: float = 0.0
        self.push_x: float = 0.0
        self.push_y: float = 0.0
        self.place(self.home_x, self.home_y)
        self.animate(self.idle_name, restart=True)
        self._show(True, False)

    def move_to(self, x: float, y: float) -> None:
        super().move_to(x, y)
        self.twin.move_to(x, y)

    def animate(self, name: str, loop: bool = True,
                restart: bool = False) -> None:
        super().animate(name, loop, restart)
        self.twin.animate(name, loop, restart)

    def update(self, dt: float) -> None:
        level = self.level
        player = level.player
        kind = self.kind
        dx = player.x - self.x
        dy = player.y - self.y
        distance = hypot(dx, dy)
        visible = True
        if self.cooldown > 0.0:
            self.cooldown -= dt

        if self.hurt_time > 0.0:
            self.hurt_time -= dt
            self.step(self.push_x * dt, self.push_y * dt, level.grid)
            visible = (self.hurt_time <= 0.0
                       or int(self.hurt_time / BLINK_TIME) % 2 == 0)
        elif self.pose > 0.0:
            self.pose -= dt
        elif distance <= kind.attack_radius:
            if self.cooldown <= 0.0:
                self.pose = MONSTER_POSE
                self.cooldown = kind.cooldown
                self.animate(self.attack_name, restart=True)
                player.hurt(kind.damage, kind.attack_effect)
            else:
                self.animate(self.idle_name)
        elif distance <= kind.notice_radius:
            reach = kind.speed * dt / distance
            self.step(dx * reach, dy * reach, level.grid)
            self.animate(self.move_name)
        else:
            self.animate(self.idle_name)

        self._show(visible, self.hitbox.y < player.hitbox.y)

    def hurt(self, damage: float) -> None:
        if self.hurt_time > 0.0:
            return
        level = self.level
        self.health -= damage
        if self.health <= 0.0:
            self.alive = False
            self._show(False, self.front)
            level.effects.play(self.kind.death_effect, self.x, self.y)
            level.player.gain(self.kind.exp)
            return
        # Thrown back, away from the player.
        player = level.player
        dx = self.x - player.x
        dy = self.y - player.y
        distance = hypot(dx, dy) or 1.0
        self.push_x = dx / distance * self.kind.knockback
        self.push_y = dy / distance * self.kind.knockback
        self.hurt_time = MONSTER_HURT
        self.pose = 0.0

    def _show(self, visible: bool, front: bool) -> None:
        if visible != self.visible or front != self.front:
            self.visible = visible
            self.front = front
            self.render.render = visible and not front
            self.twin.render.render = visible and front
