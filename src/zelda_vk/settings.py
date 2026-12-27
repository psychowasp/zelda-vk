from __future__ import annotations

from typing import NamedTuple

TILE_SIZE: int = 64
# Tiles of the world on screen from top to bottom, whatever the window's size.
VIEW_TILES: int = 12
# The water of the ground image, for what a big window shows around the map.
WATER_COLOR: tuple[float, float, float, float] = (0.443, 0.867, 0.933, 1.0)

# What the numbers in the map layers (assets/map/*.csv) stand for.
EMPTY: str = "-1"
PLAYER_ID: str = "394"
MONSTER_IDS: dict[str, str] = {
    "390": "bamboo",
    "391": "spirit",
    "392": "raccoon",
    "393": "squid",
}
GRASS_IDS: dict[str, str] = {"8": "grass_1", "9": "grass_2", "10": "grass_3"}

# Keys to what they do. Kivy's key codes.
KEYS: dict[int, str] = {
    ord("w"): "up",
    273: "up",
    ord("s"): "down",
    274: "down",
    ord("a"): "left",
    276: "left",
    ord("d"): "right",
    275: "right",
    32: "attack",
    ord("f"): "magic",
    305: "magic",
    ord("q"): "weapon",
    ord("e"): "spell",
    ord("m"): "menu",
    9: "menu",
    13: "confirm",
    271: "confirm",
}

FACINGS: tuple[str, ...] = ("down", "up", "left", "right")

# The part of a sprite that is solid: how far in from its left and right
# edges, how far up from its bottom edge, and how tall.
Body = tuple[float, float, float]

PLAYER_BODY: Body = (10.0, 2.0, 34.0)
GRASS_BODY: Body = (6.0, 10.0, 36.0)
OBJECT_BODY: Body = (8.0, 12.0, 84.0)
# How far above the bottom of its solid part a prop is cut in two: the part
# below is drawn under whoever walks by, the part above over them.
PROP_SPLIT: float = 30.0

# Strides of the player's walk a second.
STRIDES: float = 2.6

# Seconds.
ATTACK_TIME: float = 0.3
CAST_TIME: float = 0.3
HURT_TIME: float = 0.5
BLINK_TIME: float = 0.07
# Energy that comes back each second, for each point of magic.
ENERGY_GAIN: float = 1.5
FLAMES: int = 5
# The leaves of cut grass are drawn low in their images: how far above the
# grass the images go.
LEAF_RISE: float = 55.0


class Stat(NamedTuple):
    name: str
    start: float
    maximum: float
    cost: int


# The player's stats, in the order of the upgrade menu.
STATS: tuple[Stat, ...] = (
    Stat("health", 100.0, 300.0, 100),
    Stat("energy", 60.0, 140.0, 100),
    Stat("attack", 10.0, 20.0, 100),
    Stat("magic", 4.0, 10.0, 100),
    Stat("speed", 300.0, 480.0, 100),
)
HEALTH, ENERGY, ATTACK, MAGIC, SPEED = range(5)
# What an upgrade does to a stat and to the price of the next one.
UPGRADE_GAIN: float = 1.2
UPGRADE_COST: float = 1.4


class Weapon(NamedTuple):
    name: str
    cooldown: float
    damage: float
    # What it hits: how far ahead of the player, and how far across.
    reach: float
    breadth: float


WEAPONS: tuple[Weapon, ...] = (
    Weapon("sword", 0.10, 15.0, 44.0, 44.0),
    Weapon("lance", 0.40, 30.0, 64.0, 24.0),
    Weapon("axe", 0.30, 20.0, 40.0, 52.0),
    Weapon("rapier", 0.05, 8.0, 46.0, 24.0),
    Weapon("sai", 0.08, 10.0, 35.0, 28.0),
)


class Magic(NamedTuple):
    name: str
    strength: float
    cost: float
    icon: str


SPELLS: tuple[Magic, ...] = (
    Magic("flame", 5.0, 20.0, "assets/particles/flame/fire.png"),
    Magic("heal", 20.0, 10.0, "assets/particles/heal/heal.png"),
)


class MonsterKind(NamedTuple):
    name: str
    health: float
    exp: int
    damage: float
    # Pixels a second.
    speed: float
    # Pixels a second it is thrown back when hit.
    knockback: float
    attack_radius: float
    notice_radius: float
    # Seconds between two attacks.
    cooldown: float
    attack_effect: str
    death_effect: str
    # How large the square it stands on is, and the solid part of that.
    size: float
    body: Body


MONSTERS: dict[str, MonsterKind] = {
    "bamboo": MonsterKind(
        "bamboo", 70.0, 120, 6.0, 180.0, 420.0, 50.0, 300.0, 0.9,
        "leaf_attack", "bamboo", 64.0, (10.0, 2.0, 34.0)),
    "spirit": MonsterKind(
        "spirit", 100.0, 110, 8.0, 240.0, 420.0, 60.0, 350.0, 0.9,
        "thunder", "nova", 64.0, (10.0, 2.0, 34.0)),
    "squid": MonsterKind(
        "squid", 100.0, 100, 20.0, 180.0, 420.0, 80.0, 360.0, 1.0,
        "slash", "smoke_orange", 64.0, (10.0, 2.0, 34.0)),
    "raccoon": MonsterKind(
        "raccoon", 300.0, 250, 40.0, 120.0, 300.0, 120.0, 400.0, 1.2,
        "claw", "raccoon", 240.0, (40.0, 12.0, 180.0)),
}
# Seconds a monster holds its attack pose and blinks after a hit.
MONSTER_POSE: float = 0.4
MONSTER_HURT: float = 0.3

# Milliseconds a frame of an effect stays.
EFFECT_FRAME_TIME: float = 60.0
# The effects of assets/particles that the game plays.
EFFECTS: tuple[str, ...] = (
    "leaf1", "leaf2", "leaf3", "leaf4", "leaf5", "leaf6",
    "aura", "bamboo", "claw", "leaf_attack", "nova", "raccoon", "slash",
    "smoke_orange", "thunder",
)
LEAVES: tuple[str, ...] = EFFECTS[:6]
