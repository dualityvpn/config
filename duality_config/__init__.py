"""duality-config: Duality VPN's products, plans, prices and strings as a live-read package.

Services depend on this package and read values at runtime; they never copy
prices or product ids into their own code.

    from duality_config import price_usd, product, products

    price_usd("example.basic.month")        # by config id or any store id
    product(id="basic_monthly")["stores"]["stripe"]["priceId"]
    product(stripe_price_id="price_...")    # current OR superseded price id
    superseded_stripe_price_ids("basic_monthly")
    [p["id"] for p in products()]

    string("Referral.Free.GB", "ru")        # the number comes from the catalogue
    string("Referral.Success.YourID", "en", arg1="AB12")
    strings("de")                           # every app string, config numbers filled

    store_listing("de-DE")["googlePlay"]["shortDescription"]   # store copy, numbers filled
    store_whats_new()["ios-1.0.10"]["ru"]

The catalogue (products, plans, paywalls) is read from `catalog_dir()`, the
one place that decides where it is: the directory named by
DUALITY_CONFIG_CATALOG when it is set, else the example catalogue this
package ships (`example_catalog_path()`).
Strings and store copy come from the `localizations/` the package ships: in an
installed wheel bundled under `duality_config/_data/`, in a checkout read
straight from the repo root (no second copy).
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from .strings import BindingContext, BindingError, BoundCopy, LocalizationsReader, StringEntry

__all__ = [
    "locales",
    "strings",
    "string",
    "store_app_name",
    "store_locales",
    "store_listing",
    "store_whats_new",
    "store_promotional_texts",
    "LocaleNotFound",
    "StringNotFound",
    "BindingError",
    "version",
    "products",
    "product",
    "price_usd",
    "stripe_price_id",
    "superseded_stripe_price_ids",
    "plans",
    "referral",
    "paywalls",
    "ProductNotFound",
    "example_catalog_path",
    "catalog_dir",
    "catalog_path",
    "CatalogNotFound",
]


# Environment variable naming the directory of the catalogue a service runs with.
CATALOG_ENV = "DUALITY_CONFIG_CATALOG"
# The documents of a catalogue.
CATALOG_FILES = ("products.json", "plans.json", "paywalls.json")
# What a directory named by CATALOG_ENV must hold to be one. paywalls.json is
# required where it is read (`paywalls()`, `duality_config.tools`: the validator, the generators, the Adapty
# exports), so a service that reads products and plans only can keep two documents.
_REQUIRED_CATALOG_FILES = CATALOG_FILES[:2]


class ProductNotFound(KeyError):
    """Raised when a product cannot be resolved by any known identifier."""


class CatalogNotFound(FileNotFoundError):
    """The catalogue's directory does not exist or lacks a document of the catalogue."""


def _data_root() -> Path:
    """Directory holding config/, localizations/ and package.json.

    Installed wheel: the files are force-included under duality_config/_data/
    with the same relative paths as in the repo. In a checkout there is no
    _data/, and the repo root itself is used (single source, no second copy).
    """
    here = Path(__file__).resolve().parent
    bundled = here / "_data"
    return bundled if bundled.is_dir() else here.parent


def _load(relative: str) -> Any:
    """Load a JSON file by its repo-relative path, e.g. "localizations/app/en.json"."""
    return json.loads((_data_root() / relative).read_text("utf-8"))


def _missing(directory: Path, names: tuple[str, ...]) -> None:
    """Raise CatalogNotFound naming the directory and each of `names` it does not hold."""
    missing = [name for name in names if not (directory / name).is_file()]
    if missing:
        raise CatalogNotFound(f"the catalogue in {directory} has no {', '.join(missing)} "
                              f"({CATALOG_ENV}={os.environ.get(CATALOG_ENV, '')})")


def catalog_dir() -> Path:
    """The directory the catalogue is read from; the one place that decides it.

    The directory named by DUALITY_CONFIG_CATALOG when it is set (a service with
    its own products and prices), else the example catalogue this package ships
    (`example_catalog_path()`). A named directory must exist and hold
    `products.json` and `plans.json`; otherwise CatalogNotFound names the
    directory and the missing document.
    """
    own = os.environ.get(CATALOG_ENV)
    if not own:
        return Path(example_catalog_path())
    directory = Path(own).resolve()
    if not directory.is_dir():
        raise CatalogNotFound(f"{CATALOG_ENV}={own}: {directory} is not a directory")
    _missing(directory, _REQUIRED_CATALOG_FILES)
    return directory


def catalog_path(name: str) -> Path:
    """The path of one document of the catalogue (a name of CATALOG_FILES) in `catalog_dir()`.

    Raises CatalogNotFound when the directory does not hold it.
    """
    if name not in CATALOG_FILES:
        raise ValueError(f"{name!r} is not a document of the catalogue ({', '.join(CATALOG_FILES)})")
    directory = catalog_dir()
    if not (directory / name).is_file():
        raise CatalogNotFound(f"the catalogue in {directory} has no {name}")
    return directory / name


