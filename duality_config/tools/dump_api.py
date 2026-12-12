"""Print everything the Python package API returns, as JSON.

Its twin `dump_api.mjs` prints the same structure from the npm package; the two outputs must be
identical (tests/test_parity.py, `python -m duality_config.tools.check_packages`). Imports whichever
`duality_config` is importable: the checkout when run from it or by pytest, the installed wheel when
check_packages runs it from outside the repository.

    python -m duality_config.tools.dump_api > python.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import duality_config as dc
from duality_config.catalog import InstalledConfig, Product


class ApiDump:
    """Calls every accessor of the package on every product, string and locale it has."""

    # Runtime placeholder names a string may take; one marker is passed for each it accepts.
    RUNTIME_PLACEHOLDERS = ("arg1", "arg2", "count", "amount", "value", "speed", "ping")

    def dump(self) -> dict[str, Any]:
        return {
            "version": dc.version(),
            "products": dc.products(),
            "plans": dc.plans(),
            "referral": dc.referral(),
            "paywalls": dc.paywalls(),
            "exampleCatalog": {name: json.loads((Path(dc.example_catalog_path()) / name).read_text("utf-8"))
                               for name in dc.CATALOG_FILES},
            "accessors": {product.id: self.accessors(product) for product in InstalledConfig.products()},
            "locales": dc.locales(),
            "app": {locale: self.app_strings(locale) for locale in dc.locales()},
            "store": {
                "appName": dc.store_app_name(),
                "locales": dc.store_locales(),
                "listing": {locale: dc.store_listing(locale) for locale in dc.store_locales()},
                "whatsNew": dc.store_whats_new(),
                "promotionalTexts": dc.store_promotional_texts(),
            },
        }

    @staticmethod
    def accessors(product: Product) -> dict[str, Any]:
        """What each id of the product resolves to: by config id, store ids and Stripe prices."""
        stores = product.stores
        identifiers = [product.id, stores.app_store, stores.play_store, stores.custom_store, stores.stripe.product_id]
        return {
            "byIdentifier": {
                identifier: {
                    "product": (dc.product(id=identifier) if identifier == product.id
                                else dc.product(store_product_id=identifier))["id"],
                    "priceUsd": dc.price_usd(identifier),
                    "stripePriceId": dc.stripe_price_id(identifier),
                    "supersededStripePriceIds": dc.superseded_stripe_price_ids(identifier),
                }
                for identifier in identifiers
            },
            "byStripePriceId": {price_id: dc.product(stripe_price_id=price_id)["id"]
                                for price_id in stores.stripe.price_ids},
        }

    def app_strings(self, locale: str) -> dict[str, Any]:
        """Every string of the locale, all at once and one by one with a marker in each open placeholder."""
        rendered = dc.strings(locale)
        one_by_one = {}
        for key in rendered:
            open_names = [name for name in self.RUNTIME_PLACEHOLDERS if self.accepts(key, locale, name)]
            one_by_one[key] = dc.string(key, locale, **{name: f"<{name}>" for name in open_names})
        return {"strings": rendered, "string": one_by_one}

    @staticmethod
    def accepts(key: str, locale: str, name: str) -> bool:
        try:
            dc.string(key, locale, **{name: "x"})
            return True
        except ValueError:
            return False


if __name__ == "__main__":
    json.dump(ApiDump().dump(), sys.stdout, ensure_ascii=False, sort_keys=True)
