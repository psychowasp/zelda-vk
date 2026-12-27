from __future__ import annotations

from math import sin, tau
from random import uniform
from typing import TYPE_CHECKING

from .kiventx.actor import Actor
from .kiventx.sprite import Rect
from .rigs import HeroRig
from .settings import (
    ATTACK,
    ATTACK_TIME,
    BLINK_TIME,
    CAST_TIME,
    ENERGY,
    ENERGY_GAIN,
    FLAMES,
    HEALTH,
    HURT_TIME,
    MAGIC,
    PLAYER_BODY,
    SPEED,
    SPELLS,
    STATS,
    STRIDES,
    TILE_SIZE,
    UPGRADE_COST,
    UPGRADE_GAIN,
    WEAPONS,
)

if TYPE_CHECKING:
    from .kiventx.input import Controls
    from .level import Level

# Which way each facing looks.
AHEAD: dict[str, tuple[int, int]] = {
    "down": (0, -1), "up": (0, 1), "left": (-1, 0), "right": (1, 0)}


class Player(Actor):
    __slots__ = ("acting", "busy", "controls", "costs", "energy", "exp",
                 "facing", "health", "hero", "hurt_time", "level", "spell",
                 "stats", "striking", "walk", "weapon", "weapon_box")

    def __init__(self, level: Level, x: float, y: float) -> None:
        self.hero: HeroRig = HeroRig(level.hero_art, x, y)
        super().__init__(
            level.gameworld, x, y, self.hero, (TILE_SIZE, TILE_SIZE),
            PLAYER_BODY, "actors")
        self.level: Level = level
        self.controls: Controls = level.controls
        # Where the weapon is while it strikes.
        self.weapon_box: Rect = Rect(0.0, 0.0, 0.0, 0.0)
        self.facing: str = "down"
        self.reset()

    def reset(self) -> None:
        self.stats: list[float] = [stat.start for stat in STATS]
        self.costs: list[int] = [stat.cost for stat in STATS]
        self.health: float = self.stats[HEALTH]
        self.energy: float = self.stats[ENERGY]
        self.exp: int = 0
        self.weapon: int = 0
        self.spell: int = 0
        # Seconds left of an attack or of a spell, how long its move takes,
        # and seconds left of flashing after a hit.
        self.busy: float = 0.0
        self.acting: float = 0.0
        self.hurt_time: float = 0.0
        self.striking: bool = False
        # Where the walk is in its two steps, 0 to 1.
        self.walk: float = 0.0
        self.facing = "down"
        self.show()

    def show(self) -> None:
        # What the player is doing now, to the rig.
        strike = -1.0
        weapon = self.weapon
        if self.busy > 0.0:
            # The move is done before the wait after it is over.
            strike = min((self.acting - self.busy) / ATTACK_TIME, 1.0)
            if not self.striking:
                weapon = -1
        self.hero.pose(
            self.facing, sin(self.walk * tau), strike, weapon,
            self.hurt_time > 0.0
            and int(self.hurt_time / BLINK_TIME) % 2 == 1)

    def update(self, dt: float) -> None:
        self.act(dt)
        self.show()

    def act(self, dt: float) -> None:
        if self.hurt_time > 0.0:
            self.hurt_time -= dt
        peak = self.stats[ENERGY]
        if self.energy < peak:
            self.energy = min(
                peak, self.energy + ENERGY_GAIN * self.stats[MAGIC] * dt)
            self.level.hud.energy = self.energy

        if self.busy > 0.0:
            self.busy -= dt
            if self.busy > 0.0:
                return
            self.striking = False

        controls = self.controls
        if controls.attack:
            self.strike()
            return
        dx = controls.x
        dy = controls.y
        if dx or dy:
            if dx:
                self.facing = "right" if dx > 0 else "left"
            else:
                self.facing = "up" if dy > 0 else "down"
            distance = self.stats[SPEED] * dt
            if dx and dy:
                distance *= 0.7071
            self.step(dx * distance, dy * distance, self.level.grid)
            self.walk = (self.walk + STRIDES * dt) % 1.0
        else:
            self.walk = 0.0

    def strike(self) -> None:
        # The weapon hits what is in a box ahead of the player, from the
        # middle of the tile he stands on.
        weapon = WEAPONS[self.weapon]
        ahead_x, ahead_y = AHEAD[self.facing]
        box = self.weapon_box
        if ahead_x:
            box.width = weapon.reach + 8.0
            box.height = weapon.breadth
            box.x = self.x + 8.0 if ahead_x > 0 else self.x - 8.0 - box.width
            box.y = self.y - 6.0 - box.height / 2
        else:
            box.width = weapon.breadth
            box.height = weapon.reach + 8.0
            box.x = self.x - box.width / 2
            box.y = self.y + 4.0 if ahead_y > 0 else self.y - 12.0 - box.height
        self.busy = self.acting = ATTACK_TIME + weapon.cooldown
        self.striking = True
        self.walk = 0.0

    @property
    def damage(self) -> float:
        return self.stats[ATTACK] + WEAPONS[self.weapon].damage

    def cast(self) -> None:
        spell = SPELLS[self.spell]
        if self.busy > 0.0 or self.energy < spell.cost:
            return
        level = self.level
        if spell.name == "heal":
            if self.health >= self.stats[HEALTH]:
                return
            self.health = min(self.stats[HEALTH], self.health + spell.strength)
            level.hud.health = self.health
            level.effects.play("aura", self.x, self.y)
            level.effects.play("heal", self.x, self.y + TILE_SIZE)
        else:
            # A line of flames ahead, each a little off the line.
            ahead_x, ahead_y = AHEAD[self.facing]
            spread = TILE_SIZE / 3
            for index in range(1, FLAMES + 1):
                level.burn(
                    self.x + ahead_x * index * TILE_SIZE
                    + uniform(-spread, spread),
                    self.y + ahead_y * index * TILE_SIZE
                    + uniform(-spread, spread),
                    self.stats[MAGIC] + spell.strength)
        self.energy -= spell.cost
        level.hud.energy = self.energy
        self.busy = self.acting = CAST_TIME
        self.walk = 0.0

    def next_weapon(self) -> None:
        if self.busy <= 0.0:
            self.weapon = (self.weapon + 1) % len(WEAPONS)
            self.level.hud.show_weapon(WEAPONS[self.weapon])

    def next_spell(self) -> None:
        if self.busy <= 0.0:
            self.spell = (self.spell + 1) % len(SPELLS)
            self.level.hud.show_spell(SPELLS[self.spell])

    def hurt(self, damage: float, effect: str) -> None:
        if self.hurt_time > 0.0 or self.health <= 0.0:
            return
        self.health = max(0.0, self.health - damage)
        self.hurt_time = HURT_TIME
        level = self.level
        level.hud.health = self.health
        level.effects.play(effect, self.x, self.y)
        if self.health <= 0.0:
            # Not stopped in the white half of a flash.
            self.hurt_time = 0.0
            self.show()
            level.game.game_over()

    def gain(self, exp: int) -> None:
        self.exp += exp
        self.level.hud.exp = self.exp

    def upgrade(self, index: int) -> bool:
        # Spends exp on one stat. False when it can't be bought.
        stat = STATS[index]
        cost = self.costs[index]
        if self.exp < cost or self.stats[index] >= stat.maximum:
            return False
        self.exp -= cost
        self.stats[index] = min(stat.maximum, self.stats[index] * UPGRADE_GAIN)
        self.costs[index] = round(cost * UPGRADE_COST)
        hud = self.level.hud
        hud.exp = self.exp
        hud.max_health = self.stats[HEALTH]
        hud.max_energy = self.stats[ENERGY]
        return True
