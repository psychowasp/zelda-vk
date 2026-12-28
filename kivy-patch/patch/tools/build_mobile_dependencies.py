# SDL2, SDL2_image, SDL2_mixer and SDL2_ttf for iOS or Android, built from
# their release sources into KIVY_DEPS_ROOT, where setup.py looks for them:
#
#   ios      dist/Frameworks/<name>.xcframework   the device and the simulator
#            dist/include/SDL2                    the headers of SDL2
#   android  dist/libs/<abi>/lib<name>.so
#            dist/include/SDL2                    the headers of all four
#            dist/java                            SDLActivity and what it needs
#
# What is there already is not built again. FORCE_REBUILD=1 starts from
# nothing. With USE_SDL2=0, which tells setup.py to build Kivy without SDL2,
# there is nothing to build.
from __future__ import annotations

from py_patcher import *  # type: ignore

add_file()

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

RELEASE: str = ('https://github.com/libsdl-org/{repository}/releases/download/'
                'release-{version}/{name}-{version}.tar.gz')


@dataclass(frozen=True)
class Library:
    # SDL2_image
    name: str
    # SDL_image, of github.com/libsdl-org
    repository: str
    version: str
    # Of the release's .tar.gz.
    sha256: str
    # iOS: its Xcode project, and the scheme in it that makes the framework.
    project: str = ''
    scheme: str = 'Framework'
    # Android: what CMake is told about it.
    cmake: tuple[str, ...] = ()
    # Android: external/ lists what it is built with, as git modules.
    externals: bool = False

    @property
    def folder(self) -> str:
        return '{}-{}'.format(self.name, self.version)

    @property
    def url(self) -> str:
        return RELEASE.format(
            repository=self.repository, version=self.version, name=self.name)


IOS: tuple[Library, ...] = (
    Library(
        'SDL2', 'SDL', '2.28.5',
        '332cb37d0be20cb9541739c61f79bae5a477427d79ae85e352089afdaf6666e4',
        project='Xcode/SDL/SDL.xcodeproj', scheme='Framework-iOS'),
    Library(
        'SDL2_image', 'SDL_image', '2.8.0',
        '76ba035fd032c12987e4a0d39aa1f2e79989a51cea72f79d18ab084a24adc9cc',
        project='Xcode/SDL_image.xcodeproj'),
    Library(
        'SDL2_mixer', 'SDL_mixer', '2.8.0',
        '1cfb34c87b26dbdbc7afd68c4f545c0116ab5f90bbfecc5aebe2a9cb4bb31549',
        project='Xcode/SDL_mixer.xcodeproj'),
    Library(
        'SDL2_ttf', 'SDL_ttf', '2.22.0',
        'd48cbd1ce475b9e178206bf3b72d56b66d84d44f64ac05803328396234d67723',
        project='Xcode/SDL_ttf.xcodeproj'),
)

ANDROID: tuple[Library, ...] = (
    Library(
        'SDL2', 'SDL', '2.30.11',
        '8b8d4aef2038533da814965220f88f77d60dfa0f32685f80ead65e501337da7f',
        cmake=('-DSDL_SHARED=ON', '-DSDL_STATIC=OFF')),
    Library(
        'SDL2_image', 'SDL_image', '2.8.2',
        '8f486bbfbcf8464dd58c9e5d93394ab0255ce68b51c5a966a918244820a76ddc',
        cmake=('-DBUILD_SHARED_LIBS=ON', '-DSDL2IMAGE_VENDORED=ON',
               '-DSDL2IMAGE_PNG=ON', '-DSDL2IMAGE_JPG=ON')),
    Library(
        'SDL2_mixer', 'SDL_mixer', '2.8.0',
        '1cfb34c87b26dbdbc7afd68c4f545c0116ab5f90bbfecc5aebe2a9cb4bb31549',
        cmake=('-DBUILD_SHARED_LIBS=ON', '-DSDL2MIXER_VENDORED=ON',
               '-DSDL2MIXER_MP3=ON', '-DSDL2MIXER_OGG=ON'),
        externals=True),
    Library(
        'SDL2_ttf', 'SDL_ttf', '2.22.0',
        'd48cbd1ce475b9e178206bf3b72d56b66d84d44f64ac05803328396234d67723',
        cmake=('-DBUILD_SHARED_LIBS=ON', '-DSDL2TTF_VENDORED=ON',
               '-DSDL2TTF_HARFBUZZ=OFF', '-DSDL2TTF_SAMPLES=OFF',
               '-DCMAKE_POLICY_VERSION_MINIMUM=3.5')),
)

