"""A product of `products.json`, typed: the document's shape and nothing else."""
from __future__ import annotations

import operator
from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class StripeTestMode:
    """The copy of a product in Stripe test mode (livemode=false)."""

    product_id: str
    price_id: str

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "StripeTestMode":
        return cls(product_id=document["productId"], price_id=document["priceId"])


@dataclass(frozen=True)
class Stripe:
    product_id: str
    price_id: str  # the price new purchases are sold on
    superseded_price_ids: tuple[str, ...] = ()  # earlier prices; existing subscribers still renew on them
    test_mode: Optional[StripeTestMode] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Stripe":
        test_mode = document.get("testMode")
        return cls(
            product_id=document["productId"],
            price_id=document["priceId"],
            superseded_price_ids=tuple(document.get("supersededPriceIds", ())),
            test_mode=StripeTestMode.from_document(test_mode) if test_mode else None,
        )

    @property
    def price_ids(self) -> tuple[str, ...]:
        """Every price the product is sold or renewed on: the current one, then the superseded ones."""
        return self.price_id, *self.superseded_price_ids


@dataclass(frozen=True)
class TelegramStars:
    price_stars: int  # price of one period in Telegram Stars

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "TelegramStars":
        return cls(price_stars=document["priceStars"])


@dataclass(frozen=True)
class ExternalPrice:
    """The price of one period of a product paid with a payment method of `plans.json` `paymentMethods`.

    Attributes:
        method_id: Id of the payment method; only the catalogue gives it a meaning
        price: Price of one period, in `currency`
        currency: ISO 4217 currency of `price`
    """

    method_id: str
    price: float
    currency: str

    @classmethod
    def from_document(cls, method_id: str, document: dict[str, Any]) -> "ExternalPrice":
        return cls(method_id=method_id, price=float(document["price"]), currency=document["currency"])


@dataclass(frozen=True)
class Stores:
    app_store: str
    play_store: str
    stripe: Stripe
    custom_store: str  # the id in the Adapty custom stores of the sales the backend makes itself
    telegram_stars: Optional[TelegramStars] = None
    adapty: Optional[str] = None  # pseudo product id under which the Adapty dashboard grants the product by hand
    external_prices: tuple[ExternalPrice, ...] = ()  # in the order of `stores.external`

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Stores":
        telegram_stars = document.get("telegramStars")
        return cls(
            app_store=document["appStore"],
            play_store=document["playStore"],
            stripe=Stripe.from_document(document["stripe"]),
            custom_store=document["customStore"],
            telegram_stars=TelegramStars.from_document(telegram_stars) if telegram_stars else None,
            adapty=document.get("adapty"),
            external_prices=tuple(ExternalPrice.from_document(method_id, price)
                                  for method_id, price in document.get("external", {}).items()),
        )


@dataclass(frozen=True)
class Trial:
    """The free trial of a new subscriber, per store, as the store has it.

    Attributes:
        app_store: ISO 8601 duration of the App Store introductory offer (`P14D`); None without one
        play_store: ISO 8601 duration of the Google Play offer; None without one
        play_store_offer_id: Id of the Google Play offer that carries the trial
    """

    app_store: Optional[str]
    play_store: Optional[str]
    play_store_offer_id: Optional[str] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Trial":
        return cls(
            app_store=document["appStore"],
            play_store=document["playStore"],
            play_store_offer_id=document.get("playStoreOfferId"),
        )

    @property
    def durations(self) -> tuple[str, ...]:
        """The trial lengths of the stores that have one: App Store, then Google Play."""
        return tuple(duration for duration in (self.app_store, self.play_store) if duration)

    @property
    def is_empty(self) -> bool:
        """True when the block names nothing: no store has the trial (the document should say null)."""
        return not (self.app_store or self.play_store or self.play_store_offer_id)


@dataclass(frozen=True)
class Product:
    """
    Attributes:
        id: Config id of the product
        access_level: Access level the product gives, as the config names it
        internal_package_id: Name of the backend package the product gives
        period_months: Subscription period in months; 0 for a one-time product
        price_usd: Price of one period in USD
        stores: The ids of the product in each store
        product_type: `productType` as the config names it (`subscription`, `consumable`, ...)
        gb_limit: Data the product gives, in GB; None when it is unlimited
        unlimited: The document says the product gives unlimited data
        trial: The free trial of a new subscriber; None when no store has one
    """

    # The `productType` of a product sold by period; the stores renew it.
    SUBSCRIPTION = "subscription"

    id: str
    access_level: str
    internal_package_id: str
    period_months: int
    price_usd: float
    stores: Stores
    product_type: str = SUBSCRIPTION
    gb_limit: Optional[int] = None
    unlimited: bool = False
    trial: Optional[Trial] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Product":
        gb_limit, trial = document.get("gbLimit"), document.get("trial")
        return cls(
            id=document["id"],
            access_level=document["accessLevel"],
            internal_package_id=document["internalPackageId"],
            # An integer: operator.index refuses 1.5 and "15" instead of rounding them.
            period_months=operator.index(document["periodMonths"]),
            price_usd=float(document["priceUSD"]),
            stores=Stores.from_document(document["stores"]),
            product_type=document["productType"],
            gb_limit=None if gb_limit is None else operator.index(gb_limit),
            unlimited=document.get("unlimited", False),
            trial=Trial.from_document(trial) if trial else None,
        )

    @property
    def is_subscription(self) -> bool:
        return self.product_type == self.SUBSCRIPTION

    @property
    def has_unlimited_data(self) -> bool:
        """Unlimited by its flag or by having no data limit."""
        return self.unlimited or self.gb_limit is None

    @property
    def store_product_ids(self) -> tuple[str, str, str]:
        """The ids the App Store, Google Play and the custom stores know the product under."""
        return self.stores.app_store, self.stores.play_store, self.stores.custom_store
