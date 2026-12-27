from __future__ import annotations

from random import uniform
from typing import TYPE_CHECKING

from .kiventx.sprite import Actor, Rect, Sprite
from .settings import (
    ATTACK,
    ATTACK_TIME,
    BLINK_TIME,
    CAST_TIME,
    ENERGY,
    ENERGY_GAIN,
    FACINGS,
    FLAMES,
    HEALTH,
    HURT_TIME,
    MAGIC,
    PLAYER_BODY,
    SPEED,
    SPELLS,
    STATS,
    TILE_SIZE,
    UPGRADE_COST,
    UPGRADE_GAIN,
    WEAPONS,
)

if TYPE_CHECKING:
    from .kiventx.input import Controls
    from .level import Level

# The names of the animations and of the weapons' models, made once.
WALK: dict[str, str] = {facing: f"player_{facing}" for facing in FACINGS}
IDLE: dict[str, str] = {facing: f"player_{facing}_idle" for facing in FACINGS}
STRIKE: dict[str, str] = {
    facing: f"player_{facing}_attack" for facing in FACINGS}
WEAPON_MODELS: dict[str, dict[str, str]] = {
    weapon.name: {
        facing: f"weapon_{weapon.name}_{facing}" for facing in FACINGS}
    for weapon in WEAPONS
}
# Which way each facing looks.
AHEAD: dict[str, tuple[int, int]] = {
    "down": (0, -1), "up": (0, 1), "left": (-1, 0), "right": (1, 0)}


class Player(Actor):
    __slots__ = ("busy", "controls", "costs", "energy", "exp", "facing",
                 "health", "hurt_time", "level", "spell", "stats", "striking",
                 "visible", "weapon", "weapon_box", "weapon_sprite")

    def __init__(self, level: Level, x: float, y: float) -> None:
        # Made first, so that it is drawn under the player.
        self.weapon_sprite: Sprite = Sprite(
            level.gameworld, x, y, level.world.name,
            WEAPON_MODELS[WEAPONS[0].name]["down"], "player", visible=False)
        animation = IDLE["down"]
        super().__init__(
            level.gameworld, x, y, level.world.name,
            level.world.first_frames[animation], (TILE_SIZE, TILE_SIZE),
            PLAYER_BODY, "player", "anim_player", animation)
        self.level: Level = level
        self.controls: Controls = level.controls
        # Where the weapon is while it strikes.
        self.weapon_box: Rect = Rect(0.0, 0.0, 0.0, 0.0)
        self.facing: str = "down"
        self.visible: bool = True
        self.reset()

    def reset(self) -> None:
        self.stats: list[float] = [stat.start for stat in STATS]
        self.costs: list[int] = [stat.cost for stat in STATS]
        self.health: float = self.stats[HEALTH]
        self.energy: float = self.stats[ENERGY]
        self.exp: int = 0
        self.weapon: int = 0
        self.spell: int = 0
        # Seconds left of an attack or of a spell, and of blinking after a
        # hit.
        self.busy: float = 0.0
        self.hurt_time: float = 0.0
        self.striking: bool = False
        self.facing = "down"
        self.weapon_sprite.hide()
        self._show(True)
        self.animate(IDLE["down"], restart=True)

    def update(self, dt: float) -> None:
        if self.hurt_time > 0.0:
            self.hurt_time -= dt
            self._show(self.hurt_time <= 0.0
                       or int(self.hurt_time / BLINK_TIME) % 2 == 0)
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
            self.weapon_sprite.hide()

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
            self.animate(WALK[self.facing])
        else:
            self.animate(IDLE[self.facing])

    def strike(self) -> None:
        weapon = WEAPONS[self.weapon]
        facing = self.facing
        model = WEAPON_MODELS[weapon.name][facing]
        region = self.level.world.regions[model]
        half = TILE_SIZE / 2
        if facing == "right":
            x = self.x + half + region.width / 2
            y = self.y - 16.0
        elif facing == "left":
            x = self.x - half - region.width / 2
            y = self.y - 16.0
        elif facing == "up":
            x = self.x - 10.0
            y = self.y + half + region.height / 2
        else:
            x = self.x - 10.0
            y = self.y - half - region.height / 2
        sprite = self.weapon_sprite
        sprite.render.model = model
        sprite.move_to(x, y)
        sprite.show()
        box = self.weapon_box
        box.x = x - region.width / 2
        box.y = y - region.height / 2
        box.width = region.width
        box.height = region.height
        self.busy = ATTACK_TIME + weapon.cooldown
        self.striking = True
        self.animate(STRIKE[facing], restart=True)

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
        self.busy = CAST_TIME
        self.animate(STRIKE[self.facing], restart=True)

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
            # Not stopped in the dark half of a blink.
            self._show(True)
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

    def _show(self, visible: bool) -> None:
        if visible != self.visible:
            self.visible = visible
            self.render.render = visible