def example_catalog_path() -> str:
    """Directory of the example catalogue: invented values in the full shape of a catalogue.

    The catalogue read when DUALITY_CONFIG_CATALOG is not set. It has the config
    ids, plan keys, paywall placement names and tags code relies on, with invented
    store ids, prices and numbers; tests of a consumer read it for the same reason.
    """
    return str(_data_root() / "examples" / "minimal")


@lru_cache(maxsize=None)
def _products_doc() -> dict[str, Any]:
    return json.loads(catalog_path("products.json").read_text("utf-8"))


@lru_cache(maxsize=None)
def _plans_doc() -> dict[str, Any]:
    return json.loads(catalog_path("plans.json").read_text("utf-8"))


@lru_cache(maxsize=None)
def _paywalls_doc() -> dict[str, Any]:
    return json.loads(catalog_path("paywalls.json").read_text("utf-8"))


def _forget_catalog() -> None:
    """Drop every document read from the catalogue and what was built from it.

    The next use reads `catalog_dir()` again (after DUALITY_CONFIG_CATALOG changed).
    """
    for cached in (_products_doc, _plans_doc, _paywalls_doc, _context):
        cached.cache_clear()


def version() -> str:
    """The package version (package.json `version`): the only version there is.

    Data files carry no version of their own; this is the tag consumers pin.
    """
    return str(_load("package.json")["version"])


def products() -> list[dict[str, Any]]:
    """All products as plain dicts (`products.json` of the catalogue)."""
    return list(_products_doc().get("products", []))


def plans() -> dict[str, Any]:
    """The plans document (free/basic/premium/oneTime): `plans.json` of the catalogue."""
    return dict(_plans_doc())


def paywalls() -> dict[str, Any]:
    """The paywalls document (placements, title tag, tags): `paywalls.json` of the catalogue."""
    return dict(_paywalls_doc())


def referral() -> dict[str, Any]:
    """Referral/gift reward config (rewardGb, referrer/referred, expiry, limits)."""
    return dict(_plans_doc().get("referral", {}))


def _store_ids(p: dict[str, Any]) -> set[str]:
    stores = p.get("stores", {}) or {}
    ids: set[str] = set()
    for key in ("appStore", "playStore", "customStore"):
        if stores.get(key):
            ids.add(stores[key])
    stripe = stores.get("stripe")
    if isinstance(stripe, dict):
        if stripe.get("productId"):
            ids.add(stripe["productId"])
    return ids


def _stripe_price_ids(p: dict[str, Any]) -> list[str]:
    """Every Stripe price id of a product: the current one, then superseded ones."""
    sp = (p.get("stores", {}) or {}).get("stripe", {}) or {}
    ids = [sp["priceId"]] if sp.get("priceId") else []
    ids.extend(sp.get("supersededPriceIds") or [])
    return ids


def product(
    *,
    id: Optional[str] = None,
    store_product_id: Optional[str] = None,
    stripe_price_id: Optional[str] = None,
) -> dict[str, Any]:
    """Resolve a product by config id, any store product id, or stripe price id.

    `stripe_price_id` matches the product's current price id and every
    superseded one (`stores.stripe.supersededPriceIds`), so subscriptions still
    renewing on a replaced price keep resolving to the same product.

    Raises ProductNotFound if nothing matches.
    """
    for p in _products_doc().get("products", []):
        if id is not None and p.get("id") == id:
            return p
        if store_product_id is not None and store_product_id in _store_ids(p):
            return p
        if stripe_price_id is not None and stripe_price_id in _stripe_price_ids(p):
            return p
    raise ProductNotFound(
        f"product(id={id!r}, store_product_id={store_product_id!r}, "
        f"stripe_price_id={stripe_price_id!r})"
    )


def _resolve(identifier: str) -> dict[str, Any]:
    """Resolve a product from a bare identifier (config id OR any store id)."""
    for p in _products_doc().get("products", []):
        if p.get("id") == identifier or identifier in _store_ids(p):
            return p
    raise ProductNotFound(identifier)


def price_usd(identifier: str) -> float:
    """Canonical USD price for a product, by config id or any store product id."""
    return float(_resolve(identifier)["priceUSD"])


def stripe_price_id(identifier: str) -> str:
    """Stripe price id for a product, by config id or any store product id."""
    return str(_resolve(identifier)["stores"]["stripe"]["priceId"])


def superseded_stripe_price_ids(identifier: str) -> list[str]:
    """Stripe price ids a product was sold on before its current one.

    By config id or any store product id. They are deactivated in Stripe but
    existing subscribers still renew on them; `stripe_price_id()` is the only
    one to sell on. Empty when the price was never replaced.
    """
    stripe = _resolve(identifier)["stores"]["stripe"]
    return [str(x) for x in stripe.get("supersededPriceIds") or []]


# --- Localized strings -------------------------------------------------------