# The SDK of Xcode, and what xcodebuild calls what it is for.
IOS_SDKS: tuple[tuple[str, str], ...] = (
    ('iphoneos', 'generic/platform=iOS'),
    ('iphonesimulator', 'generic/platform=iOS Simulator'),
)

ANDROID_ABIS: tuple[str, ...] = ('arm64-v8a', 'x86_64')
# The oldest Android the libraries run on.
ANDROID_API: int = 21


class Failed(Exception):
    pass


def say(text: str) -> None:
    print(text, flush=True)


def without_sdl2() -> bool:
    # USE_SDL2=0, as setup.py reads it.
    try:
        return not int(os.environ.get('USE_SDL2') or '1')
    except ValueError:
        return False


def run(command: list[str], cwd: Path | None = None) -> None:
    say('$ ' + ' '.join(command))
    try:
        code = subprocess.call(command, cwd=cwd)
    except OSError as error:
        raise Failed('{}: {}'.format(command[0], error)) from None
    if code != 0:
        raise Failed('{} ended with {}'.format(command[0], code))


def download(library: Library, folder: Path) -> Path:
    archive = folder / (library.folder + '.tar.gz')
    if not archive.is_file():
        say('Downloading {}'.format(library.url))
        folder.mkdir(parents=True, exist_ok=True)
        part = archive.with_name(archive.name + '.part')
        try:
            with urllib.request.urlopen(library.url, timeout=60) as response, \
                    open(part, 'wb') as fd:
                shutil.copyfileobj(response, fd)
        except OSError as error:
            raise Failed('{}: {}'.format(library.url, error)) from None
        part.replace(archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != library.sha256:
        archive.unlink()
        raise Failed(
            '{} is not the release that is built here: its sha256 is {}, '
            'not {}'.format(library.url, digest, library.sha256))
    return archive


def source_of(library: Library, root: Path) -> Path:
    # The source of the library, taken out of its archive once.
    source = root / 'build' / library.folder
    if not source.is_dir():
        archive = download(library, root / 'download')
        say('Unpacking {}'.format(archive.name))
        fresh = root / 'build' / (library.folder + '.unpacking')
        if fresh.exists():
            shutil.rmtree(fresh)
        with tarfile.open(archive) as tar:
            tar.extractall(fresh, filter='data')
        (fresh / library.folder).replace(source)
        shutil.rmtree(fresh)
    return source


def copy_tree(source: Path, target: Path) -> None:
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target, symlinks=True)


# MARK: - iOS

def ios_slice(xcframework: Path, sdk: str) -> Path:
    # The folder in an xcframework that has the framework for an SDK.
    simulator = sdk == 'iphonesimulator'
    for part in sorted(xcframework.iterdir()):
        if part.name.startswith('ios-') and (
                part.name.endswith('-simulator') == simulator):
            return part
    raise Failed('{} has nothing for {}'.format(xcframework, sdk))


