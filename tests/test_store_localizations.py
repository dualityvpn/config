"""Store listing copy: schemas, limits, placeholder bindings, and numbers that must come from the config."""
import json

import jsonschema
import pytest

import duality_config
from conftest import REPO, checked, checkout_copy, failures, leaves, load
from duality_config.strings import BindingContext, BoundCopy, Template
from duality_config.rules import Rules

STORE_DIR = REPO / "localizations" / "store"
STORE_LOCALES = duality_config.store_locales()
TEXT_FILES = sorted(p.relative_to(REPO).as_posix()
                    for kind in ("whats_new", "promotional_text") for p in (STORE_DIR / kind).glob("*.json"))

# Store copy allowed to hold a literal number: (text path, number) -> the reason.
# A path matches itself and everything under it. Any other digit fails: either
# the config holds that number (bind it in store.json) or it is added here with
# a reason. "CONTRADICTS" marks copy that disagrees with the config; it is kept
# as written until the owner decides.
STORE_LITERAL_NUMBERS = {
    ("description", "7"): "7-day Premium trial, App Store only: set in the stores, not in the config",
    ("appStore.promotionalText", "7"): "7-day Premium trial: set in the stores, not in the config",
    ("whatsNew", "1.0.7"): "release note: the app version",
    ("whatsNew", "14"): "release note: the number of languages added",
    ("inAppPurchases.premium_monthly", "1"): "subscription period in the product name",
    ("inAppPurchases.basic_monthly", "1"): "subscription period in the product name",
    ("inAppPurchases.basic_yearly", "1"): "subscription period in the product name",
    ("inAppPurchases.premium_yearly", "1"): "subscription period in the product name",
    ("whats_new.ios-1.0.6", "1.0.6"): "release note: the app version",
    ("whats_new.ios-1.0.7", "1.0.7"): "release note: the app version",
    ("whats_new.ios-1.0.8", "1.0.8"): "release note: the app version",
    ("whats_new.macos-1.1.3", "1.1.3"): "release note: the app version",
    ("promotional_text", "7"): "7-day Premium trial: set in the stores, not in the config",
}


def locale_doc(locale):
    return load(f"localizations/store/locales/{locale}.json")


def store_texts():
    """(path, locale, template) of every text of the store copy."""
    for locale in STORE_LOCALES:
        doc = locale_doc(locale)
        for path, text in leaves({k: v for k, v in doc.items() if k != "metadata"}):
            yield path, locale, text
    for relative in TEXT_FILES:
        doc = load(relative)
        kind, key = relative.split("/")[-2], relative.split("/")[-1][:-len(".json")]
        for locale, text in doc.get("texts", {}).items():
            yield f"{kind}.{key}", locale, text


def covers(entry, path, number):
    """True when an allowlist entry allows `number` in the text at `path`."""
    prefix, allowed_number = entry
    return number == allowed_number and (path == prefix or path.startswith(prefix + "."))


# --- files and schemas -------------------------------------------------------

def test_store_locales_are_the_twenty_one_files_of_the_store_copy():
    assert STORE_LOCALES == sorted(p.stem for p in (STORE_DIR / "locales").glob("*.json"))
    assert len(STORE_LOCALES) == 21


@pytest.mark.parametrize("data_file,schema", [("localizations/store/store.json", "store")]
                         + [(f"localizations/store/locales/{l}.json", "store-locale") for l in STORE_LOCALES]
                         + [(f, "store-texts") for f in TEXT_FILES])
def test_store_file_matches_its_schema(data_file, schema):
    schema_doc = load(f"schema/{schema}.schema.json")
    jsonschema.Draft7Validator.check_schema(schema_doc)
    jsonschema.validate(load(data_file), schema_doc)


@pytest.mark.parametrize("locale", STORE_LOCALES)
def test_store_locale_has_the_texts_en_us_has(locale):
    """Every locale has the listing texts; in-app purchase copy only some have.

    Placeholders may differ: store copy is written per market (only some short
    descriptions mention devices).
    """
    english = {path for path, _ in leaves(locale_doc("en-US"))}
    other = {path for path, _ in leaves(locale_doc(locale))}
    listing = {path for path in english if not path.startswith(("inAppPurchases.", "metadata."))}
    assert listing <= other
    assert other - {"metadata.note"} <= english


