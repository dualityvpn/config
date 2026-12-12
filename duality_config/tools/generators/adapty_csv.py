"""
Write an Adapty paywall's localisation files for every app locale.

The legacy Paywall Builder exports a locale as CSV (`en.csv`, UTF-8, columns `id`, `name`,
`value`) and imports a file of the same shape per locale. The English export of a paywall built
with tags is the template (`--template`; it belongs to the operator's paywall and is kept with the
operator's catalogue, not here); this reads it and writes `<locale>.csv` for every app locale,
English included, with the texts filled in from the app strings. Changing a text is then: edit
the config, run this, import the files in Adapty. No app release.

In the export a custom tag reads `</PW_F1/>` and a product tag `</PRICE/>`. A row is filled when
its value is a paywall tag of the placement, when it is the fallback of one
(`<id>-adp-fallback`), when it is the trial line (`</OFFER_NUMBER_OF_PERIOD/> free, then
</PRICE/> per year`, product tags kept), the purchase button of a plan with a trial
(`</PWB_CTA_TRIAL/>`, written as "Start 14-day free trial" with the length from products.json; its
fallback is the button text without the length) or a link text (terms, privacy, restore).
`</PW_SAVE/>` stays a tag: the saving needs the store prices, which the apps fill in; its fallback
keeps the percent the English fallback has. Every other row (prices, URLs) is copied as it is.

    python -m duality_config.tools.generators.adapty_csv --placement example_onboarding --template en.csv
    python -m duality_config.tools.generators.adapty_csv --placement example_onboarding --template en.csv \
        --output-dir /tmp/adapty
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

import duality_config
from duality_config.catalog import InstalledConfig, Paywalls, Product
from duality_config.strings import AppStrings


@dataclass(frozen=True)
class CsvRow:
    """A row of an Adapty localisation file."""

    id: str
    name: str
    value: str


class AdaptyCsv:
    """The file format of the legacy Builder's localisation export and import."""

    COLUMNS = ("id", "name", "value")

    @classmethod
    def read(cls, source: str) -> list[CsvRow]:
        reader = csv.DictReader(io.StringIO(source))
        rows = [CsvRow(id=row["id"], name=row["name"], value=row["value"]) for row in reader] \
            if tuple(reader.fieldnames or ()) == cls.COLUMNS else []
        if not rows:
            raise ValueError("not an Adapty localisation file: the columns must be id, name, value")
        return rows

    @classmethod
    def write(cls, rows: list[CsvRow]) -> str:
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\r\n")
        writer.writerow(cls.COLUMNS)
        writer.writerows((row.id, row.name, row.value) for row in rows)
        return out.getvalue()


