"""`duality_config.catalog`: the products and plans as typed objects, and the lookups over them.

The catalogue in use (`catalogue`: the example, or the directory DUALITY_CONFIG_CATALOG names)
and catalogues built here from one product of `examples/minimal`, so nothing in the lookups depends
on the products of one service.
"""
from dataclasses import replace

import pytest

import duality_config
from duality_config.catalog import (
    AccessLevels, CatalogBuilder, FreePlanGrant, InstalledConfig, Parameters, PaymentMethod, Plan, Plans, Product,
    Store, StripeTestMode, Subscription,
)


@pytest.fixture
def in_use():
    """The catalogue in use; what was read is dropped before and after."""
    InstalledConfig.forget()
    yield InstalledConfig
    InstalledConfig.forget()


@pytest.fixture
def example(monkeypatch):
    """The package reading `examples/minimal`; what was read is dropped before and after."""
    monkeypatch.setenv(duality_config.CATALOG_ENV, duality_config.example_catalog_path())
    InstalledConfig.forget()
    yield InstalledConfig
    monkeypatch.delenv(duality_config.CATALOG_ENV)
    InstalledConfig.forget()


@pytest.fixture
def example_product(example) -> Product:
    """A product of the example without the optional blocks: no manual grant, test-mode copy or Stars price."""
    product = next(p for p in example.products() if p.id == "basic_yearly")
    stores = replace(product.stores, adapty=None, telegram_stars=None,
                     stripe=replace(product.stores.stripe, test_mode=None, superseded_price_ids=()))
    return replace(product, stores=stores)


@pytest.mark.catalogue
class TestTypedDocuments:

    def test_every_product_reads_as_the_document_says(self, in_use, products):
        for typed, document in zip(in_use.products(), products, strict=True):
            stores, stripe = document["stores"], document["stores"]["stripe"]
            assert (typed.id, typed.access_level, typed.internal_package_id) == (
                document["id"], document["accessLevel"], document["internalPackageId"])
            assert (typed.period_months, typed.price_usd) == (document["periodMonths"], document["priceUSD"])
            assert (typed.stores.app_store, typed.stores.play_store, typed.stores.custom_store) == (
                stores["appStore"], stores["playStore"], stores["customStore"])
            assert (typed.stores.stripe.product_id, typed.stores.stripe.price_id) == (
                stripe["productId"], stripe["priceId"])
            assert list(typed.stores.stripe.superseded_price_ids) == stripe.get("supersededPriceIds", [])
            assert typed.stores.adapty == stores.get("adapty")
            assert (typed.stores.stripe.test_mode is None) == ("testMode" not in stripe)
            assert (typed.stores.telegram_stars is None) == ("telegramStars" not in stores)
            assert {price.method_id: {"price": price.price, "currency": price.currency}
                    for price in typed.stores.external_prices} == stores.get("external", {})

    def test_the_payment_methods_read_as_the_document_says(self, in_use, plans_doc):
        methods = in_use.payment_methods()

        assert [(m.id, m.adapty_store, m.labels) for m in methods] == [
            (m["id"], m["adaptyStore"], m["labels"]) for m in plans_doc.get("paymentMethods", [])]
        for method in methods:
            assert method.label(None) == method.label("xx") == method.labels["en"]

    def test_a_plan_is_sold_when_it_has_subscriptions(self, in_use, plans_doc):
        plans = in_use.plans().plans

        assert list(plans) == list(plans_doc["plans"])
        for name, document in plans_doc["plans"].items():
            assert plans[name].is_sold == bool(document.get("subscriptions"))
            assert plans[name].access_level == document.get("accessLevel")


