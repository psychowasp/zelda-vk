from __future__ import annotations

from random import choice
from typing import TYPE_CHECKING

from kivent_core.managers.resource_managers import texture_manager
from kivy.resources import resource_find

from .kiventx.atlas import MODEL_FORMAT, Atlas
from .kiventx.effects import Effects
from .kiventx.grid import Grid
from .kiventx.sprite import Rect
from .kiventx.tile import Tile
from .kiventx.util import import_csv_layout
from .monster import Monster
from .player import WEAPON_MODELS, Player
from .settings import (
    EFFECT_FRAME_TIME,
    EFFECTS,
    EMPTY,
    FACINGS,
    FLAMES,
    FRAME_TIME,
    GRASS_BODY,
    GRASS_IDS,
    HEALTH,
    ENERGY,
    LEAF_RISE,
    LEAVES,
    MONSTER_IDS,
    MONSTER_STATES,
    MONSTERS,
    OBJECT_BODY,
    PLAYER_ID,
    PROP_SPLIT,
    SPELLS,
    TILE_SIZE,
    WEAPONS,
)

if TYPE_CHECKING:
    from kivent_core.gameworld import GameWorld
    from kivent_core.systems.gameview import GameView
    from kivent_core.systems.renderers import RenderComponent

    from .app import Game
    from .kiventx.input import Controls
    from .settings import Body
    from .ui import Hud


class Flame(Rect):
    # Where a flame of the fire spell burns, for `time` more seconds.
    __slots__ = ("damage", "time")

    def __init__(self) -> None:
        super().__init__(0.0, 0.0, 44.0, 48.0)
        self.damage: float = 0.0
        self.time: float = 0.0


