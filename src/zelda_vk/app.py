from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import kivy_vulkan  # noqa: F401

from kivy.resources import resource_add_path, resource_find

# The package folder holds app.kv and assets/. Kivy looks files up from it,
# so the app runs from whatever folder it is started in.
resource_add_path(str(Path(__file__).resolve().parent))

from kivy.config import Config

#Config.set("graphics", "fullscreen", "auto")
# Config.set("graphics", "width", "1280")
# Config.set("graphics", "height", "720")

from kivent_core.systems.animation_sys import AnimationSystem
from kivent_core.systems.gamesystem import GameSystem
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import ObjectProperty, StringProperty
from kivy.uix.widget import Widget

from .kiventx.ground import Ground
from .kiventx.input import Controls
from .kiventx.stage import Stage
from .level import Level
from .settings import KEYS, WATER_COLOR
from .ui import DebugPanel, Hud, UpgradeMenu  # noqa: F401

# The layers, from the one drawn first to the one drawn last, and the
# animation systems of those whose sprites are animated. `ground` is a
# shader over masks Skia drew, `stage` what stands on the map, drawn by
# Skia and put there by a shader; `effects` is a renderer of KivEnt's.
LAYERS: list[str] = ["ground", "stage", "effects"]
ANIMATORS: list[str] = ["anim_effects"]
# What stands still while the game is paused.
RUNNING: list[str] = ["logic", *ANIMATORS]


class LogicSystem(GameSystem):
    # Runs the game: `target` is called once a frame with the time since
    # the last one. (A GameSystem's own _update calls update in steps of a
    # fixed length, none or several a frame, which makes movement stutter.)
    target: Callable[[float], None] | None = None

    def _update(self, dt: float) -> None:
        if self.target is not None:
            # A long frame, such as the first one, is not a long jump.
            self.target(min(dt, 0.05))


class FrameAnimationSystem(AnimationSystem):
    # KivEnt's animation system, stepped once a frame like the logic.
    def _update(self, dt: float) -> None:
        self.update(dt)


Factory.register("LogicSystem", cls=LogicSystem)
Factory.register("FrameAnimationSystem", cls=FrameAnimationSystem)
Factory.register("Ground", cls=Ground)
Factory.register("Stage", cls=Stage)


class Game(Widget):
    gameworld: ObjectProperty = ObjectProperty()
    hud: ObjectProperty = ObjectProperty()
    menu: ObjectProperty = ObjectProperty()
    level: ObjectProperty = ObjectProperty()
    # What is shown over the game: '', 'menu' or 'over'.
    overlay: StringProperty = StringProperty("")

    def on_kv_post(self, base_widget: Widget) -> None:
        # KivEnt adds the systems of the kv file on the next frame: asked
        # for now, they would not be there, and it waits a second.
        Clock.schedule_once(self.start)

    def start(self, dt: float) -> None:
        self.gameworld.init_gameworld(
            ["position", *LAYERS, *ANIMATORS, "camera", "logic"],
            callback=self.init_game,
        )

    def init_game(self) -> None:
        gameworld = self.gameworld
        # Into the camera one by one, each over the ones before it. Set in
        # the kv file, they would be added in an order nobody chose.
        for layer in LAYERS:
            gameworld.system_manager[layer].gameview = "camera"
        self.setup_states()
        # The game moves things, then their frames change, then they are
        # drawn.
        gameworld.system_manager.update_order = [*RUNNING, *LAYERS]
        self.controls: Controls = Controls(KEYS, self.on_action)
        self.level = Level(self)
        gameworld.system_manager["logic"].target = self.level.update
        self.menu.bind(on_buy=self.on_buy)
        gameworld.state = "main"

    def setup_states(self) -> None:
        # Systems are drawn in the order they are added. Every state shows
        # the same screen: `overlay` says what is on top of it.
        self.gameworld.add_state(
            state_name="main",
            systems_added=LAYERS,
            systems_removed=[],
            systems_paused=[],
            systems_unpaused=RUNNING,
            screenmanager_screen="main",
        )
        self.gameworld.add_state(
            state_name="paused",
            systems_added=LAYERS,
            systems_removed=[],
            systems_paused=RUNNING,
            systems_unpaused=[],
            screenmanager_screen="main",
        )

    def on_action(self, action: str) -> None:
        # A key went down.
        player = self.level.player
        if self.overlay == "menu":
            if action == "menu":
                self.resume()
            elif action == "left":
                self.menu.move(-1)
            elif action == "right":
                self.menu.move(1)
            elif action in ("attack", "confirm"):
                self.on_buy(self.menu, self.menu.selected)
        elif self.overlay == "over":
            if action in ("attack", "confirm"):
                self.level.reset()
                self.resume()
        elif action == "magic":
            player.cast()
        elif action == "weapon":
            player.next_weapon()
        elif action == "spell":
            player.next_spell()
        elif action == "menu":
            self.menu.show(player)
            self.pause("menu")

    def on_buy(self, menu: UpgradeMenu, index: int) -> None:
        if self.level.player.upgrade(index):
            menu.show(self.level.player)

    def game_over(self) -> None:
        self.pause("over")

    def pause(self, overlay: str) -> None:
        self.overlay = overlay
        self.gameworld.state = "paused"

    def resume(self) -> None:
        self.overlay = ""
        self.gameworld.state = "main"


class GameApp(App):
    def build(self) -> Game:
        Window.clearcolor = WATER_COLOR
        Clock.schedule_interval(print, 0)
        return Builder.load_file(resource_find("app.kv"))


def main() -> None:
    app = GameApp()
    app.run()
