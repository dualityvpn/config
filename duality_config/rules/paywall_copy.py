"""Rules of the Paywall.* copy: in every locale, within its length, without a forbidden claim or a number."""
from __future__ import annotations

from .config import ConfigUnderCheck
from .rule import Rule
from .violation import Violation


class PaywallCopy:
    """The Paywall.* keys of the reference locale, in key order: the strings every rule of the copy covers."""

    @staticmethod
    def keys(config: ConfigUnderCheck) -> list[str]:
        prefix = config.paywall_rules.KEY_PREFIX
        return sorted(key for key in config.app_strings.reference.strings if key.startswith(prefix))


class PaywallCopyRulesAreComplete(Rule):
    """Every Paywall.* key has a length limit and every app locale a list of forbidden claims."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        rules = config.paywall_rules
        return ([Violation(key, f"{key} has no length limit in {rules.DOCUMENT}")
                 for key in PaywallCopy.keys(config) if key not in rules.max_length]
                + [Violation(locale, f"{locale}: no list of forbidden claims in {rules.DOCUMENT}")
                   for locale in config.app_strings.locales if locale not in rules.forbidden_claims])


class PaywallCopyIsInEveryLocale(Rule):
    """Every locale, a partial one too, has every Paywall.* string: they are never taken from English."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        return [Violation(locale.name, f"{locale.name}: {key} is missing (Paywall.* strings are never taken "
                                       f"from English)")
                for locale in config.app_strings.locales.values()
                for key in PaywallCopy.keys(config) if key not in locale.strings]


class PaywallCopyFits(Rule):
    """A Paywall.* string is at most its limit, in characters of the template (`%1$@` counts four)."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        limits = config.paywall_rules.max_length
        violations = []
        for locale in config.app_strings.locales.values():
            for key in PaywallCopy.keys(config):
                entry = locale.strings.get(key)
                if entry is not None and key in limits and len(entry.value) > limits[key]:
                    violations.append(Violation(locale.name, f"{locale.name}: {key} is {len(entry.value)} characters, "
                                                             f"the limit is {limits[key]}"))
        return violations


class PaywallCopyMakesNoForbiddenClaim(Rule):
    """No Paywall.* string holds a claim its locale's list forbids, matched in lower case."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        for locale in config.app_strings.locales.values():
            claims = config.paywall_rules.forbidden_claims.get(locale.name, ())
            for key in PaywallCopy.keys(config):
                entry = locale.strings.get(key)
                if entry is None:
                    continue
                violations += [Violation(locale.name, f"{locale.name}: {key} says {claim!r}: {entry.value}")
                               for claim in claims if claim in entry.value.lower()]
        return violations


class PaywallCopyHoldsNoNumber(Rule):
    """No Paywall.* string holds a number: one the config holds is a placeholder bound to it."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        return [Violation(locale.name, f"{locale.name}: {key} holds a number; bind it to the config: "
                                       f"{locale.strings[key].value}")
                for locale in config.app_strings.locales.values()
                for key in PaywallCopy.keys(config)
                if key in locale.strings and locale.strings[key].template.has_literal_digit()]
