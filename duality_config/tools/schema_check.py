"""JSON Schema validation of the documents: the one tool that needs jsonschema, imported when it runs."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from duality_config.rules import Violation
from duality_config.strings import ReleaseText


class SchemaCheck:
    """Every document of a configuration against its schema in `<root>/schema`."""

    MISSING_JSONSCHEMA = ("jsonschema is not installed, so no document is validated against its schema "
                          "(pip install -r requirements-dev.txt)")

    def __init__(self, root: Path, catalog_dir: Path):
        """
        Args:
            root: The directory holding `schema/` and `localizations/`
            catalog_dir: The directory of the catalogue's documents
        """
        self.schemas = root / "schema"
        self.localizations = root / "localizations"
        self.catalog_dir = catalog_dir

    def catalogue(self, *names: str) -> list[tuple[Path, str]]:
        """(document, schema name) of the named documents of the catalogue (`products`, `plans`, `paywalls`)."""
        return [(self.catalog_dir / f"{name}.json", name) for name in names]

    def app_strings(self) -> list[tuple[Path, str]]:
        """Every app locale and the rules of the paywall copy."""
        return ([(path, "localizations") for path in sorted((self.localizations / "app").glob("*.json"))]
                + [(self.localizations / "app" / "rules" / "paywall.json", "paywall-rules")])

    def store(self) -> list[tuple[Path, str]]:
        store = self.localizations / "store"
        return ([(store / "store.json", "store")]
                + [(path, "store-locale") for path in sorted((store / "locales").glob("*.json"))]
                + [(path, "store-texts") for kind in ReleaseText.KINDS for path in sorted((store / kind).glob("*.json"))])

    def everything(self) -> list[tuple[Path, str]]:
        return self.catalogue("products", "plans") + self.app_strings() + self.store() + self.catalogue("paywalls")

    @staticmethod
    def _read(path: Path) -> Any:
        return json.loads(path.read_text(encoding="utf-8"))

    def check(self, documents: list[tuple[Path, str]]) -> list[Violation]:
        """A violation for every document that is missing, is not JSON, or does not match its schema."""
        try:
            import jsonschema
        except ImportError:
            return [Violation("jsonschema", self.MISSING_JSONSCHEMA)]

        violations = []
        for path, schema_name in documents:
            schema_path = self.schemas / f"{schema_name}.schema.json"
            if not path.exists():
                violations.append(Violation(path.name, f"File not found: {path}"))
            elif not schema_path.exists():
                violations.append(Violation(path.name, f"Schema not found: {schema_path}"))
            else:
                try:
                    jsonschema.validate(self._read(path), self._read(schema_path))
                except json.JSONDecodeError as e:
                    violations.append(Violation(path.name, f"{path.name}: Invalid JSON - {e}"))
                except jsonschema.ValidationError as e:
                    violations.append(Violation(path.name, f"{path.name}: Schema validation failed - {e.message}"))
        return violations
