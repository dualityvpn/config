"""Product catalogue invariants: complete store ids, and ids that identify one product.

Rules every catalogue satisfies; no value of one catalogue is pinned here.
"""
import json
import re
from collections import Counter

import pytest

from conftest import load
from duality_config.catalog import Store
from duality_config.rules import (
    ExternalPricesNameAMethod, ManualGrantsAreUnambiguous, PartnerCodePackageIsSold, PaymentMethodStoresAreCustom,
    ReferralPremiumHasATrial,
    PlanDataMatchesProducts, PlanProductsExist, StripePriceIdsAreUnique, TelegramStarsAreMonthly,
)

pytestmark = pytest.mark.catalogue

STORES = ("appStore", "playStore", "customStore")


def test_there_are_products(products):
    assert products


def test_config_ids_are_unique(products):
    assert [k for k, n in Counter(p["id"] for p in products).items() if n > 1] == []


def test_every_product_has_every_store_id(products):
    for p in products:
        stores = p["stores"]
        for store in STORES:
            assert isinstance(stores.get(store), str) and stores[store], f"{p['id']}: no {store} id"
        stripe = stores.get("stripe") or {}
        assert re.fullmatch(r"prod_\w+", stripe.get("productId", "")), p["id"]
        assert re.fullmatch(r"price_\w+", stripe.get("priceId", "")), p["id"]
        for old in stripe.get("supersededPriceIds", []):
            assert re.fullmatch(r"price_\w+", old), p["id"]


@pytest.mark.parametrize("store", STORES)
def test_a_store_product_id_belongs_to_exactly_one_product(products, store):
    counts = Counter(p["stores"][store] for p in products)
    assert [k for k, n in counts.items() if n > 1] == []


def test_a_stripe_product_id_belongs_to_exactly_one_product(products):
    counts = Counter(p["stores"]["stripe"]["productId"] for p in products)
    assert [k for k, n in counts.items() if n > 1] == []


def test_a_stripe_price_id_belongs_to_exactly_one_product(products):
    owners = {}
    for p in products:
        stripe = p["stores"]["stripe"]
        ids = [stripe["priceId"], *stripe.get("supersededPriceIds", [])]
        assert len(ids) == len(set(ids)), f"{p['id']}: a price id is listed twice"
        for price_id in ids:
            assert price_id not in owners, f"{price_id}: {owners.get(price_id)} and {p['id']}"
            owners[price_id] = p["id"]


def test_the_validator_rejects_a_price_id_shared_by_two_products(products_doc, plans_doc, paywalls_doc, with_catalog):
    import copy
    broken = copy.deepcopy(products_doc)
    broken["products"][1]["stores"]["stripe"]["supersededPriceIds"] = [broken["products"][0]["stores"]["stripe"]["priceId"]]
    [violation] = StripePriceIdsAreUnique().check(with_catalog(broken, plans_doc, paywalls_doc))
    assert "belongs to both" in violation.message and violation.subject == broken["products"][1]["id"]
    assert StripePriceIdsAreUnique().check(with_catalog(products_doc, plans_doc, paywalls_doc)) == []


def test_the_validator_rejects_a_current_price_id_listed_as_superseded(products_doc, plans_doc, paywalls_doc,
                                                                       with_catalog):
    import copy
    broken = copy.deepcopy(products_doc)
    stripe = broken["products"][0]["stores"]["stripe"]
    stripe["supersededPriceIds"] = [*stripe.get("supersededPriceIds", []), stripe["priceId"]]
    assert [v.message for v in StripePriceIdsAreUnique().check(with_catalog(broken, plans_doc, paywalls_doc))] == [
        f"{broken['products'][0]['id']}: current Stripe priceId {stripe['priceId']} is also listed in "
        f"supersededPriceIds"]


def test_prices_are_positive_usd_amounts_in_whole_cents(products):
    for p in products:
        assert p["priceUSD"] > 0
        assert abs(p["priceUSD"] * 100 - round(p["priceUSD"] * 100)) < 1e-6


