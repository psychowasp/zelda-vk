#!/usr/bin/env python3
# The index of the game's wheels
# ==============================
#
# Lays a folder of wheels out as a package index, the pages uv and pip read
# to find and install them::
#
#     python tools/wheel_index.py wheels site
#     python tools/wheel_index.py wheels site --title zelda-vk
#
# ``site/wheels``
#     the wheels, and beside each its metadata (``<wheel>.metadata``): an
#     installer reads that to see what a wheel needs, without taking the
#     wheel.
# ``site/simple/index.html``
#     the projects.
# ``site/simple/<project>/index.html``
#     the wheels of a project, each with its sha256 and the Pythons it is
#     for.
# ``site/index.html``
#     the projects, for who opens the site in a browser.
# ``site/.nojekyll``
#     GitHub Pages serves the files as they are.
#
# The site is made again from nothing at every run. It needs only Python.

# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///

from __future__ import annotations

import argparse
import hashlib
import html
import re
import shutil
import sys
import zipfile
from dataclasses import dataclass
from email.parser import BytesHeaderParser
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

if TYPE_CHECKING:
    from collections.abc import Sequence

#: The folders of the site, and what says a folder is one.
WHEELS: str = 'wheels'
SIMPLE: str = 'simple'
MARK: str = '.nojekyll'

#: A page: ``{title}`` and ``{body}`` are replaced.
PAGE: str = '''\
<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8">
    <meta name="pypi:repository-version" content="1.0">
    <title>{title}</title>
  </head>
  <body>
    <h1>{title}</h1>
{body}
  </body>
</html>
'''


@dataclass(frozen=True)
class Wheel:
    path: Path
    #: The project it is of, as an index names it.
    project: str
    sha256: str
    #: Its METADATA, and the Pythons that says it is for ('' for any).
    metadata: bytes
    requires_python: str

    @property
    def name(self) -> str:
        return self.path.name


def log(message: str) -> None:
    print('[index] {}'.format(message), flush=True)


def normalized(name: str) -> str:
    # The name of a project as an index spells it.
    return re.sub(r'[-_.]+', '-', name).lower()


def read(path: Path) -> Wheel:
    with zipfile.ZipFile(path) as archive:
        found = [
            name for name in archive.namelist()
            if name.endswith('.dist-info/METADATA') and name.count('/') == 1]
        if len(found) != 1:
            raise SystemExit('{} has no METADATA of its own'.format(path.name))
        metadata = archive.read(found[0])
    said = BytesHeaderParser().parsebytes(metadata)
    return Wheel(
        path=path,
        # What a wheel is named by starts with its project.
        project=normalized(path.name.split('-', 1)[0]),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        metadata=metadata,
        requires_python=str(said.get('Requires-Python', '')).strip())


def page(title: str, lines: Sequence[str]) -> str:
    return PAGE.format(
        title=html.escape(title),
        body='\n'.join('    ' + line for line in lines))


def link(wheel: Wheel) -> str:
    # A wheel in the page of its project: from simple/<project>/.
    of_metadata = 'sha256=' + hashlib.sha256(wheel.metadata).hexdigest()
    said = [
        'href="../../{}/{}#sha256={}"'.format(
            WHEELS, quote(wheel.name), wheel.sha256),
        # Both names of the same thing: the older one is still asked for.
        'data-core-metadata="{}"'.format(of_metadata),
        'data-dist-info-metadata="{}"'.format(of_metadata)]
    if wheel.requires_python:
        said.append('data-requires-python="{}"'.format(
            html.escape(wheel.requires_python)))
    return '<a {}>{}</a><br>'.format(' '.join(said), html.escape(wheel.name))


def check(site: Path) -> None:
    # A site takes the place of the one before it, and of nothing else.
    if not site.exists():
        return
    if not site.is_dir():
        raise SystemExit('{} is no folder'.format(site))
    if not (site / MARK).is_file() and any(site.iterdir()):
        raise SystemExit(
            '{} has files in it and is no site of this: name a new folder '
            'or an empty one'.format(site))


def write(wheels: Sequence[Wheel], site: Path, title: str) -> None:
    check(site)
    if site.exists():
        shutil.rmtree(site)
    (site / WHEELS).mkdir(parents=True)
    (site / MARK).write_bytes(b'')

    projects: dict[str, list[Wheel]] = {}
    for wheel in wheels:
        projects.setdefault(wheel.project, []).append(wheel)
        shutil.copyfile(wheel.path, site / WHEELS / wheel.name)
        (site / WHEELS / (wheel.name + '.metadata')).write_bytes(
            wheel.metadata)

    for project, files in sorted(projects.items()):
        folder = site / SIMPLE / project
        folder.mkdir(parents=True)
        (folder / 'index.html').write_text(page(
            'Links for {}'.format(project),
            [link(wheel) for wheel in files]), encoding='utf-8')
        log('{}: {}'.format(project, len(files)))

    names = sorted(projects)
    (site / SIMPLE / 'index.html').write_text(page(
        'Simple index',
        ['<a href="{0}/">{0}</a><br>'.format(name) for name in names]),
        encoding='utf-8')
    (site / 'index.html').write_text(page(
        title,
        ['<a href="{0}/{1}/">{1}</a><br>'.format(SIMPLE, name)
         for name in names]), encoding='utf-8')


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Lays a folder of wheels out as a package index.')
    parser.add_argument(
        'wheels', type=Path, help='the folder the wheels are in')
    parser.add_argument(
        'site', type=Path, help='the folder the index is made in')
    parser.add_argument(
        '--title', default='Wheels',
        help='what the first page is called (default: Wheels)')
    args = parser.parse_args(argv)

    found = sorted(args.wheels.glob('*.whl'))
    if not found:
        raise SystemExit('no wheel in {}'.format(args.wheels))
    write([read(path) for path in found], args.site.resolve(), args.title)
    log('done, in {}'.format(args.site.resolve()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
