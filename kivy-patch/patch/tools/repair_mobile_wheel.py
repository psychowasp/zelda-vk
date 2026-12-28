# Puts what a Kivy wheel for iOS or Android is used with into the wheel, from
# KIVY_DEPS_ROOT, where tools/build_mobile_dependencies.py has built it:
#
#   ios      .frameworks/<name>.xcframework   SDL2 and its libraries
#   android  .libs/<abi>/lib<name>.so         the same, for the ABI of the wheel
#            .java/                           SDLActivity and what it needs
#            .include/                        the headers of SDL2
#
# The project that makes the app takes them from there. The wheel is written
# again into DEST_DIR, with what was added in its RECORD. A wheel that was
# built with USE_SDL2=0 uses none of it, and goes there as it is.
from __future__ import annotations

from py_patcher import *  # type: ignore

add_file()

import argparse
import base64
import hashlib
import os
import shutil
import sys
import zipfile
from pathlib import Path

# The platform tag of an Android wheel has the ABI in it.
ANDROID_ABIS: dict[str, str] = {'arm64_v8a': 'arm64-v8a', 'x86_64': 'x86_64'}


class Failed(Exception):
    pass


def without_sdl2() -> bool:
    # USE_SDL2=0, as setup.py reads it.
    try:
        return not int(os.environ.get('USE_SDL2') or '1')
    except ValueError:
        return False


def files_in(folder: Path, under: str) -> list[tuple[Path, str]]:
    # The files of a folder, each with its name in the wheel.
    return [
        (path, '{}/{}'.format(under, path.relative_to(folder).as_posix()))
        for path in sorted(folder.rglob('*')) if path.is_file()]


def ios_files(dist: Path) -> list[tuple[Path, str]]:
    frameworks = dist / 'Frameworks'
    found = sorted(frameworks.glob('*.xcframework')) \
        if frameworks.is_dir() else []
    if not found:
        raise Failed('there is no xcframework in {}'.format(frameworks))
    return [file for xcframework in found for file in files_in(
        xcframework, '.frameworks/' + xcframework.name)]


def android_files(dist: Path, tag: str) -> list[tuple[Path, str]]:
    abi = next((abi for name, abi in ANDROID_ABIS.items()
                if tag.endswith(name)), None)
    if abi is None:
        raise Failed('{} is not an ABI of Android that is known here: '
                     '{}'.format(tag, ', '.join(ANDROID_ABIS)))
    libraries = dist / 'libs' / abi
    files = [(path, '.libs/{}/{}'.format(abi, path.name))
             for path in sorted(libraries.glob('*.so'))] \
        if libraries.is_dir() else []
    if not files:
        raise Failed('there is no library in {}'.format(libraries))
    # The same for every ABI, so every wheel has all of it.
    for folder, under in (('java', '.java'), ('include', '.include')):
        if (dist / folder).is_dir():
            files += files_in(dist / folder, under)
    return files


def record_line(name: str, data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest())
    return '{},sha256={},{}'.format(
        name, digest.rstrip(b'=').decode('ascii'), len(data))


def repair(wheel: Path, target: Path, dist: Path) -> Path:
    # name-version-python-abi-platform.whl
    tag = wheel.stem.split('-')[-1]
    if tag.startswith('ios_'):
        added = ios_files(dist)
    elif tag.startswith('android_'):
        added = android_files(dist, tag)
    else:
        raise Failed('{} is not a wheel for iOS or Android'.format(wheel.name))
    target.mkdir(parents=True, exist_ok=True)
    repaired = target / wheel.name
    with zipfile.ZipFile(wheel) as source, zipfile.ZipFile(
            repaired, 'w', compression=zipfile.ZIP_DEFLATED) as out:
        record = next(
            (name for name in source.namelist()
             if name.endswith('.dist-info/RECORD')), None)
        if record is None:
            raise Failed('{} has no RECORD'.format(wheel.name))
        there = set(source.namelist())
        for info in source.infolist():
            if info.filename != record:
                out.writestr(info, source.read(info.filename))
        lines = source.read(record).decode('utf-8').splitlines()
        for path, name in added:
            if name in there:
                raise Failed('{} has {} already'.format(wheel.name, name))
            data = path.read_bytes()
            out.writestr(name, data)
            lines.append(record_line(name, data))
        out.writestr(record, '\n'.join(lines) + '\n')
    print('{}: {} files added'.format(repaired.name, len(added)))
    return repaired


def keep(wheel: Path, target: Path) -> Path:
    # The wheel as it is: nothing it is used with has to be in it.
    target.mkdir(parents=True, exist_ok=True)
    kept = target / wheel.name
    shutil.copyfile(wheel, kept)
    print('{}: built without SDL2, nothing added'.format(kept.name))
    return kept


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Add SDL2 to a Kivy wheel for iOS or Android.')
    parser.add_argument('wheel', type=Path)
    parser.add_argument('dest_dir', type=Path)
    options = parser.parse_args()
    root = os.environ.get('KIVY_DEPS_ROOT')
    try:
        if without_sdl2():
            keep(options.wheel, options.dest_dir)
        elif not root:
            raise Failed('KIVY_DEPS_ROOT is not set')
        else:
            repair(options.wheel, options.dest_dir, Path(root) / 'dist')
    except (Failed, OSError, zipfile.BadZipFile) as error:
        print('error: {}'.format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
