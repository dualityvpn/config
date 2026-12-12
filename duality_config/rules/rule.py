"""One rule a configuration must satisfy."""
from __future__ import annotations

from abc import ABC, abstractmethod

from .config import ConfigUnderCheck
from .violation import Violation


class Rule(ABC):
    """A rule checks one thing of the configuration and names every place that breaks it."""

    @abstractmethod
    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        """The violations of the rule, in the order of the documents; empty when the rule holds."""
