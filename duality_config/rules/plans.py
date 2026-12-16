"""Rules of `plans.json` against `products.json`: every product a plan sells exists, with the same data."""
from __future__ import annotations

from .config import ConfigUnderCheck
from .rule import Rule
from .violation import Violation


class PlanProductsExist(Rule):
    """Every subscription and one-time package of a plan names a product by its App Store id."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        products = config.catalog.by_app_store_id()
        violations = []
        for name, plan in config.catalog.plans.plans.items():
            violations += [Violation(name, f"Plan '{name}' references non-existent product: {subscription.product_id}")
                           for subscription in plan.subscriptions if subscription.product_id not in products]
            violations += [Violation(name, f"One-time package references non-existent product: {package.product_id}")
                           for package in plan.packages if package.product_id not in products]
        return violations


class PlanDataMatchesProducts(Rule):
    """A plan gives the data its product gives: both unlimited, or the same number of GB."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        plans = config.catalog.plans.plans.values()
        violations = []
        for product in config.catalog.products:
            app_store_id = product.stores.app_store
            for subscription in (s for plan in plans for s in plan.subscriptions if s.product_id == app_store_id):
                if subscription.has_unlimited_data or product.has_unlimited_data:
                    if subscription.has_unlimited_data != product.has_unlimited_data:
                        violations.append(Violation(app_store_id, (
                            f"Unlimited flag mismatch for {app_store_id}: products.json "
                            f"unlimited={product.has_unlimited_data}, plans.json "
                            f"unlimited={subscription.has_unlimited_data}")))
                elif subscription.gb_per_month != product.gb_limit:
                    violations.append(Violation(app_store_id, (
                        f"GB limit mismatch for {app_store_id}: products.json has {product.gb_limit}, "
                        f"plans.json has {subscription.gb_per_month}")))
            for package in (p for plan in plans for p in plan.packages if p.product_id == app_store_id):
                if package.gb != product.gb_limit:
                    violations.append(Violation(app_store_id, (
                        f"GB limit mismatch for {app_store_id}: products.json has {product.gb_limit}, "
                        f"plans.json has {package.gb}")))
        return violations


class PartnerCodePackageIsSold(Rule):
    """The package a self-signed-up partner's code gives is a one-time package a product of the catalogue sells."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        package = config.catalog.partners.code_bonus_package
        if any(product.internal_package_id == package and not product.is_subscription
               for product in config.catalog.products):
            return []
        return [Violation("partners.codeBonusPackage",
                          f"No one-time product has internalPackageId {package}")]


class ReferralPremiumHasATrial(Rule):
    """The premium a referral code gives is a period of `partners.followerPremiumTrial`: the catalogue has one."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        if config.catalog.referral.premium is None or config.catalog.partners.follower_premium_trial is not None:
            return []
        return [Violation("referral.referredPremiumDays",
                          "The referral premium has no partners.followerPremiumTrial to take its product and "
                          "price from")]
