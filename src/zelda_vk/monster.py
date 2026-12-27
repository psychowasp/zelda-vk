from __future__ import annotations

from math import hypot
from typing import TYPE_CHECKING

from .art.monsters import ATTACK, IDLE, MOVE
from .kiventx.actor import Actor
from .rigs import MonsterRig
from .settings import BLINK_TIME, MONSTER_HURT, MONSTER_POSE

if TYPE_CHECKING:
    from .level import Level
    from .settings import MonsterKind


class Monster(Actor):
    __slots__ = ("alive", "cooldown", "health", "home_x", "home_y",
                 "hurt_time", "kind", "level", "look", "phase", "pose",
                 "push_x", "push_y", "rates", "state")

    def __init__(self, level: Level, kind: MonsterKind, x: float,
                 y: float) -> None:
        art = level.monster_art[kind.name]
        self.look: MonsterRig = MonsterRig(art, x, y)
        super().__init__(
            level.gameworld, x, y, self.look, (kind.size, kind.size),
            kind.body, "actors")
        self.level: Level = level
        self.kind: MonsterKind = kind
        self.rates: tuple[float, float, float] = art.RATE
        self.home_x: float = x
        self.home_y: float = y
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
        # What it is doing, and where it is in the movement of that.
        self.state: int = IDLE
        self.phase: float = 0.0
        self.look.hidden = False
        self.place(self.home_x, self.home_y)
        self.look.pose(IDLE, 0.0, False)

    def update(self, dt: float) -> None:
        level = self.level
        player = level.player
        kind = self.kind
        dx = player.x - self.x
        dy = player.y - self.y
        distance = hypot(dx, dy)
        state = IDLE
        flash = False
        if self.cooldown > 0.0:
            self.cooldown -= dt

        if self.hurt_time > 0.0:
            self.hurt_time -= dt
            self.step(self.push_x * dt, self.push_y * dt, level.grid)
            state = self.state
            flash = (self.hurt_time > 0.0
                     and int(self.hurt_time / BLINK_TIME) % 2 == 1)
        elif self.pose > 0.0:
            self.pose -= dt
            state = ATTACK
        elif distance <= kind.attack_radius:
            if self.cooldown <= 0.0:
                self.pose = MONSTER_POSE
                self.cooldown = kind.cooldown
                state = ATTACK
                player.hurt(kind.damage, kind.attack_effect)
        elif distance <= kind.notice_radius:
            reach = kind.speed * dt / distance
            self.step(dx * reach, dy * reach, level.grid)
            state = MOVE

        if state != self.state:
            self.state = state
            self.phase = 0.0
        else:
            self.phase = (self.phase + self.rates[state] * dt) % 1.0
        self.look.pose(state, self.phase, flash)

    def hurt(self, damage: float) -> None:
        if self.hurt_time > 0.0:
            return
        level = self.level
        self.health -= damage
        if self.health <= 0.0:
            self.alive = False
            self.look.hidden = True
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
