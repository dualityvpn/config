"""
The iOS app's strings: `<locale>.lproj/Localizable.strings` for every app locale.

Every locale has every key, so each file is written from its own locale alone.
"""
from __future__ import annotations

from duality_config.strings import AppStrings, StringEntry


class IosStrings:
    """Renders the .strings files of the app locales."""

    # The group of a key without a dot.
    COMMON_GROUP = 'Common'

    def __init__(self, strings: AppStrings):
        """
        Args:
            strings: Every app locale; the app ships them all
        """
        self.strings = strings

    def files(self) -> dict[str, str]:
        return {f"{locale}.lproj/Localizable.strings": self.render(locale) for locale in self.strings.locales}

    @staticmethod
    def escape(value: str) -> str:
        """A value as the .strings format writes it."""
        return value.replace('"', '\\"').replace('\n', '\\n')

    @classmethod
    def entry(cls, key: str, entry: StringEntry) -> str:
        """One .strings entry, its comment above it."""
        line = f'"{key}" = "{cls.escape(entry.value)}";'
        return f"/* {entry.comment} */\n{line}" if entry.comment else line

    @classmethod
    def groups(cls, strings: dict[str, StringEntry]) -> dict[str, dict[str, StringEntry]]:
        """The strings by the prefix of their key (`Dashboard`, `SignIn`)."""
        groups: dict[str, dict[str, StringEntry]] = {}
        for key, entry in strings.items():
            groups.setdefault(key.split('.')[0] if '.' in key else cls.COMMON_GROUP, {})[key] = entry
        return groups

    def render(self, name: str) -> str:
        locale = self.strings.locales[name]
        lines = [f"// Generated from {name}.json"]
        lines += [f"// Language: {locale.language}", "// DO NOT EDIT - This file is auto-generated", ""]
        groups = self.groups(locale.strings)
        for group in sorted(groups):
            lines.append(f"// MARK: - {group}")
            lines += [self.entry(key, groups[group][key]) for key in sorted(groups[group])]
            lines.append("")
        return '\n'.join(lines)
