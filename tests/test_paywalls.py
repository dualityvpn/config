"""Paywalls: free trials, paywalls.json, the Paywall.* copy and its checks, the generated code and the Adapty export.

Rules every catalogue satisfies (`catalogue`) and checks of the copy alone (unmarked). Values of one
catalogue (which placements, which paywall, which trials) are not pinned here.
"""
import copy
import json
import subprocess
import sys

import jsonschema
import pytest

import duality_config
from conftest import APP_LOCALES, LOCALIZATIONS, REPO, checked, checkout_copy, documents_of, failures, load
from duality_config.strings import BindingContext, StringEntry
from duality_config.tools.generators.flutter_arb import FlutterArb
from duality_config.tools.generators.adapty_csv import AdaptyCsv, AdaptyLocalisation
from duality_config.tools.generators.adapty_tsv import AdaptyFallbackExport
from duality_config.tools.generators.dart_config import DartConfig
from duality_config.tools.generators.ios_config import SwiftConfig
from duality_config.rules import Rules, TrialsBelongToSubscriptions

# The rules of the Paywall.* copy, as the configuration holds them.
PAYWALL_RULES = LOCALIZATIONS.paywall_copy_rules()


def paywall_keys(app_strings):
    return sorted(key for key in app_strings["en"] if key.startswith("Paywall."))


def repo_copy(tmp_path):
    return checkout_copy(tmp_path, "schema", "localizations")


def edit_json(path, change):
    doc = json.loads(path.read_text(encoding="utf-8"))
    change(doc)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def placement_ids(paywalls_doc):
    """The Adapty placement ids by the placement's name in the code."""
    return {placement["name"]: placement["id"] for placement in paywalls_doc["placements"]}


# --- free trials in products.json --------------------------------------------

@pytest.mark.catalogue
@pytest.mark.parametrize("trial,error", [
    ({"appStore": None, "playStore": "P14D"},
     "basic_monthly: trial.playStore and trial.playStoreOfferId go together (playStore='P14D', "
     "playStoreOfferId=None)"),
    ({"appStore": "P14D", "playStore": None, "playStoreOfferId": "an-offer"},
     "basic_monthly: trial.playStore and trial.playStoreOfferId go together (playStore=None, "
     "playStoreOfferId='an-offer')"),
])
def test_a_play_trial_names_its_offer(products_doc, plans_doc, paywalls_doc, with_catalog, trial, error):
    broken = copy.deepcopy(products_doc)
    next(p for p in broken["products"] if p["id"] == "basic_monthly").update(trial=trial)
    assert failures(Rules.CATALOGUE, with_catalog(broken, plans_doc, paywalls_doc)) == [error]


@pytest.mark.catalogue
@pytest.mark.parametrize("product_id,trial,error", [
    ("bandwidth_small", {"appStore": "P14D", "playStore": None},
     "bandwidth_small: a consumable product has no free trial, set trial to null"),
    ("basic_monthly", {"appStore": None, "playStore": None},
     "basic_monthly: no store has a trial, set trial to null"),
])
def test_a_trial_that_cannot_be_fails_validation(products_doc, plans_doc, paywalls_doc, with_catalog, product_id,
                                                trial, error):
    broken = copy.deepcopy(products_doc)
    next(p for p in broken["products"] if p["id"] == product_id).update(trial=trial)
    assert failures(Rules.CATALOGUE, with_catalog(broken, plans_doc, paywalls_doc)) == [error]
    assert TrialsBelongToSubscriptions().check(with_catalog(products_doc, plans_doc, paywalls_doc)) == []


@pytest.mark.catalogue
def test_a_trial_must_be_an_iso_duration(products_doc):
    schema = load("schema/products.schema.json")
    broken = copy.deepcopy(products_doc)
    broken["products"][0]["trial"] = {"appStore": "7 days", "playStore": None}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(broken, schema)
    del broken["products"][0]["trial"]
    with pytest.raises(jsonschema.ValidationError, match="'trial' is a required property"):
        jsonschema.validate(broken, schema)


# --- paywalls.json -------------------------------------------------------------

@pytest.mark.catalogue
def test_paywalls_match_their_schema(paywalls_doc):
    schema = load("schema/paywalls.schema.json")
    jsonschema.Draft7Validator.check_schema(schema)
    jsonschema.validate(paywalls_doc, schema)


