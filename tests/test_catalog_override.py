"""A service with its own products reads them from the directory named by DUALITY_CONFIG_CATALOG.

`examples/minimal` is the catalogue read without the variable: invented values in the full shape (the
config ids, plan keys, placement names and tags code relies on, with invented store ids, prices and
numbers). Both packages must read a named directory the same way.
"""
import json
import os
import shutil
import subprocess
import sys

from pathlib import Path

import pytest

import duality_config
from conftest import REPO, load

EXAMPLE = Path(duality_config.example_catalog_path())

NODE_DUMP = """
import { products, plans, referral, paywalls, priceUsd, product } from './js/index.mjs';
const [id, storeId, supersededPriceId] = JSON.parse(process.argv[1]);
console.log(JSON.stringify({
  ids: products().map((p) => p.id),
  plans: plans(),
  referral: referral(),
  paywalls: paywalls(),
  price: priceUsd(storeId),
  bySupersededPrice: product({ stripePriceId: supersededPriceId }).id,
}));
"""


def example(name):
    return json.loads((EXAMPLE / name).read_text(encoding="utf-8"))


@pytest.fixture
def own_catalog(monkeypatch):
    """The Python package reading `examples/minimal`; what was read is dropped before and after."""
    monkeypatch.setenv(duality_config.CATALOG_ENV, str(EXAMPLE))
    duality_config._forget_catalog()
    yield
    monkeypatch.delenv(duality_config.CATALOG_ENV)
    duality_config._forget_catalog()


@pytest.fixture(scope="module")
def superseded():
    """(config id, App Store id, superseded Stripe price id) of the example's product with a replaced price."""
    product = next(p for p in example("products.json")["products"] if p["stores"]["stripe"]["supersededPriceIds"])
    return product["id"], product["stores"]["appStore"], product["stores"]["stripe"]["supersededPriceIds"][0]


def test_the_example_is_a_whole_catalogue():
    assert sorted(p.name for p in EXAMPLE.iterdir()) == sorted(duality_config.CATALOG_FILES)


@pytest.mark.parametrize("name", duality_config.CATALOG_FILES)
def test_the_example_matches_the_schema(name):
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(example(name), load(f"schema/{name.removesuffix('.json')}.schema.json"))


def test_the_example_has_each_optional_block():
    """A Stripe test-mode copy, a superseded price, a Stars price, a manual grant for each paid level, an App
    Store trial, a Play-only trial and one-time packages: each code path, and each product a consumer's tests
    select by what it is, exists in the example."""
    products = example("products.json")["products"]
    stores = [p["stores"] for p in products]
    assert sum("testMode" in s["stripe"] for s in stores) == 1
    assert sum(len(s["stripe"]["supersededPriceIds"]) for s in stores) == 1
    assert [p["id"] for p in products if "telegramStars" in p["stores"]] == ["basic_monthly"]
    assert sorted(p["accessLevel"] for p in products if "adapty" in p["stores"]) == ["basic", "premium"]
    assert any(p["trial"] and p["trial"]["appStore"] for p in products)
    assert any(p["trial"] and p["trial"]["playStore"] and not p["trial"]["appStore"] for p in products)
    assert sorted(p["id"] for p in products if p["periodMonths"] == 0) == [
        "bandwidth_large", "bandwidth_medium", "bandwidth_small"]


def test_the_example_is_fictional():
    """Every store id, Stripe id, grant id, offer id, placement id and paywall id says `example`."""
    products, paywalls = example("products.json")["products"], example("paywalls.json")
    ids = []
    for product in products:
        stores, stripe = product["stores"], product["stores"]["stripe"]
        ids += [stores[k] for k in ("appStore", "playStore", "customStore", "adapty") if k in stores]
        ids += [stripe["productId"], stripe["priceId"], *stripe["supersededPriceIds"],
                *stripe.get("testMode", {}).values(), (product["trial"] or {}).get("playStoreOfferId")]
    ids += [p["id"] for p in paywalls["placements"]] + [p["adaptyPaywallId"] for p in paywalls["placements"]]
    assert [i for i in ids if i is not None and "example" not in i] == []


def test_python_reads_the_catalogue_of_the_named_directory(own_catalog, superseded):
    config_id, store_id, superseded_price_id = superseded
    products = example("products.json")["products"]

    assert duality_config.catalog_dir() == EXAMPLE.resolve()
    assert duality_config.products() == products
    assert duality_config.price_usd(store_id) == next(p["priceUSD"] for p in products if p["id"] == config_id)
    assert duality_config.product(stripe_price_id=superseded_price_id)["id"] == config_id
    assert duality_config.plans() == example("plans.json")
    assert duality_config.paywalls() == example("paywalls.json")


