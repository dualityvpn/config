"""The npm package returns exactly what the Python package returns.

Both dumpers walk every product (by config id, every store id, every current
and superseded Stripe price id) and every string of every locale.
"""
import json
import os
import shutil
import subprocess

import pytest

from duality_config.tools import dump_api
from conftest import REPO

pytestmark = pytest.mark.catalogue


@pytest.fixture(scope="module")
def npm_dump():
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("node is required in CI for the Python/npm parity tests")
        pytest.skip("node is not installed")
    out = subprocess.run([node, str(REPO / "duality_config" / "tools" / "dump_api.mjs")],
                         capture_output=True, text=True, check=True, cwd=REPO)
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def python_dump():
    # Through JSON, so both sides are compared as the same plain types.
    return json.loads(json.dumps(dump_api.ApiDump().dump()))


@pytest.mark.parametrize("section", ["version", "products", "plans", "referral", "paywalls", "exampleCatalog",
                                     "accessors", "locales", "app", "store"])
def test_section_is_identical(python_dump, npm_dump, section):
    assert npm_dump[section] == python_dump[section]


def test_nothing_is_dumped_by_one_side_only(python_dump, npm_dump):
    assert set(npm_dump) == set(python_dump)


def test_the_dump_covers_every_product_and_price_id(python_dump, products):
    accessors = python_dump["accessors"]
    assert set(accessors) == {p["id"] for p in products}
    for p in products:
        stripe = p["stores"]["stripe"]
        superseded = stripe.get("supersededPriceIds", [])
        assert set(accessors[p["id"]]["byStripePriceId"]) == {stripe["priceId"], *superseded}
        for entry in accessors[p["id"]]["byIdentifier"].values():
            assert entry == {"product": p["id"], "priceUsd": p["priceUSD"],
                             "stripePriceId": stripe["priceId"],
                             "supersededStripePriceIds": superseded}


def test_the_dump_covers_every_string(python_dump, app_strings):
    for locale, strings in app_strings.items():
        assert set(python_dump["app"][locale]["strings"]) == set(strings)
        assert set(python_dump["app"][locale]["string"]) == set(strings)


def test_npm_errors_match(npm_dump):
    node = shutil.which("node")
    script = """
      const d = await import(process.argv[1]);
      const name = (f) => { try { f(); return 'none'; } catch (e) { return e.constructor.name; } };
      console.log(JSON.stringify([
        name(() => d.string('No.Such.Key', 'en')),
        name(() => d.string('toString', 'en')),
        name(() => d.strings('xx')),
        name(() => d.storeListing('xx')),
        name(() => d.string('Referral.Free.GB', 'en', { amount: 1 })),
        name(() => d.string('Common.Cancel', 'en', { count: 1 })),
        name(() => d.product({ id: 'nope' })),
      ]));
    """
    out = subprocess.run([node, "--input-type=module", "-e", script, (REPO / "js" / "index.mjs").as_uri()],
                         capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) == ["StringNotFound", "StringNotFound", "LocaleNotFound",
                                      "LocaleNotFound", "Error", "Error", "ProductNotFound"]
