#!/usr/bin/env python3
# The wheels, tried together
# ==========================
#
# Installs every project a folder has wheels of into one environment, as the
# game gets them, and imports what is named: once for each Python the folder
# has wheels for::
#
#     uv run tools/try_wheels.py wheels --import kivy_vulkan --import skia
#
# The folder goes before PyPI: a project it has is taken from it. What its
# wheels need and it does not have comes from PyPI. Wheels for another
# machine than this one (arm64 on an Intel Mac) are left where they are:
# they do not run here.
#
# The environments are under ``build/try``, made again at every run.
#
# Needs uv: it makes the environments and installs into them.

# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

ROOT: Path = Path(__file__).resolve().parent.parent

#: Where the Python of an environment is, from its folder. By
#: ``sys.platform``; the first row is for those that have none.
PYTHONS: dict[str, str] = {
    '': 'bin/python',
    'win32': 'Scripts/python.exe',
}

#: The tag of a wheel that is for one CPython, like cp313.
CPYTHON: re.Pattern[str] = re.compile(r'cp3(\d+)')


def log(message: str) -> None:
    print('[try] {}'.format(message), flush=True)


def run(command: Sequence[str], env: dict[str, str]) -> None:
    log(' '.join(command))
    subprocess.run(command, check=True, env=env)


def projects(wheels: Sequence[Path]) -> list[str]:
    # What a wheel is named by starts with its project.
    return sorted({
        re.sub(r'[-_.]+', '-', wheel.name.split('-', 1)[0]).lower()
        for wheel in wheels})


def pythons(wheels: Sequence[Path]) -> list[str]:
    # The Pythons the wheels are for, like 3.13: the tag before the last
    # two of a wheel's name.
    found: set[int] = set()
    for wheel in wheels:
        tag = CPYTHON.fullmatch(wheel.stem.split('-')[-3])
        if tag is not None:
            found.add(int(tag.group(1)))
    return ['3.{}'.format(minor) for minor in sorted(found)]


def attempt(
        python: str, folder: Path, names: Sequence[str],
        modules: Sequence[str], work: Path, uv: str, env: dict[str, str],
) -> None:
    home = work / python
    run([uv, 'venv', '--python', python, str(home)], env)
    inside = home / PYTHONS.get(sys.platform, PYTHONS[''])
    run([
        uv, 'pip', 'install', '--python', str(inside),
        '--find-links', str(folder), *names], env)
    if modules:
        run([str(inside), '-c', 'import ' + ', '.join(modules)], env)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Installs the wheels of a folder together and imports '
                    'what they hold.')
    parser.add_argument(
        'wheels', type=Path, help='the folder the wheels are in')
    parser.add_argument(
        '--import', dest='modules', action='append', default=[],
        metavar='MODULE', help='a module to import; may be repeated')
    parser.add_argument(
        '--work', type=Path, default=ROOT / 'build' / 'try',
        help='where the environments are made (default: build/try)')
    args = parser.parse_args(argv)

    uv = shutil.which('uv')
    if uv is None:
        raise SystemExit('uv is not on the path: it makes the environments')
    folder: Path = args.wheels.resolve()
    found = sorted(folder.glob('*.whl'))
    if not found:
        raise SystemExit('no wheel in {}'.format(folder))
    versions = pythons(found)
    if not versions:
        raise SystemExit('no wheel in {} is for one Python'.format(folder))

    work: Path = args.work.resolve()
    if work.exists():
        shutil.rmtree(work)
    env = dict(os.environ)
    # The environment uv runs this script in is not one that is tried.
    env.pop('VIRTUAL_ENV', None)
    # Kivy is imported: it keeps no log of that in the user's own folder.
    env.setdefault('KIVY_HOME', str(work / 'home'))
    env.setdefault('KIVY_NO_FILELOG', '1')
    names = projects(found)
    for python in versions:
        log('Python {}: {}'.format(python, ', '.join(names)))
        attempt(python, folder, names, args.modules, work, uv, env)
    log('done: {} with Python {}'.format(
        ', '.join(names), ', '.join(versions)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