@pytest.mark.catalogue
def test_a_text_over_its_store_limit_fails_validation(tmp_path):
    root = checkout_copy(tmp_path, "schema", "localizations")
    path = root / "localizations/store/locales/tr.json"
    path.write_text(path.read_text(encoding="utf-8").replace(
        '"title": "Duality VPN: Hızlı ve Güvenli"', '"title": "Duality VPN: Hızlı ve Güvenli Proxy"'), encoding="utf-8")
    assert failures(Rules.STORE, checked(root)) == [
        "tr.json googlePlay.title (googlePlay title) is 35 characters, the limit is 30"]


@pytest.mark.catalogue
def test_an_in_app_purchase_description_over_the_limit_fails_outside_the_known_locales(tmp_path):
    root = checkout_copy(tmp_path, "schema", "localizations")
    path = root / "localizations/store/locales/ja-JP.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["inAppPurchases"]["premium_monthly"]["description"] = "x" * 46
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert failures(Rules.STORE, checked(root)) == [
        "ja-JP.json inAppPurchases.premium_monthly.description is 46 characters, the limit is 45"]


@pytest.mark.catalogue
def test_in_app_purchase_copy_is_keyed_by_config_product_id(config_in_use):
    products = {product.id for product in config_in_use.catalog.products}
    keyed = {purchase.product_id for listing in config_in_use.store.listings
             for purchase in listing.in_app_purchases}
    assert keyed and keyed <= products


@pytest.mark.catalogue
def test_in_app_purchase_copy_of_no_product_fails(tmp_path):
    root = checkout_copy(tmp_path, "schema", "localizations")
    path = root / "localizations/store/locales/ja-JP.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["inAppPurchases"]["subscription.premium.month"] = doc["inAppPurchases"].pop("premium_monthly")
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert failures(Rules.STORE, checked(root)) == [
        "ja-JP.json inAppPurchases.subscription.premium.month: no product subscription.premium.month in "
        "products.json (the copy is keyed by config product id)"]


@pytest.mark.catalogue
def test_a_locale_accepted_over_the_limit_that_fits_fails(tmp_path):
    """The list of accepted locales only shrinks: a locale on it whose descriptions fit must leave it."""
    root = checkout_copy(tmp_path, "schema", "localizations")
    path = root / "localizations/store/locales/de-DE.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    for purchase in doc["inAppPurchases"].values():
        purchase["description"] = purchase["description"][:40]
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert failures(Rules.STORE, checked(root)) == [
        "de-DE is in store.json overLimitAccepted.inAppPurchaseDescription but fits: remove it"]


@pytest.mark.catalogue
def test_a_release_text_reusing_a_missing_one_fails(tmp_path):
    root = checkout_copy(tmp_path, "schema", "localizations")
    (root / "localizations/store/whats_new/ios-9.9.9.json").write_text(
        json.dumps({"description": "broken", "same_as": "ios-0.0.0"}), encoding="utf-8")
    assert failures(Rules.STORE, checked(root)) == ["whats_new/ios-9.9.9.json: same_as 'ios-0.0.0' names no file with texts"]


@pytest.mark.catalogue
def test_the_current_copy_fits_every_limit(config_in_use):
    assert failures(Rules.STORE, config_in_use) == []


# --- placeholders bound to the config -------------------------------------

@pytest.mark.catalogue
def test_every_store_placeholder_is_bound_and_every_binding_is_used(plans_doc, products_doc):
    store = load("localizations/store/store.json")
    used = {name for _, _, text in store_texts() for name in Template(text).placeholder_names()}
    assert used == set(store["bindings"])
    assert set(store["placeholders"]) == set(store["bindings"]), "describe every placeholder"
    ctx = BindingContext.from_documents(plans_doc, products_doc)
    for path in store["bindings"].values():
        assert isinstance(ctx.resolve(path), int)


@pytest.mark.catalogue
@pytest.mark.parametrize("locale", STORE_LOCALES)
def test_filled_listing_has_no_open_placeholder(locale):
    listing = duality_config.store_listing(locale)
    assert [p for p, v in leaves(listing) if "{" in v] == []