@pytest.mark.catalogue
class TestCatalogInUse:

    def test_it_has_an_entry_per_product_manual_grant_and_test_mode_copy(self, in_use, products):
        grants = [p for p in products if p["stores"].get("adapty")]
        copies = [p for p in products if p["stores"]["stripe"].get("testMode")]

        entries = in_use.catalog().products

        assert len(entries) == len(products) + len(grants) + len(copies)
        assert [e.config_product_id for e in entries[:len(products)]] == [p["id"] for p in products]
        assert [e.adapty_product_id for e in entries if e.is_manual_grant] == [p["stores"]["adapty"] for p in grants]
        assert [e.config_product_id for e in entries if e.is_test_mode] == [p["id"] for p in copies]

    def test_every_product_resolves_by_each_of_its_ids(self, in_use, products):
        catalog = in_use.catalog()
        for document in products:
            stores, stripe = document["stores"], document["stores"]["stripe"]
            entry = catalog.get_by_config_product_id(document["id"])

            assert catalog.resolve_product(stores["appStore"], "app_store") is entry
            assert catalog.resolve_product(stores["playStore"], "play_store") is entry
            for method in in_use.payment_methods():
                assert catalog.resolve_product(stores["customStore"], method.adapty_store) is entry
            assert catalog.resolve_product(stripe["productId"], "stripe") is entry
            for price_id in [stripe["priceId"], *stripe.get("supersededPriceIds", [])]:
                assert catalog.get_by_stripe_price_id(price_id) is entry
                assert catalog.resolve_product("unknown", "stripe", base_plan_id=price_id) is entry

    def test_the_stars_products_are_those_with_a_stars_price(self, in_use, products):
        catalog = in_use.catalog()
        priced = {p["id"]: p["stores"]["telegramStars"]["priceStars"] for p in products
                  if p["stores"].get("telegramStars")}

        assert {e.config_product_id: e.telegram_stars_price for e in catalog.get_telegram_stars_products()} == priced
        for document in products:
            entry = catalog.get_telegram_stars_product(document["id"])
            assert (entry is not None) == (document["id"] in priced)
            if entry:
                assert catalog.resolve_product(document["stores"]["customStore"], "telegram_stars") is entry

    def test_the_products_of_a_payment_method_are_those_it_has_a_price_for(self, in_use, products):
        catalog = in_use.catalog()
        for method in in_use.payment_methods():
            priced = {p["id"]: p["stores"]["external"][method.id] for p in products
                      if method.id in p["stores"].get("external", {})}

            entries = catalog.get_external_products(method.id)

            assert [e.config_product_id for e in entries] == list(priced)
            for entry in entries:
                assert not entry.is_manual_grant and not entry.is_test_mode
                price = entry.external_price(method.id)
                assert (price.price, price.currency) == (priced[entry.config_product_id]["price"],
                                                         priced[entry.config_product_id]["currency"])
                assert catalog.get_external_product(method.id, entry.config_product_id) is entry
            for document in products:
                if document["id"] not in priced:
                    assert catalog.get_external_product(method.id, document["id"]) is None
        assert catalog.get_external_products("unknown") == []

    def test_the_voucher_products_are_the_subscriptions_as_sold(self, in_use, products):
        catalog = in_use.catalog()
        subscriptions = [p["id"] for p in products if p["productType"] == "subscription"]

        assert [e.config_product_id for e in catalog.get_voucher_products()] == subscriptions
        for document in products:
            entry = catalog.get_voucher_product(document["id"])
            voucher = catalog.resolve_product(document["stores"]["customStore"], "voucher")
            if document["id"] in subscriptions:
                assert entry is voucher is catalog.get_by_config_product_id(document["id"])
            else:
                assert entry is None and voucher is None

    def test_a_test_mode_copy_resolves_by_its_stripe_ids_and_is_not_the_sold_entry(self, in_use, products):
        catalog = in_use.catalog()
        for document in products:
            test_mode = document["stores"]["stripe"].get("testMode")
            if not test_mode:
                continue
            copy = catalog.resolve_product(test_mode["productId"], "stripe", base_plan_id=test_mode["priceId"])

            assert (copy.is_test_mode, copy.config_product_id) == (True, document["id"])
            assert catalog.get_by_config_product_id(document["id"]) is not copy

    def test_an_unknown_id_or_store_resolves_to_nothing(self, in_use):
        catalog = in_use.catalog()

        assert catalog.resolve_product("unknown", "app_store") is None
        assert catalog.resolve_product(catalog.products[0].app_store_product_id, "unknown_store") is None
        assert catalog.get_by_stripe_price_id("unknown") is None
        assert catalog.get_by_config_product_id("unknown") is None

    def test_it_is_built_once(self, in_use):
        assert in_use.catalog() is in_use.catalog()
        assert in_use.access_levels() is in_use.access_levels()


