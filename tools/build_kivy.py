#!/usr/bin/env python3
# The Kivy the game runs on
# =========================
#
# The game runs on a Kivy with patches. `projectk export` writes them into
# ``kivy-patch``, as the one patch they come to:
#
# ``export.toml``
#     the Kivy it is for, where its source comes from, and the PyPatcher it
#     is made with.
# ``patch``
#     the patch files, laid out as the source of Kivy is.
# ``cibuildwheel.toml``
#     what the patches add to the build, when they add anything.
#
# This script takes the source of that Kivy (a release from PyPI, checked
# against the sha256 PyPI gives for it; a branch or a commit from Kivy's
# repository), patches it with that PyPatcher and builds the wheels with
# cibuildwheel::
#
#     uv run tools/build_kivy.py
#     uv run tools/build_kivy.py --python cp313 --python cp314
#     uv run tools/build_kivy.py --output ../global_wheelhouse
#
# The Pythons: ``--python``, else ``CIBW_BUILD`` of the environment, else
# the one that runs this script. What else cibuildwheel reads from the
# environment (``CIBW_ARCHS``, ``MACOSX_DEPLOYMENT_TARGET``, ...) is kept as
# it is set.
#
# The source and the patched copy of it are under ``build/kivy``. The patched
# copy is made again at every run: a patch cannot be applied twice.
#
# Run by uv, cibuildwheel comes with the script (the block below). uv brings
# PyPatcher as well, the one the export names.

# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "cibuildwheel>=3.1",
#     "tomli-w>=1.0",
# ]
# ///

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, Any

import tomli_w

if TYPE_CHECKING:
    from collections.abc import Sequence

ROOT: Path = Path(__file__).resolve().parent.parent

#: What `projectk export` writes, and the files of it.
EXPORT: Path = ROOT / 'kivy-patch'
MANIFEST: str = 'export.toml'
PATCH: str = 'patch'
CONFIG: str = 'cibuildwheel.toml'

#: Where PyPI says what a release of Kivy is made of, and where a branch or
#: a commit of Kivy is taken from, all of it as an archive.
PYPI_RELEASE: str = 'https://pypi.org/pypi/kivy/{}/json'
ARCHIVE: str = 'https://github.com/kivy/kivy/archive/{}.tar.gz'

#: What a branch or a commit may be written as: it goes into an address.
REF: re.Pattern[str] = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,99}')

#: The platform wheels are built for when ``--platform`` names no other, as
#: cibuildwheel calls it. By ``sys.platform``.
PLATFORMS: dict[str, str] = {
    'darwin': 'macos',
    'linux': 'linux',
    'win32': 'windows',
}

#: The Python wheels are built for when nothing names one: the one that
#: runs this script, as cibuildwheel calls it.
PYTHON: str = 'cp{}{}'.format(*sys.version_info[:2])


def log(message: str) -> None:
    print('[kivy] {}'.format(message), flush=True)


def run(command: Sequence[str], env: dict[str, str]) -> None:
    log(' '.join(command))
    subprocess.run(command, check=True, env=env)


def manifest(export: Path) -> dict[str, Any]:
    path = export / MANIFEST
    if not path.is_file():
        raise SystemExit(
            'no {} in {}: `projectk export` writes the patches of Kivy '
            'there'.format(MANIFEST, export))
    with open(path, 'rb') as file:
        return tomllib.load(file)


def download(url: str, archive: Path) -> None:
    archive.parent.mkdir(parents=True, exist_ok=True)
    log('fetching {}'.format(url))
    partial = archive.with_suffix('.part')
    with urllib.request.urlopen(url, timeout=60) as response, \
            open(partial, 'wb') as file:
        shutil.copyfileobj(response, file)
    partial.replace(archive)


def fetch_release(version: str, downloads: Path) -> Path:
    # The source archive of a release, checked against the sha256 PyPI
    # gives for it.
    with urllib.request.urlopen(
            PYPI_RELEASE.format(version), timeout=30) as response:
        release = json.load(response)
    sources = [
        entry for entry in release['urls']
        if entry['packagetype'] == 'sdist']
    if len(sources) != 1:
        raise SystemExit(
            'PyPI has {} source archives for Kivy {}'.format(
                len(sources), version))
    source = sources[0]
    archive = downloads / source['filename']
    if not archive.exists():
        download(source['url'], archive)
    found = hashlib.sha256(archive.read_bytes()).hexdigest()
    wanted: str = source['digests']['sha256']
    if found != wanted:
        archive.unlink()
        raise SystemExit(
            '{} had sha256 {}, PyPI gives {}'.format(
                archive.name, found, wanted))
    return archive


def fetch(kind: str, value: str, downloads: Path) -> Path:
    # The archive of the source, kept in `downloads`.
    if kind == 'version':
        return fetch_release(value, downloads)
    if kind not in ('branch', 'commit'):
        raise SystemExit(
            'Kivy is taken by version, branch or commit, not by '
            '{!r}'.format(kind))
    if not REF.fullmatch(value) or '..' in value:
        raise SystemExit('{!r} is no {} of Kivy'.format(value, kind))
    archive = downloads / 'kivy-{}.tar.gz'.format(value.replace('/', '-'))
    # A branch is not what it was at the last run.
    if kind == 'branch' or not archive.exists():
        download(ARCHIVE.format(value), archive)
    return archive


