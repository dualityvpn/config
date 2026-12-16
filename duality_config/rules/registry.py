"""Which rules there are, by what they cover; the validator runs them by group."""
from __future__ import annotations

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
from .rule import Rule
from .store_copy import InAppPurchasesFit, InAppPurchasesNameProducts, ReleaseTextsReuseExistingTexts, StoreTextsFit
from .violation import Violation


class Rules:
    """Every rule, once, in the order the validator reports them."""

    # Products and plans agree, and every id names one product.
    CATALOGUE: tuple[Rule, ...] = (
        PlanProductsExist(),
        PlanDataMatchesProducts(),
        StripePriceIdsAreUnique(),
        TelegramStarsAreMonthly(),
        ExternalPricesNameAMethod(),
        PaymentMethodStoresAreCustom(),
        TrialsBelongToSubscriptions(),
        PlayTrialsNameTheirOffer(),
        ManualGrantsAreUnambiguous(),
        PartnerCodePackageIsSold(),
        ReferralPremiumHasATrial(),
    )
    # The placements and tags of paywalls.json, and the Paywall.* copy they show.
    PAYWALLS: tuple[Rule, ...] = (
        PaywallNamesAreUnique(),
        PlacementsSellSubscriptions(),
        TagProductsExist(),
        PaywallStringsAreShown(),
        PaywallCopyRulesAreComplete(),
        PaywallCopyIsInEveryLocale(),
        PaywallCopyFits(),
        PaywallCopyMakesNoForbiddenClaim(),
        PaywallCopyHoldsNoNumber(),
    )
    # The store copy and its limits.
    STORE: tuple[Rule, ...] = (
        StoreTextsFit(),
        InAppPurchasesFit(),
        InAppPurchasesNameProducts(),
        ReleaseTextsReuseExistingTexts(),
    )
    # One dictionary: every locale has every key, and no key belongs to one app.
    LOCALES: tuple[Rule, ...] = (
        LocalesHaveTheReferenceKeys(),
        KeysNameNoPlatform(),
    )

    @classmethod
    def configuration(cls) -> tuple[Rule, ...]:
        """What every configuration must satisfy: the catalogue, the paywalls, the store copy and the locales."""
        return cls.CATALOGUE + cls.PAYWALLS + cls.STORE + cls.LOCALES

    @staticmethod
    def run(rules: tuple[Rule, ...], config: ConfigUnderCheck) -> list[Violation]:
        """The violations of the rules, rule by rule."""
        return [violation for rule in rules for violation in rule.check(config)]
