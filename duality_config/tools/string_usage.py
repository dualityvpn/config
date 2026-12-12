"""
Which app references which app string: holds the dictionary to "every key in every locale, every
key shown by an app".

    python -m duality_config.tools.string_usage --ios PATH/TO/ios --android PATH/TO/android

Prints one row per key (the locales that lack it, whether the iOS app, the Android app and this
package's own exports reference it) and exits 1 when a locale lacks a key or no one references a
key. It reads the apps' checkouts and keeps no list of its own:

  * iOS: the accessors SwiftGen generated (`Loc.Dashboard.ButtonTitle.connect` for
    `Dashboard.ButtonTitle.Connect`), read from the SwiftGen output in the checkout; a key is
    referenced when a Swift file names its accessor or the key itself as a literal (the paywall
    reads keys from the generated `DualityConfig.swift`).
  * Android: the getter on `S` the Flutter generator derives from the key (`FlutterArb.arb_key`);
    a key is referenced when a Dart file names `.getter` or the getter as a literal (the paywall
    tags of `product_config.dart`). The files intl_utils generates are not read.
  * This package: the keys the paywalls show and the Adapty exports write.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

import duality_config
from duality_config.catalog import InstalledConfig
from duality_config.strings import AppStrings, LocalizationsReader

from .generators.adapty_csv import AdaptyLocalisation
from .generators.flutter_arb import FlutterArb


class SourceTree:
    """The source files of one app checkout with one extension, the generated ones a predicate leaves out."""

    # Directories of build output and dependencies, never the app's own source.
    SKIPPED_DIRECTORIES = frozenset({".git", ".build", ".dart_tool", "build", "Pods", "DerivedData"})
    # The checkout of this repository inside an app (its git submodule): not the app's source.
    CONFIG_SUBMODULE = "config"

    def __init__(self, root: Path, suffix: str):
        self.root = root
        self.suffix = suffix

    def files(self) -> Iterator[Path]:
        for path in sorted(self.root.rglob(f"*{self.suffix}")):
            relative = path.relative_to(self.root).parts
            directories = relative[:-1]
            if directories[:1] == (self.CONFIG_SUBMODULE,):
                continue
            if not any(part in self.SKIPPED_DIRECTORIES or part.startswith(".dd") for part in directories):
                yield path

    def texts(self) -> Iterator[tuple[Path, str]]:
        for path in self.files():
            yield path, path.read_text(encoding="utf-8", errors="ignore")


class SwiftGenAccessors:
    """The accessor SwiftGen's `structured-swift5` template generates for each key, read from its output."""

    MARKER = "Generated using SwiftGen"
    ENUM = re.compile(r"^\s*(?:internal |public )?enum `?(\w+)`? \{")
    CONSTANT = re.compile(r'static let `?(\w+)`? = \w+\.tr\("[^"]+", "([^"]+)"')
    FUNCTION = re.compile(r"static func `?(\w+)`?\(")
    CALL = re.compile(r'return \w+\.tr\("[^"]+", "([^"]+)"')
    CLOSE = re.compile(r"^\s*\}\s*$")

    @classmethod
    def is_strings_file(cls, text: str) -> bool:
        return cls.MARKER in text and ".tr(" in text and "Localizable" in text

    @classmethod
    def parse(cls, text: str) -> dict[str, str]:
        """Key -> accessor path (`Loc.Common.cancel`)."""
        enums: list[str] = []
        function: Optional[str] = None
        accessors: dict[str, str] = {}
        for line in text.splitlines():
            if enum := cls.ENUM.match(line):
                enums.append(enum.group(1))
            elif constant := cls.CONSTANT.search(line):
                accessors[constant.group(2)] = ".".join([*enums, constant.group(1)])
            elif opened := cls.FUNCTION.search(line):
                function = opened.group(1)
            elif (call := cls.CALL.search(line)) and function:
                accessors[call.group(1)] = ".".join([*enums, function])
            elif cls.CLOSE.match(line):
                if function:
                    function = None
                elif enums:
                    enums.pop()
        return accessors


class IosReferences:
    """The keys the iOS app references: by SwiftGen accessor, or as a literal key."""

    CHAIN = re.compile(r"[A-Za-z_]\w*(?:\.`?[A-Za-z_]\w*`?)+")
    LITERAL = re.compile(r'"([^"\\\n]*)"')

    def __init__(self, root: Path):
        self.accessors: dict[str, str] = {}
        self.chains: set[str] = set()
        self.literals: set[str] = set()
        for _, text in SourceTree(root, ".swift").texts():
            if SwiftGenAccessors.is_strings_file(text):
                self.accessors.update(SwiftGenAccessors.parse(text))
                continue
            for chain in self.CHAIN.findall(text):
                parts = chain.replace("`", "").split(".")
                self.chains.update(".".join(parts[:end]) for end in range(2, len(parts) + 1))
            self.literals.update(self.LITERAL.findall(text))
        if not self.accessors:
            raise ValueError(f"{root}: no SwiftGen strings output found; run the app's SwiftGen step first")

    def references(self, key: str) -> bool:
        return self.accessors.get(key) in self.chains or key in self.literals