@pytest.mark.catalogue
def test_the_apps_name_two_placements_with_their_titles(paywalls_doc):
    """The code has `onboarding` and `trafficOut`; their Adapty ids are the catalogue's."""
    titles = {placement["name"]: placement["titleKey"] for placement in paywalls_doc["placements"]}
    assert titles == {"onboarding": "Paywall.Onboarding.Title", "trafficOut": "Paywall.TrafficOut.Title"}


@pytest.mark.catalogue
def test_the_tags_a_layout_must_contain(paywalls_doc):
    assert paywalls_doc["titleTag"] == "PW_TITLE"
    assert [t["tag"] for t in paywalls_doc["tags"]] == [
        "PW_SUBTITLE", "PW_F1", "PW_F2", "PW_F3", "PW_F4", "PW_YEARLY", "PW_MONTHLY", "PW_PER_YEAR",
        "PW_PER_MONTH", "PW_SAVE", "PW_TRIAL_YEARLY", "PW_TRIAL_MONTHLY", "PW_CTA_TRIAL", "PW_CTA",
        "PW_RENEWAL", "PW_RESTORE", "PW_TERMS", "PW_PRIVACY"]


@pytest.mark.catalogue
@pytest.mark.parametrize("locale", APP_LOCALES)
def test_every_tag_resolves_in_every_locale(paywalls_doc, app_strings, locale):
    """What the apps do: every tag of every placement has a non-empty string, never English's by fallback."""
    for placement in paywalls_doc["placements"]:
        keys = [placement["titleKey"]] + [tag["key"] for tag in paywalls_doc["tags"]]
        for key in keys:
            assert StringEntry.from_document(app_strings[locale][key]).value.strip(), (locale, key)


@pytest.mark.catalogue
def test_the_current_paywalls_and_copy_pass_validation(config_in_use):
    assert failures(Rules.PAYWALLS, config_in_use) == []


@pytest.mark.catalogue
@pytest.mark.parametrize("change,error", [
    (lambda doc: doc["placements"][0]["products"][1].update(highlighted=True),
     "placement {0}: exactly one product must be highlighted"),
    (lambda doc: doc["placements"][1]["products"].append({"product": "bandwidth_small", "highlighted": False}),
     "placement {1}: bandwidth_small is not a subscription"),
    (lambda doc: doc["tags"].append({"tag": "PW_F1", "key": "Paywall.Feature.1"}), "tag PW_F1 is listed twice"),
    (lambda doc: doc["tags"].append({"tag": "PW_F5", "key": "Paywall.Feature.5"}),
     "Paywall.Feature.5 is mapped by paywalls.json but en.json has no such string"),
    (lambda doc: doc["tags"].pop(), "Paywall.Privacy is in en.json but no tag or title of paywalls.json shows it"),
    (lambda doc: doc["tags"][9].update(product="premium_weekly"), "tag PW_SAVE: no product premium_weekly in products.json"),
])
def test_an_inconsistent_paywalls_file_fails_validation(tmp_path, paywalls_doc, change, error):
    """`{0}`, `{1}`: the ids of the first and second placement."""
    root = repo_copy(tmp_path)
    edit_json(root / "catalog/paywalls.json", change)
    assert failures(Rules.PAYWALLS, checked(root)) == [error.format(*(p["id"] for p in paywalls_doc["placements"]))]


# --- the Paywall.* copy --------------------------------------------------------

def test_the_english_copy(app_strings):
    en = {key: StringEntry.from_document(app_strings["en"][key]).value for key in paywall_keys(app_strings)}
    assert en == {
        "Paywall.Onboarding.Title": "Get Duality Premium",
        "Paywall.TrafficOut.Title": "You've used your free traffic",
        "Paywall.Subtitle": "Choose a plan. Cancel anytime.",
        "Paywall.Feature.1": "Servers around the world",
        "Paywall.Feature.2": "No traffic limit",
        "Paywall.Feature.3": "Up to %1$@ devices",
        "Paywall.Feature.4": "Smart routing by country",
        "Paywall.Plan.Yearly": "Yearly",
        "Paywall.Plan.Monthly": "Monthly",
        "Paywall.Plan.PerYear": "per year",
        "Paywall.Plan.PerMonth": "per month",
        "Paywall.Plan.Save": "Save %1$@",
        "Paywall.Trial.Line": "%1$@ free, then %2$@ %3$@",
        "Paywall.CTA.Trial": "Start free trial",
        "Paywall.CTA.Subscribe": "Subscribe",
        "Paywall.Renewal": "Renews automatically. Cancel anytime in Settings.",
        "Paywall.Restore": "Restore purchases",
        "Paywall.Terms": "Terms of Service",
        "Paywall.Privacy": "Privacy Policy",
    }


