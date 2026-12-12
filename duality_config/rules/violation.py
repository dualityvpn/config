"""What a rule reports: the subject that breaks it and how."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Violation:
    """
    Attributes:
        subject: What breaks the rule: a product id, a placement, a locale, a file
        message: The whole sentence as the validator prints it
        accepted: A known violation the config accepts until the owner fixes it: reported, not failed
    """

    subject: str
    message: str
    accepted: bool = False

    def __str__(self) -> str:
        return self.message