class Level:
    def __init__(self, game: Game) -> None:
        self.game: Game = game
        self.gameworld: GameWorld = game.gameworld
        self.hud: Hud = game.hud
        self.controls: Controls = game.controls
        self.camera: GameView = self.gameworld.system_manager["camera"]
        # Everything that stands on the map, and the effects.
        self.world: Atlas = Atlas(self.gameworld, "world")
        self.sparks: Atlas = Atlas(self.gameworld, "sparks")
        self.monsters: list[Monster] = []
        self.cut_grass: list[Tile] = []
        self.flames: list[Flame] = [Flame() for _ in range(4 * FLAMES)]
        self._split: set[str] = set()
        self._view: list[float] = [0.0, 0.0, 0.0, 0.0]

        self.blocks: list[list[str]] = import_csv_layout(
            "assets/map/map_FloorBlocks.csv")
        self.grass: list[list[str]] = import_csv_layout(
            "assets/map/map_Grass.csv")
        self.objects: list[list[str]] = import_csv_layout(
            "assets/map/map_Objects.csv")
        self.entities: list[list[str]] = import_csv_layout(
            "assets/map/map_Entities.csv")
        self.rows: int = len(self.blocks)
        self.columns: int = len(self.blocks[0])
        self.width: float = self.columns * TILE_SIZE
        self.height: float = self.rows * TILE_SIZE
        self.grid: Grid = Grid(self.columns, self.rows, TILE_SIZE)

        self.load_graphics()
        self.create_map()
        self.effects: Effects = Effects(
            self.gameworld, self.sparks, "effects", "anim_effects", 48)
        self.show_stats()

    def load_graphics(self) -> None:
        texture_manager.load_image(
            resource_find("assets/graphics/tilemap/ground.png"))
        self.gameworld.model_manager.load_textured_rectangle(
            MODEL_FORMAT, self.width, self.height, "ground", "ground")

        world = self.world
        for facing in FACINGS:
            for name in (facing, f"{facing}_idle", f"{facing}_attack"):
                world.add_frames(
                    f"player_{name}", f"assets/player/{name}", FRAME_TIME)
        for name in MONSTERS:
            for state in MONSTER_STATES:
                world.add_frames(
                    f"{name}_{state}", f"assets/monsters/{name}/{state}",
                    FRAME_TIME)
        for weapon in WEAPONS:
            for facing in FACINGS:
                world.add(
                    WEAPON_MODELS[weapon.name][facing],
                    f"assets/weapons/{weapon.name}/{facing}.png")
        for key in GRASS_IDS.values():
            world.add(key, f"assets/grass/{key}.png")
        for row in self.objects:
            for number in row:
                if number != EMPTY:
                    world.add(
                        f"object_{number}", f"assets/objects/{number:0>2}.png")
        world.build()

        sparks = self.sparks
        for name in EFFECTS:
            sparks.add_frames(
                name, f"assets/particles/{name}", EFFECT_FRAME_TIME)
        sparks.add_frames(
            "flame", "assets/particles/flame/frames", EFFECT_FRAME_TIME)
        sparks.add_frames(
            "heal", "assets/particles/heal/frames", EFFECT_FRAME_TIME)
        sparks.build()

    def create_map(self) -> None:
        gameworld = self.gameworld
        gameworld.init_entity(
            {
                "position": (self.width / 2, self.height / 2),
                "floor": {"texture": "ground", "model_key": "ground"},
            },
            ["position", "floor"],
        )
        half = TILE_SIZE / 2
        start = (half, half)
        # From the top row down: what stands further down is made later,
        # and so drawn over what stands behind it.
        for row in range(self.rows):
            y = (self.rows - 1 - row) * TILE_SIZE
            for column in range(self.columns):
                x = column * TILE_SIZE
                if self.blocks[row][column] != EMPTY:
                    self.grid.add(Tile(x, y, TILE_SIZE, TILE_SIZE, "edge"))
                number = self.grass[row][column]
                if number != EMPTY:
                    self.add_prop(GRASS_IDS[number], x, y, "grass", GRASS_BODY)
                number = self.objects[row][column]
                if number != EMPTY:
                    self.add_prop(
                        f"object_{number}", x, y, "object", OBJECT_BODY)
                number = self.entities[row][column]
                if number == PLAYER_ID:
                    start = (x + half, y + half)
                elif number != EMPTY:
                    self.monsters.append(Monster(
                        self, MONSTERS[MONSTER_IDS[number]],
                        x + half, y + half))
        self.start: tuple[float, float] = start
        self.player: Player = Player(self, *start)

    def add_prop(self, key: str, x: float, y: float, kind: str,
                 body: Body) -> Tile:
        # Something that stands on the map, its bottom left corner at x, y.
        # It is two entities: the foot of it is drawn under whoever walks
        # by, the rest of it over them.
        region = self.world.regions[key]
        inset, bottom, tall = body
        low = int(bottom + PROP_SPLIT)
        high = region.height - low
        if key not in self._split:
            self.world.add_model(f"{key}_high", key, 0, high)
            self.world.add_model(f"{key}_low", key, high, low)
            self._split.add(key)
        center = x + region.width / 2
        tile = Tile(
            x + inset, y + bottom, region.width - 2 * inset, tall, kind,
            (
                self._part("under", f"{key}_low", center, y + low / 2),
                self._part("over", f"{key}_high", center, y + low + high / 2),
            ),
        )
        self.grid.add(tile)
        return tile

    def _part(self, layer: str, model: str, x: float,
              y: float) -> RenderComponent:
        entity = self.gameworld.init_entity(
            {
                "position": (x, y),
                layer: {"texture": self.world.name, "model_key": model},
            },
            ["position", layer],
        )
        return getattr(self.gameworld.entities[entity], layer)

    def update(self, dt: float) -> None:
        player = self.player
        player.update(dt)
        if player.striking:
            self.hit(player.weapon_box, player.damage)
        for flame in self.flames:
            if flame.time > 0.0:
                flame.time -= dt
                self.hit(flame, flame.damage)
        for monster in self.monsters:
            if monster.alive:
                monster.update(dt)
        self.effects.update(dt)
        self.follow()

    def hit(self, box: Rect, damage: float) -> None:
        # What a weapon or a flame does to the grass and the monsters in it.
        grid = self.grid
        tile = grid.find(box, "grass")
        while tile is not None:
            tile.show(False)
            grid.remove(tile)
            self.cut_grass.append(tile)
            self.effects.play(
                choice(LEAVES), tile.center_x, tile.center_y + LEAF_RISE)
            tile = grid.find(box, "grass")
        for monster in self.monsters:
            if (monster.alive and monster.hurt_time <= 0.0
                    and monster.touches(box)):
                monster.hurt(damage)

    def burn(self, x: float, y: float, damage: float) -> None:
        for flame in self.flames:
            if flame.time <= 0.0:
                flame.x = x - flame.width / 2
                flame.y = y - flame.height / 2
                flame.damage = damage
                flame.time = self.effects.durations["flame"]
                self.effects.play("flame", x, y)
                return

    def follow(self) -> None:
        # The camera shows the player in the middle, and stops at the
        # edges of the map.
        camera = self.camera
        scale = camera.camera_scale
        width = camera.width * scale
        height = camera.height * scale
        left = _within(self.player.x - width / 2, self.width - width)
        bottom = _within(self.player.y - height / 2, self.height - height)
        view = self._view
        if (left != view[0] or bottom != view[1] or width != view[2]
                or height != view[3]):
            view[0] = left
            view[1] = bottom
            view[2] = width
            view[3] = height
            camera.camera_pos = (-left, -bottom)
            camera.update_render_state()

    def reset(self) -> None:
        # Back to how the level starts.
        for tile in self.cut_grass:
            tile.show(True)
            self.grid.add(tile)
        self.cut_grass.clear()
        for monster in self.monsters:
            monster.reset()
        for flame in self.flames:
            flame.time = 0.0
        self.effects.clear()
        self.player.reset()
        self.player.place(*self.start)
        self.show_stats()

    def show_stats(self) -> None:
        player = self.player
        hud = self.hud
        hud.max_health = player.stats[HEALTH]
        hud.max_energy = player.stats[ENERGY]
        hud.health = player.health
        hud.energy = player.energy
        hud.exp = player.exp
        hud.show_weapon(WEAPONS[player.weapon])
        hud.show_spell(SPELLS[player.spell])


def _within(value: float, span: float) -> float:
    # A view's edge kept on a map: `span` is how far it can go. A view
    # larger than the map is centred on it.
    if span < 0.0:
        return span / 2
    return min(max(value, 0.0), span)
