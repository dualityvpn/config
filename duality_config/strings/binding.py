"""The config values a string may be filled from, by their path (`plans.basic.maxDevices`)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Union

# A JSON document as `json.loads` returns it.
JsonValue = Union[None, bool, int, float, str, list["JsonValue"], dict[str, "JsonValue"]]
# A value a binding resolves to: one number, flag or text of the config.
ConfigScalar = Union[bool, int, float, str]


class BindingError(LookupError):
    """A string is bound to a config path that does not resolve to a value."""


@dataclass(frozen=True)
class BindingContext:
    """
    The roots a binding path starts from: `plans.<plan>.<field>` (plans.json `plans`),
    `referral.<field>` (plans.json `referral`) and `products.<config product id>.<field>`
    (products.json). Built once per catalogue.
    """

    plans: Mapping[str, JsonValue] = field(default_factory=dict)
    referral: Mapping[str, JsonValue] = field(default_factory=dict)
    products: Mapping[str, JsonValue] = field(default_factory=dict)

    @classmethod
    def from_documents(cls, plans_doc: Mapping[str, JsonValue],
                       products_doc: Optional[Mapping[str, JsonValue]] = None) -> "BindingContext":
        """The context of the catalogue's documents as their files hold them."""
        products = (products_doc or {}).get("products", [])
        return cls(
            plans=plans_doc.get("plans", {}),
            referral=plans_doc.get("referral", {}),
            products={product["id"]: product for product in products},
        )

    def resolve(self, path: str) -> ConfigScalar:
        """The value at a dotted path; BindingError when the path does not end on a single value."""
        node: JsonValue = {"plans": dict(self.plans), "referral": dict(self.referral), "products": dict(self.products)}
        for part in path.split("."):
            if not isinstance(node, Mapping) or part not in node:
                raise BindingError(f"config path {path!r} does not exist (at {part!r})")
            node = node[part]
        if node is None or isinstance(node, (Mapping, list)):
            raise BindingError(f"config path {path!r} does not hold a single value")
        return node

    def values(self, bindings: Mapping[str, str]) -> dict[str, ConfigScalar]:
        """One string's {placeholder: config path} bindings resolved to values."""
        return {name: self.resolve(path) for name, path in bindings.items()}
