from __future__ import annotations

from typing import TYPE_CHECKING

import skia
from kivent_core.systems.gamesystem import GameSystem
from kivy_vk_skia import SkiaPyCanvas

if TYPE_CHECKING:
    from kivent_core.systems.gamesystem import Component
    from kivent_core.systems.gameview import GameView


class Rig(SkiaPyCanvas):
    # A canvas of Skia's that shows one thing of the world: `span` units
    # each way around where the thing is, which is (0, 0) in what is drawn,
    # in units of the world whatever the camera makes of them.
    #
    # A class of its own draws in `paint()`. Whoever changes what it shows
    # calls `redraw()`: nothing is drawn again otherwise.

    def __init__(self, span: float, x: float, y: float) -> None:
        super().__init__(rect=(x - span, y - span, 2.0 * span, 2.0 * span))
        self.span: float = span
        self.x: float = x
        self.y: float = y
        # From the middle down to where it stands, and where that is: what
        # stands lower is drawn over what stands higher.
        self.drop: float = 0.0
        self.foot: float = y
        # Not to be seen, whatever the camera shows.
        self.hidden: bool = False
        # The layer's: whether it is being drawn, whether what it shows is
        # older than what it should show, and whether it has a surface that
        # was set up.
        self.shown: bool = False
        self.stale: bool = True
        self.ready: bool = False

    def place(self, x: float, y: float) -> None:
        span = self.span
        self.x = x
        self.y = y
        self.foot = y - self.drop
        self.rect = (x - span, y - span, 2.0 * span, 2.0 * span)

    def on_first_draw(self) -> None:
        # A surface, of as many pixels as the rig takes up on the screen.
        width, height = self.surface_size
        side = 2.0 * self.span
        canvas = self.canvas
        canvas.resetMatrix()
        canvas.scale(width / side, height / side)
        canvas.translate(self.span, self.span)
        self.ready = True
        self._draw()

    def redraw(self) -> None:
        if self.shown and self.ready:
            self._draw()
            self.ask_update()
        else:
            self.stale = True

    def show(self) -> None:
        self.shown = True
        if self.stale and self.ready:
            self._draw()
            self.ask_update()

    def paint(self, canvas: skia.Canvas) -> None:
        pass

    def _draw(self) -> None:
        canvas = self.canvas
        canvas.clear(skia.ColorTRANSPARENT)
        self.paint(canvas)
        self.stale = False


class SkiaLayer(GameSystem):
    # A layer of the game that Skia draws. The component of an entity is
    # its canvas, `rig`: the layer keeps it where the entity's position is,
    # draws the ones the camera shows, and those from the back to the
    # front.

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._shown: list[Rig] = []
        self._camera: GameView | None = None

    def _update(self, dt: float) -> None:
        # Once a frame, not in steps of a fixed length.
        self.update(dt)

    def init_component(self, component_index: int, entity_id: int, zone: str,
                       args: dict[str, object]) -> None:
        super().init_component(component_index, entity_id, zone, args)
        component: Component = self.components[component_index]
        component.position = self.gameworld.entities[entity_id].position

    def clear_component(self, component_index: int) -> None:
        rig: Rig = self.components[component_index].rig
        if rig.shown:
            rig.shown = False
            self._shown.remove(rig)
            self.canvas.remove(rig)

    def update(self, dt: float) -> None:
        camera = self._camera
        if camera is None:
            camera = self._camera = self.gameworld.system_manager[self.gameview]
        scale = camera.camera_scale
        left = -camera.camera_pos[0]
        bottom = -camera.camera_pos[1]
        right = left + camera.width * scale
        top = bottom + camera.height * scale
        shown = self._shown
        changed = False
        for component in self.components:
            if component is None:
                continue
            rig: Rig = component.rig
            position = component.position
            x = position.x
            y = position.y
            if x != rig.x or y != rig.y:
                rig.place(x, y)
            span = rig.span
            visible = (
                not rig.hidden and x + span > left and x - span < right
                and y + span > bottom and y - span < top)
            if visible != rig.shown:
                changed = True
                if visible:
                    shown.append(rig)
                    rig.show()
                else:
                    shown.remove(rig)
                    rig.shown = False
        # Nearly in order already: each goes back past the ones that stand
        # lower than it.
        for index in range(1, len(shown)):
            rig = shown[index]
            at = index
            while at > 0 and shown[at - 1].foot < rig.foot:
                shown[at] = shown[at - 1]
                at -= 1
            if at != index:
                shown[at] = rig
                changed = True
        if changed:
            canvas = self.canvas
            canvas.clear()
            for rig in shown:
                canvas.add(rig)
