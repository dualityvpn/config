"""The paywalls of `paywalls.json`, typed: the placements the apps show and the tags of their layouts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class PaywallProduct:
    """A product a placement shows.

    Attributes:
        product: Config id of the product
        highlighted: The product the paywall selects first
    """

    product: str
    highlighted: bool

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "PaywallProduct":
        return cls(product=document["product"], highlighted=document["highlighted"])


@dataclass(frozen=True)
class Placement:
    """
    Attributes:
        id: Adapty placement id, as the apps request it
        name: The placement's name in the generated code
        title_key: The app string the title tag shows on this placement
        adapty_paywall_id: The Adapty paywall assigned to the placement; None until there is one
        products: The products of the paywall in display order
        shown_when: When the app shows the placement
    """

    id: str
    name: str
    title_key: str
    adapty_paywall_id: Optional[str]
    products: tuple[PaywallProduct, ...]
    shown_when: str = ""

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Placement":
        return cls(
            id=document["id"],
            name=document["name"],
            title_key=document["titleKey"],
            adapty_paywall_id=document["adaptyPaywallId"],
            products=tuple(PaywallProduct.from_document(item) for item in document["products"]),
            shown_when=document["shownWhen"],
        )

    @property
    def product_ids(self) -> tuple[str, ...]:
        """Config ids of the products in display order."""
        return tuple(item.product for item in self.products)

    @property
    def highlighted_products(self) -> tuple[str, ...]:
        """Config ids of the highlighted products; a consistent placement has exactly one."""
        return tuple(item.product for item in self.products if item.highlighted)

    @property
    def highlighted_product(self) -> str:
        """Config id of the product the paywall selects first; ValueError unless exactly one is highlighted."""
        highlighted = self.highlighted_products
        if len(highlighted) != 1:
            raise ValueError(f"{self.id}: exactly one product must be highlighted")
        return highlighted[0]


@dataclass(frozen=True)
class PaywallTag:
    """A custom tag of the layouts (`<PW_F1/>`) and the app string it shows.

    Attributes:
        tag: The tag as written in the layout, without the brackets
        key: The app string the tag shows
        product: Config id of the product whose store offer fills the string's placeholders
            (trial, price, saving); None for a string without them
    """

    tag: str
    key: str
    product: Optional[str] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "PaywallTag":
        return cls(tag=document["tag"], key=document["key"], product=document.get("product"))


@dataclass(frozen=True)
class Paywalls:
    """
    Attributes:
        title_tag: The tag of the paywall title; each placement maps it to its own string
        placements: The placements, in the order of the document
        tags: Every other tag a layout holds, in the order of the document
    """

    title_tag: str
    placements: tuple[Placement, ...]
    tags: tuple[PaywallTag, ...]

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Paywalls":
        return cls(
            title_tag=document["titleTag"],
            placements=tuple(Placement.from_document(placement) for placement in document["placements"]),
            tags=tuple(PaywallTag.from_document(tag) for tag in document["tags"]),
        )

    def placement(self, placement_id: str) -> Placement:
        """The placement with this Adapty id; ValueError naming the known ones when there is none."""
        found = next((placement for placement in self.placements if placement.id == placement_id), None)
        if found is None:
            known = ", ".join(placement.id for placement in self.placements)
            raise ValueError(f"unknown placement {placement_id!r} (known: {known})")
        return found

    def tags_of(self, placement: Placement) -> tuple[PaywallTag, ...]:
        """Every tag of the placement's layout, the title first, as it maps them."""
        return PaywallTag(tag=self.title_tag, key=placement.title_key), *self.tags

    @property
    def tag_names(self) -> tuple[str, ...]:
        """Every tag of a layout, the title tag last; a consistent document names each once."""
        return *(tag.tag for tag in self.tags), self.title_tag

    @property
    def shown_keys(self) -> set[str]:
        """The app strings a layout shows: those of the tags and the placements' titles."""
        return {tag.key for tag in self.tags} | {placement.title_key for placement in self.placements}
