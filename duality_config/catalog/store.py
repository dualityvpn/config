"""The stores a product can be bought or granted in."""
from enum import Enum


class Store(str, Enum):
    """
    Each value is the store's name in a purchase event.

    Each store but the voucher one has a key under a product's `stores`. A voucher (a reseller's
    key, redeemed in the backend) gives one period of any subscription as it is sold, reported
    under the product's `customStore` id, as a Telegram Stars purchase is, so it needs no id of
    its own. The custom store of a payment method is not one of these: the catalogue names it
    (`adaptyStore` of a method in `plans.json` `paymentMethods`).
    """

    APP_STORE = "app_store"
    PLAY_STORE = "play_store"
    STRIPE = "stripe"
    TELEGRAM_STARS = "telegram_stars"
    ADAPTY = "adapty"  # access given by hand from the Adapty dashboard, not bought
    VOUCHER = "voucher"  # a reseller's voucher key, bought outside the app and redeemed in it
