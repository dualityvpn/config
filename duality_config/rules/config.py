"""What the rules check: the catalogue and the localisation documents, typed, read once."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..catalog import CatalogDocuments
from ..strings import AppStrings, BindingContext, LocalizationsReader, PaywallCopyRules, StoreCopy


@dataclass(frozen=True)
class ConfigUnderCheck:
    """
    Attributes:
        catalog: Products, plans, referral rewards and paywalls of the catalogue
        app_strings: Every app locale
        paywall_rules: Lengths and forbidden claims of the Paywall.* copy
        store: The store copy, numbers filled from the catalogue
    """

    catalog: CatalogDocuments
    app_strings: AppStrings
    paywall_rules: PaywallCopyRules
    store: StoreCopy

    @staticmethod
    def _read(path: Path) -> Any:
        return json.loads(path.read_text(encoding="utf-8"))

    @classmethod
    def read(cls, root: Path, catalog_dir: Path) -> "ConfigUnderCheck":
        """The catalogue in `catalog_dir` and the localisation documents under `root`.

        Every document must have the shape of its schema: check them with the schemas first.
        """
        products, plans, paywalls = (cls._read(catalog_dir / name)
                                     for name in ("products.json", "plans.json", "paywalls.json"))
        reader = LocalizationsReader(root)
        return cls(
            catalog=CatalogDocuments.from_documents(products, plans, paywalls),
            app_strings=reader.app_strings(),
            paywall_rules=reader.paywall_copy_rules(),
            # The store copy's placeholders resolve against the documents as the files hold them.
            store=reader.store_copy(BindingContext.from_documents(plans, products)),
        )
