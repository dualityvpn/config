"""The localisation documents as typed views: what the tools and the locale accessors read.

    from duality_config.strings import LocalizationsReader

    reader = LocalizationsReader(root)            # the directory holding localizations/
    reader.app_strings().reference                # the English locale, every key

Only the documents' structure is typed; the strings themselves stay text.
"""
from .app_strings import AppLocale, AppStrings
from .binding import BindingContext, BindingError, ConfigScalar, JsonValue
from .bound_copy import BoundCopy
from .entry import StringEntry, StringParameter
from .paywall_rules import PaywallCopyRules
from .reader import LocalizationsReader
from .template import Template
from .store import (
    AppStoreLimits, GooglePlayLimits, InAppPurchase, LimitedText, ReleaseText, StoreCopy, StoreLimits, StoreListing,
)

__all__ = [
    "AppLocale",
    "AppStoreLimits",
    "AppStrings",
    "BindingContext",
    "BindingError",
    "BoundCopy",
    "ConfigScalar",
    "GooglePlayLimits",
    "InAppPurchase",
    "JsonValue",
    "LimitedText",
    "LocalizationsReader",
    "PaywallCopyRules",
    "ReleaseText",
    "StoreCopy",
    "StoreLimits",
    "StoreListing",
    "StringEntry",
    "StringParameter",
    "Template",
]
