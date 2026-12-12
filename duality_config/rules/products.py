"""Rules of `products.json`: ids that name one product, and store blocks a product can have."""
from __future__ import annotations

from ..catalog.store import Store
from .config import ConfigUnderCheck
from .rule import Rule
from .violation import Violation


class StripePriceIdsAreUnique(Rule):
    """A Stripe price id, current or superseded, identifies exactly one product."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        owner: dict[str, str] = {}
        for product in config.catalog.products:
            stripe = product.stores.stripe
            if stripe.price_id in stripe.superseded_price_ids:
                violations.append(Violation(product.id, f"{product.id}: current Stripe priceId {stripe.price_id} "
                                                        f"is also listed in supersededPriceIds"))
            for price_id in dict.fromkeys(stripe.price_ids):
                if price_id in owner:
                    violations.append(Violation(product.id, f"Stripe price id {price_id} belongs to both "
                                                            f"{owner[price_id]} and {product.id}"))
                owner[price_id] = product.id
        return violations


class TelegramStarsAreMonthly(Rule):
    """Telegram Stars sells monthly subscriptions only: a Stars subscription renews every 30 days."""

    # The period of a subscription Telegram Stars renews.
    PERIOD_MONTHS = 1

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        return [Violation(product.id, f"{product.id}: stores.telegramStars is for monthly subscriptions (a Telegram "
                                      f"Stars subscription renews every 30 days), this product is "
                                      f"{product.product_type} with periodMonths={product.period_months}")
                for product in config.catalog.products
                if product.stores.telegram_stars
                and not (product.is_subscription and product.period_months == self.PERIOD_MONTHS)]


class ExternalPricesNameAMethod(Rule):
    """A price in `stores.external` names a payment method of `paymentMethods`, and a method id names one method."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        method_ids = [method.id for method in config.catalog.payment_methods]
        for method_id in sorted({method_id for method_id in method_ids if method_ids.count(method_id) > 1}):
            violations.append(Violation(method_id, f"payment method {method_id} is listed twice in paymentMethods"))
        for product in config.catalog.products:
            for price in product.stores.external_prices:
                if price.method_id not in method_ids:
                    violations.append(Violation(product.id, f"{product.id}: stores.external names {price.method_id}, "
                                                            f"which is not in paymentMethods of plans.json"))
        return violations


class PaymentMethodStoresAreCustom(Rule):
    """
    A payment method's `adaptyStore` is a custom store of its own: a store of `Store` names other purchases, and a
    purchase in it would be taken for one of them.
    """

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        stores = {store.value for store in Store}
        return [Violation(method.id, f"payment method {method.id}: adaptyStore {method.adapty_store} is the store of "
                                     f"other purchases, name a custom store of the method's own")
                for method in config.catalog.payment_methods if method.adapty_store in stores]


class TrialsBelongToSubscriptions(Rule):
    """A free trial belongs to a subscription, and a trial block names at least one store."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        for product in config.catalog.products:
            if product.trial is None:
                continue
            if not product.is_subscription:
                violations.append(Violation(product.id, f"{product.id}: a {product.product_type} product has no "
                                                        f"free trial, set trial to null"))
            elif product.trial.is_empty:
                violations.append(Violation(product.id, f"{product.id}: no store has a trial, set trial to null"))
        return violations


class PlayTrialsNameTheirOffer(Rule):
    """A Google Play trial names the offer that carries it (`playStoreOfferId`), and an offer id has a trial."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        for product in config.catalog.products:
            trial = product.trial
            if trial is None or (trial.play_store is None) == (trial.play_store_offer_id is None):
                continue
            violations.append(Violation(product.id, f"{product.id}: trial.playStore and trial.playStoreOfferId "
                                                    f"go together (playStore={trial.play_store!r}, "
                                                    f"playStoreOfferId={trial.play_store_offer_id!r})"))
        return violations


class ManualGrantsAreUnambiguous(Rule):
    """A manual grant id (`stores.adapty`) belongs to one product and is no store id; a level has one grant.

    A grant is found by its id and, when the grant names no product, by its access level.
    """

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        products = config.catalog.products
        owner = {store_id: product.id for product in products for store_id in product.store_product_ids}
        by_level: dict[str, str] = {}
        violations = []
        for product in products:
            grant = product.stores.adapty
            if grant is None:
                continue
            if grant in owner:
                violations.append(Violation(product.id, f"{product.id}: manual grant id {grant} is already an id "
                                                        f"of {owner[grant]}"))
            owner[grant] = product.id
            if product.access_level in by_level:
                violations.append(Violation(product.id, f"{product.id}: access level {product.access_level} already "
                                                        f"has the manual grant of {by_level[product.access_level]}"))
            by_level[product.access_level] = product.id
        return violations
