"""One resolution of where the catalogue is: `catalog_dir()` / `catalogDir()`, and every tool through it.

DUALITY_CONFIG_CATALOG names the directory; without it the example catalogue shipped here is read. A
named directory that is missing, or lacks a document that is read, fails at once with
CatalogNotFound naming the directory and the document.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

import duality_config
from duality_config.tools.generators.dart_config import DartConfig
from duality_config.tools.generators.ios_config import SwiftConfig
from duality_config.tools.generators.orchestrator import ExampleCatalogRefused, Generation
from conftest import REPO, catalog
from duality_config.catalog import InstalledConfig

NODE_ERROR = """
const d = await import(process.argv[1]);
const outcome = (f) => { try { return ['none', String(f())]; } catch (e) { return [e.constructor.name, e.message]; } };
console.log(JSON.stringify({
  dir: outcome(() => d.catalogDir()),
  paywalls: outcome(() => d.paywalls()),
  products: outcome(() => d.products().length),
}));
"""


@pytest.fixture
def catalog_in(monkeypatch, tmp_path):
    """Points DUALITY_CONFIG_CATALOG at a directory holding the given documents of the catalogue in use."""
    def point_at(*names, directory=tmp_path / "catalog"):
        directory.mkdir(exist_ok=True)
        for name in names:
            shutil.copy(duality_config.catalog_path(name), directory / name)
        monkeypatch.setenv(duality_config.CATALOG_ENV, str(directory))
        duality_config._forget_catalog()
        return directory

    yield point_at
    monkeypatch.delenv(duality_config.CATALOG_ENV, raising=False)
    duality_config._forget_catalog()


def node_outcome(env):
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("node is required in CI for the Python/npm parity tests")
        pytest.skip("node is not installed")
    out = subprocess.run([node, "--input-type=module", "-e", NODE_ERROR, (REPO / "js" / "index.mjs").as_uri()],
                         capture_output=True, text=True, check=True, env=env)
    return json.loads(out.stdout)


def run_tool(tool, *args, env=None):
    """Runs `python -m duality_config.tools.<tool>` from the checkout."""
    return subprocess.run([sys.executable, "-m", f"duality_config.tools.{tool}", *args],
                          capture_output=True, text=True, env=env, cwd=REPO)


def test_the_catalogue_is_three_documents():
    assert duality_config.CATALOG_FILES == ("products.json", "plans.json", "paywalls.json")


def test_a_named_directory_is_the_catalogue(catalog_in):
    directory = catalog_in(*duality_config.CATALOG_FILES)

    assert duality_config.catalog_dir() == directory
    assert duality_config.catalog_path("paywalls.json") == directory / "paywalls.json"
    assert duality_config.paywalls() == json.loads((directory / "paywalls.json").read_text("utf-8"))


def test_a_name_that_is_not_a_document_of_the_catalogue_is_refused():
    with pytest.raises(ValueError, match="not a document of the catalogue"):
        duality_config.catalog_path("store.json")


def test_a_missing_directory_fails_at_once_in_both_packages(catalog_in, monkeypatch, tmp_path):
    missing = tmp_path / "nowhere"
    catalog_in()
    monkeypatch.setenv(duality_config.CATALOG_ENV, str(missing))

    with pytest.raises(duality_config.CatalogNotFound, match=f"{missing} is not a directory"):
        duality_config.catalog_dir()
    with pytest.raises(duality_config.CatalogNotFound):
        duality_config.products()
    assert issubclass(duality_config.CatalogNotFound, FileNotFoundError)

    outcome = node_outcome(dict(os.environ))
    assert outcome["dir"][0] == outcome["products"][0] == "CatalogNotFound"
    assert f"{missing} is not a directory" in outcome["dir"][1]


def test_a_directory_without_plans_fails_naming_it(catalog_in):
    directory = catalog_in("products.json")

    with pytest.raises(duality_config.CatalogNotFound) as refused:
        duality_config.catalog_dir()
    assert f"the catalogue in {directory} has no plans.json" in str(refused.value)

    outcome = node_outcome(dict(os.environ))
    assert outcome["dir"] == ["CatalogNotFound", outcome["dir"][1]]
    assert f"the catalogue in {directory} has no plans.json" in outcome["dir"][1]


def test_products_and_plans_are_enough_until_the_paywalls_are_read(catalog_in):
    """What a service that reads products and plans only keeps; paywalls() then names the missing document."""
    directory = catalog_in("products.json", "plans.json")

    assert duality_config.catalog_dir() == directory
    assert duality_config.products() == catalog("products.json")["products"]
    with pytest.raises(duality_config.CatalogNotFound, match=f"the catalogue in {directory} has no paywalls.json"):
        duality_config.paywalls()

    outcome = node_outcome(dict(os.environ))
    assert outcome["products"] == ["none", str(len(duality_config.products()))]
    assert outcome["paywalls"][0] == "CatalogNotFound"
    assert f"the catalogue in {directory} has no paywalls.json" in outcome["paywalls"][1]


def test_forget_drops_the_paywalls_too(catalog_in):
    directory = catalog_in(*duality_config.CATALOG_FILES)
    assert duality_config.paywalls()["titleTag"] == catalog("paywalls.json")["titleTag"]
    changed = {**duality_config.paywalls(), "titleTag": "PW_HEADLINE"}
    (directory / "paywalls.json").write_text(json.dumps(changed), encoding="utf-8")

    assert duality_config.paywalls()["titleTag"] != "PW_HEADLINE"
    InstalledConfig.forget()
    assert duality_config.paywalls()["titleTag"] == "PW_HEADLINE"


def test_the_tools_name_the_missing_document(catalog_in):
    directory = catalog_in("products.json", "plans.json")

    for script, args in (("generate", ["--all", "--dry-run"]), ("validate", ["--products"])):
        run = run_tool(script, *args, env=dict(os.environ))
        assert run.returncode == 1, (script, run.stdout + run.stderr)
        assert f"the catalogue in {directory} has no paywalls.json" in run.stdout + run.stderr, script


def test_validate_checks_the_catalogue_it_is_given(tmp_path):
    broken = tmp_path / "broken"
    shutil.copytree(duality_config.catalog_dir(), broken)
    doc = json.loads((broken / "products.json").read_text("utf-8"))
    doc["products"][1]["stores"]["stripe"]["priceId"] = doc["products"][0]["stores"]["stripe"]["priceId"]
    (broken / "products.json").write_text(json.dumps(doc), encoding="utf-8")

    assert run_tool("validate", "--check-consistency", "--catalog", str(duality_config.catalog_dir())
                      ).returncode == 0
    run = run_tool("validate", "--check-consistency", "--catalog", str(broken))
    assert run.returncode == 1, run.stdout
    assert f"Catalogue: {broken}" in run.stdout


def test_every_generator_reads_the_named_catalogue(tmp_path):
    """A number changed in the named catalogue reaches the output of every platform."""
    own = tmp_path / "own"
    shutil.copytree(duality_config.catalog_dir(), own)
    plans = json.loads((own / "plans.json").read_text("utf-8"))
    plans["referral"]["rewardGb"] = 987
    plans["plans"]["free"]["servers"] = 41
    (own / "plans.json").write_text(json.dumps(plans), encoding="utf-8")
    products = json.loads((own / "products.json").read_text("utf-8"))
    next(p for p in products["products"] if p["id"] == "bandwidth_small")["gbLimit"] = 21
    (own / "products.json").write_text(json.dumps(products), encoding="utf-8")
    paywalls = json.loads((own / "paywalls.json").read_text("utf-8"))
    paywalls["placements"][0]["id"] = "placement_of_another_service"
    (own / "paywalls.json").write_text(json.dumps(paywalls), encoding="utf-8")
    out = tmp_path / "out"

    run = run_tool("generate", "--all", "--output-dir", str(out),
                     env={**os.environ, duality_config.CATALOG_ENV: str(own)})

    assert run.returncode == 0, run.stdout + run.stderr
    swift = (out / "ios" / SwiftConfig.FILE_NAME).read_text("utf-8")
    dart = (out / "flutter" / DartConfig.FILE_NAME).read_text("utf-8")
    assert "public static let rewardGb = 987\n" in swift and "case .bandwidthSmall: return 21\n" in swift
    assert '"placement_of_another_service"' in swift
    assert "static const int rewardGb = 987;\n" in dart and "id: 'placement_of_another_service'" in dart
    assert "public static let servers = 41\n" in swift and "static const int servers = 41;\n" in dart


def test_a_release_build_refuses_the_default_catalogue(monkeypatch):
    """Without DUALITY_CONFIG_CATALOG the catalogue is the example, which a release build never ships."""
    monkeypatch.delenv(duality_config.CATALOG_ENV, raising=False)

    with pytest.raises(ExampleCatalogRefused, match=duality_config.CATALOG_ENV):
        Generation.resolve_catalog(require_own=True)
    assert Generation.resolve_catalog(require_own=False) == duality_config.catalog_dir()


def test_a_release_build_takes_a_catalogue_of_its_own(catalog_in):
    directory = catalog_in(*duality_config.CATALOG_FILES)

    assert Generation.resolve_catalog(require_own=True) == directory
    run = run_tool("generate", "--all", "--dry-run", "--require-own-catalog", env=dict(os.environ))
    assert run.returncode == 0, run.stdout + run.stderr
    assert f"Catalogue: {directory}" in run.stdout