def test_subscriptions_have_a_period_and_data_packs_a_size(products):
    for p in products:
        if p["productType"] == "subscription":
            assert p["periodMonths"] in (1, 12), p["id"]
        else:
            assert p["periodMonths"] == 0 and isinstance(p["gbLimit"], int), p["id"]


def test_plans_reference_existing_products_with_the_same_data(products, plans_doc):
    by_store_id = {p["stores"]["appStore"]: p for p in products}
    plans = plans_doc["plans"]
    referenced = []
    for tier in ("basic", "premium"):
        for sub in plans[tier]["subscriptions"]:
            product = by_store_id[sub["productId"]]
            assert product["accessLevel"] == tier
            assert product["periodMonths"] == {"monthly": 1, "yearly": 12}[sub["period"]]
            referenced.append(sub["productId"])
    for pack in plans["oneTime"]["packages"]:
        assert by_store_id[pack["productId"]]["gbLimit"] == pack["gb"]
        referenced.append(pack["productId"])
    assert sorted(referenced) == sorted(by_store_id), "every product appears in plans.json once"


# What Telegram pays out for one Star, in USD (approximate; the reason the prices are what they are).
USD_PER_STAR = 0.013


def test_a_telegram_stars_price_pays_out_about_the_usd_price(products):
    for p in products:
        stars = p["stores"].get("telegramStars")
        if stars:
            assert isinstance(stars["priceStars"], int) and stars["priceStars"] > 0
            assert abs(stars["priceStars"] * USD_PER_STAR - p["priceUSD"]) < 0.10, p["id"]


def test_the_validator_rejects_a_telegram_stars_price_on_a_data_pack(products_doc, plans_doc, paywalls_doc,
                                                                      with_catalog):
    import copy
    broken = copy.deepcopy(products_doc)
    pack = next(p for p in broken["products"] if p["productType"] == "consumable")
    pack["stores"]["telegramStars"] = {"priceStars": 100}
    [violation] = TelegramStarsAreMonthly().check(with_catalog(broken, plans_doc, paywalls_doc))
    assert pack["id"] in violation.message
    assert TelegramStarsAreMonthly().check(with_catalog(products_doc, plans_doc, paywalls_doc)) == []


def test_validation_refuses_a_telegram_stars_price_on_a_yearly_subscription(products_doc, plans_doc, paywalls_doc,
                                                                            with_catalog):
    import copy
    broken = copy.deepcopy(products_doc)
    yearly = next(p for p in broken["products"] if p["productType"] == "subscription" and p["periodMonths"] == 12)
    yearly["stores"]["telegramStars"] = {"priceStars": 1850}
    [violation] = TelegramStarsAreMonthly().check(with_catalog(broken, plans_doc, paywalls_doc))
    assert yearly["id"] in violation.message and "30 days" in violation.message


def test_the_validator_rejects_an_external_price_of_a_method_the_catalogue_does_not_have(
        products_doc, plans_doc, paywalls_doc, with_catalog):
    import copy
    broken = copy.deepcopy(products_doc)
    product = broken["products"][0]
    product["stores"].setdefault("external", {})["no_such_method"] = {"price": 100, "currency": "EUR"}
    [violation] = ExternalPricesNameAMethod().check(with_catalog(broken, plans_doc, paywalls_doc))
    assert product["id"] in violation.message and "no_such_method" in violation.message
    assert ExternalPricesNameAMethod().check(with_catalog(products_doc, plans_doc, paywalls_doc)) == []


def test_the_validator_rejects_a_payment_method_listed_twice(products_doc, plans_doc, paywalls_doc, with_catalog):
    import copy
    broken = copy.deepcopy(plans_doc)
    method = {"id": "a_method", "adaptyStore": "a_store", "labels": {"en": "A method"}}
    broken["paymentMethods"] = [*broken.get("paymentMethods", []), method, method]
    [violation] = ExternalPricesNameAMethod().check(with_catalog(products_doc, broken, paywalls_doc))
    assert "a_method" in violation.message


