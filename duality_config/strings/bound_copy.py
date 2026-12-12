"""Store copy by locale whose `{name}` placeholders are bound to config values."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .binding import BindingContext, JsonValue
from .template import Template


@dataclass(frozen=True)
class BoundCopy:
    """
    Attributes:
        bindings: Placeholder name -> the config path it is filled from
        locales: The copy of each locale: a tree of texts
    """

    bindings: Mapping[str, str]
    locales: Mapping[str, JsonValue]

    def values(self, context: BindingContext) -> dict[str, str]:
        """What each bound placeholder reads, as the copy writes it."""
        return {name: Template.written(context.resolve(path)) for name, path in self.bindings.items()}

    def filled(self, locale: str, context: BindingContext) -> JsonValue:
        """The locale's copy with the bound placeholders filled; other placeholders as written."""
        values = self.values(context)

        def walk(node: JsonValue) -> JsonValue:
            if isinstance(node, str):
                return Template(node).fill_named(values)
            if isinstance(node, list):
                return [walk(item) for item in node]
            if isinstance(node, dict):
                return {key: walk(value) for key, value in node.items()}
            return node

        return walk(self.locales[locale])