@pytest.mark.catalogue
def test_store_numbers_follow_the_config(plans_doc, products_doc):
    plans = plans_doc["plans"]
    changed = {**plans_doc, "plans": {**plans, "basic": {**plans["basic"], "maxDevices": 41},
                                      "premium": {**plans["premium"], "maxDevices": 42}}}
    ctx = BindingContext.from_documents(changed, products_doc)
    store = load("localizations/store/store.json")
    listing = BoundCopy(bindings=store["bindings"], locales={"en-US": locale_doc("en-US")}).filled("en-US", ctx)
    assert "Up to 41 devices on Basic, up to 42 on Premium" in listing["description"]
    assert listing["googlePlay"]["shortDescription"].endswith("Premium on 42 devices")


@pytest.mark.catalogue
def test_listing_and_release_texts_render_from_the_config(plans_doc):
    """The in-app purchase copy is keyed by config product id; its numbers are those of that product."""
    basic, premium = (plans_doc["plans"][plan]["maxDevices"] for plan in ("basic", "premium"))
    listing = duality_config.store_listing("de-DE")
    assert f"Bis zu {basic} Geräte im Basis-Tarif, bis zu {premium} im Premium-Tarif" in listing["description"]
    purchases = duality_config.store_listing("en-US")["inAppPurchases"]
    for product_id in ("bandwidth_small", "bandwidth_medium", "bandwidth_large"):
        assert purchases[product_id]["name"] == f"Package of {duality_config.product(id=product_id)['gbLimit']} GB"
    assert duality_config.store_app_name() == "Duality - VPN & Proxy"


def test_a_release_that_reuses_notes_has_the_same_texts():
    notes = duality_config.store_whats_new()
    assert notes["macos-1.1.5"] == notes["ios-1.0.10"]
    assert notes["macos-1.1.4"] == notes["ios-1.0.9"]
    assert duality_config.store_promotional_texts()["v1.0.8"] == duality_config.store_promotional_texts()["v1.0.7"]


def test_an_unknown_store_locale_is_an_error():
    with pytest.raises(duality_config.LocaleNotFound):
        duality_config.store_listing("en")


# --- numbers that must come from the config --------------------------------

def test_numbers_in_store_copy_are_placeholders_not_literals():
    offenders = []
    for path, locale, text in store_texts():
        for number in Template(text).literal_numbers():
            if not any(covers(entry, path, number) for entry in STORE_LITERAL_NUMBERS):
                offenders.append((path, locale, number))
    assert offenders == [], "literal number: bind it in localizations/store/store.json or allow it with a reason"


def test_store_literal_number_allowlist_has_no_dead_entries():
    found = {(path, number) for path, _, text in store_texts() for number in Template(text).literal_numbers()}
    for entry in STORE_LITERAL_NUMBERS:
        assert any(covers(entry, path, number) for path, number in found), f"{entry} no longer matches"


@pytest.mark.parametrize("locale", STORE_LOCALES)
def test_google_play_has_its_own_release_notes(locale):
    """The App Store `whatsNew` names iOS versions; Play gets only `googlePlay.whatsNew`."""
    listing = duality_config.store_listing(locale)
    assert listing["googlePlay"]["whatsNew"] != listing["whatsNew"]
    assert "1.0." not in listing["googlePlay"]["whatsNew"]


@pytest.mark.parametrize("locale", STORE_LOCALES)
def test_google_play_title_is_the_locale_title_not_the_app_name(locale):
    """Play titles are per locale ("Duality VPN: Fast Secure Proxy"); the app name is App Store only."""
    title = duality_config.store_listing(locale)["googlePlay"]["title"]
    assert title.startswith("Duality VPN")
    assert title != duality_config.store_app_name()


@pytest.mark.parametrize("locale", STORE_LOCALES)
def test_description_bullets_are_indented_alike(locale):
    listing = duality_config.store_listing(locale)
    for text in (listing["description"], listing["googlePlay"]["fullDescription"]):
        bullets = [line for line in text.split("\n") if "•" in line]
        assert bullets and all(line.startswith("\t•\t") for line in bullets)
