"""
Export the English fallback texts of the paywall tags for Adapty's localisation import.

An Adapty layout holds custom tags (`<PW_F1/>`) that the apps fill at runtime; the fallback is
what a tag shows when an app cannot fill it. This writes one row per tag of each placement in the
TSV format Adapty imports: UTF-8, tab-separated, columns `id`, `Screen`, then one per locale (here
only the reference locale, English). `id` is the tag, `Screen` the placement id.

The text is the English app string with the config numbers filled in. A tag whose string needs
runtime values from the store (trial length, price, saving) gets an empty fallback: the raw
placeholder would show instead.

    python -m duality_config.tools.generators.adapty_tsv
    python -m duality_config.tools.generators.adapty_tsv --output /tmp/paywall_fallback_en.tsv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import duality_config
from duality_config.catalog import InstalledConfig, Paywalls
from duality_config.strings import AppStrings, Template


class AdaptyFallbackExport:
    """The rows of the export: [tag, placement id, English fallback] for every tag of every placement."""

    LOCALE = AppStrings.REFERENCE_LOCALE
    COLUMNS = ("id", "Screen", LOCALE)
    DEFAULT_OUTPUT = Path("dist") / "adapty" / f"paywall_fallback_{LOCALE}.tsv"

    def __init__(self, paywalls: Paywalls):
        self.paywalls = paywalls

    @classmethod
    def fallback_text(cls, key: str) -> str:
        """The English string with the config values in; empty when it needs runtime values."""
        text = duality_config.string(key, cls.LOCALE)
        if Template(text).placeholder_names():
            return ""
        if "\t" in text or "\n" in text:
            raise ValueError(f"{key}: a tab or a line break cannot go into a TSV cell")
        return text

    def rows(self) -> list[tuple[str, str, str]]:
        """The title tag, then every other tag, of each placement."""
        return [(tag.tag, placement.id, self.fallback_text(tag.key))
                for placement in self.paywalls.placements for tag in self.paywalls.tags_of(placement)]

    def tsv(self) -> str:
        return "".join("\t".join(row) + "\n" for row in [self.COLUMNS, *self.rows()])

    @classmethod
    def main(cls) -> None:
        parser = argparse.ArgumentParser(description="Export the paywall tags' English fallback texts as Adapty TSV")
        parser.add_argument("--paywalls", help="paywalls.json (default: the catalogue's)")
        parser.add_argument("--output", default=str(cls.DEFAULT_OUTPUT), help="Output .tsv file")
        args = parser.parse_args()

        paywalls = (Paywalls.from_document(json.loads(Path(args.paywalls).read_text(encoding="utf-8")))
                    if args.paywalls else InstalledConfig.documents().paywalls)
        export = cls(paywalls)
        rows = export.rows()
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(export.tsv(), encoding="utf-8")
        empty = sorted({tag for tag, _, text in rows if not text})
        print(f"✓ Wrote {len(rows)} rows to {output_path}")
        if empty:
            print(f"  Empty fallback (filled from the store at runtime): {', '.join(empty)}")


if __name__ == "__main__":
    AdaptyFallbackExport.main()
