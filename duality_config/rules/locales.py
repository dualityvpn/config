"""Rules of the app locales: one dictionary for both apps, every key in every locale."""
from __future__ import annotations

from .config import ConfigUnderCheck
from .rule import Rule
from .violation import Violation


class LocalesHaveTheReferenceKeys(Rule):
    """Every locale has exactly the reference locale's keys: an app shows every string in every language."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        reference = config.app_strings.reference
        violations = []
        for locale in config.app_strings.locales.values():
            if locale is reference:
                continue
            missing = set(reference.strings) - set(locale.strings)
            extra = set(locale.strings) - set(reference.strings)
            if missing:
                violations.append(Violation(locale.name, f"{locale.language}: Missing {len(missing)} keys"))
            if extra:
                violations.append(Violation(locale.name, f"{locale.language}: Has {len(extra)} extra keys"))
        return violations


class KeysNameNoPlatform(Rule):
    """No key belongs to one app: both apps read one dictionary, so a key names a feature, never a platform.

    A string only one app shows still has a feature's name (`Routing.EmptyList`), not `Flutter.*`.
    """

    # The first part of a key that would make it one app's (compared without case).
    PLATFORM_NAMES = frozenset({"ios", "macos", "android", "flutter"})

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        return [Violation(key, f"{key} names a platform; give it the name of its feature")
                for key in config.app_strings.reference.strings
                if key.split(".")[0].lower() in self.PLATFORM_NAMES]