@pytest.mark.parametrize("locale", APP_LOCALES)
def test_every_paywall_string_is_in_every_locale_and_fits(app_strings, locale):
    for key in paywall_keys(app_strings):
        assert key in app_strings[locale], f"{locale} lacks {key}"
        assert len(StringEntry.from_document(app_strings[locale][key]).value) <= PAYWALL_RULES.max_length[key], (locale, key)


def test_every_locale_has_a_forbidden_list_and_every_key_a_length_limit(app_strings):
    assert sorted(PAYWALL_RULES.forbidden_claims) == APP_LOCALES
    assert sorted(PAYWALL_RULES.max_length) == paywall_keys(app_strings)


@pytest.mark.catalogue
def test_a_paywall_string_without_a_limit_or_a_locale_without_claims_fails(tmp_path):
    root = repo_copy(tmp_path)
    edit_json(root / "localizations/app/rules/paywall.json",
              lambda doc: (doc["maxLength"].pop("Paywall.Renewal"), doc["forbiddenClaims"].pop("uz")))
    assert failures(Rules.PAYWALLS, checked(root)) == [
        "Paywall.Renewal has no length limit in localizations/app/rules/paywall.json",
        "uz: no list of forbidden claims in localizations/app/rules/paywall.json"]


@pytest.mark.catalogue
def test_premium_devices_come_from_the_config(plans_doc, products_doc):
    devices = plans_doc["plans"]["premium"]["maxDevices"]
    assert duality_config.string("Paywall.Feature.3", "en") == f"Up to {devices} devices"
    assert duality_config.string("Paywall.Feature.3", "ru") == f"До {devices} устройств"
    plans = plans_doc["plans"]
    changed = {**plans_doc, "plans": {**plans, "premium": {**plans["premium"], "maxDevices": 12}}}
    ctx = BindingContext.from_documents(changed, products_doc)
    entry = StringEntry.from_document(load("localizations/app/en.json")["strings"]["Paywall.Feature.3"])
    assert entry.template.render({"premiumDevices": ctx.resolve("plans.premium.maxDevices")}) == "Up to 12 devices"


@pytest.mark.catalogue
@pytest.mark.parametrize("locale,key,text,error", [
    ("en", "Paywall.Feature.2", "Unlimited data", "en: Paywall.Feature.2 says 'unlimited': Unlimited data"),
    ("de", "Paywall.Subtitle", "VPN ohne Limit", "de: Paywall.Subtitle says 'ohne limit': VPN ohne Limit"),
    ("ru", "Paywall.Feature.1", "Безлимитный VPN", "ru: Paywall.Feature.1 says 'безлимит': Безлимитный VPN"),
    ("ja", "Paywall.Feature.3", "すべてのデバイス", "ja: Paywall.Feature.3 says 'すべてのデバイス': すべてのデバイス"),
    ("tr", "Paywall.Subtitle", "Ücretsiz VPN", "tr: Paywall.Subtitle says 'ücretsiz vpn': Ücretsiz VPN"),
    ("en", "Paywall.Feature.1", "Servers in 40 countries",
     "en: Paywall.Feature.1 holds a number; bind it to the config: Servers in 40 countries"),
    ("fr", "Paywall.CTA.Trial", "Commencer l'essai gratuit maintenant",
     "fr: Paywall.CTA.Trial is 36 characters, the limit is 24"),
])
def test_copy_that_breaks_a_rule_fails(tmp_path, locale, key, text, error):
    root = repo_copy(tmp_path)
    edit_json(root / f"localizations/app/{locale}.json", lambda doc: doc["strings"].update({key: text}))
    assert failures(Rules.PAYWALLS, checked(root)) == [error]


