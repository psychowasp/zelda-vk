# The builder and the parser of the kv language are built: Cython is told of
# kivy/lang/builder.pyx and parser.pyx, and their stubs go into the wheel
# beside what is built of them.
#
# Both are edits, which go where the code they name is: another patch of
# setup.py can come before this one or after it.
# setup.py has a merge() of its own, so the names of py_patcher are in `p`.
# iOS and Android wheels from cibuildwheel, as kivy2x builds them.
# Kivy 2.3.x builds for iOS only inside of kivy-ios and for Android only
# inside of python-for-android, both from C files that were made on another
# machine. With this it builds like any other platform: Cython runs, and SDL2
# is taken from KIVY_DEPS_ROOT, where tools/build_mobile_dependencies.py puts
# it. USE_SDL2=0 builds without SDL2 there too, as it does everywhere else.
# ---- patch: cython-lang ----
import py_patcher as p  # type: ignore

p.insert_after(
    'sources = ...',
    "sources['lang/parser.pyx'] = base_flags\n"
    "sources['lang/builder.pyx'] = base_flags")

p.replace(
    "glob_paths('*.pxd', '*.pxi')",
    "glob_paths('*.pxd', '*.pxi', 'lang/*.pyi')")


# ---- patch: mobile-support/wheels ----
import py_patcher as p  # type: ignore


@p.modify
def pkgconfig():
    ...


@p.add
def ios_is_simulator() -> bool:
    from platform import ios_ver
    return bool(ios_ver().is_simulator)


@p.add
def ios_framework(name: str) -> str:
    # <name>.framework for what is built, the device or the simulator, from
    # KIVY_DEPS_ROOT/dist/Frameworks/<name>.xcframework.
    xcframework = join(
        KIVY_DEPS_ROOT or '', 'dist', 'Frameworks', name + '.xcframework')
    simulator = ios_is_simulator()
    for part in sorted(os.listdir(xcframework)) if isdir(xcframework) else ():
        if part.startswith('ios-') and part.endswith('-simulator') == simulator:
            return join(xcframework, part, name + '.framework')
    return join(xcframework, 'ios', name + '.framework')


