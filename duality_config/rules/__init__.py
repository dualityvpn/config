"""The rules a configuration must satisfy: one rule, one class, one `check` over the typed configuration.

    from duality_config.rules import ConfigUnderCheck, Rules

    config = ConfigUnderCheck.read(root, catalog_dir)
    violations = Rules.run(Rules.configuration(), config)

Not imported by `duality_config`; `python -m duality_config.tools.validate` runs them.
"""
from .config import ConfigUnderCheck
from .locales import KeysNameNoPlatform, LocalesHaveTheReferenceKeys
from .paywall_copy import (
    PaywallCopyFits, PaywallCopyHoldsNoNumber, PaywallCopyIsInEveryLocale, PaywallCopyMakesNoForbiddenClaim,
    PaywallCopyRulesAreComplete,
)
from .paywalls import (
    PaywallNamesAreUnique, PaywallStringsAreShown, PlacementsSellSubscriptions,
    TagProductsExist,
)
from .plans import PartnerCodePackageIsSold, PlanDataMatchesProducts, PlanProductsExist, ReferralPremiumHasATrial
from .products import (
    ExternalPricesNameAMethod, ManualGrantsAreUnambiguous, PaymentMethodStoresAreCustom, PlayTrialsNameTheirOffer,
    StripePriceIdsAreUnique, TelegramStarsAreMonthly, TrialsBelongToSubscriptions,
)
from .registry import Rules
from .rule import Rule
from .store_copy import InAppPurchasesFit, InAppPurchasesNameProducts, ReleaseTextsReuseExistingTexts, StoreTextsFit
from .violation import Violation

__all__ = [
    "ConfigUnderCheck",
    "ExternalPricesNameAMethod",
    "InAppPurchasesFit",
    "InAppPurchasesNameProducts",
    "KeysNameNoPlatform",
    "LocalesHaveTheReferenceKeys",
    "ManualGrantsAreUnambiguous",
    "PaymentMethodStoresAreCustom",
    "PaywallCopyFits",
    "PaywallCopyHoldsNoNumber",
    "PaywallCopyIsInEveryLocale",
    "PaywallCopyMakesNoForbiddenClaim",
    "PaywallCopyRulesAreComplete",
    "PaywallNamesAreUnique",
    "PaywallStringsAreShown",
    "PlacementsSellSubscriptions",
    "PartnerCodePackageIsSold",
    "PlanDataMatchesProducts",
    "PlanProductsExist",
    "PlayTrialsNameTheirOffer",
    "ReferralPremiumHasATrial",
    "ReleaseTextsReuseExistingTexts",
    "Rule",
    "Rules",
    "StoreTextsFit",
    "StripePriceIdsAreUnique",
    "TagProductsExist",
    "TelegramStarsAreMonthly",
    "TrialsBelongToSubscriptions",
    "Violation",
]