def test_the_strings_fill_in_the_numbers_of_the_named_catalogue(own_catalog):
    devices = example("plans.json")["plans"]["premium"]["maxDevices"]
    small = next(p["gbLimit"] for p in example("products.json")["products"] if p["id"] == "bandwidth_small")

    assert duality_config.string("Paywall.Feature.3", "en") == f"Up to {devices} devices"
    assert duality_config.string("Referral.Free.GB", "en") == f"Free {example('plans.json')['referral']['rewardGb']} GB"
    purchases = duality_config.store_listing("en-US")["inAppPurchases"]
    assert purchases["bandwidth_small"]["name"] == f"Package of {small} GB"


def test_the_voucher_terms_are_the_catalogues(own_catalog):
    from duality_config.catalog import InstalledConfig, Voucher

    block = example("plans.json")["voucher"]
    assert InstalledConfig.voucher() == Voucher(reported_price=block["reportedPrice"],
                                                reported_currency=block["reportedCurrency"])


def test_the_partner_terms_are_the_catalogues(own_catalog):
    from duality_config.catalog import FollowerDiscount, FollowerPremiumTrial, InstalledConfig, Partners

    block = example("plans.json")["partners"]
    discount = block["followerDiscount"]
    trial = block["followerPremiumTrial"]
    terms = InstalledConfig.partners()
    assert terms == Partners(attribution_window_days=block["attributionWindowDays"],
                             campaign_prefix=block["campaignPrefix"],
                             full_share_payments=block["fullSharePayments"],
                             full_share_percent=block["fullSharePercent"],
                             later_share_percent=block["laterSharePercent"],
                             minimum_payout_usd=block["minimumPayoutUsd"],
                             payout_delay_days=block["payoutDelayDays"],
                             payout_within_days=block["payoutWithinDays"],
                             code_bonus_package=block["codeBonusPackage"],
                             follower_discount=FollowerDiscount(percent=discount["percent"],
                                                                stripe_coupon_id=discount["stripeCouponId"],
                                                                app_store_offer_id=discount["appStoreOfferId"],
                                                                play_offer_id=discount["playOfferId"],
                                                                telegram_stars=discount["telegramStars"]),
                             follower_premium_trial=FollowerPremiumTrial(product_id=trial["productId"],
                                                                         days=trial["days"],
                                                                         reported_price=trial["reportedPrice"],
                                                                         reported_currency=trial["reportedCurrency"]),
                             terms_version=block["termsVersion"])
    assert terms.is_partner(block["campaignPrefix"] + "anna")
    assert not terms.is_partner("spring_sale")
    assert terms.share_percent(block["fullSharePayments"]) == block["fullSharePercent"]
    assert terms.share_percent(block["fullSharePayments"] + 1) == block["laterSharePercent"]


