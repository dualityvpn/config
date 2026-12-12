"""Reads the localisation documents of a data root into their typed views; the one place that opens them."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .app_strings import AppLocale, AppStrings
from .binding import BindingContext
from .bound_copy import BoundCopy
from .paywall_rules import PaywallCopyRules
from .store import ReleaseText, StoreCopy, StoreLimits, StoreListing


class LocalizationsReader:
    """The documents under `<root>/localizations`: the package's own, or a copy of them a test breaks."""

    def __init__(self, root: Path):
        """
        Args:
            root: The directory holding `localizations/` (`duality_config._data_root()` for the package's own)
        """
        self.directory = root / "localizations"

    def _read(self, relative: str) -> Any:
        return json.loads((self.directory / relative).read_text(encoding="utf-8"))

    def _names(self, relative: str) -> list[str]:
        """The names of the JSON files of a directory, in name order."""
        return sorted(path.stem for path in (self.directory / relative).glob("*.json"))

    def app_locale_names(self) -> list[str]:
        """The app locales, one `app/<locale>.json` each, in name order."""
        return self._names("app")

    def app_locale(self, name: str) -> AppLocale:
        """One app locale; KeyError-free only when its file has the shape of its schema."""
        return AppLocale.from_document(name, self._read(f"app/{name}.json"))

    def app_strings(self) -> AppStrings:
        """Every app locale."""
        return AppStrings(locales={name: self.app_locale(name) for name in self.app_locale_names()})

    def paywall_copy_rules(self) -> PaywallCopyRules:
        return PaywallCopyRules.from_document(self._read("app/rules/paywall.json"))

    def store_copy(self, context: BindingContext) -> StoreCopy:
        """The store copy with its placeholders filled from the catalogue's values."""
        store = self._read("store/store.json")

        def fill(texts_by_locale: dict[str, Any], locale: str) -> Any:
            return BoundCopy(bindings=store["bindings"], locales=texts_by_locale).filled(locale, context)

        listings = tuple(
            StoreListing.from_document(locale, fill({locale: self._read(f"store/locales/{locale}.json")}, locale))
            for locale in self._names("store/locales"))
        release_texts = []
        for kind in ReleaseText.KINDS:
            for key in self._names(f"store/{kind}"):
                document = self._read(f"store/{kind}/{key}.json")
                texts = document.get("texts", {})
                release_texts.append(ReleaseText(kind=kind, key=key, same_as=document.get("same_as"),
                                                 texts={locale: fill(texts, locale) for locale in texts}))
        return StoreCopy(
            app_name=store["appName"],
            limits=StoreLimits.from_document(store["limits"]),
            listings=listings,
            release_texts=tuple(release_texts),
            accepted_iap_descriptions_over_limit=frozenset(
                store.get("overLimitAccepted", {}).get("inAppPurchaseDescription", ())),
        )