def build_ios(root: Path) -> None:
    frameworks = root / 'dist' / 'Frameworks'
    frameworks.mkdir(parents=True, exist_ok=True)
    jobs = str(os.cpu_count() or 4)
    for library in IOS:
        made = frameworks / (library.name + '.xcframework')
        if made.is_dir():
            say('{} is there already'.format(made))
            continue
        source = source_of(library, root)
        archives = source / 'build-ios'
        if archives.exists():
            shutil.rmtree(archives)
        parts: list[str] = []
        for sdk, destination in IOS_SDKS:
            say('-- {} for {}'.format(library.name, sdk))
            settings = ['BUILD_LIBRARY_FOR_DISTRIBUTION=YES',
                        'SKIP_INSTALL=NO', 'MACH_O_TYPE=mh_dylib',
                        # SDL2 has its Metal shaders compiled in a header:
                        # their source needs a Metal toolchain for nothing.
                        'EXCLUDED_SOURCE_FILE_NAMES=SDL_shaders_metal.metal',
                        # Thousands of them, and none is about this build.
                        'GCC_WARN_INHIBIT_ALL_WARNINGS=YES']
            if library.name != 'SDL2':
                sdl2 = ios_slice(frameworks / 'SDL2.xcframework', sdk)
                settings += [
                    'FRAMEWORK_SEARCH_PATHS={}'.format(sdl2),
                    'HEADER_SEARCH_PATHS={}'.format(
                        sdl2 / 'SDL2.framework' / 'Headers')]
            run(['xcodebuild', 'archive', '-quiet',
                 '-project', library.project, '-scheme', library.scheme,
                 '-archivePath', str(archives / sdk),
                 '-destination', destination, '-configuration', 'Release',
                 '-jobs', jobs, *settings], cwd=source)
            parts += ['-framework', str(
                archives / (sdk + '.xcarchive') / 'Products' / 'Library'
                / 'Frameworks' / (library.name + '.framework'))]
        # Made beside the others and then moved: one that is there is whole.
        fresh = archives / (library.name + '.xcframework')
        run(['xcodebuild', '-create-xcframework', *parts,
             '-output', str(fresh)])
        if library.name == 'SDL2':
            copy_tree(
                ios_slice(fresh, 'iphoneos') / 'SDL2.framework' / 'Headers',
                root / 'dist' / 'include' / 'SDL2')
        fresh.replace(made)
        shutil.rmtree(archives)


# MARK: - Android

def version_key(path: Path) -> tuple[int, ...]:
    return tuple(int(part) for part in path.name.split('.') if part.isdigit())


def newest(folder: Path) -> Path | None:
    # The folder of the newest version in a folder of versions.
    versions = [path for path in folder.iterdir() if path.is_dir()] \
        if folder.is_dir() else []
    return max(versions, key=version_key, default=None)


def android_ndk() -> Path:
    for name in ('ANDROID_NDK_HOME', 'ANDROID_NDK_ROOT'):
        if os.environ.get(name):
            return Path(os.environ[name])
    home = os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')
    if not home:
        raise Failed(
            'ANDROID_HOME is not set: it is the folder of the Android SDK, '
            'with the NDK in ndk/<version>')
    ndk = newest(Path(home) / 'ndk')
    if ndk is None:
        raise Failed(
            'there is no NDK in {}: install one with the sdkmanager, or set '
            'ANDROID_NDK_HOME'.format(Path(home) / 'ndk'))
    return ndk


def cmake_command() -> str:
    found = shutil.which('cmake')
    if found:
        return found
    home = os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')
    own = newest(Path(home) / 'cmake') if home else None
    if own is None or not (own / 'bin' / 'cmake').is_file():
        raise Failed(
            'there is no cmake: install it, or the one of the Android SDK '
            'with the sdkmanager')
    return str(own / 'bin' / 'cmake')


def clone_externals(source: Path) -> None:
    # What external/download.sh of the library does: the git modules of
    # .gitmodules, each on the branch that is named there.
    module: dict[str, str] = {}
    modules: list[dict[str, str]] = []
    for line in (source / '.gitmodules').read_text().splitlines():
        if line.startswith('['):
            module = {}
            modules.append(module)
        elif '=' in line:
            key, _, value = line.partition('=')
            module[key.strip()] = value.strip()
    for module in modules:
        target = source / module['path']
        if target.is_dir() and any(target.iterdir()):
            continue
        if target.exists():
            shutil.rmtree(target)
        run(['git', 'clone', '--depth', '1', '--recursive',
             '--shallow-submodules', '--branch', module['branch'],
             module['url'], str(target)])


