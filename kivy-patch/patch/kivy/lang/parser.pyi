# What kivy/lang/parser.pyx says of itself. The module is built, so this is
# where an editor reads what is in it and what Kivy has written about it.
from py_patcher import *  # type: ignore

add_file()

'''
Parser
======

Class used for the parsing of .kv files into rules.
'''
import ast
import re
from collections import OrderedDict, defaultdict
from collections.abc import Callable, Iterator
from types import TracebackType
from typing import Any

from kivy.uix.widget import Widget

__all__ = ('Parser', 'ParserException')


trace: Callable[..., None]
global_idmap: dict[str, Any]

__KV_INCLUDES__: list[str]
'''All previously included files.'''

str_re: str
lang_str: re.Pattern[str]
lang_fstr: re.Pattern[str]
lang_key: re.Pattern[str]
lang_keyvalue: re.Pattern[str]
lang_tr: re.Pattern[str]
lang_cls_split_pat: re.Pattern[str]

_handlers: defaultdict[int, defaultdict[str, list[list[list[Any]]]]]
('All the widget handlers, used to correctly unbind all the callbacks then '
 'the widget is deleted.')


class ProxyApp:
    __slots__ = ['_obj']

    def __init__(self) -> None: ...

    def _ensure_app(self) -> Any: ...

    def __getattribute__(self, name: str) -> Any: ...

    def __delattr__(self, name: str) -> None: ...

    def __setattr__(self, name: str, value: Any) -> None: ...

    def __bool__(self) -> bool: ...

    def __str__(self) -> str: ...

    def __repr__(self) -> str: ...


class ParserException(Exception):
    '''Exception raised when something wrong happened in a kv file.
    '''

    filename: str
    line: int

    def __init__(
            self, context: Parser, line: int, message: str,
            cause: TracebackType | None = None) -> None: ...


class ParserRuleProperty:
    '''Represent a property inside a rule.
    '''

    __slots__ = ('ctx', 'line', 'name', 'value', 'co_value',
                 'watched_keys', 'mode', 'count', 'ignore_prev')

    ctx: Parser
    '''Associated parser'''
    line: int
    '''Line of the rule'''
    name: str
    '''Name of the property'''
    value: str
    '''Value of the property'''
    co_value: Any
    '''Compiled value'''
    mode: str | None
    '''Compilation mode'''
    watched_keys: list[list[str]] | None
    '''Watched keys'''
    count: int
    '''Stats'''
    ignore_prev: bool
    '''whether previous rules targeting name should be cleared'''

    def __init__(
            self, ctx: Parser, line: int, name: str, value: str,
            ignore_prev: bool = False) -> None: ...

    def precompile(self) -> None: ...

    @classmethod
    def get_names_from_expression(cls, node: ast.AST) -> Iterator[str]:
        """
        Look for all the symbols used in an ast node.
        """

    def __repr__(self) -> str: ...


class ParserRule:
    '''Represents a rule, in terms of the Kivy internal language.
    '''

    __slots__ = ('ctx', 'line', 'name', 'children', 'id', 'properties',
                 'canvas_before', 'canvas_root', 'canvas_after',
                 'handlers', 'level', 'cache_marked', 'avoid_previous_rules')

    level: int
    '''Level of the rule in the kv'''
    ctx: Parser
    '''Associated parser'''
    line: int
    '''Line of the rule'''
    name: str
    '''Name of the rule'''
    children: list[ParserRule]
    '''List of children to create'''
    id: str | None
    '''Id given to the rule'''
    properties: OrderedDict[str, ParserRuleProperty]
    '''Properties associated to the rule'''
    canvas_root: ParserRule | None
    '''Canvas normal'''
    canvas_before: ParserRule | None
    '''Canvas before'''
    canvas_after: ParserRule | None
    '''Canvas after'''
    handlers: list[ParserRuleProperty]
    '''Handlers associated to the rule'''
    cache_marked: list[type]
    '''Properties cache list: mark which class have already been checked'''
    avoid_previous_rules: bool
    '''Indicate if any previous rules should be avoided.'''

    def __init__(
            self, ctx: Parser, line: int, name: str, level: int) -> None: ...

    def precompile(self) -> None: ...

    def create_missing(self, widget: Widget) -> None: ...

    def _forbid_selectors(self) -> None: ...

    def _detect_selectors(self) -> None: ...

    def _build_rule(self) -> None: ...

    def _build_template(self) -> None: ...

    def __repr__(self) -> str: ...


class Parser:
    '''Create a Parser object to parse a Kivy language file or Kivy content.
    '''

    PROP_ALLOWED: tuple[str, ...]
    CLASS_RANGE: list[int]
    PROP_RANGE: list[int]

    __slots__ = ('rules', 'templates', 'root', 'sourcecode',
                 'directives', 'filename', 'dynamic_classes')

    rules: list[tuple[ParserSelector, ParserRule]]
    templates: list[tuple[str, str, ParserRule]]
    root: ParserRule | None
    sourcecode: list[tuple[int, str]]
    directives: list[tuple[int, str]]
    dynamic_classes: dict[str, str]
    filename: str | None

    def __init__(self, **kwargs: Any) -> None: ...

    def execute_directives(self) -> None: ...

    def parse(self, content: str) -> None:
        '''Parse the contents of a Parser file and return a list
        of root objects.
        '''

    def strip_comments(self, lines: list[tuple[int, str]]) -> None:
        '''Remove all comments from all lines in-place.
           Comments need to be on a single line and not at the end of a line.
           i.e. a comment line's first non-whitespace character must be a #.
        '''

    def parse_level(
            self, level: int, lines: list[tuple[int, str]], spaces: int = 0,
    ) -> tuple[list[ParserRule], list[tuple[int, str]]]:
        '''Parse the current level (level * spaces) indentation.
        '''


class ParserSelector:

    key: str

    def __init__(self, key: str) -> None: ...

    def match(self, widget: Widget) -> bool: ...

    def __repr__(self) -> str: ...


class ParserSelectorClass(ParserSelector):

    def match(self, widget: Widget) -> bool: ...


class ParserSelectorName(ParserSelector):

    parents: dict[type, list[str]]

    def get_bases(self, cls: type) -> Iterator[type]: ...

    def match(self, widget: Widget) -> bool: ...

    def match_rule_name(self, rule_name: str) -> bool: ...