def unpack(archive: Path, tree: Path) -> Path:
    # A fresh copy of the source: what a build before this one left is gone.
    if tree.exists():
        shutil.rmtree(tree)
    tree.mkdir(parents=True)
    with tarfile.open(archive) as tar:
        tar.extractall(tree, filter='data')
    roots = [path for path in tree.iterdir() if path.is_dir()]
    if len(roots) != 1:
        raise SystemExit('{} holds no single folder'.format(archive.name))
    return roots[0]


def patch(patches: Path, source: Path, pypatcher: str) -> None:
    uv = shutil.which('uv')
    if uv is None:
        raise SystemExit('uv is not on the path: it brings PyPatcher')
    env = dict(os.environ)
    # The environment uv runs this script in is not PyPatcher's.
    env.pop('VIRTUAL_ENV', None)
    run([
        uv, 'run', '--no-project', '--with', pypatcher,
        'python', '-m', 'py_patcher', str(patches), str(source),
        '--in-place'], env)


def quoted(value: str) -> str:
    # cibuildwheel reads a value of `environment` as bash reads what is
    # between double quotes: this is taken as it is written.
    for mark in ('\\', '"', '$', '`'):
        value = value.replace(mark, '\\' + mark)
    return value


def expanded(value: Any, cache: Path, quote: bool = False) -> Any:
    # A part of the configuration, with `{cache}` in it as the folder that
    # stays from build to build.
    if isinstance(value, str):
        folder = cache.as_posix()
        return value.replace('{cache}', quoted(folder) if quote else folder)
    if isinstance(value, dict):
        return {key: expanded(item, cache, quote or key == 'environment')
                for key, item in value.items()}
    if isinstance(value, list):
        return [expanded(item, cache, quote) for item in value]
    return value


def merged(base: dict[str, Any], more: dict[str, Any]) -> dict[str, Any]:
    # Tables are merged key by key, a list is added to, any other value is
    # replaced: what comes later has the last word.
    result = dict(base)
    for key, value in more.items():
        current = result.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            result[key] = merged(current, value)
        elif isinstance(current, list) and isinstance(value, list):
            result[key] = current + [
                item for item in value if item not in current]
        else:
            result[key] = value
    return result


def cibuildwheel_table(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with open(path, 'rb') as file:
        table: dict[str, Any] = tomllib.load(file).get(
            'tool', {}).get('cibuildwheel', {})
    return table


def configuration(source: Path, export: Path, work: Path) -> Path | None:
    # What cibuildwheel is told: what Kivy itself has in [tool.cibuildwheel],
    # then what the patches add. None when the patches add nothing: Kivy's
    # own word is read where it is.
    added = cibuildwheel_table(export / CONFIG)
    if not added:
        return None
    cache = work / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    # cibuildwheel reads one file, and not Kivy's beside it.
    config = work / CONFIG
    config.write_text(tomli_w.dumps({'tool': {'cibuildwheel': merged(
        cibuildwheel_table(source / 'pyproject.toml'),
        expanded(added, cache))}}), encoding='utf-8')
    return config


def build(
        source: Path, config: Path | None, platform: str,
        pythons: Sequence[str], output: Path, home: Path,
) -> None:
    env = dict(os.environ)
    if pythons:
        env['CIBW_BUILD'] = ' '.join(
            '{}-*'.format(python) for python in pythons)
    else:
        env.setdefault('CIBW_BUILD', '{}-*'.format(PYTHON))
    # Kivy's setup.py imports Kivy, which writes a log of the whole build
    # into the user's own Kivy folder and drops the oldest logs there.
    env.setdefault('KIVY_HOME', str(home))
    env.setdefault('KIVY_NO_FILELOG', '1')
    output.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable, '-m', 'cibuildwheel', str(source),
        '--platform', platform, '--output-dir', str(output)]
    if config is not None:
        command += ['--config-file', str(config)]
    run(command, env)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Builds the wheels of the patched Kivy the game runs '
                    'on, from the export of its patches.')
    parser.add_argument(
        '--export', type=Path, default=EXPORT,
        help='the folder `projectk export` wrote (default: kivy-patch)')
    parser.add_argument(
        '--platform', default=PLATFORMS.get(sys.platform),
        help='a platform of cibuildwheel (default: this machine\'s)')
    parser.add_argument(
        '--python', action='append', default=[], metavar='TAG',
        help='a Python, like cp313; may be repeated (default: CIBW_BUILD '
             'of the environment, else {})'.format(PYTHON))
    parser.add_argument(
        '--output', type=Path, default=ROOT / 'wheelhouse',
        help='where the wheels are put (default: wheelhouse)')
    parser.add_argument(
        '--work', type=Path, default=ROOT / 'build' / 'kivy',
        help='where the source is kept and patched (default: build/kivy)')
    args = parser.parse_args(argv)

    if args.platform is None:
        raise SystemExit(
            'no row for {} in PLATFORMS: name one with --platform'.format(
                sys.platform))
    export: Path = args.export.resolve()
    work: Path = args.work.resolve()
    said = manifest(export)
    origin: dict[str, str] = said.get(
        'source', {'kind': 'version', 'value': said['kivy']})
    log('Kivy {} with {}'.format(
        said['kivy'], ', '.join(said.get('patches', [])) or 'no patch'))

    archive = fetch(origin['kind'], origin['value'], work / 'download')
    source = unpack(archive, work / 'source')
    if (export / PATCH).is_dir():
        if not said.get('pypatcher'):
            raise SystemExit(
                '{} names no PyPatcher to patch with'.format(
                    export / MANIFEST))
        patch(export / PATCH, source, said['pypatcher'])
    build(
        source, configuration(source, export, work), args.platform,
        args.python, args.output.resolve(), work / 'home')
    log('done. The wheels are in {}'.format(args.output.resolve()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
