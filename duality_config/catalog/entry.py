"""One entry of the product catalog: a product under the ids one way of getting it uses."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .product import ExternalPrice


@dataclass(frozen=True)
class CatalogEntry:
    """
    A product gives up to three entries: as it is sold, as it is granted by hand from the
    Adapty dashboard, and as its Stripe test-mode copy.

    Attributes:
        access_level: Access level the product gives, as the config names it
        internal_package_id: Name of the backend package the product gives
        app_store_product_id: Product id in the App Store
        play_store_product_id: Product id in Google Play
        stripe_product_id: Product id in Stripe
        stripe_price_id: Stripe price new purchases are sold on
        custom_store_product_id: Product id in the Adapty custom stores the backend registers
            the sales it makes itself in: Telegram Stars, vouchers, the payment methods
        adapty_product_id: Pseudo product id of a manual grant from the Adapty dashboard
        is_manual_grant: The entry of a manual grant; it is not sold, so every store id
            is the pseudo id
        is_test_mode: The entry of the Stripe test-mode copy
        config_product_id: Id of the product in the config; None for a manual grant
        superseded_stripe_price_ids: Stripe prices the product was sold on before;
            existing subscribers still renew on them
        telegram_stars_price: Price of one period in Telegram Stars; None when the
            product is not sold for Stars
        period_months: Subscription period (0 for a one-time product and a manual grant)
        price_usd: Price of one period in USD; None for a manual grant
        external_prices: Prices of one period with the payment methods of `plans.json` that sell
            the product; only on the entry of a product as it is sold
    """

    access_level: str
    internal_package_id: str
    app_store_product_id: str
    play_store_product_id: str
    stripe_product_id: str
    stripe_price_id: str
    custom_store_product_id: str
    adapty_product_id: Optional[str] = None
    is_manual_grant: bool = False
    is_test_mode: bool = False
    config_product_id: Optional[str] = None
    superseded_stripe_price_ids: tuple[str, ...] = ()
    telegram_stars_price: Optional[int] = None
    period_months: int = 0
    price_usd: Optional[float] = None
    external_prices: tuple[ExternalPrice, ...] = ()

    def external_price(self, method_id: str) -> Optional[ExternalPrice]:
        """The price of one period with the payment method; None when the method does not sell the entry."""
        return next((price for price in self.external_prices if price.method_id == method_id), None)