class AdaptyLocalisation:
    """Fills the rows of one placement's English export in any app locale."""

    FALLBACK_SUFFIX = "-adp-fallback"
    CUSTOM_TAG = re.compile(r"^</(PW_[A-Z0-9_]+)/>$")
    DURATION_TAG = "</OFFER_NUMBER_OF_PERIOD/>"
    PRICE_TAG = "</PRICE/>"
    KEPT_AS_TAG = frozenset({"PW_SAVE"})
    # The purchase button of a plan with a trial. Not a tag of the layout: it is replaced with the
    # button text, which names the trial length.
    TRIAL_BUTTON = "</PWB_CTA_TRIAL/>"
    # The trial lengths the button's wording (its plural forms) holds for, in days.
    TRIAL_BUTTON_DAYS = range(5, 21)
    TRIAL_LINE_KEY = "Paywall.Trial.Line"
    TRIAL_PERIOD_KEYS = ("Paywall.Plan.PerYear", "Paywall.Plan.PerMonth")
    TRIAL_BUTTON_KEY = "PaywallBuilder.CTA.Trial"
    TRIAL_FALLBACK_KEY = "Paywall.CTA.Trial"
    LINK_KEYS = {"-terms-string": "Paywall.Terms", "-privacy-string": "Paywall.Privacy",
                 "-restore-string": "Paywall.Restore"}
    REFERENCE_LOCALE = AppStrings.REFERENCE_LOCALE

    def __init__(self, paywalls: Paywalls, products: tuple[Product, ...], placement_id: str):
        """ValueError for an unknown placement, or plans whose trials the button cannot name."""
        self.placement = paywalls.placement(placement_id)
        self.tags = {tag.tag: tag.key for tag in paywalls.tags_of(self.placement)}
        self.trial_days = self.common_trial_days(products)

    def common_trial_days(self, products: tuple[Product, ...]) -> int:
        """Length of the free trial the placement's plans share, in days.

        The purchase button names it, and the legacy Builder resolves offer tags only in a plan's
        own texts, not in the button, so the number is written into the file. Plans of one paywall
        must therefore have the same trial in both stores.
        """
        by_id = {product.id: product for product in products}
        lengths = {duration for product_id in self.placement.product_ids
                   if (trial := by_id[product_id].trial) for duration in trial.durations}
        if len(lengths) != 1:
            raise ValueError(f"{self.placement.id}: its plans need one trial length for the button, "
                             f"found {sorted(lengths)}")
        match = re.fullmatch(r"P(\d+)D", lengths.pop())
        if match is None or int(match.group(1)) not in self.TRIAL_BUTTON_DAYS:
            raise ValueError(f"{self.placement.id}: the button's wording covers trials of "
                             f"{self.TRIAL_BUTTON_DAYS.start} to {self.TRIAL_BUTTON_DAYS.stop - 1} days")
        return int(match.group(1))

    @classmethod
    def trial_line(cls, period_key: str, locale: str) -> str:
        period = duality_config.string(period_key, locale)
        return duality_config.string(cls.TRIAL_LINE_KEY, locale, duration=cls.DURATION_TAG, price=cls.PRICE_TAG,
                                     period=period)

    def trial_button(self, locale: str) -> str:
        """The purchase button of a plan with a trial.

        The string lives outside `Paywall.*` because only the Adapty layout shows it: the apps'
        own paywall screens keep `Paywall.CTA.Trial`.
        """
        return duality_config.string(self.TRIAL_BUTTON_KEY, locale, days=str(self.trial_days))

    def tag_text(self, tag: str, locale: str, english_fallback: str = "") -> str:
        """What a tag reads in a locale. PW_SAVE's text keeps the percent of its English fallback."""
        if tag in self.KEPT_AS_TAG:
            percent = re.search(r"\d+\s*%", english_fallback)
            if percent is None:
                raise ValueError(f"{tag}: the English fallback {english_fallback!r} has no percent")
            return duality_config.string(self.tags[tag], locale, percent=percent.group(0).replace(" ", ""))
        return duality_config.string(self.tags[tag], locale)

    def localized_value(self, row: CsvRow, by_id: dict[str, CsvRow], locale: str) -> Optional[str]:
        """The row's value in a locale, or None when the row is copied as it is."""
        value = row.value.strip()
        tag = self.CUSTOM_TAG.match(value)
        if tag is not None and tag.group(1) in self.tags:
            return None if tag.group(1) in self.KEPT_AS_TAG else self.tag_text(tag.group(1), locale)

        if row.id.endswith(self.FALLBACK_SUFFIX):
            owner = by_id.get(row.id[:-len(self.FALLBACK_SUFFIX)])
            tag = self.CUSTOM_TAG.match(owner.value.strip()) if owner else None
            if tag is not None and tag.group(1) in self.tags:
                return self.tag_text(tag.group(1), locale, english_fallback=value)
            if owner is not None and owner.value.strip() == self.TRIAL_BUTTON:
                return duality_config.string(self.TRIAL_FALLBACK_KEY, locale)

        if value == self.TRIAL_BUTTON:
            return self.trial_button(locale)

        for period_key in self.TRIAL_PERIOD_KEYS:
            if value == self.trial_line(period_key, self.REFERENCE_LOCALE):
                return self.trial_line(period_key, locale)

        for suffix, key in self.LINK_KEYS.items():
            if row.id.endswith(suffix):
                return duality_config.string(key, locale)
        return None

    def localize(self, rows: list[CsvRow], locale: str) -> list[CsvRow]:
        by_id = {row.id: row for row in rows}
        filled = []
        for row in rows:
            value = self.localized_value(row, by_id, locale)
            if value is not None and ("\n" in value or "\r" in value):
                raise ValueError(f"{row.id} ({locale}): a line break cannot go into the file")
            filled.append(row if value is None else replace(row, value=value))
        return filled

    @classmethod
    def main(cls) -> None:
        parser = argparse.ArgumentParser(description="Write an Adapty paywall's localisation CSV for every app locale")
        parser.add_argument("--placement", required=True, help="Placement id from the catalogue's paywalls.json")
        parser.add_argument("--template", required=True, help="The paywall's English export (en.csv)")
        parser.add_argument("--paywalls", help="paywalls.json (default: the catalogue's)")
        parser.add_argument("--output-dir", help="Output folder (default: dist/adapty/<placement>)")
        args = parser.parse_args()

        documents = InstalledConfig.documents()
        paywalls = (Paywalls.from_document(json.loads(Path(args.paywalls).read_text(encoding="utf-8")))
                    if args.paywalls else documents.paywalls)
        localisation = cls(paywalls, documents.products, args.placement)
        rows = AdaptyCsv.read(Path(args.template).read_text(encoding="utf-8"))

        output_dir = Path(args.output_dir) if args.output_dir else Path("dist") / "adapty" / args.placement
        output_dir.mkdir(parents=True, exist_ok=True)
        for locale in duality_config.locales():
            (output_dir / f"{locale}.csv").write_text(AdaptyCsv.write(localisation.localize(rows, locale)),
                                                     encoding="utf-8")
        by_id = {row.id: row for row in rows}
        filled = sum(localisation.localized_value(row, by_id, cls.REFERENCE_LOCALE) is not None for row in rows)
        print(f"✓ Wrote {len(duality_config.locales())} files to {output_dir}: {filled} of {len(rows)} rows localised")


if __name__ == "__main__":
    AdaptyLocalisation.main()
