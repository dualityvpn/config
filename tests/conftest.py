"""Shared fixtures. The suite reads the checkout only; nothing touches the network.

The catalogue is the one `duality_config.catalog_dir()` resolves: the example shipped here, or the
directory DUALITY_CONFIG_CATALOG names.
"""
import json
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

import duality_config
from duality_config.catalog import CatalogDocuments, InstalledConfig
from duality_config.rules import ConfigUnderCheck, Rule
from duality_config.strings import LocalizationsReader

REPO = Path(__file__).resolve().parent.parent

# The localisation documents of the checkout, typed; every locale list of the suite comes from here.
LOCALIZATIONS = LocalizationsReader(REPO)
APP_STRINGS = LOCALIZATIONS.app_strings()
APP_LOCALES = list(APP_STRINGS.locales)


def load(relative: str):
    return json.loads((REPO / relative).read_text(encoding="utf-8"))


def catalog(name: str):
    """A document of the catalogue in use, by its name (`products.json`)."""
    return json.loads(duality_config.catalog_path(name).read_text(encoding="utf-8"))


def checkout_copy(tmp_path: Path, *directories: str) -> Path:
    """A copy to break in a test: `directories` of the checkout, and the catalogue in use as `catalog/`.

    Its localisations are read with LocalizationsReader(root), its catalogue from root / "catalog".
    """
    for directory in directories:
        shutil.copytree(REPO / directory, tmp_path / directory)
    shutil.copytree(duality_config.catalog_dir(), tmp_path / "catalog")
    return tmp_path


def leaves(node, path=""):
    """(dotted path, text) of every string in a nested JSON tree."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, list):
        for i, item in enumerate(node):
            yield from leaves(item, f"{path}[{i}]")
    else:
        for key, value in node.items():
            yield from leaves(value, f"{path}.{key}" if path else key)


def documents_of(products_doc, plans_doc, paywalls_doc) -> CatalogDocuments:
    """The typed catalogue of three documents as their files would hold them (a test's changed copy)."""
    return CatalogDocuments.from_documents(products_doc, plans_doc, paywalls_doc)


def checked(root: Path) -> ConfigUnderCheck:
    """The configuration of a checkout copy (`checkout_copy`) as the rules check it."""
    return ConfigUnderCheck.read(root, root / "catalog")


def failures(rules: tuple[Rule, ...], config: ConfigUnderCheck) -> list[str]:
    """What the rules report against the configuration, accepted violations left out."""
    return [str(violation) for rule in rules for violation in rule.check(config) if not violation.accepted]


@pytest.fixture(scope="session")
def config_in_use():
    """The configuration in use (the checkout's strings, the catalogue in use) as the rules check it."""
    return ConfigUnderCheck.read(REPO, duality_config.catalog_dir())


@pytest.fixture(scope="session")
def with_catalog(config_in_use):
    """The configuration in use with the catalogue of three changed documents."""
    def changed(products_doc, plans_doc, paywalls_doc) -> ConfigUnderCheck:
        return replace(config_in_use, catalog=documents_of(products_doc, plans_doc, paywalls_doc))
    return changed


@pytest.fixture(scope="session")
def products_doc():
    return catalog("products.json")


@pytest.fixture(scope="session")
def products(products_doc):
    return products_doc["products"]


@pytest.fixture(scope="session")
def plans_doc():
    return catalog("plans.json")


@pytest.fixture(scope="session")
def paywalls_doc():
    return catalog("paywalls.json")


@pytest.fixture(scope="session")
def app_strings():
    return {locale: load(f"localizations/app/{locale}.json")["strings"] for locale in APP_LOCALES}


@pytest.fixture(scope="session")
def documents():
    """The catalogue in use, typed."""
    return InstalledConfig.documents()


@pytest.fixture(scope="session")
def generated(tmp_path_factory):
    """The output of `python -m duality_config.tools.generate --all`, by platform."""
    out = tmp_path_factory.mktemp("generated")
    run = subprocess.run([sys.executable, "-m", "duality_config.tools.generate", "--all",
                          "--output-dir", str(out)], capture_output=True, text=True, cwd=REPO)
    assert run.returncode == 0, run.stdout + run.stderr
    return out
