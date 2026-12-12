"""Rules of the store copy: every text, config numbers filled, fits the limit of its store."""
from __future__ import annotations

from .config import ConfigUnderCheck
from .rule import Rule
from .violation import Violation


class StoreTextsFit(Rule):
    """The app name, every listing text and every release text fit their store's limit."""

    @staticmethod
    def over(subject: str, where: str, text: str, limit: int) -> list[Violation]:
        return [Violation(subject, f"{where} is {len(text)} characters, the limit is {limit}")] if len(text) > limit else []

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        store = config.store
        violations = self.over("store.json", "store.json appName", store.app_name, store.limits.app_store.name)
        for listing in store.listings:
            for text in listing.limited_texts(store.limits):
                violations += self.over(listing.locale, f"{listing.locale}.json {text.path} ({text.store} "
                                                        f"{text.limit_name})", text.text, text.limit)
        for release in store.release_texts:
            for locale, text in release.texts.items():
                violations += self.over(f"{release.kind}/{release.key}.json",
                                        f"{release.kind}/{release.key}.json {locale}", text,
                                        release.limit(store.limits.app_store))
        return violations


class InAppPurchasesFit(Rule):
    """An in-app purchase's name and description fit App Store Connect's limits.

    A store locale listed in `store.json` `overLimitAccepted.inAppPurchaseDescription` has its long
    descriptions reported as accepted until the owner shortens them; listed while they fit, it fails.
    """

    ACCEPTED_LIST = "store.json overLimitAccepted.inAppPurchaseDescription"

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        limits = config.store.limits.app_store
        accepted = config.store.accepted_iap_descriptions_over_limit
        violations = []
        for listing in config.store.listings:
            over = []
            for purchase in listing.in_app_purchases:
                where = f"{listing.locale}.json inAppPurchases.{purchase.product_id}"
                if len(purchase.name) > limits.in_app_purchase_name:
                    violations.append(Violation(listing.locale, f"{where}.name is {len(purchase.name)} characters, "
                                                                f"the limit is {limits.in_app_purchase_name}"))
                if len(purchase.description) > limits.in_app_purchase_description:
                    known = listing.locale in accepted
                    over.append(Violation(listing.locale, f"{where}.description is {len(purchase.description)} "
                                                          f"characters, the limit is "
                                                          f"{limits.in_app_purchase_description}"
                                                          + (" (known, owner decides)" if known else ""),
                                          accepted=known))
            if listing.locale in accepted and not over:
                violations.append(Violation(listing.locale, f"{listing.locale} is in {self.ACCEPTED_LIST} but fits: "
                                                            f"remove it"))
            violations += over
        return violations


class InAppPurchasesNameProducts(Rule):
    """The in-app purchase copy is keyed by config product id: every key is a product of the catalogue."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        return [Violation(listing.locale, f"{listing.locale}.json inAppPurchases.{purchase.product_id}: no product "
                                          f"{purchase.product_id} in products.json (the copy is keyed by config "
                                          f"product id)")
                for listing in config.store.listings for purchase in listing.in_app_purchases
                if config.catalog.product(purchase.product_id) is None]


class ReleaseTextsReuseExistingTexts(Rule):
    """A release text with `same_as` names a file of its directory that has texts of its own."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        for release in config.store.release_texts:
            if release.same_as is None:
                continue
            target = config.store.release_text(release.kind, release.same_as)
            if target is None or target.same_as is not None:
                violations.append(Violation(f"{release.kind}/{release.key}.json",
                                            f"{release.kind}/{release.key}.json: same_as {release.same_as!r} "
                                            f"names no file with texts"))
        return violations
