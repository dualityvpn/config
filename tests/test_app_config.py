"""Both apps get the config's values as constants: the shared rules, then each platform's rendering."""
import copy
import re
from dataclasses import replace

import pytest

from conftest import documents_of
from duality_config.catalog import Parameters, Plans, Product
from duality_config.tools.generators.app_config import AppConfigSource, Identifiers, UniqueNames
from duality_config.tools.generators.dart_config import DartConfig, DartLiterals
from duality_config.tools.generators.ios_config import SwiftConfig, SwiftLiterals

pytestmark = pytest.mark.catalogue

# platform -> its config generator, the store whose ids the app looks up.
PLATFORMS = {"ios": (SwiftConfig, "appStore"), "flutter": (DartConfig, "playStore")}
NOTHING_RESERVED = frozenset()


@pytest.fixture(scope="module")
def source(documents):
    """The shared rules over the catalogue in use, with no reserved word."""
    return AppConfigSource(documents, NOTHING_RESERVED)


@pytest.fixture(scope="module")
def swift(documents):
    return SwiftConfig(documents).render()


@pytest.fixture(scope="module")
def dart(documents):
    return DartConfig(documents).render()


@pytest.fixture(params=sorted(PLATFORMS))
def platform(request):
    """(generate from three documents, generator class, store) of one platform."""
    generator, store = PLATFORMS[request.param]
    return (lambda products, plans, paywalls: generator(documents_of(products, plans, paywalls)).render(),
            generator, store)


def changed_config(products_doc, plans_doc):
    """The config with two numbers changed, and a product and a plan it does not have."""
    products, plans = copy.deepcopy(products_doc), copy.deepcopy(plans_doc)
    small = next(p for p in products["products"] if p["id"] == "bandwidth_small")
    small["gbLimit"] = 21
    plans["referral"]["rewardGb"] = 20
    plans["plans"]["family"] = {"name": "Family", "maxDevices": 12, "priority": True, "ratio": 1.5}
    products["products"].append({**small, "id": "family_yearly", "gbLimit": None,
                                 "productType": "subscription", "periodMonths": 12,
                                 "stores": {**small["stores"], "appStore": "family.year", "playStore": "family.year"}})
    return products, plans


# --- the shared rules (duality_config/tools/generators/app_config.py) -------------

def test_a_config_name_makes_one_identifier(products, plans_doc):
    identifiers = Identifiers(NOTHING_RESERVED)
    assert identifiers.lower_camel("basic_yearly") == "basicYearly"
    assert identifiers.lower_camel("max-devices") == "maxDevices"
    assert identifiers.lower_camel("oneTime") == "oneTime"
    assert identifiers.upper_camel("oneTime") == "OneTime"
    for not_a_name in ("", "__", "2weeks"):
        with pytest.raises(ValueError, match="does not make an identifier"):
            identifiers.lower_camel(not_a_name)
    with pytest.raises(ValueError, match="reserved word 'default'"):
        Identifiers(frozenset({"default"})).lower_camel("default")
    with pytest.raises(ValueError, match="reserved word 'Self'"):
        Identifiers(frozenset({"Self"})).upper_camel("self")
    assert Identifiers(frozenset({"default"})).upper_camel("default") == "Default"
    # Every name the config has today makes one.
    for name in [p["id"] for p in products] + list(plans_doc["plans"]) + list(plans_doc["referral"]):
        assert re.fullmatch(r"[a-z][A-Za-z0-9]*", identifiers.lower_camel(name))


def test_duplicates_are_named():
    UniqueNames.require(["a", "b", "c"], "thing")
    with pytest.raises(ValueError, match="duplicate thing: a, c$"):
        UniqueNames.require(["c", "a", "b", "a", "c"], "thing")


def test_products_come_in_id_order_whatever_the_file_order(source, documents, products_doc):
    in_order = source.products()
    assert [p.id for p in in_order] == sorted(p["id"] for p in products_doc["products"])
    assert replace(documents, products=documents.products[::-1]).sorted_products() == in_order


def test_a_product_number_is_a_whole_number(products):
    product = Product.from_document({**products[0], "gbLimit": 15})
    assert product.gb_limit == 15
    assert Product.from_document({**products[0], "gbLimit": None}).gb_limit is None
    for value in (1.5, "15"):
        with pytest.raises(TypeError):
            Product.from_document({**products[0], "gbLimit": value})
    for value in (None, 1.5, "15"):
        with pytest.raises(TypeError):
            Product.from_document({**products[0], "periodMonths": value})


