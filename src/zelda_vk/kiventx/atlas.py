from __future__ import annotations

from os import listdir
from os.path import join
from typing import TYPE_CHECKING, NamedTuple

from kivent_core.managers.resource_managers import texture_manager
from kivy.core.image import ImageLoader
from kivy.graphics.texture import Texture
from kivy.resources import resource_find

if TYPE_CHECKING:
    from kivent_core.gameworld import GameWorld
    from kivy.core.image import ImageData

MODEL_FORMAT: str = "vertex_format_4f"


class Region(NamedTuple):
    # Where an image is in the atlas, in pixels. `top_first` says its first
    # row of pixels is its top one, as nearly every loader gives them.
    x: int
    y: int
    width: int
    height: int
    top_first: bool


class Atlas:
    # One texture made of many image files, with a KivEnt model for each.
    #
    # KivEnt draws a renderer's entities one texture after the other, so
    # sprites of separate textures overlap by texture, not by where they
    # stand. With one texture they are drawn in the order they were made.
    # It also lets KivEnt's animation system change a sprite's frame in
    # place.

    def __init__(self, gameworld: GameWorld, name: str, width: int = 2048,
                 padding: int = 2) -> None:
        self.gameworld: GameWorld = gameworld
        self.name: str = name
        self.width: int = width
        self.height: int = 0
        self.padding: int = padding
        self.texture: Texture | None = None
        self.regions: dict[str, Region] = {}
        # Seconds each animation lasts, and the model of its first frame.
        self.durations: dict[str, float] = {}
        self.first_frames: dict[str, str] = {}
        self._files: dict[str, str] = {}
        self._animations: dict[str, tuple[list[str], float]] = {}

    def add(self, key: str, path: str) -> None:
        self._files[key] = resource_find(path)

    def add_frames(self, name: str, folder: str, frame_time: float) -> None:
        # Every image of a folder, in the order of their names, as the
        # animation `name`. `frame_time` is in milliseconds.
        found = resource_find(folder)
        keys: list[str] = []
        for filename in sorted(listdir(found)):
            if filename.endswith(".png"):
                key = f"{name}_{len(keys)}"
                self._files[key] = join(found, filename)
                keys.append(key)
        self._animations[name] = (keys, frame_time)

    def build(self) -> None:
        images = self._load()
        self._pack(images)
        texture = Texture.create(
            size=(self.width, self.height), colorfmt="rgba")
        self._fill(texture, images)
        texture.add_reload_observer(self._reload)
        self.texture = texture
        texture_manager.load_texture(self.name, texture)
        for key in self.regions:
            self.add_model(key, key)
        animations = self.gameworld.animation_manager
        for name, (keys, frame_time) in self._animations.items():
            frames = [
                {"texture": self.name, "model": key, "duration": frame_time}
                for key in keys
            ]
            animations.load_animation(name, len(frames), frames)
            self.durations[name] = len(frames) * frame_time / 1000.0
            self.first_frames[name] = keys[0]

    def add_model(self, model: str, key: str, top: int = 0,
                  height: int = 0) -> str:
        # A model that shows the image `key`, or `height` rows of it from
        # `top` rows below its top edge.
        region = self.regions[key]
        if not height:
            height = region.height
        left = region.x / self.width
        right = (region.x + region.width) / self.width
        if region.top_first:
            upper = (region.y + top) / self.height
            lower = (region.y + top + height) / self.height
        else:
            upper = (region.y + region.height - top) / self.height
            lower = (region.y + region.height - top - height) / self.height
        models = self.gameworld.model_manager
        name = models.load_textured_rectangle(
            MODEL_FORMAT, region.width, height, self.name, model)
        models.models[name].set_textured_rectangle(
            region.width, height, [left, lower, right, upper])
        return name

    def _load(self) -> dict[str, ImageData]:
        # The pixels of every file. Kivy's loaders keep them only when asked.
        return {
            key: ImageLoader.load(path, keep_data=True)._data[0]
            for key, path in self._files.items()
        }

    def _pack(self, images: dict[str, ImageData]) -> None:
        # In rows, the tallest images first.
        order = sorted((-image.height, key) for key, image in images.items())
        padding = self.padding
        x = y = padding
        row_height = 0
        for _, key in order:
            image = images[key]
            if x + image.width + padding > self.width:
                x = padding
                y += row_height + padding
                row_height = 0
            self.regions[key] = Region(
                x, y, image.width, image.height, image.flip_vertical)
            x += image.width + padding
            row_height = max(row_height, image.height)
        height = 64
        while height < y + row_height + padding:
            height *= 2
        self.height = height

    def _fill(self, texture: Texture, images: dict[str, ImageData]) -> None:
        # A new texture holds whatever was in memory: cleared first, so that
        # the gaps between the images are transparent.
        texture.blit_buffer(
            bytes(self.width * self.height * 4), colorfmt="rgba",
            bufferfmt="ubyte")
        for key, image in images.items():
            region = self.regions[key]
            texture.blit_buffer(
                image.data, size=(region.width, region.height),
                pos=(region.x, region.y), colorfmt=image.fmt,
                bufferfmt="ubyte", rowlength=image.rowlength)

    def _reload(self, texture: Texture) -> None:
        # Kivy calls this when the graphics context was lost.
        self._fill(texture, self._load())
