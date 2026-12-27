from __future__ import annotations

from collections.abc import Callable

from kivy.core.window import Window


class Controls:
    # What the keys ask for. `x` and `y` are the direction held (-1, 0 or
    # 1), `attack` says whether that key is held, and `listener` is called
    # with the name of an action when its key goes down.
    # Kivy keeps the handlers it is bound to by weak reference.
    __slots__ = ("__weakref__", "_keys", "attack", "keymap", "listener", "x",
                 "y")

    def __init__(self, keymap: dict[int, str],
                 listener: Callable[[str], None]) -> None:
        self.keymap: dict[int, str] = keymap
        self.listener: Callable[[str], None] = listener
        self.x: int = 0
        self.y: int = 0
        self.attack: bool = False
        self._keys: set[int] = set()
        Window.bind(on_key_down=self._key_down, on_key_up=self._key_up)

    def release(self) -> None:
        self._keys.clear()
        self._refresh()

    def _key_down(self, window: object, key: int, *args: object) -> None:
        # A held key comes again and again: only its first time counts.
        if key in self.keymap and key not in self._keys:
            self._keys.add(key)
            self._refresh()
            self.listener(self.keymap[key])

    def _key_up(self, window: object, key: int, *args: object) -> None:
        if key in self._keys:
            self._keys.discard(key)
            self._refresh()

    def _refresh(self) -> None:
        x = y = 0
        attack = False
        keymap = self.keymap
        for key in self._keys:
            action = keymap[key]
            if action == "left":
                x -= 1
            elif action == "right":
                x += 1
            elif action == "down":
                y -= 1
            elif action == "up":
                y += 1
            elif action == "attack":
                attack = True
        # Two keys of one direction (an arrow and a letter) are still one.
        self.x = max(-1, min(1, x))
        self.y = max(-1, min(1, y))
        self.attack = attack