def test_constants_are_the_int_bool_and_float_fields(source, documents):
    fields = {"name": "Family", "max_devices": 12, "priority": True, "ratio": 1.5,
              "features": ["a"], "nested": {"count": 1}, "nothing": None}
    assert [(c.name, c.type, c.literal) for c in source.constants(Parameters.from_document(fields))] == [
        ("maxDevices", int, "12"), ("priority", bool, "true"), ("ratio", float, "1.5")]
    with pytest.raises(ValueError, match="duplicate constant name: maxDevices"):
        source.constants(Parameters.from_document({"max_devices": 1, "maxDevices": 2}))
    with pytest.raises(ValueError, match="reserved word 'class'"):
        AppConfigSource(documents, frozenset({"class"})).constants(Parameters.from_document({"class": 1}))
    with pytest.raises(ValueError, match="ratio"):
        source.constants(Parameters.from_document({"ratio": float("nan")}))


def test_every_plan_and_every_scalar_field_of_the_config_is_a_constant(source, documents, plans_doc):
    def expected(fields):
        return {name: str(value).lower() if isinstance(value, bool) else repr(value)
                for name, value in fields.items() if type(value) in (bool, int, float)}

    def literals(constants):
        return {constant.name: constant.literal for constant in constants}

    emitted = {plan.name: plan for plan in source.plans()}
    for name, fields in plans_doc["plans"].items():
        if expected(fields):
            assert literals(emitted[name].constants) == expected(fields)
            assert emitted[name].type_name == name[0].upper() + name[1:]
        else:
            # A plan without a number (the one-time packs) has no block.
            assert name not in emitted
    assert len(emitted) >= 3
    assert literals(source.referral_constants()) == expected(plans_doc["referral"])
    twins = replace(documents, plans=Plans.from_document({"plans": {"basic": {"a": 1}, "Basic": {"a": 1}}}))
    with pytest.raises(ValueError, match="duplicate plan name: Basic"):
        AppConfigSource(twins, NOTHING_RESERVED).plans()


# --- rendering, one test per platform ------------------------------------------

def test_swift_has_every_product_and_constant(swift, documents, products, plans_doc):
    source = AppConfigSource(documents, SwiftConfig.KEYWORDS)
    assert swift.count("\n        case ") == len(products)
    for p in products:
        case = source.identifiers.lower_camel(p["id"])
        assert f'        case {case} = "{p["stores"]["appStore"]}"\n' in swift
        size = "nil" if p["gbLimit"] is None else p["gbLimit"]
        assert f'            case .{case}: return {size}\n' in swift
        assert f'            case .{case}: return "{p["internalPackageId"]}"\n' in swift
        trial = (p["trial"] or {}).get("appStore")
        assert f'            case .{case}: return {"nil" if trial is None else chr(34) + trial + chr(34)}\n' in swift

    blocks = {f"        public enum {plan.type_name} {{\n": (plan.constants, " " * 12) for plan in source.plans()}
    blocks["    public enum Referral {\n"] = (source.referral_constants(), " " * 8)
    for opening, (constants, indent) in blocks.items():
        assert swift.split(opening, 1)[1].split("}", 1)[0].rstrip(" ") == "".join(
            f"{indent}public static let {c.name} = {c.literal}\n" for c in constants)
    assert swift.count("public enum ") == len(blocks) + 5  # DualityConfig, Product, Plans, Paywall, Placement


def test_dart_has_every_product_and_constant(dart, documents, products, plans_doc):
    source = AppConfigSource(documents, DartConfig.RESERVED)
    body = dart.split("enum ConfigProduct {")[1].split("const ConfigProduct(")[0]
    values = {name: dict(re.findall(r"(\w+): ([^\n]+),\n", fields))
              for name, fields in re.findall(r"  (\w+)\(\n(.*?)  \)[,;]", body, re.S)}
    assert len(values) == len(products)
    for p in products:
        assert values[source.identifiers.lower_camel(p["id"])] == {
            "id": f"'{p['id']}'",
            "storeProductId": f"'{p['stores']['playStore']}'",
            "accessLevel": f"'{p['accessLevel']}'",
            "isSubscription": "true" if p["productType"] == "subscription" else "false",
            "periodMonths": str(p["periodMonths"]),
            "gbLimit": "null" if p["gbLimit"] is None else str(p["gbLimit"]),
            "trial": "null" if not (p["trial"] or {}).get("playStore") else f"'{p['trial']['playStore']}'",
        }

    blocks = {f"abstract final class Config{plan.type_name}Plan {{\n": plan.constants for plan in source.plans()}
    blocks["abstract final class ConfigReferral {\n"] = source.referral_constants()
    for opening, constants in blocks.items():
        assert dart.split(opening, 1)[1].split("}", 1)[0] == "".join(
            f"  static const {DartLiterals.TYPES[c.type]} {c.name} = {c.literal};\n" for c in constants)
    assert dart.count("abstract final class ") == len(blocks) + 1  # ConfigPaywall