@pytest.mark.parametrize("store", [store.value for store in Store])
def test_the_validator_rejects_a_payment_method_in_the_store_of_other_purchases(
        products_doc, plans_doc, paywalls_doc, with_catalog, store):
    import copy
    broken = copy.deepcopy(plans_doc)
    broken["paymentMethods"] = [{"id": "a_method", "adaptyStore": store, "labels": {"en": "A method"}}]
    [violation] = PaymentMethodStoresAreCustom().check(with_catalog(products_doc, broken, paywalls_doc))
    assert "a_method" in violation.message and store in violation.message
    assert PaymentMethodStoresAreCustom().check(with_catalog(products_doc, plans_doc, paywalls_doc)) == []


def test_schema_requires_the_custom_store_of_a_payment_method(plans_doc):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    doc["paymentMethods"] = [{"id": "a_method", "labels": {"en": "A method"}}]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("price", [{"price": 0, "currency": "EUR"}, {"price": 10, "currency": "eur"},
                                   {"price": 10}])
def test_schema_rejects_an_external_price_without_a_positive_amount_and_currency_code(products_doc, price):
    import copy
    import jsonschema
    doc = copy.deepcopy(products_doc)
    doc["products"][0]["stores"]["external"] = {"a_method": price}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/products.schema.json"))


def test_schema_rejects_a_payment_method_without_an_english_label(plans_doc):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    doc["paymentMethods"] = [{"id": "a_method", "adaptyStore": "a_store", "labels": {"ru": "Способ"}}]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


def test_schema_rejects_a_telegram_stars_price_that_is_not_a_whole_number_of_stars(products_doc):
    import copy
    import jsonschema
    doc = copy.deepcopy(products_doc)
    doc["products"][0]["stores"]["telegramStars"] = {"priceStars": 459.5}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/products.schema.json"))


def test_a_stripe_test_mode_id_belongs_to_exactly_one_product_and_is_not_a_live_id(products):
    live = {i for p in products for i in (p["stores"]["stripe"]["productId"], p["stores"]["stripe"]["priceId"],
                                          *p["stores"]["stripe"].get("supersededPriceIds", []))}
    test_mode = [i for p in products if "testMode" in p["stores"]["stripe"]
                 for i in p["stores"]["stripe"]["testMode"].values()]
    assert len(test_mode) == len(set(test_mode))
    assert not live & set(test_mode)


def test_an_adapty_manual_grant_id_belongs_to_one_product_and_a_level_has_one_grant(config_in_use):
    assert ManualGrantsAreUnambiguous().check(config_in_use) == []


@pytest.mark.parametrize("break_it,error", [
    (lambda grant, other: other["stores"].update(adapty=grant["stores"]["adapty"]), "is already an id of"),
    (lambda grant, other: grant["stores"].update(adapty=other["stores"]["appStore"]), "is already an id of"),
    (lambda grant, other: other.update(accessLevel=grant["accessLevel"], stores={
        **other["stores"], "adapty": "another_grant"}), "already has the manual grant of"),
])
def test_the_validator_rejects_a_manual_grant_that_is_ambiguous(products_doc, plans_doc, paywalls_doc, with_catalog,
                                                               break_it, error):
    import copy
    broken = copy.deepcopy(products_doc)
    grant = next((p for p in broken["products"] if "adapty" in p["stores"]), broken["products"][0])
    grant["stores"].setdefault("adapty", "a_manual_grant")
    other = next(p for p in broken["products"] if p is not grant and "adapty" not in p["stores"])
    break_it(grant, other)
    violations = ManualGrantsAreUnambiguous().check(with_catalog(broken, plans_doc, paywalls_doc))
    assert error in violations[0].message


