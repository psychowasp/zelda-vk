'''External providers for Kivy 2.3.x, like in Kivy 3.0.0.

A package outside of kivy can register a provider before Kivy takes one of
its own, like another window instead of the one of SDL2::

    from kivy.core import register_external_provider
    register_external_provider('window', 'thor',
                               'my_package.window_thor', 'WindowThor')

2.3.x has no PROVIDER_CONFIGS that the callers of core_select_lib build
their list from, so core_select_lib puts the external providers in front of
that list itself.
'''
from py_patcher import *  # type: ignore

#: Registry for external (out-of-tree) providers.
#: Maps (category, option_name) → provider class **or**
#: ``(module_path, class_name)`` tuple for lazy resolution.
#: Populated by :func:`register_external_provider` before Kivy creates
#: the Window or any other core singleton.
_external_providers = {}


@add
def register_external_provider(category, option_name, cls_or_module,
                               classname=None):
    '''Register an external provider for a core category.

    This allows out-of-tree packages to inject providers (e.g. a custom
    window backend) without placing files inside the kivy package tree.

    Must be called **before** the provider is instantiated — i.e. before
    ``from kivy.core.window import Window`` or equivalent.

    Two calling conventions are supported:

    **Eager** — pass the class directly (the provider module must already
    be importable without triggering the core singleton)::

        from kivy.core import register_external_provider
        from my_package import WindowThor
        register_external_provider('window', 'thor', WindowThor)

    **Lazy** — pass the module path and class name as strings.  The class
    is imported only when ``core_select_lib`` actually tries the provider,
    which avoids circular-import issues when the provider subclasses a
    base class defined in the same ``kivy.core.<category>`` module::

        from kivy.core import register_external_provider
        register_external_provider('window', 'thor',
                                   'my_package.window_thor', 'WindowThor')

    :Parameters:
        `category`: str
            Core category (``'window'``, ``'text'``, ``'image'``, …).
        `option_name`: str
            Short name used in ``KIVY_WINDOW`` / config filtering
            (e.g. ``'thor'``).
        `cls_or_module`: type or str
            Either the provider **class** (eager) or a dotted
            **module path** string (lazy).
        `classname`: str or None
            Required when *cls_or_module* is a string — the name of the
            class inside that module.

    .. versionadded:: 3.0.0
    '''
    category = category.lower()
    option_name = option_name.lower()

    if isinstance(cls_or_module, str):
        # Lazy registration — store (module_path, class_name) for later
        if not classname:
            raise ValueError(
                'classname is required when cls_or_module is a string')
        _external_providers[(category, option_name)] = (
            cls_or_module, classname)
    else:
        # Eager registration — store the class directly
        _external_providers[(category, option_name)] = cls_or_module

    # Patch kivy_options live so the config gate doesn't filter it out.
    # A category without options, like 'cutbuffer', has no gate.
    opts = kivy.kivy_options.get(category)
    if isinstance(opts, tuple):
        if option_name not in opts:
            kivy.kivy_options[category] = (option_name,) + opts
    elif isinstance(opts, list):
        if option_name not in opts:
            opts.insert(0, option_name)

    Logger.info(
        'Core: Registered external {0} provider <{1}>'.format(
            category, option_name))


@modify
def core_select_lib(category, llist, create_instance=False,
                    base='kivy.core', basemodule=None):
    errs = []

    # The external providers of this category go in front of the list:
    # highest priority, and the one that was registered last comes first.
    # One with the name of a built-in provider is used in the place of it.
    builtin_options = [option for option, _, _ in llist]
    llist = [
        (option, '__external__', None)
        for ext_category, option in reversed(list(_external_providers))
        if ext_category == category and option not in builtin_options
    ] + list(llist)

    for option, modulename, classname in llist:
        try:
            # module activated in config ?
            try:
                ...
            except KeyError:
                pass

            # ---- external provider shortcut ----
            ext_entry = _external_providers.get((category, option))
            if ext_entry is not None:
                # Resolve lazy (module_path, class_name) or eager (class)
                if isinstance(ext_entry, tuple):
                    mod_path, cls_name = ext_entry
                    mod = importlib.__import__(
                        mod_path, globals=globals(),
                        locals=locals(),
                        fromlist=[cls_name], level=0)
                    ext_cls = getattr(mod, cls_name)
                    # Cache the resolved class for next time
                    _external_providers[(category, option)] = ext_cls
                else:
                    ext_cls = ext_entry
                Logger.info(
                    '{0}: Provider: {1} (external){2}'.format(
                        category.capitalize(), option,
                        ' ({0} ignored)'.format(
                            libs_ignored) if libs_ignored else ''))
                if create_instance:
                    ext_cls = ext_cls()
                return ext_cls

            # import module
            ...

        except ImportError as e:
            ...
