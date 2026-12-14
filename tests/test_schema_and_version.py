"""Data files are schema-valid, and the only version is package.json's."""
import copy
import re

import jsonschema
import pytest

import duality_config
from conftest import APP_LOCALES, REPO, catalog, load

LOCALIZATION_FILES = [f"localizations/app/{l}.json" for l in APP_LOCALES]
# A document of the catalogue -> its schema.
SCHEMA_OF = {name: name.removesuffix(".json") for name in duality_config.CATALOG_FILES}


def document(data_file):
    """A document of the catalogue in use by its name, or a file of the checkout by its path."""
    return catalog(data_file) if data_file in SCHEMA_OF else load(data_file)


@pytest.mark.catalogue
@pytest.mark.parametrize("data_file", list(duality_config.CATALOG_FILES)
                         + [f"localizations/app/{l}.json" for l in APP_LOCALES])
def test_data_file_matches_its_schema(data_file):
    schema = load(f"schema/{SCHEMA_OF.get(data_file, 'localizations')}.schema.json")
    jsonschema.Draft7Validator.check_schema(schema)
    jsonschema.validate(document(data_file), schema)


def test_app_locales_are_the_twenty_one_the_documentation_lists():
    """What the README and the wiki state; every one has every key (tests/test_localizations.py)."""
    assert APP_LOCALES == ["ar", "de", "el", "en", "es", "fr", "hi", "hy", "id", "it", "ja", "kk", "ky", "pl", "pt",
                           "ro", "ru", "tr", "uk", "uz", "vi"]


def test_the_paywall_rules_match_their_schema():
    schema_doc = load("schema/paywall-rules.schema.json")
    jsonschema.Draft7Validator.check_schema(schema_doc)
    jsonschema.validate(load("localizations/app/rules/paywall.json"), schema_doc)


def test_the_schema_rejects_a_fallback_locale():
    """Every locale is complete; a locale that names a fallback is a document of the old format."""
    doc = copy.deepcopy(load("localizations/app/uz.json"))
    doc["metadata"]["fallback"] = "en"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load("schema/localizations.schema.json"))


def test_locale_file_declares_its_own_language():
    for locale in APP_LOCALES:
        assert load(f"localizations/app/{locale}.json")["metadata"]["language"] == locale


@pytest.mark.catalogue
@pytest.mark.parametrize("data_file", list(duality_config.CATALOG_FILES) + LOCALIZATION_FILES)
def test_no_data_file_carries_a_version_or_timestamp(data_file):
    doc = document(data_file)
    for holder in (doc, doc.get("metadata", {})):
        assert "version" not in holder, f"{data_file}: the only version is package.json's"
        assert "lastUpdated" not in holder, f"{data_file}: timestamps are not maintained by hand"


@pytest.mark.catalogue
@pytest.mark.parametrize("name,where", [("products", None), ("plans", None), ("paywalls", None),
                                        ("localizations", "metadata")])
@pytest.mark.parametrize("field", ["version", "lastUpdated"])
def test_schema_rejects_an_inner_version(name, where, field):
    doc = copy.deepcopy(load("localizations/app/en.json") if name == "localizations" else catalog(f"{name}.json"))
    (doc[where] if where else doc)[field] = "1.0.0"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(doc, load(f"schema/{name}.schema.json"))


@pytest.mark.catalogue
@pytest.mark.parametrize("field", ["gbLimit", "periodMonths", "internalPackageId", "trial"])
def test_schema_requires_the_product_fields_the_app_generators_read(field):
    doc = copy.deepcopy(catalog("products.json"))
    del doc["products"][0][field]
    with pytest.raises(jsonschema.ValidationError, match=field):
        jsonschema.validate(doc, load("schema/products.schema.json"))


@pytest.mark.catalogue
def test_schema_requires_the_referral_block():
    doc = copy.deepcopy(catalog("plans.json"))
    del doc["referral"]
    with pytest.raises(jsonschema.ValidationError, match="referral"):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.catalogue
@pytest.mark.parametrize("field", ["welcomeGb", "recurringMb", "recurringTtlDays"])
def test_schema_requires_the_free_plan_grant(field):
    doc = copy.deepcopy(catalog("plans.json"))
    del doc["plans"]["free"][field]
    with pytest.raises(jsonschema.ValidationError, match=field):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


@pytest.mark.catalogue
def test_schema_rejects_a_field_the_free_plan_does_not_have():
    """`gbPerWeek` was removed in 4.0.0; nothing reads a field the schema does not name."""
    doc = copy.deepcopy(catalog("plans.json"))
    doc["plans"]["free"]["gbPerWeek"] = 1
    with pytest.raises(jsonschema.ValidationError, match="gbPerWeek"):
        jsonschema.validate(doc, load("schema/plans.schema.json"))


def test_version_is_defined_once_in_package_json():
    package = load("package.json")
    assert re.fullmatch(r"\d+\.\d+\.\d+", package["version"])
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert not re.search(r'^version\s*=', pyproject, flags=re.M), "pyproject must not hold a version"
    assert 'dynamic = ["version"]' in pyproject
    assert 'path = "package.json"' in pyproject
    assert duality_config.version() == package["version"]


def test_hatch_version_pattern_finds_the_package_json_version():
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    pattern = re.search(r"^pattern = '(.+)'$", pyproject, flags=re.M).group(1)
    found = re.search(pattern, (REPO / "package.json").read_text(encoding="utf-8"), flags=re.M)
    assert found.group("version") == load("package.json")["version"]


def test_changelog_has_an_entry_for_the_current_version():
    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## {load('package.json')['version']}" in changelog
