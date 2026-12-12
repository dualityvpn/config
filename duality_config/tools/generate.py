"""
Generate the files every platform gets from the catalogue and the strings.

    python -m duality_config.tools.generate --all --output-dir ./generated
    python -m duality_config.tools.generate --platforms ios flutter --output-dir /tmp/gen
    python -m duality_config.tools.generate --all --dry-run
    python -m duality_config.tools.generate --all --require-own-catalog   # a release build: never the example

Run from the repository root, or anywhere with the package importable. The catalogue (products,
plans, paywalls) is the one `duality_config.catalog_dir()` resolves: DUALITY_CONFIG_CATALOG when it
is set, else the package's example.

Generated files are not committed here: the consumers commit them, so a change to a string, a
config number or a generator shows in the consumer's diff.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

import duality_config

from .generators.orchestrator import ExampleCatalogRefused, Generation


class GenerateCommand:
    """The command line: resolves the catalogue, runs the generators, writes their files."""

    DEFAULT_OUTPUT = Path("generated")

    @staticmethod
    def parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(description='Generate platform-specific files from the config')
        parser.add_argument('--platforms', nargs='+', choices=Generation.PLATFORMS, help='Platforms to generate for')
        parser.add_argument('--all', action='store_true', help='Generate for all platforms')
        parser.add_argument('--output-dir', type=Path,
                            help='Output directory; with several platforms each gets a directory of its name '
                                 '(default: ./generated/<platform>)')
        parser.add_argument('--dry-run', action='store_true', help='List the files without writing any')
        parser.add_argument('--require-own-catalog', action='store_true',
                            help="Fail when the catalogue in use is the package's example catalogue "
                                 "(release builds of the apps, so they never ship example values)")
        return parser

    @classmethod
    def output_directory(cls, platform: str, output_dir: Optional[Path], several: bool) -> Path:
        """Where a platform's files go: --output-dir itself for one platform, a directory per platform for several."""
        if output_dir is None:
            return cls.DEFAULT_OUTPUT / platform
        return output_dir / platform if several else output_dir

    def generate(self, generation: Generation, platforms: tuple[str, ...], output_dir: Optional[Path],
                 dry_run: bool) -> int:
        for platform in platforms:
            directory = self.output_directory(platform, output_dir, len(platforms) > 1)
            print(f"\n=== {platform} -> {directory}")
            if dry_run:
                for relative in generation.files(platform):
                    print(f"  [dry-run] {directory / relative}")
            else:
                for path in generation.write(platform, directory):
                    print(f"  ✓ {path}")
        print("\n✓ All files generated successfully!" + (" (dry-run)" if dry_run else ""))
        return 0

    def run(self, argv: Optional[list[str]] = None) -> int:
        parser = self.parser()
        args = parser.parse_args(argv)
        try:
            catalog = Generation.resolve_catalog(args.require_own_catalog)
        except (duality_config.CatalogNotFound, ExampleCatalogRefused) as e:
            print(f"✗ {e}")
            return 1
        print(f"Catalogue: {catalog}")
        if not (args.platforms or args.all):
            print("Error: Specify --platforms or --all")
            parser.print_help()
            return 1

        try:
            generation = Generation.of_catalog_in_use()
            platforms = Generation.PLATFORMS if args.all else tuple(args.platforms)
            return self.generate(generation, platforms, args.output_dir, args.dry_run)
        except (ValueError, LookupError) as e:
            print(f"\n✗ A generator failed: {e}")
            return 1


if __name__ == '__main__':
    sys.exit(GenerateCommand().run())
