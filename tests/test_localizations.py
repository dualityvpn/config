"""Locale parity, placeholder parity, and numbers that must come from the config."""
import json
import re

import pytest

from conftest import APP_LOCALES, checked, checkout_copy, failures, load
from duality_config.rules import Rules
from duality_config.strings import BindingContext, BindingError, StringEntry, Template

OTHER_LOCALES = [l for l in APP_LOCALES if l != "en"]
ICU_BLOCK_ARGUMENT = re.compile(r"\{\s*([A-Za-z_]\w*)\s*,\s*(?:plural|select|selectordinal)\b")

# App strings allowed to contain a literal number, with the reason. A digit in
# any other string fails: either the config holds that number (bind it in
# localizations/app/bindings/config.json) or it is added here with a reason.
LITERAL_NUMBERS = {
    "FieldsErrors.Password.TooLowPrivacy": "minimum password length, an app rule, not in the config",
    "Subscriptions.Basic.description3": "'1 server' describes the tier, no config field",
    # Japanese writes "one more" / "at least one" with a digit.
    "CustomRouting.addAnotherButton.title": "ja: 'one more'",
}


def template(entry) -> Template:
    return StringEntry.from_document(entry).template


def placeholders(entry):
    """What a translation must preserve: named slots and ICU block arguments."""
    return sorted(template(entry).placeholder_names()), sorted(ICU_BLOCK_ARGUMENT.findall(template(entry).text))


def metadata(entry):
    if isinstance(entry, str):
        return None
    return {k: entry.get(k) for k in ("parameters", "icuPlaceholders")}


def test_english_has_the_expected_number_of_keys(app_strings):
    assert len(app_strings["en"]) == 327


@pytest.mark.parametrize("locale", OTHER_LOCALES)
def test_locale_has_exactly_the_english_key_set(app_strings, locale):
    """One dictionary: every locale has every key, nothing is taken from another language."""
    en, other = set(app_strings["en"]), set(app_strings[locale])
    assert sorted(en - other) == [], f"{locale} is missing keys"
    assert sorted(other - en) == [], f"{locale} has keys English does not"


def test_no_locale_names_a_fallback(app_strings):
    assert [l for l in APP_LOCALES if "fallback" in load(f"localizations/app/{l}.json")["metadata"]] == []


@pytest.mark.catalogue
def test_the_locales_have_the_reference_keys(config_in_use):
    """Every locale has English's keys and no key names a platform: nothing to report, nothing accepted."""
    assert Rules.run(Rules.LOCALES, config_in_use) == []


@pytest.mark.catalogue
def test_a_complete_locale_missing_a_key_or_holding_an_extra_one_fails(tmp_path):
    root = checkout_copy(tmp_path, "schema", "localizations")
    path = root / "localizations/app/de.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["strings"].pop("Common.Cancel")
    doc["strings"]["Only.In.German"] = "x"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert failures(Rules.LOCALES, checked(root)) == ["de: Missing 1 keys", "de: Has 1 extra keys"]


@pytest.mark.catalogue
def test_a_key_that_names_a_platform_fails(tmp_path):
    """Both apps read one dictionary: a string only one app shows still has a feature's name."""
    root = checkout_copy(tmp_path, "schema", "localizations")
    for path in (root / "localizations/app").glob("*.json"):
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["strings"]["Flutter.Routing.EmptyList"] = "x"
        doc["strings"]["ios.Only"] = "y"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert failures(Rules.LOCALES, checked(root)) == [
        "Flutter.Routing.EmptyList names a platform; give it the name of its feature",
        "ios.Only names a platform; give it the name of its feature"]


@pytest.mark.parametrize("locale", OTHER_LOCALES)
def test_locale_has_the_same_placeholders_as_english(app_strings, locale):
    differing = {
        key: (placeholders(app_strings["en"][key]), placeholders(app_strings[locale][key]))
        for key in app_strings[locale]
        if placeholders(app_strings["en"][key]) != placeholders(app_strings[locale][key])
    }
    assert differing == {}


@pytest.mark.parametrize("locale", OTHER_LOCALES)
def test_locale_declares_the_same_parameters_as_english(app_strings, locale):
    differing = [key for key in app_strings[locale]
                 if metadata(app_strings["en"][key]) != metadata(app_strings[locale][key])]
    assert differing == []


@pytest.mark.parametrize("locale", APP_LOCALES)
def test_no_string_is_empty(app_strings, locale):
    assert [k for k, v in app_strings[locale].items() if not template(v).text.strip()] == []


@pytest.mark.parametrize("locale", APP_LOCALES)
def test_numbers_in_app_strings_are_placeholders_not_literals(app_strings, locale):
    offenders = {}
    for key, entry in app_strings[locale].items():
        if template(entry).has_literal_digit() and key not in LITERAL_NUMBERS:
            offenders[key] = template(entry).text
    assert offenders == {}, "literal number: bind it to the config or allow it with a reason"


def test_literal_number_allowlist_has_no_dead_entries(app_strings):
    for key in LITERAL_NUMBERS:
        assert any(template(app_strings[l][key]).has_literal_digit()
                   for l in APP_LOCALES if key in app_strings[l]), f"{key} no longer holds a literal number"


# --- config bindings of the app strings -----------------------------------

def bindings():
    return load("localizations/app/bindings/config.json")["bindings"]


def test_the_config_held_numbers_are_bound():
    assert bindings() == {
        "Routing.Custom_Routing.Tailor_VPN.Gift.title": {"amount": "plans.free.welcomeGb"},
        "Referral.Free.GB": {"amount": "referral.rewardGb"},
        "Paywall.Feature.3": {"premiumDevices": "plans.premium.maxDevices"},
    }


@pytest.mark.catalogue
@pytest.mark.parametrize("locale", APP_LOCALES)
def test_every_binding_names_a_real_placeholder_and_a_real_config_value(app_strings, locale, plans_doc, products_doc):
    ctx = BindingContext.from_documents(plans_doc, products_doc)
    for key, bound in bindings().items():
        assert key in app_strings[locale], key
        names = template(app_strings[locale][key]).placeholder_names()
        for name, path in bound.items():
            assert name in names, f"{key} ({locale}) has no placeholder {name}"
            assert isinstance(ctx.resolve(path), int)


@pytest.mark.catalogue
@pytest.mark.parametrize("locale", APP_LOCALES)
def test_bound_strings_follow_the_config_value(app_strings, locale, plans_doc, products_doc):
    """Change the config number and the rendered string changes with it."""
    changed = {**plans_doc, "referral": {**plans_doc["referral"], "rewardGb": 987}}
    ctx = BindingContext.from_documents(changed, products_doc)
    key = "Referral.Free.GB"
    rendered = template(app_strings[locale][key]).render(ctx.values(bindings()[key]))
    assert "987" in rendered and str(plans_doc["referral"]["rewardGb"]) not in rendered


@pytest.mark.catalogue
def test_a_binding_to_a_missing_config_path_is_an_error(plans_doc, products_doc):
    ctx = BindingContext.from_documents(plans_doc, products_doc)
    for path in ("plans.basic.maxDevicez", "products.nope.gbLimit", "plans.basic", "products.basic_yearly.gbLimit"):
        with pytest.raises(BindingError):
            ctx.resolve(path)
    assert ctx.resolve("products.bandwidth_small.gbLimit") == products_doc["products"][
        [p["id"] for p in products_doc["products"]].index("bandwidth_small")]["gbLimit"]