@p.add
def ios_sdk_path() -> str:
    # cibuildwheel sets no SDKROOT: Xcode says where the SDK is.
    import subprocess
    sdk = 'iphonesimulator' if ios_is_simulator() else 'iphoneos'
    try:
        return subprocess.check_output(
            ['xcrun', '--sdk', sdk, '--show-sdk-path'],
            stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return ''


@p.add
def android_abi() -> str:
    # cibuildwheel says which Android is built with CIBW_HOST_TRIPLET.
    if 'x86_64' in environ.get('CIBW_HOST_TRIPLET', ''):
        return 'x86_64'
    return 'arm64-v8a'


# Cython runs on iOS and Android as it does everywhere else.
p.remove('''
if platform in ('ios', 'android'):
    print('Not using cython on %s' % platform)
    can_use_cython = False
''')

# The window of iOS and of Android is the one of SDL2, unless the build was
# told USE_SDL2=0: until now iOS had it whatever was said.
if platform == 'ios':
    ...
    p.replace(
        "c_options['use_sdl2'] = True",
        "c_options['use_sdl2'] = c_options['use_sdl2'] is not False")
elif platform == 'android':
    c_options['use_android'] = True
    c_options['use_sdl2'] = c_options['use_sdl2'] is not False

p.replace(
    'if not sdl2_valid and platform != "ios":',
    'if not sdl2_valid and platform not in ("ios", "android"):')

if c_options['use_sdl2'] or can_autodetect_sdl2:
    ...
    if platform == 'ios':
        sdl2_flags = {'extra_link_args': [], 'include_dirs': []}
        sdl2_valid = True
        for name in ('SDL2', 'SDL2_ttf', 'SDL2_image', 'SDL2_mixer'):
            f_path = ios_framework(name)
            if not exists(f_path):
                print('Missing framework {}'.format(f_path))
                sdl2_valid = False
                continue
            sdl2_flags['extra_link_args'] += [
                '-framework', name, '-F', dirname(f_path)]
            sdl2_flags['include_dirs'] += [
                join(f_path, 'Headers'),
                join(KIVY_DEPS_ROOT, 'dist', 'include')]
            print('Found sdl2 frameworks: {}'.format(f_path))
        c_options['use_sdl2'] = sdl2_valid
        if sdl2_valid:
            sdl2_source = 'ios-frameworks'
            print('Activate SDL2 compilation')
    if platform == 'android':
        android_dist = join(KIVY_DEPS_ROOT or os.getcwd(), 'dist')
        sdl2_flags = {
            'libraries': ['SDL2', 'SDL2_ttf', 'SDL2_image', 'SDL2_mixer'],
            'extra_link_args': [],
            # <SDL2/SDL.h> and "SDL.h" are both written.
            'include_dirs': [
                join(android_dist, 'include'),
                join(android_dist, 'include', 'SDL2')],
            'library_dirs': [join(android_dist, 'libs', android_abi())]}
        for f_path in sdl2_flags['include_dirs'] + sdl2_flags['library_dirs']:
            if not exists(f_path):
                print('Missing SDL2 folder {}'.format(f_path))
        sdl2_source = 'android-libraries'


@p.modify
def determine_base_flags():
    p.replace(
        "sysroot = environ.get('IOSSDKROOT', environ.get('SDKROOT'))",
        "sysroot = environ.get('IOSSDKROOT', environ.get('SDKROOT')) "
        "or ios_sdk_path()")


@p.modify
def determine_gl_flags():
    if platform == 'win32':
        ...
    elif platform == 'ios':
        # OpenGL ES is a framework there, not a library.
        p.remove("flags['libraries'] = ['GLESv2']")
    elif platform == 'android':
        # The compiler of the NDK knows where its headers and libraries are.
        p.replace(
            "flags['include_dirs'] = [join(ndkplatform, 'usr', 'include')]",
            "flags['include_dirs'] = ("
            "[join(ndkplatform, 'usr', 'include')] if ndkplatform else [])")
        p.replace(
            "flags['library_dirs'] = [join(ndkplatform, 'usr', 'lib')]",
            "flags['library_dirs'] = ("
            "[join(ndkplatform, 'usr', 'lib')] if ndkplatform else [])")


@p.modify
def determine_sdl2():
    # What was found above is all there is to say for these.
    p.replace(
        'sdl2_source == "macos-frameworks"',
        'sdl2_source in ("macos-frameworks", "ios-frameworks", '
        '"android-libraries")')


# The headers of SDL2 for iOS are Objective-C.
if c_options['use_sdl2'] and sdl2_flags:
    ...
    if platform == 'ios':
        for source_file in ('core/window/_window_sdl2.pyx',
                            'core/text/_text_sdl2.pyx',
                            'core/audio/audio_sdl2.pyx',
                            'core/clipboard/_clipboard_sdl2.pyx'):
            sources[source_file] = merge(
                sources[source_file], {'extra_compile_args': ['-ObjC']})
        sources['core/image/_img_sdl2.pyx'] = merge(
            sources['core/image/_img_sdl2.pyx'],
            {'extra_compile_args': ['-ObjC++']})

if c_options['use_avfoundation']:
    # The machine that builds for iOS has a version of macOS, or none.
    p.replace(
        "mac_ver = [int(x) for x in _platform.mac_ver()[0].split('.')[:2]]",
        "mac_ver = [int(x) for x in _platform.mac_ver()[0].split('.')[:2] "
        "if x]")
    if mac_ver >= [10, 7] or platform == 'ios':
        osx_flags = ...
        if platform == 'ios':
            # Nothing is looked up when an iOS library is loaded: all it
            # uses is linked, and its Objective-C++ needs the C++ library.
            osx_flags['extra_link_args'] += [
                '-framework', 'Foundation', '-framework', 'UIKit',
                '-framework', 'CoreGraphics', '-framework', 'CoreMedia',
                '-framework', 'CoreVideo', '-lobjc', '-lc++']