@pytest.mark.catalogue
def test_a_paywall_string_missing_in_a_locale_fails(tmp_path):
    """No locale takes a string from English, a Paywall.* string least of all."""
    root = repo_copy(tmp_path)
    edit_json(root / "localizations/app/uz.json", lambda doc: doc["strings"].pop("Paywall.Renewal"))
    assert failures(Rules.PAYWALLS, checked(root)) == [
        "uz: Paywall.Renewal is missing (Paywall.* strings are never taken from English)"]


# --- generated code ------------------------------------------------------------

@pytest.mark.catalogue
def test_swift_has_the_placements_and_tags(documents, paywalls_doc):
    swift = SwiftConfig(documents).render()
    ids = placement_ids(paywalls_doc)
    assert '        public static let titleTag = "PW_TITLE"\n' in swift
    for tag in paywalls_doc["tags"]:
        assert f'            "{tag["tag"]}": "{tag["key"]}",\n' in swift
    assert '            "PW_TRIAL_MONTHLY": .premiumMonthly,\n' in swift
    assert f'            case onboarding = "{ids["onboarding"]}"\n' in swift
    assert f'            case trafficOut = "{ids["trafficOut"]}"\n' in swift
    assert '                case .trafficOut: return "Paywall.TrafficOut.Title"\n' in swift
    assert '                case .onboarding: return [.premiumYearly, .premiumMonthly]\n' in swift
    assert '                case .onboarding: return .premiumYearly\n' in swift


@pytest.mark.catalogue
def test_dart_has_the_placements_and_tags(documents, paywalls_doc):
    dart = DartConfig(documents).render()
    to_arb = FlutterArb.arb_key
    traffic_out = next(p for p in paywalls_doc["placements"] if p["name"] == "trafficOut")
    paywall_id = traffic_out["adaptyPaywallId"]
    assert "  static const String titleTag = 'PW_TITLE';\n" in dart
    for tag in paywalls_doc["tags"]:
        assert f"    '{tag['tag']}': '{to_arb(tag['key'])}',\n" in dart
    assert (f"  trafficOut(\n    id: '{traffic_out['id']}',\n    titleKey: 'paywallTrafficOutTitle',\n"
            f"    adaptyPaywallId: {'null' if paywall_id is None else repr(paywall_id)},\n"
            "    products: [ConfigProduct.premiumYearly, ConfigProduct.premiumMonthly],\n"
            "    highlightedProduct: ConfigProduct.premiumYearly,\n  );\n") in dart


@pytest.mark.catalogue
def test_dart_tags_are_the_arb_keys_the_app_gets(generated, paywalls_doc):
    arb = json.loads((generated / "flutter" / "intl_en.arb").read_text(encoding="utf-8"))
    dart = (generated / "flutter" / "product_config.dart").read_text(encoding="utf-8")
    tag_map = dart.split("static const Map<String, String> tags = {")[1].split("};")[0]
    arb_keys = [line.split(": ")[1].strip("',") for line in tag_map.strip().splitlines()]
    assert len(arb_keys) == len(paywalls_doc["tags"])
    assert all(key in arb for key in arb_keys)


@pytest.mark.catalogue
@pytest.mark.parametrize("generator", [SwiftConfig, DartConfig])
def test_a_new_placement_reaches_the_code_and_a_bad_one_is_rejected(products_doc, plans_doc, paywalls_doc, generator):
    def generate(products, plans, paywalls):
        return generator(documents_of(products, plans, paywalls)).render()
    added = copy.deepcopy(paywalls_doc)
    added["placements"].append({**added["placements"][0], "id": "paywall_qa", "name": "qa",
                                "adaptyPaywallId": "pw_123"})
    out = generate(products_doc, plans_doc, added)
    assert "paywall_qa" in out and "pw_123" in out
    added["placements"][-1]["name"] = "onboarding"
    with pytest.raises(ValueError, match="duplicate placement name: onboarding"):
        generate(products_doc, plans_doc, added)
    no_highlight = copy.deepcopy(paywalls_doc)
    no_highlight["placements"][0]["products"][0]["highlighted"] = False
    with pytest.raises(ValueError, match="exactly one product must be highlighted"):
        generate(products_doc, plans_doc, no_highlight)


# --- the Adapty export ---------------------------------------------------------

