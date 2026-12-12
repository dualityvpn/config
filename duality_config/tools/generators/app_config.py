"""
What the iOS and Flutter config generators share: which values of the catalogue reach the apps,
under which names. Both apps get the same constants because both generators ask here.

A generator adds its language's reserved words and its rendering, nothing else.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable

from duality_config.catalog import CatalogDocuments, Parameter, Parameters, PaywallTag, Placement, Product


class UniqueNames:
    """Refuses a list of names that holds one twice: two of them would be the same symbol."""

    @staticmethod
    def require(names: Iterable[str], what: str) -> None:
        """ValueError naming every name that is in the list more than once."""
        listed = list(names)
        duplicates = sorted({name for name in listed if listed.count(name) > 1})
        if duplicates:
            raise ValueError(f"duplicate {what}: {', '.join(duplicates)}")


class Identifiers:
    """Identifiers of config names in a language with these reserved words."""

    def __init__(self, reserved: frozenset[str]):
        self.reserved = reserved

    @staticmethod
    def _camel(name: str) -> str:
        parts = [part for part in re.split(r'[^A-Za-z0-9]+', name) if part]
        if not parts or not parts[0][0].isalpha():
            raise ValueError(f"{name!r} does not make an identifier")
        return parts[0][0].lower() + parts[0][1:] + ''.join(part[0].upper() + part[1:] for part in parts[1:])

    def _not_reserved(self, identifier: str, name: str) -> str:
        if identifier in self.reserved:
            raise ValueError(f"{name!r} makes the reserved word {identifier!r}")
        return identifier

    def lower_camel(self, name: str) -> str:
        """lowerCamelCase identifier of a config name (`basic_yearly` -> `basicYearly`)."""
        return self._not_reserved(self._camel(name), name)

    def upper_camel(self, name: str) -> str:
        """UpperCamelCase identifier of a config name (`oneTime` -> `OneTime`)."""
        camel = self._camel(name)
        return self._not_reserved(camel[0].upper() + camel[1:], name)


@dataclass(frozen=True)
class Constant:
    """A parameter of a plan or of the referral rewards as a constant.

    Attributes:
        name: lowerCamelCase identifier
        type: bool, int or float
        literal: The value; Swift and Dart write these three types the same way
    """

    name: str
    type: type
    literal: str

    @staticmethod
    def bool_literal(value: bool) -> str:
        return 'true' if value else 'false'

    @classmethod
    def of(cls, name: str, value: Parameter) -> "Constant":
        if isinstance(value, bool):
            return cls(name, bool, cls.bool_literal(value))
        if isinstance(value, int):
            return cls(name, int, str(value))
        if not math.isfinite(value):
            raise ValueError(f"{name}: {value!r} is not a number a constant can hold")
        return cls(name, float, repr(value))


@dataclass(frozen=True)
class PlanConstants:
    """A plan of `plans` and its constants.

    Attributes:
        name: The key in `plans`
        type_name: UpperCamelCase identifier
        constants: One per parameter, in the order of the document
    """

    name: str
    type_name: str
    constants: tuple[Constant, ...]


@dataclass(frozen=True)
class AppPlacement:
    """A paywall placement as an app gets it.

    Attributes:
        name: Its identifier in the app's language
        placement: The placement of the catalogue
        highlighted: Config id of the product the paywall selects first
    """

    name: str
    placement: Placement
    highlighted: str


class AppConfigSource:
    """The values of a catalogue that become an app's constants, named for one language."""

    # The first lines of a generated file; `//` is a comment in Swift and in Dart.
    HEADER = (
        "// Generated from products.json, plans.json and paywalls.json",
        "// DO NOT EDIT - This file is auto-generated",
    )

    def __init__(self, documents: CatalogDocuments, reserved: frozenset[str]):
        self.documents = documents
        self.identifiers = Identifiers(reserved)

    def products(self) -> tuple[Product, ...]:
        """The products in config id order, so the output does not follow the file's order."""
        return self.documents.sorted_products()

    def constants(self, parameters: Parameters) -> tuple[Constant, ...]:
        """One constant per parameter, in the order the config lists them."""
        found = tuple(Constant.of(self.identifiers.lower_camel(name), value)
                      for name, value in parameters.values.items())
        UniqueNames.require([constant.name for constant in found], 'constant name')
        return found

    def plans(self) -> tuple[PlanConstants, ...]:
        """Every plan that has a constant, in config order.

        A plan without one (the one-time packs: their sizes are products) is left out.
        """
        found = tuple(PlanConstants(name, self.identifiers.upper_camel(name), self.constants(plan.parameters))
                      for name, plan in self.documents.plans.plans.items())
        found = tuple(plan for plan in found if plan.constants)
        UniqueNames.require([plan.type_name for plan in found], 'plan name')
        return found

    def referral_constants(self) -> tuple[Constant, ...]:
        return self.constants(self.documents.referral.parameters)

    def placements(self) -> tuple[AppPlacement, ...]:
        """Every placement, in config order; ValueError for one that does not highlight exactly one product."""
        found = tuple(AppPlacement(self.identifiers.lower_camel(placement.name), placement, placement.highlighted_product)
                      for placement in self.documents.paywalls.placements)
        UniqueNames.require([placement.name for placement in found], 'placement name')
        UniqueNames.require([placement.placement.id for placement in found], 'placement id')
        return found

    def tags(self) -> tuple[PaywallTag, ...]:
        """The tags every layout has besides the title tag, in config order."""
        paywalls = self.documents.paywalls
        UniqueNames.require(paywalls.tag_names, 'paywall tag')
        return paywalls.tags