class LocaleNotFound(KeyError):
    """Raised when a string source has no such locale."""


class StringNotFound(KeyError):
    """Raised when the app strings have no such key."""


@lru_cache(maxsize=None)
def _context() -> BindingContext:
    return BindingContext.from_documents(_plans_doc(), _products_doc())


@lru_cache(maxsize=None)
def _app_bindings() -> dict[str, dict[str, str]]:
    return _load("localizations/app/bindings/config.json")["bindings"]


@lru_cache(maxsize=None)
def _app_doc(locale: str) -> dict[str, StringEntry]:
    if locale not in locales():
        raise LocaleNotFound(f"{locale!r} (app locales: {', '.join(locales())})")
    return _localizations().app_locale(locale).strings


def locales() -> list[str]:
    """Locales of the app strings (one `localizations/app/<locale>.json` each)."""
    return _localizations().app_locale_names()


def _config_values(key: str) -> dict[str, Any]:
    return _context().values(_app_bindings().get(key, {}))


def strings(locale: str) -> dict[str, str]:
    """Every app string of a locale, keyed by canonical key.

    Placeholders the config holds a value for (referral GB, device counts, data
    pack sizes; see `localizations/app/bindings/config.json`) are filled in.
    Runtime placeholders stay as written (`%@`, `%1$@`, `{name}`).
    """
    return {
        key: entry.template.render(_config_values(key))
        for key, entry in _app_doc(locale).items()
    }


def string(key: str, locale: str, /, **params: Any) -> str:
    """One app string with config values filled in and `params` applied.

    `params` are the runtime placeholders by name: the string's
    `parameters[].name` (or `icuPlaceholders[].name`), else `arg1`, `arg2`, ...
    in order. Raises ValueError for a name the string does not have, or one the
    config already fills. ICU plural/select blocks are returned verbatim.
    """
    doc = _app_doc(locale)
    if key not in doc:
        raise StringNotFound(key)
    template = doc[key].template
    from_config = _config_values(key)
    names = template.placeholder_names()
    for name in params:
        if name in from_config:
            raise ValueError(f"{key}: {name!r} is filled from the config, do not pass it")
        if name not in names:
            raise ValueError(f"{key}: no placeholder {name!r} (has: {', '.join(names) or 'none'})")
    return template.render({**params, **from_config})


@lru_cache(maxsize=None)
def _localizations() -> LocalizationsReader:
    return LocalizationsReader(_data_root())


# --- Store listings ----------------------------------------------------------


@lru_cache(maxsize=None)
def _store_doc() -> dict[str, Any]:
    return _load("localizations/store/store.json")


def _store_fill(by_locale: dict[str, Any], locale: str) -> Any:
    """Fill the store placeholders of one locale's copy from the config."""
    return BoundCopy(bindings=_store_doc()["bindings"], locales=by_locale).filled(locale, _context())


def _store_texts(kind: str) -> dict[str, dict[str, str]]:
    """Every `localizations/store/<kind>/<key>.json` as {key: {locale: text}}.

    A file holding `same_as` instead of `texts` has the texts of that key.
    """
    directory = _data_root() / "localizations" / "store" / kind
    docs = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted(directory.glob("*.json"))}
    out = {}
    for key, doc in docs.items():
        texts = docs[doc["same_as"]]["texts"] if "same_as" in doc else doc["texts"]
        out[key] = {locale: _store_fill(texts, locale) for locale in texts}
    return out


def store_app_name() -> str:
    """The app's store name, used where a locale has no title of its own."""
    return _store_doc()["appName"]


def store_locales() -> list[str]:
    """Store locales (one `localizations/store/locales/<locale>.json` each).

    One key for both stores (`en-US`, `ru-RU`, `tr`); mapping it to the App Store
    and Google Play codes is left to the tooling that pushes the copy.
    """
    return sorted(p.stem for p in (_data_root() / "localizations" / "store" / "locales").glob("*.json"))


def store_listing(locale: str) -> dict[str, Any]:
    """The store copy of one locale, config numbers filled.

    `description` (App Store description), `whatsNew`, `appStore` (subtitle,
    keywords, promotionalText), `googlePlay` (title, shortDescription,
    fullDescription, whatsNew), `metadata`, and `inAppPurchases` by config
    product id (`premium_yearly`) where the locale has them.
    """
    if locale not in store_locales():
        raise LocaleNotFound(f"{locale!r} (store locales: {', '.join(store_locales())})")
    doc = _load(f"localizations/store/locales/{locale}.json")
    return _store_fill({locale: doc}, locale)


def store_whats_new() -> dict[str, dict[str, str]]:
    """Release notes by key (`<app>-<version>`, e.g. `ios-1.0.10`), each {locale: text}."""
    return _store_texts("whats_new")


def store_promotional_texts() -> dict[str, dict[str, str]]:
    """Promotional texts by key (e.g. `v1.0.7`), each {locale: text}."""
    return _store_texts("promotional_text")