class TestCatalogOfOneProduct:

    def test_it_has_that_product_and_nothing_else(self, example_product):
        [entry] = CatalogBuilder([example_product]).build().products

        assert (entry.config_product_id, entry.access_level, entry.internal_package_id) == (
            example_product.id, example_product.access_level, example_product.internal_package_id)
        assert (entry.period_months, entry.price_usd) == (example_product.period_months, example_product.price_usd)
        assert not entry.is_manual_grant and not entry.is_test_mode

    def test_without_the_optional_blocks_there_is_no_manual_grant_or_stars_product(self, example_product):
        catalog = CatalogBuilder([example_product]).build()

        assert catalog.get_manual_grant_by_access_level(example_product.access_level) is None
        assert catalog.get_telegram_stars_products() == []

    def test_a_subscription_is_a_voucher_product_under_its_custom_store_id(self, example_product):
        catalog = CatalogBuilder([example_product]).build()

        [entry] = catalog.products
        assert catalog.get_voucher_products() == [entry]
        assert catalog.get_voucher_product(example_product.id) is entry
        assert catalog.resolve_product(example_product.stores.custom_store, "voucher") is entry

    def test_a_one_time_product_is_not_a_voucher_product(self, example_product):
        pack = replace(example_product, product_type="consumable", period_months=0)

        catalog = CatalogBuilder([pack]).build()

        assert catalog.get_voucher_products() == []
        assert catalog.get_voucher_product(pack.id) is None
        assert catalog.resolve_product(pack.stores.custom_store, "voucher") is None

    def test_a_manual_grant_or_test_mode_copy_is_not_a_voucher_product(self, example_product):
        stores = example_product.stores
        both = replace(example_product, stores=replace(
            stores, adapty="dashboard",
            stripe=replace(stores.stripe, test_mode=StripeTestMode(product_id="prod_test", price_id="price_test"))))

        catalog = CatalogBuilder([both]).build()

        [sold] = catalog.get_voucher_products()
        assert not sold.is_manual_grant and not sold.is_test_mode
        assert catalog.resolve_product("dashboard", "voucher") is None
        assert catalog.resolve_product(stores.custom_store + CatalogBuilder.TEST_MODE_STORE_ID_SUFFIX, "voucher") is None

    def test_a_manual_grant_id_adds_the_grant_entry(self, example_product):
        granted = replace(example_product, stores=replace(example_product.stores, adapty="dashboard"))

        catalog = CatalogBuilder([granted]).build()

        grant = catalog.get_manual_grant_by_access_level(example_product.access_level)
        assert grant is catalog.resolve_product("dashboard", "adapty")
        assert (grant.is_manual_grant, grant.internal_package_id, grant.config_product_id) == (
            True, example_product.internal_package_id, None)

    def test_a_test_mode_block_adds_the_copy(self, example_product):
        test_mode = StripeTestMode(product_id="prod_test", price_id="price_test")
        with_copy = replace(example_product, stores=replace(
            example_product.stores, stripe=replace(example_product.stores.stripe, test_mode=test_mode)))

        catalog = CatalogBuilder([with_copy]).build()

        copy = catalog.resolve_product("prod_test", "stripe", base_plan_id="price_test")
        assert (copy.is_test_mode, copy.config_product_id) == (True, example_product.id)
        assert copy.app_store_product_id == (
            example_product.stores.app_store + CatalogBuilder.TEST_MODE_STORE_ID_SUFFIX)
        assert catalog.get_by_config_product_id(example_product.id) is catalog.products[0]

    def test_a_payment_method_store_knows_every_entry_under_its_custom_store_id(self, example_product):
        method = PaymentMethod(id="a_method", adapty_store="a_store", labels={"en": "A method"})
        stores = example_product.stores
        both = replace(example_product, stores=replace(
            stores, adapty="dashboard",
            stripe=replace(stores.stripe, test_mode=StripeTestMode(product_id="prod_test", price_id="price_test"))))

        catalog = CatalogBuilder([both], (method,)).build()

        sold, grant, copy = catalog.products
        assert catalog.resolve_product(stores.custom_store, "a_store") is sold
        assert catalog.resolve_product("dashboard", "a_store") is grant
        assert catalog.resolve_product(stores.custom_store + CatalogBuilder.TEST_MODE_STORE_ID_SUFFIX, "a_store") is copy
        assert catalog.resolve_product(stores.custom_store, "another_store") is None

    def test_the_custom_stores_are_those_of_stars_vouchers_and_the_payment_methods(self, example_product):
        method = PaymentMethod(id="a_method", adapty_store="a_store", labels={"en": "A method"})

        catalog = CatalogBuilder([example_product], (method,)).build()

        assert catalog.payment_method_stores == {"a_store"}
        assert catalog.custom_stores == {Store.TELEGRAM_STARS.value, Store.VOUCHER.value, "a_store"}
        assert catalog.get_payment_method("a_method") is method
        assert catalog.get_payment_method("another_method") is None
        assert CatalogBuilder([example_product]).build().custom_stores == {
            Store.TELEGRAM_STARS.value, Store.VOUCHER.value}

    def test_a_stripe_price_of_two_products_is_refused(self, example_product):
        twin = replace(example_product, id="twin")

        with pytest.raises(ValueError, match=example_product.stores.stripe.price_id):
            CatalogBuilder([example_product, twin]).build()


