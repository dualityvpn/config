"""Generators run on the catalogue in use, write every file, and agree with the package API."""
import json
import re

import pytest

import duality_config as dc
from conftest import APP_LOCALES
from duality_config.strings import AppLocale, AppStrings, StringEntry
from duality_config.tools.generate import GenerateCommand
from duality_config.tools.generators.dart_config import DartConfig
from duality_config.tools.generators.flutter_arb import FlutterArb
from duality_config.tools.generators.ios_config import SwiftConfig
from duality_config.tools.generators.ios_strings import IosStrings
from duality_config.tools.generators.orchestrator import Generation

pytestmark = pytest.mark.catalogue


def test_the_command_fails_when_a_generator_errors(monkeypatch, tmp_path, capsys):
    def failing(self):
        raise ValueError("the flutter generator failed")
    monkeypatch.setattr(Generation, "flutter", failing)
    assert GenerateCommand().run(["--all", "--output-dir", str(tmp_path)]) == 1
    assert "A generator failed: the flutter generator failed" in capsys.readouterr().out


def test_the_platforms_are_the_two_apps(capsys):
    assert Generation.PLATFORMS == ("ios", "flutter")
    with pytest.raises(SystemExit):
        GenerateCommand().run(["--platforms", "site"])
    assert "invalid choice: 'site'" in capsys.readouterr().err


def expected_files():
    """Every file the generators write for every platform, by its path under the output directory."""
    return sorted(
        [f"ios/{l}.lproj/Localizable.strings" for l in dc.locales()]
        + [f"ios/{SwiftConfig.FILE_NAME}"]
        + [f"flutter/intl_{l}.arb" for l in dc.locales()]
        + [f"flutter/{DartConfig.FILE_NAME}"]
    )


def written(directory):
    return sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file() and p.stat().st_size)


def test_all_platforms_and_locales_are_generated(generated):
    assert written(generated) == expected_files()


def test_flutter_generator_refuses_colliding_arb_keys():
    """Two keys on one ARB key: the later would replace the earlier in the .arb."""
    english = AppLocale(name="en", language="en",
                        strings={"Network.Privacy": StringEntry("Privacy"), "Network_Privacy": StringEntry("Network Privacy")})
    with pytest.raises(ValueError, match="'networkPrivacy' is produced by both"):
        FlutterArb(AppStrings(locales={"en": english})).render("en")


@pytest.mark.parametrize("key,getter", [
    ("Dashboard.ButtonTitle.Connect", "dashboardButtonTitleConnect"),
    ("Account.Delete_Account", "accountDeleteAccount"),
    ("subscription.error_server", "subscriptionErrorServer"),
    ("Paywall.Feature.1", "paywallFeature1"),
    ("VPNError.file_writing_denied", "vpnErrorFileWritingDenied"),
    ("FAQ.title", "faqTitle"),
])
def test_the_arb_key_is_the_key_in_lower_camel_case(key, getter):
    """One rule for every key, no table of names: what the Android app calls on `S`."""
    assert FlutterArb.arb_key(key) == getter


def test_both_apps_get_every_app_locale(generated):
    """One dictionary, complete in every locale: both apps ship all of them."""
    assert sorted(p.parent.name for p in (generated / "ios").glob("*.lproj/Localizable.strings")) == [
        f"{l}.lproj" for l in APP_LOCALES]
    assert sorted(p.name for p in (generated / "flutter").glob("intl_*.arb")) == sorted(
        f"intl_{l}.arb" for l in APP_LOCALES)


def ios_strings(generated, locale):
    return (generated / "ios" / f"{locale}.lproj" / "Localizable.strings").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def ios_entry():
    def entry_text(key, entry):
        return IosStrings.entry(key, StringEntry.from_document(entry)) + "\n"
    return entry_text


@pytest.mark.parametrize("locale", APP_LOCALES)
def test_ios_generator_emits_every_key_with_runtime_placeholders_intact(generated, locale, app_strings, ios_entry):
    strings_file = ios_strings(generated, locale)
    # Every English key, in every locale.
    for key in app_strings["en"]:
        assert f'"{key}" = "' in strings_file
    for key, entry in app_strings[locale].items():
        assert ios_entry(key, entry) in strings_file
    # The apps fill these at runtime from the same config, so they stay templates.
    assert '"Referral.Free.GB" = "' in strings_file and "%1$@" in strings_file
    assert "Version:" not in strings_file


@pytest.mark.parametrize("locale", APP_LOCALES)
def test_flutter_generator_emits_every_key_with_runtime_placeholders_intact(generated, locale, app_strings):
    arb = json.loads((generated / "flutter" / f"intl_{locale}.arb").read_text(encoding="utf-8"))
    assert arb["@@locale"] == locale
    assert arb["routingEmptyList"] == app_strings[locale]["Routing.EmptyList"]
    assert arb["fieldsErrorsPasswordTooLong"] == app_strings[locale]["FieldsErrors.Password.TooLong"]
    assert arb["subscriptionsFeatureUpTo"] == StringEntry.from_document(
        app_strings[locale]["Subscriptions.Feature.UpTo"]).value.replace("%1$@", "{count}")
    assert arb["@subscriptionsFeatureUpTo"]["placeholders"] == {"count": {"type": "int"}}
    assert len([k for k in arb if not k.startswith("@")]) == len(app_strings[locale])
    assert "@@last_modified" not in arb


def test_the_ios_and_flutter_outputs_keep_the_ios_only_keys(generated):
    """FieldsErrors.Password.TooLong and Subscriptions.RenewalTerms: SwiftGen's tooLong and renewalTerms(_:_:)."""
    for locale in APP_LOCALES:
        strings_file = ios_strings(generated, locale)
        assert '"FieldsErrors.Password.TooLong" = "' in strings_file
        line = next(l for l in strings_file.splitlines() if l.startswith('"Subscriptions.RenewalTerms"'))
        assert sorted(re.findall(r"%\d\$@", line)) == ["%1$@", "%2$@"], locale
    en = ios_strings(generated, "en")
    assert '"Subscriptions.RenewalTerms" = "%1$@ %2$@, auto-renews. Cancel anytime in Settings.";' in en
    assert '"FieldsErrors.Password.TooLong" = "Password is too long";' in en
