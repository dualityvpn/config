"""One app string of a locale file, typed: its template and what the apps need to fill it."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Union

from .template import Template


@dataclass(frozen=True)
class StringParameter:
    """A runtime placeholder of a string.

    Attributes:
        name: The placeholder's name; None when the document gives none
        type: Its type as the document writes it (`string`, `int`, `num`, ...)
    """

    name: Optional[str]
    type: str = "String"

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "StringParameter":
        return cls(name=document.get("name"), type=document.get("type", "String"))


@dataclass(frozen=True)
class StringEntry:
    """
    A locale file writes a string as plain text or as an object with its comment and placeholders;
    both read as one entry.

    Attributes:
        value: The template, placeholders as written (`%1$@`, `{count}`)
        comment: What the string is for; empty without one
        parameters: The iOS-style placeholders (`%1$@`) by position
        icu_placeholders: The placeholders of a native ICU string (`{name}`, plural blocks)
    """

    value: str
    comment: str = ""
    parameters: tuple[StringParameter, ...] = ()
    icu_placeholders: tuple[StringParameter, ...] = ()

    @classmethod
    def from_document(cls, document: Union[str, dict[str, Any]]) -> "StringEntry":
        if isinstance(document, str):
            return cls(value=document)
        return cls(
            value=document.get("value", ""),
            comment=document.get("comment", ""),
            parameters=tuple(StringParameter.from_document(p) for p in document.get("parameters", ())),
            icu_placeholders=tuple(StringParameter.from_document(p) for p in document.get("icuPlaceholders", ())),
        )

    @property
    def template(self) -> Template:
        """The value as a template: its placeholders named by the declared parameters."""
        return Template(self.value, tuple(parameter.name for parameter in self.parameters))