def test_the_plans_and_the_products_agree(config_in_use):
    assert PlanProductsExist().check(config_in_use) == []
    assert PlanDataMatchesProducts().check(config_in_use) == []
    assert PartnerCodePackageIsSold().check(config_in_use) == []
    assert ReferralPremiumHasATrial().check(config_in_use) == []


def test_a_referral_premium_without_a_follower_premium_trial_fails(products_doc, plans_doc, paywalls_doc,
                                                                    with_catalog):
    import copy
    plans = copy.deepcopy(plans_doc)
    plans["partners"].pop("followerPremiumTrial")
    [violation] = ReferralPremiumHasATrial().check(with_catalog(products_doc, plans, paywalls_doc))
    assert violation.subject == "referral.referredPremiumDays"
    for key in ("referredPremiumDays", "referrerPremiumDays", "referrerRewardsPerYear"):
        plans["referral"].pop(key)
    assert ReferralPremiumHasATrial().check(with_catalog(products_doc, plans, paywalls_doc)) == []


@pytest.mark.parametrize("change", [
    lambda block: [block.pop(key) for key in ("referredPremiumDays", "referrerPremiumDays", "referrerRewardsPerYear",
                                              "referredJoinedFrom")],
    lambda block: block.update(referrerRewardsPerYear=1),
    lambda block: block.pop("referredJoinedFrom"),
    lambda block: block.update(referredJoinedFrom=None),
    lambda block: block.update(referredJoinedFrom="2027-01-01"),
])
def test_schema_accepts_a_referral_premium_left_out_or_whole(plans_doc, change):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    change(doc["referral"])
    jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("change", [
    lambda block: block.pop("referrerPremiumDays"),
    lambda block: block.pop("referrerRewardsPerYear"),
    lambda block: block.update(referredPremiumDays=0),
    lambda block: block.update(referrerPremiumDays=30.5),
    lambda block: block.update(referrerRewardsPerYear=0),
    lambda block: block.update(referredJoinedFrom="2027-01-01T00:00:00+03:00"),
    lambda block: block.update(referredJoinedFrom="2027-13-01"),
    lambda block: block.update(referredJoinedFrom="01.01.2027"),
    lambda block: block.update(referredJoinedFrom=20270101),
    lambda block: [block.pop(key) for key in ("referredPremiumDays", "referrerPremiumDays", "referrerRewardsPerYear")],
])
def test_schema_rejects_a_referral_premium_that_is_not_whole(plans_doc, change):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    change(doc["referral"])
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("package", ["NOPE", "RECURRENT_LARGE"])
def test_a_partner_code_package_no_one_time_product_gives_fails(products_doc, plans_doc, paywalls_doc, with_catalog,
                                                                package):
    import copy
    plans = copy.deepcopy(plans_doc)
    plans["partners"]["codeBonusPackage"] = package
    [violation] = PartnerCodePackageIsSold().check(with_catalog(products_doc, plans, paywalls_doc))
    assert violation.subject == "partners.codeBonusPackage" and package in violation.message


@pytest.mark.parametrize("break_it,error", [
    (lambda products, plans: plans["plans"]["basic"]["subscriptions"][0].update(productId="nope"),
     "Plan 'basic' references non-existent product: nope"),
    (lambda products, plans: plans["plans"]["oneTime"]["packages"][0].update(productId="nope"),
     "One-time package references non-existent product: nope"),
])
def test_a_plan_selling_an_unknown_product_fails(products_doc, plans_doc, paywalls_doc, with_catalog, break_it, error):
    import copy
    products, plans = copy.deepcopy(products_doc), copy.deepcopy(plans_doc)
    break_it(products, plans)
    assert [v.message for v in PlanProductsExist().check(with_catalog(products, plans, paywalls_doc))] == [error]


