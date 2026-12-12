"""The usage report: every key in every locale, every key referenced by an app (duality_config.tools.string_usage).

The report reads the apps' checkouts. Here it runs on small trees written by each test; with
DUALITY_IOS_DIR and DUALITY_ANDROID_DIR naming the app checkouts it also runs on the apps.
"""
import os
from pathlib import Path

import pytest

from duality_config.strings import AppLocale, AppStrings, StringEntry
from duality_config.tools.string_usage import (
    AndroidReferences, IosReferences, PackageReferences, StringUsage, SwiftGenAccessors,
)

SWIFTGEN = '''// swiftlint:disable all
// Generated using SwiftGen — https://github.com/SwiftGen/SwiftGen
internal enum Loc {
  internal enum Common {
    /// Cancel
    internal static let cancel = Loc.tr("Localizable", "Common.Cancel", fallback: "Cancel")
    internal static let `continue` = Loc.tr("Localizable", "Common.Continue", fallback: "Continue")
  }
  internal enum Subscriptions {
    internal enum Feature {
      internal static func upTo(_ p1: Any) -> String {
        return Loc.tr("Localizable", "Subscriptions.Feature.UpTo", String(describing: p1), fallback: "Up to %1$@ devices")
      }
    }
    internal static let title = Loc.tr("Localizable", "Subscriptions.title", fallback: "Plans")
  }
}
extension Loc {
  private static func tr(_ table: String, _ key: String, _ args: CVarArg..., fallback value: String) -> String {
    return value
  }
}
'''
INTL_OUTPUT = '''// GENERATED CODE - DO NOT MODIFY BY HAND
class S {
  String get subscriptionsTitle => 'Plans';
}
'''


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def strings(*locales: dict) -> AppStrings:
    names = ["en", "uz"][:len(locales)]
    return AppStrings(locales={name: AppLocale(name=name, language=name,
                                               strings={key: StringEntry(text) for key, text in doc.items()})
                               for name, doc in zip(names, locales)})


def test_the_swiftgen_accessors_follow_the_enums():
    assert SwiftGenAccessors.parse(SWIFTGEN) == {
        "Common.Cancel": "Loc.Common.cancel",
        "Common.Continue": "Loc.Common.continue",
        "Subscriptions.Feature.UpTo": "Loc.Subscriptions.Feature.upTo",
        "Subscriptions.title": "Loc.Subscriptions.title",
    }


def test_ios_references_by_accessor_or_by_literal_key(tmp_path):
    write(tmp_path, "App/Generated/Strings.swift", SWIFTGEN)
    write(tmp_path, "App/View.swift", 'Text(Loc.Common.`continue`)\nlet s = Loc.Subscriptions.Feature.upTo(3).uppercased()\n'
                                      'bundle.localizedString(forKey: "Common.Cancel", value: nil, table: nil)\n')
    write(tmp_path, "config/Other.swift", "Loc.Subscriptions.title")  # the config submodule: not the app
    ios = IosReferences(tmp_path)
    assert [key for key in SwiftGenAccessors.parse(SWIFTGEN) if ios.references(key)] == [
        "Common.Cancel", "Common.Continue", "Subscriptions.Feature.UpTo"]


def test_ios_without_swiftgen_output_is_an_error(tmp_path):
    write(tmp_path, "App/View.swift", "Text(Loc.Common.cancel)")
    with pytest.raises(ValueError, match="no SwiftGen strings output"):
        IosReferences(tmp_path)


def test_android_references_by_getter_or_by_literal_getter(tmp_path):
    write(tmp_path, "lib/page.dart", "Text(S.of(context).commonCancel);\nfinal S ln = S.current;\nln\n  .commonContinue;\n")
    write(tmp_path, "lib/tags.dart", "'paywallFeature1' => S.current.paywallFeature1,\n")
    write(tmp_path, "lib/generated/l10n.dart", INTL_OUTPUT)  # intl_utils output defines every getter
    android = AndroidReferences(tmp_path)
    assert [key for key in ("Common.Cancel", "Common.Continue", "Paywall.Feature.1", "Subscriptions.title")
            if android.references(key)] == ["Common.Cancel", "Common.Continue", "Paywall.Feature.1"]


def test_the_package_references_the_paywall_and_adapty_keys():
    package = PackageReferences()
    assert package.references("Paywall.Feature.1") and package.references("PaywallBuilder.CTA.Trial")
    assert not package.references("Common.Cancel")


def test_the_report_fails_on_a_missing_locale_or_an_unreferenced_key(tmp_path):
    write(tmp_path / "ios", "Strings.swift", SWIFTGEN)
    write(tmp_path / "ios", "View.swift", "Loc.Common.cancel")
    write(tmp_path / "android", "lib/page.dart", "S.current.subscriptionsTitle")
    usage = StringUsage(strings({"Common.Cancel": "Cancel", "Subscriptions.title": "Plans", "Common.Continue": "Go"},
                                {"Common.Cancel": "Bekor", "Subscriptions.title": "Tariflar"}),
                        IosReferences(tmp_path / "ios"), AndroidReferences(tmp_path / "android"), PackageReferences())
    rows = usage.rows()
    assert [row.row() for row in rows] == ["Common.Cancel\tall\tyes\t-\t-", "Subscriptions.title\tall\t-\tyes\t-",
                                           "Common.Continue\tuz\t-\t-\t-"]
    assert StringUsage.failures(rows) == ["Common.Continue: no locale of uz has it",
                                          "Common.Continue: neither app references it"]


APPS = {"ios": os.environ.get("DUALITY_IOS_DIR"), "android": os.environ.get("DUALITY_ANDROID_DIR")}


@pytest.mark.skipif(not all(APPS.values()), reason="DUALITY_IOS_DIR and DUALITY_ANDROID_DIR name the app checkouts")
def test_every_key_is_in_every_locale_and_referenced_by_an_app(capsys):
    assert StringUsage.main(["--ios", APPS["ios"], "--android", APPS["android"], "--quiet"]) == 0, (
        capsys.readouterr().err)
