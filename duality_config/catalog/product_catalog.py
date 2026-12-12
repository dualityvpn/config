"""Lookups over the entries of the product catalog: by store id, Stripe price, config id, access level."""
from __future__ import annotations

from typing import Optional

from .entry import CatalogEntry
from .plans import PaymentMethod
from .store import Store


class ProductCatalog:
    """Finds the product a purchase event, an invoice or a grant is about."""

    def __init__(self, products: list[CatalogEntry], payment_methods: tuple[PaymentMethod, ...] = ()):
        """
        Args:
            products: The entries, in the order CatalogBuilder.build gives them
            payment_methods: The payment methods of `plans.json`; each one's custom store knows every entry
        """
        self.products = products
        self.payment_methods = payment_methods
        # By a store's name in a purchase event: a Store, or the custom store of a payment method.
        self._by_store_id: dict[tuple[str, str], CatalogEntry] = {}
        self._by_stripe_price: dict[str, CatalogEntry] = {}
        self._manual_grants: dict[str, CatalogEntry] = {}
        self._for_telegram_stars: dict[str, CatalogEntry] = {}
        self._for_vouchers: dict[str, CatalogEntry] = {}
        for product in products:
            self._index(product)

    def _index(self, product: CatalogEntry) -> None:
        self._by_store_id[(product.app_store_product_id, Store.APP_STORE.value)] = product
        self._by_store_id[(product.play_store_product_id, Store.PLAY_STORE.value)] = product
        self._by_store_id[(product.stripe_product_id, Store.STRIPE.value)] = product
        for store in self.payment_method_stores:
            self._by_store_id[(product.custom_store_product_id, store)] = product

        # The current price and the superseded ones existing subscribers still renew on.
        for price_id in (product.stripe_price_id, *product.superseded_stripe_price_ids):
            if price_id in self._by_stripe_price:
                raise ValueError(f"Stripe price id '{price_id}' belongs to two products")
            self._by_stripe_price[price_id] = product

        # A Stars purchase is reported under the custom store product id; the invoice uses the
        # config id. Only a product as it is sold carries a Stars price.
        if product.telegram_stars_price and product.config_product_id:
            self._by_store_id[(product.custom_store_product_id, Store.TELEGRAM_STARS.value)] = product
            self._for_telegram_stars[product.config_product_id] = product

        # A voucher gives one period of a subscription as it is sold, reported under the
        # custom store product id like a Stars purchase; the key names the config id.
        if product.config_product_id and not product.is_test_mode and product.period_months:
            self._by_store_id[(product.custom_store_product_id, Store.VOUCHER.value)] = product
            self._for_vouchers[product.config_product_id] = product

        if product.adapty_product_id:
            self._by_store_id[(product.adapty_product_id, Store.ADAPTY.value)] = product

        if product.is_manual_grant:
            self._manual_grants[product.access_level] = product

    @property
    def payment_method_stores(self) -> frozenset[str]:
        """The custom stores the payments with the payment methods are registered in."""
        return frozenset(method.adapty_store for method in self.payment_methods)

    @property
    def custom_stores(self) -> frozenset[str]:
        """
        The stores of the sales the backend makes itself and registers in Adapty (setTransaction): Telegram Stars,
        vouchers and the payment methods' stores. Each knows a product under its custom store product id.
        """
        return frozenset({Store.TELEGRAM_STARS.value, Store.VOUCHER.value}) | self.payment_method_stores

    def get_payment_method(self, method_id: str) -> Optional[PaymentMethod]:
        """The payment method of this id; None for an unknown one."""
        return next((method for method in self.payment_methods if method.id == method_id), None)

    def get_by_vendor_product_id(self, vendor_product_id: str, store: str) -> Optional[CatalogEntry]:
        """The product a store knows under this id; None for an unknown id or store."""
        return self._by_store_id.get((vendor_product_id, store))

    def get_by_stripe_price_id(self, price_id: str) -> Optional[CatalogEntry]:
        """The product sold on this Stripe price, current or superseded; None if unknown."""
        return self._by_stripe_price.get(price_id)

    def get_by_config_product_id(self, config_product_id: Optional[str]) -> Optional[CatalogEntry]:
        """The entry of a config product as it is sold (not its test-mode copy); None if unknown."""
        return next(
            (p for p in self.products if p.config_product_id == config_product_id
             and not p.is_manual_grant and not p.is_test_mode),
            None,
        )

    def get_telegram_stars_products(self) -> list[CatalogEntry]:
        """The products sold for Telegram Stars, in catalog order; empty when there are none."""
        return list(self._for_telegram_stars.values())

    def get_telegram_stars_product(self, config_product_id: Optional[str]) -> Optional[CatalogEntry]:
        """The product sold for Stars under this config id; None if it is not sold for Stars."""
        return self._for_telegram_stars.get(config_product_id)

    def get_external_products(self, method_id: str) -> list[CatalogEntry]:
        """The products sold with this payment method, as they are sold, in catalog order; empty for none."""
        return [product for product in self.products if product.external_price(method_id)]

    def get_external_product(self, method_id: str, config_product_id: Optional[str]) -> Optional[CatalogEntry]:
        """The product sold with the payment method under this config id; None if the method does not sell it."""
        return next((product for product in self.get_external_products(method_id)
                     if product.config_product_id == config_product_id), None)

    def get_voucher_products(self) -> list[CatalogEntry]:
        """The subscriptions a voucher can give, as they are sold, in catalog order."""
        return list(self._for_vouchers.values())

    def get_voucher_product(self, config_product_id: Optional[str]) -> Optional[CatalogEntry]:
        """The subscription a voucher of this config id gives; None for a one-time product or an unknown id."""
        return self._for_vouchers.get(config_product_id)

    def get_manual_grant_by_access_level(self, access_level: Optional[str]) -> Optional[CatalogEntry]:
        """
        The manual grant that gives this access level; None if there is none.

        For a grant whose product id does not say the level (Adapty's server-side API).
        """
        return self._manual_grants.get(access_level)

    def resolve_product(
        self,
        vendor_product_id: str,
        store: str,
        base_plan_id: Optional[str] = None,
    ) -> Optional[CatalogEntry]:
        """
        The product of a purchase event, by every id the event has.

        For Stripe the price id (`base_plan_id`) is tried first, then the product id;
        for the other stores the product id alone.
        """
        if store == Store.STRIPE.value and base_plan_id:
            product = self.get_by_stripe_price_id(base_plan_id)
            if product:
                return product
        return self.get_by_vendor_product_id(vendor_product_id, store)
