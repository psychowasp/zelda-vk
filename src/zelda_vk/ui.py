from __future__ import annotations

from typing import TYPE_CHECKING

from kivy.clock import Clock, triggered
from kivy.properties import (
    BooleanProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.widget import Widget
from kivy_vk_skia import SkiaPyCanvas

from .art.icons import SPAN, SPELLS, WeaponIcon
from .art.weapons import WeaponArt
from .settings import STATS

if TYPE_CHECKING:
    from kivy.input.motionevent import MotionEvent

    from .art.icons import Icon
    from .player import Player
    from .settings import Magic, Weapon


class IconCanvas(SkiaPyCanvas):
    # An icon, drawn by Skia as large as its rect lets it be: again when
    # another is to be shown, and when the size of the rect changes.

    def __init__(self) -> None:
        super().__init__()
        self.icon: Icon | None = None

    def show(self, icon: Icon | None) -> None:
        self.icon = icon
        if self.canvas is not None:
            self.on_first_draw()
            self.ask_update()

    def on_first_draw(self) -> None:
        width, height = self.surface_size
        canvas = self.canvas
        canvas.resetMatrix()
        canvas.clear(0)
        icon = self.icon
        if icon is not None:
            scale = min(width, height) / SPAN
            canvas.translate(width / 2, height / 2)
            canvas.scale(scale, scale)
            icon.draw(canvas)


class Slot(RelativeLayout):
    # A square of the screen that shows an icon.
    icon: ObjectProperty = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs: object) -> None:
        self.picture: IconCanvas = IconCanvas()
        super().__init__(**kwargs)
        self.canvas.add(self.picture)
        self.on_size(self, self.size)

    def on_size(self, slot: Slot, size: tuple[float, float]) -> None:
        # A little room around the icon.
        inset = min(size) * 0.14
        self.picture.rect = (
            inset, inset, size[0] - 2 * inset, size[1] - 2 * inset)

    def on_icon(self, slot: Slot, icon: Icon | None) -> None:
        self.picture.show(icon)


class Hud(FloatLayout):
    # What the player has, drawn over the game. The level sets the values.
    health: NumericProperty = NumericProperty(0.0)
    max_health: NumericProperty = NumericProperty(1.0)
    energy: NumericProperty = NumericProperty(0.0)
    max_energy: NumericProperty = NumericProperty(1.0)
    exp: NumericProperty = NumericProperty(0)
    weapon_icon: ObjectProperty = ObjectProperty(None, allownone=True)
    spell_icon: ObjectProperty = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        # Each icon is made when it is first shown, and kept.
        self.icons: dict[str, Icon] = {}

    def show_weapon(self, weapon: Weapon) -> None:
        icon = self.icons.get(weapon.name)
        if icon is None:
            icon = self.icons[weapon.name] = WeaponIcon(
                WeaponArt(weapon.name))
        self.weapon_icon = icon

    def show_spell(self, spell: Magic) -> None:
        icon = self.icons.get(spell.name)
        if icon is None:
            icon = self.icons[spell.name] = SPELLS[spell.name]()
        self.spell_icon = icon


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
