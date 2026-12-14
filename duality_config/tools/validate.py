"""
Validate the configuration: the documents against their schemas, then the rules, then what the
generators make of it.

    python -m duality_config.tools.validate                  # everything (--all)
    python -m duality_config.tools.validate --catalog DIR    # another catalogue for this run
    python -m duality_config.tools.validate --check-consistency
    python -m duality_config.tools.validate --check-duplicates

The catalogue checked is the one `duality_config.catalog_dir()` resolves (DUALITY_CONFIG_CATALOG,
else the package's example); `--catalog DIR` names another for this run (an operator's own
catalogue), and the generators checked read the same one. Needs jsonschema (the dev group of pyproject.toml).
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Optional

import duality_config
from duality_config.catalog import InstalledConfig
from duality_config.rules import ConfigUnderCheck, Rule, Rules, Violation
from duality_config.strings import LocalizationsReader

from .generated_check import GeneratedOutputCheck
from .generators.orchestrator import Generation
from .schema_check import SchemaCheck


class ValidateCommand:
    """The command line: resolves the catalogue, runs the checks the options ask for, prints, sets the exit code."""

    def __init__(self, root: Optional[Path] = None):
        """
        Args:
            root: The directory holding `schema/` and `localizations/`; the package's own by default
        """
        self.root = root or duality_config._data_root()
        self.passed: list[str] = []
        self.skipped: list[str] = []

    @staticmethod
    def parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(description='Validate the configuration')
        parser.add_argument('--all', action='store_true', help='Every check (the default)')
        parser.add_argument('--products', action='store_true', help='products.json against its schema')
        parser.add_argument('--plans', action='store_true', help='plans.json against its schema')
        parser.add_argument('--localizations', action='store_true', help='The app locales against their schema')
        parser.add_argument('--check-duplicates', action='store_true', help='Missing and extra keys of the locales')
        parser.add_argument('--check-consistency', action='store_true', help='The rules of products and plans')
        parser.add_argument('--check-generated', action='store_true', help='Run the generators and check their output')
        parser.add_argument('--catalog', type=Path, metavar='DIR',
                            help='Validate the catalogue in DIR (products.json, plans.json, paywalls.json) '
                                 'instead of the one DUALITY_CONFIG_CATALOG or the package names')
        return parser

    def rules(self, rules: tuple[Rule, ...]) -> list[Violation]:
        try:
            config = ConfigUnderCheck.read(self.root, duality_config.catalog_dir())
        except (KeyError, TypeError, ValueError) as e:
            return [Violation("documents", f"the documents could not be read: {e!r}")]
        return Rules.run(rules, config)

    def generated(self) -> list[Violation]:
        check = GeneratedOutputCheck(Generation(InstalledConfig.documents(), LocalizationsReader(self.root)), self.root)
        violations = check.check()
        self.passed += check.passed
        self.skipped += check.skipped
        return violations

    def violations(self, args: argparse.Namespace, schemas: SchemaCheck) -> list[Violation]:
        """Every violation the options ask for. The rules and the generators run on schema-valid documents only."""
        documents = schemas.everything() if args.all else []
        if args.products:
            documents += schemas.catalogue("products")
        if args.plans:
            documents += schemas.catalogue("plans")
        if args.localizations:
            documents += schemas.app_strings()
        found = schemas.check(documents)
        if args.all and not found:
            found += self.rules(Rules.configuration()) + self.generated()
        if args.check_consistency:
            found += schemas.check(schemas.catalogue("products", "plans", "paywalls")) or self.rules(Rules.CATALOGUE)
        if args.check_generated:
            found += self.generated()
        if args.check_duplicates:
            found += self.rules(Rules.LOCALES)
        return found

    def report(self, violations: list[Violation]) -> int:
        for line in self.passed:
            print(f"  ✓ {line}")
        for line in self.skipped:
            print(f"  ⚠ {line}")
        for violation in (v for v in violations if v.accepted):
            print(f"  ⚠ {violation}")
        failures = [violation for violation in violations if not violation.accepted]
        if not failures:
            print("\n✓ All validations passed!")
            return 0
        print(f"\n✗ Validation failed with {len(failures)} errors")
        for violation in failures:
            print(f"  - {violation}")
        return 1

    def run(self, argv: Optional[list[str]] = None) -> int:
        args = self.parser().parse_args(argv)
        if args.catalog is not None:
            # An explicit override of the resolver for this run (and the generators it checks).
            os.environ[duality_config.CATALOG_ENV] = str(args.catalog.resolve())
            InstalledConfig.forget()
        try:
            for name in duality_config.CATALOG_FILES:
                duality_config.catalog_path(name)
        except duality_config.CatalogNotFound as e:
            print(f"✗ {e}", file=sys.stderr)
            return 1
        print(f"Catalogue: {duality_config.catalog_dir()}\n")
        if not any([args.products, args.plans, args.localizations, args.check_duplicates,
                    args.check_consistency, args.check_generated]):
            args.all = True
        return self.report(self.violations(args, SchemaCheck(self.root, duality_config.catalog_dir())))


if __name__ == '__main__':
    sys.exit(ValidateCommand().run())
