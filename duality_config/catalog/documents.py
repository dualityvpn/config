"""The documents of one catalogue, typed: what the tools read instead of the JSON."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .paywalls import Paywalls
from .plans import Partners, PaymentMethod, Plans, Referral
from .product import Product


@dataclass(frozen=True)
class CatalogDocuments:
    """
    Attributes:
        products: The products, in the order of `products.json`
        plans: The plans of `plans.json`
        referral: The referral rewards of `plans.json`
        partners: How partners are counted and paid, from `plans.json`
        paywalls: The paywalls of `paywalls.json`
        payment_methods: The payment methods of `plans.json`, in its order
    """

    products: tuple[Product, ...]
    plans: Plans
    referral: Referral
    partners: Partners
    paywalls: Paywalls
    payment_methods: tuple[PaymentMethod, ...] = ()

    @classmethod
    def from_documents(cls, products: dict[str, Any], plans: dict[str, Any],
                       paywalls: dict[str, Any]) -> "CatalogDocuments":
        """The typed catalogue of the three JSON documents, as their files hold them."""
        return cls(
            products=tuple(Product.from_document(product) for product in products["products"]),
            plans=Plans.from_document(plans),
            referral=Referral.from_document(plans["referral"]),
            partners=Partners.from_document(plans["partners"]),
            paywalls=Paywalls.from_document(paywalls),
            payment_methods=PaymentMethod.all_of(plans),
        )

    def product(self, config_id: str) -> Optional[Product]:
        """The product with this config id; None when there is none."""
        return next((product for product in self.products if product.id == config_id), None)

    def by_app_store_id(self) -> dict[str, Product]:
        """The products by App Store id, the id plans.json names them by."""
        return {product.stores.app_store: product for product in self.products}

    def sorted_products(self) -> tuple[Product, ...]:
        """The products in config id order, so what is made of them does not follow the file's order."""
        return tuple(sorted(self.products, key=lambda product: product.id))
