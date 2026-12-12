"""
The Flutter app's strings: `intl_<locale>.arb` for every app locale.

A Dart getter cannot hold a dot, so the ARB key of a string is its key in lower camel case, one
rule for every key (`Dashboard.ButtonTitle.Connect` -> `dashboardButtonTitleConnect`). The iOS app
gets the same keys through SwiftGen; there is no second set of names.

Two kinds of parameterized strings:
  * iOS-style `%1$@` placeholders (`parameters`) -> ARB `{name}` with `@key.placeholders` metadata.
  * Native ICU strings that already use `{name}` / ICU plural syntax (`icuPlaceholders`) -> the
    value verbatim, with `@key.placeholders` metadata so `intl` codegen accepts them.
"""
from __future__ import annotations

import json
import re
from typing import Any

from duality_config.strings import AppStrings, StringEntry, StringParameter


class FlutterArb:
    """Renders the .arb files of the app locales."""

    # A placeholder type of the documents -> its Dart type.
    DART_TYPES = {
        'string': 'String',
        'int': 'int',
        'float': 'double',
        'date': 'DateTime',
        'num': 'num',
        'String': 'String',
    }
    DEFAULT_DART_TYPE = 'String'

    # The capitals a key starts with that the getter writes in lower case (`VPNError` -> `vpnError`).
    LEADING_CAPITALS = re.compile(r"^[A-Z]+(?=[A-Z][a-z])|^[A-Z]+")

    def __init__(self, strings: AppStrings):
        """
        Args:
            strings: Every app locale; the app ships them all
        """
        self.strings = strings

    def files(self) -> dict[str, str]:
        return {f"intl_{locale}.arb": self.render(locale) for locale in self.strings.locales}

    @classmethod
    def arb_key(cls, key: str) -> str:
        """The ARB key, the getter on `S`, of a key: its words joined in lower camel case.

        The words are the parts between `.`, `_` and `-`; each keeps its letters, the first starts
        lower case and every other upper case (`Account.Delete_Account` -> `accountDeleteAccount`).
        """
        words = [word for word in re.split(r"[._-]", key) if word]
        first = cls.LEADING_CAPITALS.sub(lambda match: match.group(0).lower(), words[0])
        return first + "".join(word[0].upper() + word[1:] for word in words[1:])

    def ios_placeholders(self, value: str, parameters: tuple[StringParameter, ...]) -> tuple[str, dict[str, Any]]:
        """The value with `%1$@` written as `{name}`, and the placeholders' metadata."""
        placeholders = {}
        for position, parameter in enumerate(parameters, start=1):
            name = parameter.name or f'arg{position}'
            value = value.replace(f'%{position}$@', f'{{{name}}}')
            placeholders[name] = {"type": self.DART_TYPES.get(parameter.type.lower(), self.DEFAULT_DART_TYPE)}
        return value, placeholders

    def icu_placeholders(self, placeholders: tuple[StringParameter, ...]) -> dict[str, Any]:
        """The metadata of a native ICU string's placeholders."""
        return {placeholder.name: {"type": self.DART_TYPES.get(placeholder.type, self.DEFAULT_DART_TYPE)}
                for placeholder in placeholders if placeholder.name}

    def entries(self, key: str, entry: StringEntry) -> dict[str, Any]:
        """The ARB entry of a string under the key the app expects, and its `@key` metadata when it has any."""
        arb_key = self.arb_key(key)
        if entry.parameters:
            value, placeholders = self.ios_placeholders(entry.value, entry.parameters)
        elif entry.icu_placeholders:
            value, placeholders = entry.value, self.icu_placeholders(entry.icu_placeholders)
        else:
            return {arb_key: entry.value, **({f'@{arb_key}': {'description': entry.comment}} if entry.comment else {})}
        meta: dict[str, Any] = {}
        if entry.comment:
            meta['description'] = entry.comment
        if placeholders:
            meta['placeholders'] = placeholders
        return {arb_key: value, f'@{arb_key}': meta}

    def render(self, name: str) -> str:
        locale = self.strings.locales[name]
        arb: dict[str, Any] = {"@@locale": locale.language}
        owners: dict[str, str] = {}
        for key, entry in sorted(locale.strings.items()):
            arb_key = self.arb_key(key)
            if arb_key in owners:
                # The later string would silently replace the earlier one.
                raise ValueError(f"ARB key '{arb_key}' is produced by both '{owners[arb_key]}' and "
                                 f"'{key}'; rename one of the keys")
            owners[arb_key] = key
            arb.update(self.entries(key, entry))
        return json.dumps(arb, indent=2, ensure_ascii=False)
