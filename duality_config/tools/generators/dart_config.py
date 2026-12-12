"""
The Flutter app's Dart constants of the catalogue: `product_config.dart`.

The app reads product ids, free trials, data pack sizes, device counts and referral rewards from
the generated `ConfigProduct` enum and `Config<Plan>Plan` / `ConfigReferral` classes, and its
paywall placements and tags from `ConfigPaywallPlacement` and `ConfigPaywall`, and holds no copy
of its own.
"""
from __future__ import annotations

from typing import Callable, Optional

from duality_config.catalog import CatalogDocuments, Product

from .app_config import AppConfigSource, Constant, Identifiers, UniqueNames
from .flutter_arb import FlutterArb


class DartLiterals:
    """Dart source text of config values."""

    TYPES = {bool: 'bool', int: 'int', float: 'double'}

    @staticmethod
    def string(value: str) -> str:
        """A Dart single-quoted literal; `$` would start an interpolation, so escape it."""
        escaped = value.replace('\\', '\\\\').replace("'", "\\'").replace('$', '\\$')
        return f"'{escaped}'"

    @staticmethod
    def optional_int(value: Optional[int]) -> str:
        return 'null' if value is None else str(value)

    @classmethod
    def optional_string(cls, value: Optional[str]) -> str:
        return 'null' if value is None else cls.string(value)


