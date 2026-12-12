"""The paid access levels of the service and which of two is the higher one."""
from __future__ import annotations

from typing import Iterable, Optional

from .plans import Plans


class AccessLevels:
    """The levels come from the plans, lowest first, so a service names its own."""

    def __init__(self, paid: tuple[str, ...]):
        self.paid = paid

    @classmethod
    def of(cls, plans: Plans) -> "AccessLevels":
        """The access levels of the plans that are sold, in the order of the document."""
        return cls(tuple(plan.access_level for plan in plans.plans.values() if plan.is_sold and plan.access_level))

    def is_paid(self, level: Optional[str]) -> bool:
        return level in self.paid

    def rank(self, level: Optional[str]) -> int:
        """Higher wins. A level the plans do not have ranks lowest."""
        return self.paid.index(level) + 1 if level in self.paid else 0

    def highest(self, levels: Iterable[Optional[str]]) -> Optional[str]:
        """The level that ranks highest; of equals the first one. None for no levels."""
        return max(levels, key=self.rank, default=None)