def test_a_plan_giving_other_data_than_its_product_fails(products_doc, plans_doc, paywalls_doc, with_catalog):
    import copy
    products, plans = copy.deepcopy(products_doc), copy.deepcopy(plans_doc)
    subscription = plans["plans"]["basic"]["subscriptions"][0]
    product = next(p for p in products["products"] if p["stores"]["appStore"] == subscription["productId"])
    product.update(unlimited=False, gbLimit=100)
    pack = plans["plans"]["oneTime"]["packages"][0]
    pack["gb"] += 1
    pack_product = next(p for p in products["products"] if p["stores"]["appStore"] == pack["productId"])
    unlimited = [v.message for v in PlanDataMatchesProducts().check(with_catalog(products, plans, paywalls_doc))]
    subscription.update(unlimited=False, gbPerMonth=50)
    limited = [v.message for v in PlanDataMatchesProducts().check(with_catalog(products, plans, paywalls_doc))]
    pack_error = (f"GB limit mismatch for {pack['productId']}: products.json has {pack_product['gbLimit']}, "
                  f"plans.json has {pack['gb']}")
    assert set(unlimited) == {f"Unlimited flag mismatch for {subscription['productId']}: products.json "
                              f"unlimited=False, plans.json unlimited=True", pack_error}
    assert set(limited) == {f"GB limit mismatch for {subscription['productId']}: products.json has 100, "
                            f"plans.json has 50", pack_error}


def test_schema_rejects_an_unknown_field_of_the_stripe_test_mode_copy(products):
    jsonschema = pytest.importorskip("jsonschema")
    product = json.loads(json.dumps(products[0]))
    product["stores"]["stripe"]["testMode"] = {"productId": "prod_test", "priceId": "price_test", "secret": "x"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"products": [product]}, load("schema/products.schema.json"))


@pytest.mark.parametrize("change", [
    lambda block: block.pop("followerDiscount"),
    lambda block: block["followerDiscount"].update(stripeCouponId=None, appStoreOfferId=None, playOfferId=None,
                                                   telegramStars=False),
])
def test_schema_accepts_a_follower_discount_left_out_or_on_no_rail(plans_doc, change):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    change(doc["partners"])
    jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("change", [
    lambda discount: discount.update(percent=0),
    lambda discount: discount.update(percent=100),
    lambda discount: discount.update(percent=50.5),
    lambda discount: discount.pop("playOfferId"),
    lambda discount: discount.update(stripeCouponId=""),
    lambda discount: discount.update(telegramStars=None),
    lambda discount: discount.update(months=1),
])
def test_schema_rejects_a_follower_discount_that_is_not_whole(plans_doc, change):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    change(doc["partners"]["followerDiscount"])
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("change", [
    lambda block: block.pop("followerPremiumTrial"),
    lambda block: block["followerPremiumTrial"].update(reportedPrice=0.01),
])
def test_schema_accepts_a_follower_premium_trial_left_out_or_at_a_nominal_price(plans_doc, change):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    change(doc["partners"])
    jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("change", [
    lambda trial: trial.update(days=0),
    lambda trial: trial.update(days=30.5),
    lambda trial: trial.update(productId=""),
    lambda trial: trial.update(reportedPrice=-1),
    lambda trial: trial.update(reportedCurrency="usd"),
    lambda trial: trial.pop("reportedPrice"),
    lambda trial: trial.update(months=1),
])
def test_schema_rejects_a_follower_premium_trial_that_is_not_whole(plans_doc, change):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    change(doc["partners"]["followerPremiumTrial"])
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


def test_schema_accepts_a_catalogue_without_a_terms_version(plans_doc):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    doc["partners"].pop("termsVersion")
    jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.parametrize("version", ["", "1", "v1.0", "1.0.0", 1.0])
def test_schema_rejects_a_terms_version_that_is_not_major_minor(plans_doc, version):
    import copy
    import jsonschema
    doc = copy.deepcopy(plans_doc)
    doc["partners"]["termsVersion"] = version
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/plans.schema.json"))
