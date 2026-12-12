"""Turns the products of the config into the entries of the catalog."""
from __future__ import annotations

from typing import Optional

from .entry import CatalogEntry
from .plans import PaymentMethod
from .product import Product
from .product_catalog import ProductCatalog


class CatalogBuilder:
    """The one place that knows which entries a product gives and under which ids."""

    # Suffix of the pseudo App Store / Play / custom store ids of test-mode entries.
    TEST_MODE_STORE_ID_SUFFIX = ".test"

    def __init__(self, products: list[Product], payment_methods: tuple[PaymentMethod, ...] = ()):
        """
        Args:
            products: The products of the config, in its order
            payment_methods: The payment methods of `plans.json`, whose custom stores know every product
        """
        self.products = products
        self.payment_methods = payment_methods

    def build(self) -> ProductCatalog:
        """The catalog: the products as sold, then their manual grants, then their test-mode copies."""
        return ProductCatalog([
            *(self.sold(product) for product in self.products),
            *(grant for product in self.products if (grant := self.manual_grant(product))),
            *(copy for product in self.products if (copy := self.test_mode_copy(product))),
        ], self.payment_methods)

    def sold(self, product: Product) -> CatalogEntry:
        """The entry of a product as it is sold."""
        stores = product.stores
        return CatalogEntry(
            access_level=product.access_level,
            internal_package_id=product.internal_package_id,
            app_store_product_id=stores.app_store,
            play_store_product_id=stores.play_store,
            stripe_product_id=stores.stripe.product_id,
            stripe_price_id=stores.stripe.price_id,
            custom_store_product_id=stores.custom_store,
            config_product_id=product.id,
            superseded_stripe_price_ids=stores.stripe.superseded_price_ids,
            telegram_stars_price=stores.telegram_stars.price_stars if stores.telegram_stars else None,
            period_months=product.period_months,
            price_usd=product.price_usd,
            external_prices=stores.external_prices,
        )

    def manual_grant(self, product: Product) -> Optional[CatalogEntry]:
        """
        The entry of a product granted by hand from the Adapty dashboard: its access level and
        package under the pseudo product id. It is not sold, so it has no store ids of its own.
        None for a product without that id.
        """
        pseudo_id = product.stores.adapty
        if pseudo_id is None:
            return None
        return CatalogEntry(
            access_level=product.access_level,
            internal_package_id=product.internal_package_id,
            app_store_product_id=pseudo_id,
            play_store_product_id=pseudo_id,
            stripe_product_id=pseudo_id,
            stripe_price_id=pseudo_id,
            custom_store_product_id=pseudo_id,
            adapty_product_id=pseudo_id,
            is_manual_grant=True,
        )

    def test_mode_copy(self, product: Product) -> Optional[CatalogEntry]:
        """The entry of a product's Stripe test-mode copy; None without one."""
        test_mode = product.stores.stripe.test_mode
        if test_mode is None:
            return None
        return CatalogEntry(
            access_level=product.access_level,
            internal_package_id=product.internal_package_id,
            app_store_product_id=product.stores.app_store + self.TEST_MODE_STORE_ID_SUFFIX,
            play_store_product_id=product.stores.play_store + self.TEST_MODE_STORE_ID_SUFFIX,
            stripe_product_id=test_mode.product_id,
            stripe_price_id=test_mode.price_id,
            custom_store_product_id=product.stores.custom_store + self.TEST_MODE_STORE_ID_SUFFIX,
            config_product_id=product.id,
            is_test_mode=True,
        )