class AndroidReferences:
    """The keys the Android app references: by getter on `S`, or as a literal getter name."""

    # What intl_utils writes at the top of the files it generates (`l10n.dart`, `messages_*.dart`).
    GENERATED_MARKERS = ("// GENERATED CODE - DO NOT MODIFY BY HAND", "package:intl/generate_localized.dart")
    MEMBER = re.compile(r"\.\s*([A-Za-z_]\w*)")
    LITERAL = re.compile(r"""'([^'\\\n]*)'|"([^"\\\n]*)\"""")

    def __init__(self, root: Path):
        self.members: set[str] = set()
        self.literals: set[str] = set()
        for _, text in SourceTree(root, ".dart").texts():
            if any(marker in text for marker in self.GENERATED_MARKERS):
                continue
            self.members.update(self.MEMBER.findall(text))
            self.literals.update(single or double for single, double in self.LITERAL.findall(text))

    def references(self, key: str) -> bool:
        getter = FlutterArb.arb_key(key)
        return getter in self.members or getter in self.literals


class PackageReferences:
    """The keys this package's own outputs show: the paywall tags and the Adapty exports."""

    def __init__(self) -> None:
        paywalls = InstalledConfig.documents().paywalls
        self.keys = set(paywalls.shown_keys) | {
            AdaptyLocalisation.TRIAL_LINE_KEY, AdaptyLocalisation.TRIAL_BUTTON_KEY,
            AdaptyLocalisation.TRIAL_FALLBACK_KEY, *AdaptyLocalisation.TRIAL_PERIOD_KEYS,
            *AdaptyLocalisation.LINK_KEYS.values()}

    def references(self, key: str) -> bool:
        return key in self.keys


@dataclass(frozen=True)
class KeyUsage:
    """One row of the report.

    Attributes:
        key: The key
        missing_in: The locales that lack it
        ios: The iOS app references it
        android: The Android app references it
        package: This package's paywalls or Adapty exports show it
    """

    key: str
    missing_in: tuple[str, ...]
    ios: bool
    android: bool
    package: bool

    @property
    def referenced(self) -> bool:
        return self.ios or self.android or self.package

    def row(self) -> str:
        mark = lambda flag: "yes" if flag else "-"
        return "\t".join([self.key, ",".join(self.missing_in) or "all",
                          mark(self.ios), mark(self.android), mark(self.package)])


class StringUsage:
    """The report over the dictionary and the references of each app."""

    HEADER = "key\tlocales missing\tiOS\tAndroid\tpackage"

    def __init__(self, strings: AppStrings, ios: IosReferences, android: AndroidReferences,
                 package: PackageReferences):
        self.strings = strings
        self.ios = ios
        self.android = android
        self.package = package

    def rows(self) -> list[KeyUsage]:
        locales = self.strings.locales.values()
        return [KeyUsage(key=key,
                         missing_in=tuple(locale.name for locale in locales if key not in locale.strings),
                         ios=self.ios.references(key), android=self.android.references(key),
                         package=self.package.references(key))
                for key in self.strings.reference.strings]

    @staticmethod
    def failures(rows: list[KeyUsage]) -> list[str]:
        return ([f"{row.key}: no locale of {', '.join(row.missing_in)} has it" for row in rows if row.missing_in]
                + [f"{row.key}: neither app references it" for row in rows if not row.referenced])

    @classmethod
    def main(cls, argv: Optional[list[str]] = None) -> int:
        parser = argparse.ArgumentParser(description="Report which app references which app string")
        parser.add_argument("--ios", type=Path, required=True, help="Checkout of the iOS app")
        parser.add_argument("--android", type=Path, required=True, help="Checkout of the Android app")
        parser.add_argument("--quiet", action="store_true", help="Print the failures only")
        args = parser.parse_args(argv)
        usage = cls(LocalizationsReader(duality_config._data_root()).app_strings(),
                    IosReferences(args.ios), AndroidReferences(args.android), PackageReferences())
        rows = usage.rows()
        if not args.quiet:
            print(cls.HEADER)
            for row in rows:
                print(row.row())
        failures = cls.failures(rows)
        both = sum(row.ios and row.android for row in rows)
        print(f"\n{len(rows)} keys: {both} referenced by both apps, "
              f"{sum(row.ios and not row.android for row in rows)} by iOS only, "
              f"{sum(row.android and not row.ios for row in rows)} by Android only, "
              f"{sum(row.package and not (row.ios or row.android) for row in rows)} by this package only",
              file=sys.stderr)
        for failure in failures:
            print(f"✗ {failure}", file=sys.stderr)
        return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(StringUsage.main())
