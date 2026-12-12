"""
The iOS app's Swift constants of the catalogue: `DualityConfig.swift`.

The app reads product ids, free trials, data pack sizes, device counts, referral rewards and its
paywall placements and tags from the generated `DualityConfig` enum and holds no copy of its own.
The same values fill the runtime placeholders of the generated .strings files.
"""
from __future__ import annotations

from typing import Callable, Optional

from duality_config.catalog import CatalogDocuments, Product

from .app_config import AppConfigSource, AppPlacement, Constant, UniqueNames


class SwiftLiterals:
    """Swift source text of config values."""

    @staticmethod
    def string(value: str) -> str:
        return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'

    @staticmethod
    def optional_int(value: Optional[int]) -> str:
        return 'nil' if value is None else str(value)

    @classmethod
    def optional_string(cls, value: Optional[str]) -> str:
        return 'nil' if value is None else cls.string(value)


class SwiftConfig:
    """Renders `DualityConfig.swift` of a catalogue."""

    FILE_NAME = 'DualityConfig.swift'
    KEYWORDS = frozenset({
        'associatedtype', 'class', 'deinit', 'enum', 'extension', 'fileprivate', 'func', 'import',
        'init', 'inout', 'internal', 'let', 'open', 'operator', 'private', 'protocol', 'public',
        'rethrows', 'static', 'struct', 'subscript', 'typealias', 'var', 'break', 'case', 'continue',
        'default', 'defer', 'do', 'else', 'fallthrough', 'for', 'guard', 'if', 'in', 'repeat',
        'return', 'switch', 'where', 'while', 'as', 'catch', 'false', 'is', 'nil', 'super', 'self',
        'Self', 'throw', 'throws', 'true', 'try', 'Type', 'Protocol',
    })

    # The properties of a DualityConfig.Product: declaration, doc comment, literal for a product.
    PRODUCT_PROPERTIES: tuple[tuple[str, str, Callable[[Product], str]], ...] = (
        ('gbLimit: Int?', "Data the product grants, in GB; nil when it is unlimited.",
         lambda product: SwiftLiterals.optional_int(product.gb_limit)),
        ('internalPackageId: String', "The backend package the product grants.",
         lambda product: SwiftLiterals.string(product.internal_package_id)),
        ('trial: String?', "The App Store free trial of a new subscriber (ISO 8601, e.g. P7D); nil when there is none.",
         lambda product: SwiftLiterals.optional_string(product.trial.app_store if product.trial else None)),
    )

    def __init__(self, documents: CatalogDocuments):
        self.source = AppConfigSource(documents, self.KEYWORDS)

    def files(self) -> dict[str, str]:
        return {self.FILE_NAME: self.render()}

    @staticmethod
    def switch_property(declaration: str, comment: str, returns: dict[str, str],
                        indent: str = "        ") -> list[str]:
        """A computed property that returns the given literal for each case."""
        lines = [f"{indent}/// {comment}",
                 f"{indent}public var {declaration} {{",
                 f"{indent}    switch self {{"]
        lines += [f"{indent}    case .{case}: return {literal}" for case, literal in returns.items()]
        lines += [f"{indent}    }}", f"{indent}}}"]
        return lines

    @staticmethod
    def constants_enum(name: str, constants: tuple[Constant, ...], indent: str) -> list[str]:
        """A caseless enum that only holds the given constants; Swift infers Int, Bool and Double."""
        lines = [f"{indent}public enum {name} {{"]
        lines += [f"{indent}    public static let {constant.name} = {constant.literal}" for constant in constants]
        return lines + [f"{indent}}}"]

    @staticmethod
    def dictionary(name: str, entries: dict[str, str], value_type: str) -> list[str]:
        """A static dictionary of string keys; the entries are already Swift literals."""
        lines = [f"        public static let {name}: [String: {value_type}] = ["]
        lines += [f"            {SwiftLiterals.string(key)}: {value}," for key, value in entries.items()]
        return lines + ["        ]"]

    def paywall_enum(self, case_of: dict[str, str]) -> list[str]:
        """`DualityConfig.Paywall`: the title tag, the tag map and one `Placement` case per placement.

        `case_of` maps a config product id to its `Product` case.
        """
        tags = self.source.tags()
        placements = self.source.placements()
        lines = [
            "    /// Paywall placements and the custom tags of their Adapty layouts (config/paywalls.json).",
            "    public enum Paywall {",
            "        /// The tag of the paywall title; each placement maps it to its own string.",
            f"        public static let titleTag = {SwiftLiterals.string(self.source.documents.paywalls.title_tag)}",
            "",
            "        /// Every other tag of a layout -> the key of the app string it shows.",
        ]
        lines += self.dictionary('tags', {tag.tag: SwiftLiterals.string(tag.key) for tag in tags}, 'String')
        lines += ["", "        /// Tags whose string is filled from this product in the store (trial, price, saving)."]
        lines += self.dictionary('tagProducts', {tag.tag: f".{case_of[tag.product]}" for tag in tags if tag.product},
                                 'Product')
        lines += ["",
                  "        /// One case per Adapty placement. The raw value is the placement id.",
                  "        public enum Placement: String, CaseIterable {"]
        lines += [f"            case {placement.name} = {SwiftLiterals.string(placement.placement.id)}"
                  for placement in placements]
        properties: tuple[tuple[str, str, Callable[[AppPlacement], str]], ...] = (
            ('titleKey: String', "The key of the string the title tag shows.",
             lambda placement: SwiftLiterals.string(placement.placement.title_key)),
            ('adaptyPaywallId: String?', "The Adapty paywall assigned to the placement; nil until there is one.",
             lambda placement: SwiftLiterals.optional_string(placement.placement.adapty_paywall_id)),
            ('products: [Product]', "The products of the paywall in display order.",
             lambda placement: "[" + ", ".join(f".{case_of[p]}" for p in placement.placement.product_ids) + "]"),
            ('highlightedProduct: Product', "The product the paywall selects first.",
             lambda placement: f".{case_of[placement.highlighted]}"),
        )
        for declaration, comment, literal in properties:
            lines.append("")
            lines += self.switch_property(declaration, comment,
                                          {placement.name: literal(placement) for placement in placements},
                                          "            ")
        lines += [
            "",
            "            /// Every tag of the layout -> the key of the app string it shows, the title included.",
            "            public var tags: [String: String] {",
            "                Paywall.tags.merging([Paywall.titleTag: titleKey]) { _, title in title }",
            "            }",
            "        }",
            "    }",
        ]
        return lines

    def render(self) -> str:
        """The Swift source of the catalogue."""
        products = self.source.products()
        cases = [self.source.identifiers.lower_camel(product.id) for product in products]
        UniqueNames.require(cases, 'product case name')
        # The App Store ids are the raw values of the cases, which Swift requires to differ.
        UniqueNames.require([product.stores.app_store for product in products], 'App Store product id')

        lines = list(self.source.HEADER) + [
            "",
            "/// Products, plan parameters and paywalls of duality-config.",
            "public enum DualityConfig {",
            "",
            "    /// One case per product. The raw value is the App Store product id.",
            "    public enum Product: String, CaseIterable {",
        ]
        lines += [f"        case {case} = {SwiftLiterals.string(product.stores.app_store)}"
                  for case, product in zip(cases, products)]
        for declaration, comment, literal in self.PRODUCT_PROPERTIES:
            lines.append("")
            lines += self.switch_property(declaration, comment,
                                          {case: literal(product) for case, product in zip(cases, products)})
        lines += ["    }", "", "    public enum Plans {"]
        for index, plan in enumerate(self.source.plans()):
            if index:
                lines.append("")
            lines += self.constants_enum(plan.type_name, plan.constants, "        ")
        lines += ["    }", ""]
        lines += self.constants_enum('Referral', self.source.referral_constants(), "    ")
        lines.append("")
        lines += self.paywall_enum({product.id: case for case, product in zip(cases, products)})
        lines += ["}", ""]
        return '\n'.join(lines)
