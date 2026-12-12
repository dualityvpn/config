"""The app strings of every locale, typed: the reference locale and the entries of each."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .entry import StringEntry


@dataclass(frozen=True)
class AppLocale:
    """One `localizations/app/<locale>.json`.

    Attributes:
        name: The locale, the file's name
        language: The language code its metadata declares
        strings: Its entries by key, in the order of the file
    """

    name: str
    language: str
    strings: dict[str, StringEntry]

    @classmethod
    def from_document(cls, name: str, document: dict[str, Any]) -> "AppLocale":
        return cls(
            name=name,
            language=document["metadata"]["language"],
            strings={key: StringEntry.from_document(entry) for key, entry in document["strings"].items()},
        )


@dataclass(frozen=True)
class AppStrings:
    """
    Attributes:
        locales: Every app locale by name, in name order; each has every key of the reference locale
    """

    # The locale every other one is checked against: the language the strings are written in.
    REFERENCE_LOCALE = "en"

    locales: dict[str, AppLocale]

    @property
    def reference(self) -> AppLocale:
        return self.locales[self.REFERENCE_LOCALE]