class TestAccessLevels:

    @pytest.mark.catalogue
    def test_the_paid_levels_are_those_of_the_plans_that_are_sold_lowest_first(self, in_use):
        sold = [plan.access_level for plan in in_use.plans().plans.values() if plan.is_sold]

        assert list(in_use.access_levels().paid) == sold
        assert len(sold) > 1 and not in_use.access_levels().is_paid("free")
        assert in_use.access_levels().highest(sold) == sold[-1]
        assert in_use.access_levels().highest(reversed(sold)) == sold[-1]

    def test_the_example_has_its_own(self, example):
        sold = [plan.access_level for plan in example.plans().plans.values() if plan.is_sold]

        assert sold and list(example.access_levels().paid) == sold

    def test_a_service_names_its_own_levels(self):
        levels = AccessLevels.of(Plans(plans={
            "free": Plan(access_level="free"),
            "pro": Plan(access_level="pro", subscriptions=(Subscription(product_id="pro.month", period="monthly"),)),
        }))

        assert levels.paid == ("pro",)
        assert levels.is_paid("pro") and not levels.is_paid("premium")

    def test_an_unknown_level_ranks_lowest_and_of_equals_the_first_wins(self):
        levels = AccessLevels(paid=("silver", "gold"))

        assert levels.highest(["gold", "silver"]) == "gold"
        assert levels.highest(["bronze", "silver"]) == "silver"
        assert levels.highest([None, "bronze"]) is None
        assert levels.highest(["unknown-a", "unknown-b"]) == "unknown-a"
        assert levels.highest([]) is None



class TestFreePlanGrant:

    @pytest.mark.catalogue
    def test_the_grant_is_the_free_plans_numbers(self, in_use):
        free = duality_config.plans()["plans"]["free"]

        assert in_use.plans().free_grant == FreePlanGrant(
            welcome_gb=free["welcomeGb"], recurring_mb=free["recurringMb"],
            recurring_ttl_days=free["recurringTtlDays"])

    def test_the_grant_follows_the_plan(self):
        plan = Plan(access_level="free", parameters=Parameters(
            values={"welcomeGb": 3, "recurringMb": 700, "recurringTtlDays": 5, "maxDevices": 1}))

        assert Plans(plans={"free": plan}).free_grant == FreePlanGrant(
            welcome_gb=3, recurring_mb=700, recurring_ttl_days=5)

    def test_a_missing_number_is_named(self):
        plan = Plan(access_level="free", parameters=Parameters(values={"welcomeGb": 3}))

        with pytest.raises(KeyError, match="plans.free has no recurringMb, recurringTtlDays"):
            Plans(plans={"free": plan}).free_grant

    def test_a_catalogue_without_a_free_plan_is_named(self):
        with pytest.raises(KeyError, match="plans.json has no plans.free"):
            Plans(plans={}).free_grant

    def test_a_fraction_is_refused(self):
        plan = Plan(access_level="free", parameters=Parameters(
            values={"welcomeGb": 1.5, "recurringMb": 700, "recurringTtlDays": 5}))

        with pytest.raises(TypeError):
            Plans(plans={"free": plan}).free_grant


class TestPaymentMethod:

    def test_its_label_is_the_buyers_locale_else_english(self):
        method = PaymentMethod.from_document({"id": "a_method", "adaptyStore": "a_store", "labels": {"en": "A method", "ru": "Способ"}})

        assert (method.label("ru"), method.label("ru-RU"), method.label("de"), method.label(None)) == (
            "Способ", "Способ", "A method", "A method")

    def test_a_catalogue_without_methods_has_none(self):
        assert PaymentMethod.all_of({"plans": {}}) == ()

    def test_a_product_without_external_prices_is_sold_with_no_method(self, example_product):
        product = replace(example_product, stores=replace(example_product.stores, external_prices=()))

        catalog = CatalogBuilder([product]).build()

        assert catalog.get_external_products("example_method") == []
        assert catalog.products[0].external_price("example_method") is None
