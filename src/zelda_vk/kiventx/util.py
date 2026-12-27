from __future__ import annotations

from csv import reader

from kivy.resources import resource_find


def import_csv_layout(path: str) -> list[list[str]]:
    with open(resource_find(path)) as level_map:
        return list(reader(level_map, delimiter=","))
