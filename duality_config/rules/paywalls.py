"""Rules of `paywalls.json`: placements that sell subscriptions, tags named once, a string for every tag."""
from __future__ import annotations

from .config import ConfigUnderCheck
from .rule import Rule
from .violation import Violation


class PaywallNamesAreUnique(Rule):
    """A placement id, a placement name and a tag (the title tag included) are each listed once."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        paywalls = config.catalog.paywalls
        listed = (("placement id", [placement.id for placement in paywalls.placements]),
                  ("placement name", [placement.name for placement in paywalls.placements]),
                  ("tag", list(paywalls.tag_names)))
        return [Violation(value, f"{what} {value} is listed twice")
                for what, values in listed for value in sorted(set(values)) if values.count(value) > 1]


class PlacementsSellSubscriptions(Rule):
    """A placement highlights exactly one product and lists each once, every one a subscription of the catalogue."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        violations = []
        for placement in config.catalog.paywalls.placements:
            where = f"placement {placement.id}"
            listed = placement.product_ids
            if len(placement.highlighted_products) != 1:
                violations.append(Violation(placement.id, f"{where}: exactly one product must be highlighted"))
            violations += [Violation(placement.id, f"{where}: {product_id} is listed twice")
                           for product_id in sorted(set(listed)) if listed.count(product_id) > 1]
            for product_id in listed:
                product = config.catalog.product(product_id)
                if product is None:
                    violations.append(Violation(placement.id, f"{where}: no product {product_id} in products.json"))
                elif not product.is_subscription:
                    violations.append(Violation(placement.id, f"{where}: {product_id} is not a subscription"))
        return violations


class TagProductsExist(Rule):
    """A tag filled from a product's store offer names a product of the catalogue."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        return [Violation(tag.tag, f"tag {tag.tag}: no product {tag.product} in products.json")
                for tag in config.catalog.paywalls.tags
                if tag.product is not None and config.catalog.product(tag.product) is None]


class PaywallStringsAreShown(Rule):
    """Every key a tag or a title maps to is a Paywall.* string of the reference locale, and every such string is shown."""

    def check(self, config: ConfigUnderCheck) -> list[Violation]:
        used = config.catalog.paywalls.shown_keys
        reference = config.app_strings.reference
        prefix = config.paywall_rules.KEY_PREFIX
        paywall_keys = {key for key in reference.strings if key.startswith(prefix)}
        return ([Violation(key, f"{key} is mapped by paywalls.json but {reference.name}.json has no such string")
                 for key in sorted(used - paywall_keys)]
                + [Violation(key, f"{key} is in {reference.name}.json but no tag or title of paywalls.json shows it")
                   for key in sorted(paywall_keys - used)])