def test_the_referral_premium_is_the_catalogues(own_catalog):
    from datetime import datetime, timezone

    from duality_config.catalog import InstalledConfig, ReferralPremium

    block = example("plans.json")["referral"]
    assert block["referredJoinedFrom"] == "2027-01-01T00:00:00Z"
    assert InstalledConfig.referral().premium == ReferralPremium(
        referred_premium_days=block["referredPremiumDays"], referrer_premium_days=block["referrerPremiumDays"],
        referrer_rewards_per_year=block["referrerRewardsPerYear"],
        referred_joined_from=datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert InstalledConfig.referral().reward_gb == block["rewardGb"]


def test_a_catalogue_without_a_referral_premium_gives_none():
    from duality_config.catalog import Referral

    block = {key: value for key, value in example("plans.json")["referral"].items()
             if key not in ("referredPremiumDays", "referrerPremiumDays", "referrerRewardsPerYear")}
    assert Referral.from_document(block).premium is None


@pytest.mark.parametrize("value, moment", [
    ("2027-01-01", (2027, 1, 1, 0, 0, 0)),
    ("2027-01-01T00:00:00Z", (2027, 1, 1, 0, 0, 0)),
    ("2027-03-15T12:30:05Z", (2027, 3, 15, 12, 30, 5)),
])
def test_the_referral_premium_signup_date_is_a_utc_moment(value, moment):
    from datetime import datetime, timezone

    from duality_config.catalog import Referral

    block = {**example("plans.json")["referral"], "referredJoinedFrom": value}
    joined_from = Referral.from_document(block).premium.referred_joined_from
    assert joined_from == datetime(*moment, tzinfo=timezone.utc) and joined_from.utcoffset().total_seconds() == 0


@pytest.mark.parametrize("change", [
    lambda block: block.pop("referredJoinedFrom"),
    lambda block: block.update(referredJoinedFrom=None),
])
def test_a_referral_premium_without_a_signup_date_goes_to_any_account(change):
    from duality_config.catalog import Referral

    block = dict(example("plans.json")["referral"])
    change(block)
    premium = Referral.from_document(block).premium
    assert premium is not None and premium.referred_joined_from is None
    assert "referredJoinedFrom" not in Referral.from_document(block).parameters.values


def test_a_catalogue_without_a_follower_discount_gives_none():
    from duality_config.catalog import Partners

    block = {key: value for key, value in example("plans.json")["partners"].items() if key != "followerDiscount"}
    assert Partners.from_document(block).follower_discount is None


def test_a_catalogue_without_a_follower_premium_trial_gives_none():
    from duality_config.catalog import Partners

    block = {key: value for key, value in example("plans.json")["partners"].items() if key != "followerPremiumTrial"}
    assert Partners.from_document(block).follower_premium_trial is None


def test_a_catalogue_without_a_terms_version_asks_for_no_acceptance():
    from duality_config.catalog import Partners

    block = {key: value for key, value in example("plans.json")["partners"].items() if key != "termsVersion"}
    assert Partners.from_document(block).terms_version is None


def test_the_example_follower_premium_trial_is_of_a_subscription_of_the_catalogue(own_catalog):
    from duality_config.catalog import InstalledConfig

    trial = InstalledConfig.partners().follower_premium_trial
    product = InstalledConfig.catalog().get_by_config_product_id(trial.product_id)
    assert product is not None and product.period_months > 0


@pytest.mark.parametrize("percent,price,discounted", [
    (50, 225, 113),  # 112.5 rounds half up
    (66, 225, 77),   # 76.5
    (50, 1, 1),      # never below one Star
    (99, 100, 1),
    (10, 30, 27),
])
def test_a_stars_price_less_the_follower_discount(percent, price, discounted):
    from duality_config.catalog import FollowerDiscount, discounted_stars

    discount = FollowerDiscount(percent=percent, stripe_coupon_id=None, app_store_offer_id=None, play_offer_id=None,
                                telegram_stars=True)
    assert discount.discounted_stars(price) == discounted_stars(price, percent) == discounted

def test_a_release_build_refuses_the_example():
    run = subprocess.run([sys.executable, "-m", "duality_config.tools.generate", "--all", "--dry-run",
                          "--require-own-catalog"], capture_output=True, text=True, cwd=REPO,
                         env={**os.environ, duality_config.CATALOG_ENV: str(EXAMPLE)})
    assert run.returncode == 1
    assert f"the catalogue is the package's example ({EXAMPLE.resolve()})" in run.stdout


def test_without_the_variable_the_example_is_read(monkeypatch):
    monkeypatch.delenv(duality_config.CATALOG_ENV, raising=False)
    assert duality_config.catalog_dir() == EXAMPLE == duality_config._data_root() / "examples" / "minimal"
    assert [duality_config.catalog_path(name) for name in duality_config.CATALOG_FILES] == [
        EXAMPLE / name for name in duality_config.CATALOG_FILES]


def test_an_empty_variable_is_no_variable(monkeypatch):
    monkeypatch.setenv(duality_config.CATALOG_ENV, "")
    assert duality_config.catalog_dir() == EXAMPLE


def test_npm_reads_the_example_without_the_variable():
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("node is required in CI for the Python/npm parity tests")
        pytest.skip("node is not installed")
    env = {k: v for k, v in os.environ.items() if k != duality_config.CATALOG_ENV}
    out = subprocess.run([node, "--input-type=module", "-e",
                          "import { catalogDir, exampleCatalogPath } from './js/index.mjs';"
                          "console.log(JSON.stringify([catalogDir(), exampleCatalogPath()]))"],
                         capture_output=True, text=True, check=True, cwd=REPO, env=env)
    assert json.loads(out.stdout) == [str(EXAMPLE), str(EXAMPLE)]


def test_npm_reads_the_same_directory_the_same_way(own_catalog, superseded):
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("node is required in CI for the Python/npm parity tests")
        pytest.skip("node is not installed")
    config_id, store_id, superseded_price_id = superseded
    out = subprocess.run([node, "--input-type=module", "-e", NODE_DUMP, json.dumps(superseded)],
                         capture_output=True, text=True, check=True, cwd=REPO,
                         env={**os.environ, duality_config.CATALOG_ENV: str(EXAMPLE)})

    assert json.loads(out.stdout) == {
        "ids": [p["id"] for p in duality_config.products()],
        "plans": duality_config.plans(),
        "referral": duality_config.referral(),
        "paywalls": duality_config.paywalls(),
        "price": duality_config.price_usd(store_id),
        "bySupersededPrice": duality_config.product(stripe_price_id=superseded_price_id)["id"],
    }