def android_library(root: Path, abi: str, library: Library) -> Path:
    return root / 'dist' / 'libs' / abi / 'lib{}.so'.format(library.name)


def build_android(root: Path) -> None:
    include = root / 'dist' / 'include' / 'SDL2'
    java = root / 'dist' / 'java'
    if include.is_dir() and java.is_dir() and all(
            android_library(root, abi, library).is_file()
            for abi in ANDROID_ABIS for library in ANDROID):
        say('The libraries are there already in {}'.format(root / 'dist'))
        return
    ndk = android_ndk()
    toolchain = ndk / 'build' / 'cmake' / 'android.toolchain.cmake'
    if not toolchain.is_file():
        raise Failed('{} is not an NDK: there is no {}'.format(ndk, toolchain))
    say('NDK: {}'.format(ndk))
    cmake = cmake_command()
    for abi in ANDROID_ABIS:
        # What is installed for one ABI: the later ones find SDL2 in it.
        staging = root / ('staging-' + abi)
        for library in ANDROID:
            made = android_library(root, abi, library)
            if made.is_file():
                continue
            say('-- {} for {}'.format(library.name, abi))
            source = source_of(library, root)
            if library.externals:
                clone_externals(source)
            build = source / ('build-' + abi)
            options = [
                '-DCMAKE_TOOLCHAIN_FILE={}'.format(toolchain),
                '-DANDROID_ABI={}'.format(abi),
                '-DANDROID_PLATFORM=android-{}'.format(ANDROID_API),
                '-DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON',
                '-DCMAKE_BUILD_TYPE=Release',
                '-DCMAKE_INSTALL_PREFIX={}'.format(staging),
                *library.cmake]
            if library.name != 'SDL2':
                options.append('-DSDL2_DIR={}'.format(
                    staging / 'lib' / 'cmake' / 'SDL2'))
            run([cmake, '-S', str(source), '-B', str(build), *options])
            run([cmake, '--build', str(build), '--config', 'Release',
                 '--parallel'])
            run([cmake, '--install', str(build), '--config', 'Release'])
            made.parent.mkdir(parents=True, exist_ok=True)
            # The name the others link to; a version is not part of it.
            shutil.copyfile(
                staging / 'lib' / made.name, made.with_name('.' + made.name))
            made.with_name('.' + made.name).replace(made)
    # The headers are the same for every ABI.
    copy_tree(root / ('staging-' + ANDROID_ABIS[0]) / 'include' / 'SDL2',
              include)
    # SDLActivity and the rest of what an app with SDL2 in it is made of.
    copy_tree(
        source_of(ANDROID[0], root) / 'android-project' / 'app' / 'src'
        / 'main' / 'java', java)


PLATFORMS: dict[str, tuple[str, Callable[[Path], None]]] = {
    'ios': ('ios-kivy-dependencies', build_ios),
    'android': ('android-kivy-dependencies', build_android),
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Build SDL2 and its libraries for iOS or Android.')
    parser.add_argument('platform', choices=sorted(PLATFORMS))
    options = parser.parse_args()
    if without_sdl2():
        say('USE_SDL2=0: Kivy is built without SDL2, nothing to build')
        return 0
    folder, build = PLATFORMS[options.platform]
    root = Path(os.environ.get('KIVY_DEPS_ROOT') or folder).resolve()
    if os.environ.get('FORCE_REBUILD', '0') not in ('', '0') and root.exists():
        say('FORCE_REBUILD: removing {}'.format(root))
        shutil.rmtree(root)
    say('SDL2 for {} in {}'.format(options.platform, root))
    try:
        build(root)
    except Failed as error:
        print('error: {}'.format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