# --- what holds on both platforms ----------------------------------------------

def test_the_generate_command_writes_what_the_generator_returns(generated, swift, dart):
    for directory, output_file, text in (("ios", SwiftConfig.FILE_NAME, swift),
                                         ("flutter", DartConfig.FILE_NAME, dart)):
        assert (generated / directory / output_file).read_text(encoding="utf-8") == text


def test_output_follows_a_changed_config(platform, products_doc, plans_doc, paywalls_doc):
    """Change a number, add a product and a plan: the output has them without a generator change."""
    generate, generator, _ = platform
    small = next(p for p in products_doc["products"] if p["id"] == "bandwidth_small")
    changed = generate(*changed_config(products_doc, plans_doc), paywalls_doc)
    assert changed != generate(products_doc, plans_doc, paywalls_doc)
    expected = {
        SwiftConfig: [
            'case familyYearly = "family.year"\n',
            "case .bandwidthSmall: return 21\n",
            "public static let rewardGb = 20\n",
            ("        public enum Family {\n"
             "            public static let maxDevices = 12\n"
             "            public static let priority = true\n"
             "            public static let ratio = 1.5\n"
             "        }\n"),
        ],
        DartConfig: [
            "  familyYearly(\n    id: 'family_yearly',\n    storeProductId: 'family.year',\n",
            (f"    id: 'bandwidth_small',\n    storeProductId: '{small['stores']['playStore']}',\n"
             "    accessLevel: 'premium',\n    isSubscription: false,\n    periodMonths: 0,\n"
             "    gbLimit: 21,\n"),
            "  static const int rewardGb = 20;\n",
            ("abstract final class ConfigFamilyPlan {\n"
             "  static const int maxDevices = 12;\n"
             "  static const bool priority = true;\n"
             "  static const double ratio = 1.5;\n"
             "}\n"),
        ],
    }[generator]
    for text in expected:
        assert text in changed


def test_output_does_not_depend_on_the_order_of_products(platform, products_doc, plans_doc, paywalls_doc):
    generate = platform[0]
    reordered = {"products": products_doc["products"][::-1]}
    assert generate(reordered, plans_doc, paywalls_doc) == generate(products_doc, plans_doc, paywalls_doc)


def test_names_that_collide_or_are_reserved_are_rejected(platform, products_doc, plans_doc, paywalls_doc):
    generate, generator, store = platform
    reserved = generator.KEYWORDS if generator is SwiftConfig else generator.RESERVED
    first, second = products_doc["products"][:2]
    assert {"default", "class"} <= reserved

    same_name = {"products": [first, {**second, "id": first["id"].replace("_", "-")}]}
    first_name = Identifiers(NOTHING_RESERVED).lower_camel(first["id"])
    with pytest.raises(ValueError, match=f"duplicate product .* name: {first_name}"):
        generate(same_name, plans_doc, paywalls_doc)

    same_store_id = {"products": [first, {**second, "stores": first["stores"]}]}
    with pytest.raises(ValueError, match=f"product id: {re.escape(first['stores'][store])}"):
        generate(same_store_id, plans_doc, paywalls_doc)

    for bad_id in ("default", "class", "2weeks", ""):
        with pytest.raises(ValueError):
            generate({"products": [{**first, "id": bad_id}]}, plans_doc, paywalls_doc)

    reserved_field = {**plans_doc, "referral": {**plans_doc["referral"], "default": 1}}
    with pytest.raises(ValueError, match="reserved word 'default'"):
        generate(products_doc, reserved_field, paywalls_doc)


def test_a_dart_enum_value_cannot_take_a_name_the_enum_has(products_doc, plans_doc, paywalls_doc):
    for taken in ("values", "index", "id", "gb_limit"):
        renamed = {"products": [{**products_doc["products"][0], "id": taken}]}
        with pytest.raises(ValueError, match="reserved word"):
            DartConfig(documents_of(renamed, plans_doc, paywalls_doc)).render()


def test_string_literals_cannot_break_out_of_the_source():
    assert DartLiterals.string("a'b$c\\d") == "'a\\'b\\$c\\\\d'"
    assert SwiftLiterals.string('a"b\\c') == '"a\\"b\\\\c"'