@pytest.mark.catalogue
def test_adapty_export_is_the_english_fallback_of_every_tag(documents, paywalls_doc, plans_doc):
    export = AdaptyFallbackExport(documents.paywalls)
    table = export.rows()
    ids = placement_ids(paywalls_doc)
    tags_per_placement = 1 + len(paywalls_doc["tags"])
    assert len(table) == tags_per_placement * len(paywalls_doc["placements"])
    by_cell = {(tag, screen): text for tag, screen, text in table}
    assert by_cell[("PW_TITLE", ids["onboarding"])] == "Get Duality Premium"
    assert by_cell[("PW_TITLE", ids["trafficOut"])] == "You've used your free traffic"
    assert by_cell[("PW_F3", ids["trafficOut"])] == f"Up to {plans_doc['plans']['premium']['maxDevices']} devices"
    # Filled from the store at runtime: an empty fallback, not a raw placeholder.
    assert by_cell[("PW_TRIAL_YEARLY", ids["trafficOut"])] == "" == by_cell[("PW_SAVE", ids["trafficOut"])]
    assert all("%" not in text and "{" not in text for text in by_cell.values())

    tsv = export.tsv()
    lines = tsv.split("\n")
    assert lines[0] == "id\tScreen\ten"
    assert lines[1] == f"PW_TITLE\t{paywalls_doc['placements'][0]['id']}\tGet Duality Premium"
    assert all(line.count("\t") == 2 for line in lines if line)
    assert tsv.endswith("\n")


# An English export of a layout built with tags, in the shape the legacy Builder writes; its element and
# product ids are invented (the operator's own export is kept with the operator's catalogue).
ADAPTY_TEMPLATE = REPO / "tests" / "fixtures" / "adapty_paywall.en.csv"


@pytest.mark.catalogue
def test_adapty_localize_writes_every_locale_from_the_english_export(documents, paywalls_doc):
    """The layout's export, localised for the onboarding placement of the catalogue in use."""
    localisation = AdaptyLocalisation(documents.paywalls, documents.products,
                                      placement_ids(paywalls_doc)["onboarding"])
    rows = AdaptyCsv.read(ADAPTY_TEMPLATE.read_text(encoding="utf-8"))
    by_id = {row.id: row for row in rows}

    for locale in APP_LOCALES:
        filled = localisation.localize(rows, locale)
        assert [row.id for row in filled] == [row.id for row in rows]
        assert AdaptyCsv.read(AdaptyCsv.write(filled)) == filled
        values = {row.id: row.value for row in filled}
        # Prices, links and the saving tag are copied; no paywall tag is left.
        for row_id, row in by_id.items():
            if row.value.strip() in ("</PRICE/>", "</PW_SAVE/>") or row_id.endswith("-url-string"):
                assert values[row_id] == row.value
        assert not any(v.startswith("</PW_") and v != "</PW_SAVE/>" for v in values.values())

    ru = {row.name: row.value for row in localisation.localize(rows, "ru")}
    assert ru["Header"] == ru["Header fallback"] == "Оформите Duality Premium"
    assert ru["Products P1 free trial text 2"] == "</OFFER_NUMBER_OF_PERIOD/> бесплатно, затем </PRICE/> в год"
    assert ru["Products P1 badge fallback"] == "Экономия 25%"
    assert ru["Restore text"] == "Восстановить покупки"
    en = {row.name: row.value for row in localisation.localize(rows, "en")}
    assert en["Products P2 default text 4"] == "per month"

    with pytest.raises(ValueError, match="unknown placement"):
        AdaptyLocalisation(documents.paywalls, documents.products, "nope")
    with pytest.raises(ValueError, match="not an Adapty localisation file"):
        AdaptyCsv.read("key,en\nx,y\n")


@pytest.mark.catalogue
def test_the_adapty_command_writes_every_locale_from_the_template_it_is_given(paywalls_doc, tmp_path):
    placement = placement_ids(paywalls_doc)["onboarding"]
    command = [sys.executable, "-m", "duality_config.tools.generators.adapty_csv", "--placement", placement]

    without = subprocess.run(command, capture_output=True, text=True, cwd=REPO)
    assert without.returncode == 2 and "--template" in without.stderr

    run = subprocess.run([*command, "--template", str(ADAPTY_TEMPLATE), "--output-dir", str(tmp_path / "out")],
                         capture_output=True, text=True, cwd=REPO)
    assert run.returncode == 0, run.stdout + run.stderr
    assert sorted(p.stem for p in (tmp_path / "out").glob("*.csv")) == APP_LOCALES
