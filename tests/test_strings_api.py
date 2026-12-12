"""The Python strings API: duality_config.locales / strings / string."""
import pytest

import duality_config as dc
from conftest import APP_LOCALES, load
from duality_config.strings import StringEntry, Template


def test_locales():
    assert dc.locales() == APP_LOCALES


@pytest.mark.parametrize("locale", APP_LOCALES)
def test_strings_returns_every_key_as_text(locale):
    rendered = dc.strings(locale)
    assert set(rendered) == set(load(f"localizations/app/{locale}.json")["strings"])
    assert all(isinstance(v, str) for v in rendered.values())


@pytest.mark.catalogue
def test_config_numbers_are_filled_in():
    plans = dc.plans()["plans"]
    assert dc.string("Referral.Free.GB", "en") == f"Free {dc.referral()['rewardGb']} GB"
    assert dc.string("Paywall.Feature.3", "en") == f"Up to {plans['premium']['maxDevices']} devices"
    gift = dc.strings("en")["Routing.Custom_Routing.Tailor_VPN.Gift.title"]
    assert gift == f"{plans['free']['welcomeGb']} GB as a gift"


def test_runtime_placeholders_are_passed_by_name():
    assert dc.string("Subscriptions.Feature.UpTo", "en", count=3) == "Up to 3 devices"
    assert dc.string("ChangeLanguage.RestartRequired.Message", "en", arg1="German").startswith("To switch to German,")
    assert dc.string("Dashboard.ConnectedInformation.PingMs", "en", ping=20) == "20 ms"


def test_runtime_placeholders_stay_as_written_when_not_passed():
    assert dc.string("Subscriptions.Feature.UpTo", "en") == "Up to %1$@ devices"
    assert dc.strings("en")["ChangeLanguage.RestartRequired.Message"].startswith("To switch to %@,")


def test_icu_plural_blocks_are_left_for_the_client():
    assert dc.string("Dashboard.Traffic.NextResetInDays", "en", count=2) == (
        "Next reset in 2 {count, plural, one {day} other {days}}"
    )


def test_text_inside_an_icu_block_is_not_a_placeholder():
    with pytest.raises(ValueError, match="no placeholder 'day'"):
        dc.string("Dashboard.Traffic.NextResetInDays", "en", day="x")


def test_braces_that_are_not_placeholders_are_copied():
    assert Template("a {b c} {open %@ {x}").render({"x": 1, "arg1": 2}) == "a {b c} {open 2 1"
    assert Template("{n, plural, one {# {x}} other {%@}}").render({"x": 1, "arg1": 2}) == (
        "{n, plural, one {# {x}} other {%@}}")
    assert Template("%2$@ %1$@ {z}", ("a", "b")).placeholder_names() == ["b", "a", "z"]


def test_a_value_is_written_once_and_never_scanned_for_placeholders():
    """One pass: a value holding a placeholder does not pull another value in."""
    assert Template("{a} %@").render({"a": "{b}", "b": "x", "arg1": "%@"}) == "{b} %@"


def test_values_are_written_as_javascript_writes_them():
    assert Template("%@ {b} {f} {i}").render({"arg1": True, "b": False, "f": 2.0, "i": 2.5}) == "true false 2 2.5"


def test_an_unnamed_parameter_is_named_by_its_position():
    template = StringEntry.from_document({"value": "%1$@ %2$@", "parameters": [{"name": "who", "type": "string"}, {"type": "string"}]}).template
    assert template.placeholder_names() == ["who", "arg2"]


def test_plain_string():
    assert dc.string("Common.Cancel", "en") == "Cancel"


def test_errors():
    with pytest.raises(dc.StringNotFound):
        dc.string("No.Such.Key", "en")
    with pytest.raises(dc.LocaleNotFound):
        dc.strings("xx")
    with pytest.raises(dc.LocaleNotFound):
        dc.store_listing("de")  # a store locale is de-DE
    with pytest.raises(dc.StringNotFound):
        dc.string("Flutter.Common.Search", "pt")  # Android's own strings have a feature's name, not Flutter.*
    with pytest.raises(ValueError, match="filled from the config"):
        dc.string("Referral.Free.GB", "en", amount=99)
    with pytest.raises(ValueError, match="no placeholder"):
        dc.string("Common.Cancel", "en", count=1)



def test_the_site_plan_copy_is_gone():
    """4.0.0 removed it: the site writes its own copy and reads the numbers from the catalogue."""
    assert not hasattr(dc, "site_strings") and not hasattr(dc, "site_locales")