class DartConfig:
    """Renders `product_config.dart` of a catalogue."""

    FILE_NAME = 'product_config.dart'
    RESERVED = frozenset({
        'assert', 'break', 'case', 'catch', 'class', 'const', 'continue', 'default', 'do', 'else',
        'enum', 'extends', 'false', 'final', 'finally', 'for', 'if', 'in', 'is', 'new', 'null',
        'rethrow', 'return', 'super', 'switch', 'this', 'throw', 'true', 'try', 'var', 'void',
        'while', 'with',
        # Members every class has; a static constant cannot take their names.
        'hashCode', 'noSuchMethod', 'runtimeType', 'toString',
    })

    # The fields of a ConfigProduct: Dart type, name, doc comment, literal for a product.
    PRODUCT_FIELDS: tuple[tuple[str, str, str, Callable[[Product], str]], ...] = (
        ('String', 'id', "Product id in config/products.json.",
         lambda product: DartLiterals.string(product.id)),
        ('String', 'storeProductId', "Google Play product id (`stores.playStore`).",
         lambda product: DartLiterals.string(product.stores.play_store)),
        ('String', 'accessLevel', "Access level the product grants (`accessLevel`).",
         lambda product: DartLiterals.string(product.access_level)),
        ('bool', 'isSubscription', "True for `productType: subscription`, false for one-time packages.",
         lambda product: Constant.bool_literal(product.is_subscription)),
        ('int', 'periodMonths', "Billing period in months; 0 for one-time packages.",
         lambda product: str(product.period_months)),
        ('int?', 'gbLimit', "Data included, in GB; null when the product is unlimited.",
         lambda product: DartLiterals.optional_int(product.gb_limit)),
        ('String?', 'trial', "Google Play free trial of a new subscriber (ISO 8601, e.g. P7D); null when there is none.",
         lambda product: DartLiterals.optional_string(product.trial.play_store if product.trial else None)),
    )

    PRODUCT_LOOKUP = """\
  /// The product sold under [storeProductId], or null when there is none.
  static ConfigProduct? fromStoreProductId(String? storeProductId) {
    for (final product in values) {
      if (product.storeProductId == storeProductId) return product;
    }
    return null;
  }
}
"""

    # Names `ConfigProduct` has already; an enum value cannot take one.
    PRODUCT_MEMBERS = frozenset({'values', 'index', 'fromStoreProductId'} | {field[1] for field in PRODUCT_FIELDS})

    PLACEMENT_LOOKUP = """\
  /// Every tag of the layout -> the ARB key of the string it shows, the title included.
  Map<String, String> get tags => {...ConfigPaywall.tags, ConfigPaywall.titleTag: titleKey};

  /// The placement with the Adapty placement id [id], or null when there is none.
  static ConfigPaywallPlacement? fromId(String? id) {
    for (final placement in values) {
      if (placement.id == id) return placement;
    }
    return null;
  }
}
"""

    # Names `ConfigPaywallPlacement` has already; an enum value cannot take one.
    PLACEMENT_MEMBERS = frozenset({'values', 'index', 'id', 'titleKey', 'adaptyPaywallId', 'products',
                                   'highlightedProduct', 'tags', 'fromId'})

    def __init__(self, documents: CatalogDocuments):
        self.documents = documents
        self.source = AppConfigSource(documents, self.RESERVED)
        self.product_identifiers = Identifiers(self.RESERVED | self.PRODUCT_MEMBERS)

    def files(self) -> dict[str, str]:
        return {self.FILE_NAME: self.render()}

    def product_enum(self, products: tuple[Product, ...]) -> list[str]:
        """`enum ConfigProduct`, one value per product."""
        names = [self.product_identifiers.lower_camel(product.id) for product in products]
        UniqueNames.require(names, 'product enum name')
        UniqueNames.require([product.stores.play_store for product in products], 'Play Store product id')

        lines = ["/// The products of config/products.json.", "enum ConfigProduct {"]
        for name, product in zip(names, products):
            lines.append(f"  {name}(")
            lines += [f"    {field}: {literal(product)}," for _, field, _, literal in self.PRODUCT_FIELDS]
            lines.append("  ),")
        lines[-1] = "  );"
        lines += ["", "  const ConfigProduct({"]
        lines += [f"    required this.{field}," for _, field, _, _ in self.PRODUCT_FIELDS]
        lines.append("  });")
        for dart_type, field, doc, _ in self.PRODUCT_FIELDS:
            lines += ["", f"  /// {doc}", f"  final {dart_type} {field};"]
        return lines + [""] + self.PRODUCT_LOOKUP.splitlines()

    @staticmethod
    def constants_class(class_name: str, doc: str, constants: tuple[Constant, ...]) -> list[str]:
        """A class that only holds the given constants."""
        lines = [f"/// {doc}", f"abstract final class {class_name} {{"]
        lines += [f"  static const {DartLiterals.TYPES[constant.type]} {constant.name} = {constant.literal};"
                  for constant in constants]
        return lines + ["}"]

    @staticmethod
    def dart_map(name: str, value_type: str, entries: dict[str, str]) -> list[str]:
        """A const map of string keys; the entries are already Dart literals."""
        lines = [f"  static const Map<String, {value_type}> {name} = {{"]
        lines += [f"    {DartLiterals.string(key)}: {value}," for key, value in entries.items()]
        return lines + ["  };"]

    def paywall_blocks(self, value_of: dict[str, str]) -> list[list[str]]:
        """`enum ConfigPaywallPlacement` and `ConfigPaywall`, the tag map.

        `value_of` maps a config product id to its `ConfigProduct` value name. A tag maps to the
        ARB key (`paywallFeature1`), the name the app's `S` has.
        """
        tags = self.source.tags()
        placements = AppConfigSource(self.documents, self.RESERVED | self.PLACEMENT_MEMBERS).placements()

        lines = ["/// The paywall placements of config/paywalls.json; [id] is the Adapty placement id.",
                 "enum ConfigPaywallPlacement {"]
        for app_placement in placements:
            placement = app_placement.placement
            products = ", ".join(f"ConfigProduct.{value_of[p]}" for p in placement.product_ids)
            lines += [f"  {app_placement.name}(",
                      f"    id: {DartLiterals.string(placement.id)},",
                      f"    titleKey: {DartLiterals.string(FlutterArb.arb_key(placement.title_key))},",
                      f"    adaptyPaywallId: {DartLiterals.optional_string(placement.adapty_paywall_id)},",
                      f"    products: [{products}],",
                      f"    highlightedProduct: ConfigProduct.{value_of[app_placement.highlighted]},",
                      "  ),"]
        lines[-1] = "  );"
        lines += ["",
                  "  const ConfigPaywallPlacement({",
                  "    required this.id,",
                  "    required this.titleKey,",
                  "    required this.adaptyPaywallId,",
                  "    required this.products,",
                  "    required this.highlightedProduct,",
                  "  });",
                  "",
                  "  /// Adapty placement id.",
                  "  final String id;",
                  "",
                  "  /// ARB key of the string the title tag shows.",
                  "  final String titleKey;",
                  "",
                  "  /// The Adapty paywall assigned to the placement; null until there is one.",
                  "  final String? adaptyPaywallId;",
                  "",
                  "  /// The products of the paywall in display order.",
                  "  final List<ConfigProduct> products;",
                  "",
                  "  /// The product the paywall selects first.",
                  "  final ConfigProduct highlightedProduct;",
                  ""]
        lines += self.PLACEMENT_LOOKUP.splitlines()

        tag_map = ["/// The custom tags of the paywall layouts (config/paywalls.json).",
                   "abstract final class ConfigPaywall {",
                   "  /// The tag of the paywall title; each placement maps it to its own string.",
                   f"  static const String titleTag = {DartLiterals.string(self.documents.paywalls.title_tag)};",
                   "",
                   "  /// Every other tag of a layout -> the ARB key of the string it shows."]
        tag_map += self.dart_map('tags', 'String', {tag.tag: DartLiterals.string(FlutterArb.arb_key(tag.key))
                                                    for tag in tags})
        tag_map += ["", "  /// Tags whose string is filled from this product in the store (trial, price, saving)."]
        tag_map += self.dart_map('tagProducts', 'ConfigProduct', {tag.tag: f"ConfigProduct.{value_of[tag.product]}"
                                                                  for tag in tags if tag.product})
        return [lines, tag_map + ["}"]]

    def render(self) -> str:
        """The Dart source of the catalogue."""
        products = self.source.products()
        blocks = [list(self.source.HEADER), self.product_enum(products)]
        blocks += [self.constants_class(f"Config{plan.type_name}Plan", f"config/plans.json `plans.{plan.name}`.",
                                        plan.constants)
                   for plan in self.source.plans()]
        blocks.append(self.constants_class("ConfigReferral", "config/plans.json `referral`.",
                                           self.source.referral_constants()))
        value_of = {product.id: self.product_identifiers.lower_camel(product.id) for product in products}
        blocks += self.paywall_blocks(value_of)
        return '\n\n'.join('\n'.join(block) for block in blocks) + '\n'
