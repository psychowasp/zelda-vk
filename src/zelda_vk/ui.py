from __future__ import annotations

from typing import TYPE_CHECKING

from kivy.clock import Clock, triggered
from kivy.properties import (
    BooleanProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty,
)
from kivy.resources import resource_find
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from .settings import STATS

if TYPE_CHECKING:
    from kivy.input.motionevent import MotionEvent

    from .player import Player
    from .settings import Magic, Weapon


class Hud(FloatLayout):
    # What the player has, drawn over the game. The level sets the values.
    health: NumericProperty = NumericProperty(0.0)
    max_health: NumericProperty = NumericProperty(1.0)
    energy: NumericProperty = NumericProperty(0.0)
    max_energy: NumericProperty = NumericProperty(1.0)
    exp: NumericProperty = NumericProperty(0)
    weapon_icon: StringProperty = StringProperty("")
    spell_icon: StringProperty = StringProperty("")

    def show_weapon(self, weapon: Weapon) -> None:
        self.weapon_icon = resource_find(
            f"assets/weapons/{weapon.name}/full.png")

    def show_spell(self, spell: Magic) -> None:
        self.spell_icon = resource_find(spell.icon)


class UpgradePanel(BoxLayout):
    # One stat of the upgrade menu.
    index: NumericProperty = NumericProperty(0)
    title: StringProperty = StringProperty("")
    value: NumericProperty = NumericProperty(0.0)
    maximum: NumericProperty = NumericProperty(1.0)
    cost: NumericProperty = NumericProperty(0)
    selected: BooleanProperty = BooleanProperty(False)
    menu: ObjectProperty = ObjectProperty(None)

    def on_touch_down(self, touch: MotionEvent) -> bool:
        if self.menu.opacity and self.collide_point(*touch.pos):
            self.menu.selected = self.index
            self.menu.dispatch("on_buy", self.index)
            return True
        return False


class UpgradeMenu(BoxLayout):
    # Where exp is spent on the player's stats. `on_buy` asks for one.
    selected: NumericProperty = NumericProperty(0)

    __events__ = ("on_buy", )

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.panels: list[UpgradePanel] = [
            UpgradePanel(index=index, title=stat.name, menu=self)
            for index, stat in enumerate(STATS)
        ]
        for panel in self.panels:
            self.add_widget(panel)
        self.on_selected(self, 0)

    def on_selected(self, instance: UpgradeMenu, selected: int) -> None:
        for panel in self.panels:
            panel.selected = panel.index == selected

    def move(self, step: int) -> None:
        self.selected = (self.selected + step) % len(self.panels)

    def show(self, player: Player) -> None:
        for panel, stat in zip(self.panels, STATS):
            panel.value = player.stats[panel.index]
            panel.maximum = stat.maximum
            panel.cost = player.costs[panel.index]

    def on_buy(self, index: int) -> None:
        pass


class DebugPanel(Widget):
    fps: StringProperty = StringProperty()

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.update_fps()

    @triggered(0.05, True)
    def update_fps(self) -> None:
        self.fps = str(int(Clock.get_fps()))
