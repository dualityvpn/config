"""What every Paywall.* string must satisfy (`localizations/app/rules/paywall.json`)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PaywallCopyRules:
    """
    Attributes:
        max_length: The longest each Paywall.* string may be, in characters of the template
        forbidden_claims: Per app locale, the phrases its copy must not hold, in lower case
    """

    # Where the rules are kept, for the messages that ask to add one.
    DOCUMENT = "localizations/app/rules/paywall.json"
    # The app strings the rules apply to.
    KEY_PREFIX = "Paywall."

    max_length: dict[str, int]
    forbidden_claims: dict[str, tuple[str, ...]]

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "PaywallCopyRules":
        return cls(max_length=dict(document["maxLength"]),
                   forbidden_claims={locale: tuple(claims) for locale, claims in document["forbiddenClaims"].items()})
