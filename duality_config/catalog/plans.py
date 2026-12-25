"""The plans of `plans.json`, typed: the access levels sold, their products and their parameters."""
from __future__ import annotations

import operator
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, ClassVar, Optional, Union

# A parameter of a plan or of the referral rewards as the apps get it: a number or a switch.
Parameter = Union[bool, int, float]


@dataclass(frozen=True)
class Parameters:
    """The fields of a plan (or of `referral`) that are numbers or switches, in the order of the document.

    What the apps get as constants: a field the config adds reaches them without a code change.
    Text, lists and nested objects are not parameters.
    """

    values: dict[str, Parameter]

    # The JSON types a parameter has; `bool` before `int`, of which it is a subclass in Python.
    TYPES = (bool, int, float)

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Parameters":
        return cls(values={name: value for name, value in document.items() if type(value) in cls.TYPES})


@dataclass(frozen=True)
class Subscription:
    """A product a plan sells by period, and the data it gives a month.

    Attributes:
        product_id: App Store id of the product
        period: `monthly` or `yearly`, as the document names it
        gb_per_month: Data a month, in GB; None when it is unlimited
        unlimited: The document says the subscription gives unlimited data
    """

    product_id: str
    period: str
    gb_per_month: Optional[int] = None
    unlimited: bool = False

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Subscription":
        return cls(
            product_id=document["productId"],
            period=document["period"],
            gb_per_month=document.get("gbPerMonth"),
            unlimited=document.get("unlimited", False),
        )

    @property
    def has_unlimited_data(self) -> bool:
        """Unlimited by its flag or by having no monthly amount."""
        return self.unlimited or self.gb_per_month is None


@dataclass(frozen=True)
class OneTimePackage:
    """A data pack a plan sells once.

    Attributes:
        product_id: App Store id of the product
        gb: Data the pack gives, in GB
    """

    product_id: str
    gb: int

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "OneTimePackage":
        return cls(product_id=document["productId"], gb=document["gb"])


@dataclass(frozen=True)
class Plan:
    """
    Attributes:
        access_level: Access level of the plan; None on an entry that is not a plan of its own
        subscriptions: The products the plan sells by period; present on a plan that is sold
        packages: The data packs the plan sells once
        parameters: The plan's numbers and switches (devices, servers, free data, ...)
    """

    access_level: Optional[str]
    subscriptions: tuple[Subscription, ...] = ()
    packages: tuple[OneTimePackage, ...] = ()
    parameters: Parameters = Parameters(values={})

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Plan":
        return cls(
            access_level=document.get("accessLevel"),
            subscriptions=tuple(Subscription.from_document(s) for s in document.get("subscriptions", ())),
            packages=tuple(OneTimePackage.from_document(p) for p in document.get("packages", ())),
            parameters=Parameters.from_document(document),
        )

    @property
    def subscription_product_ids(self) -> tuple[str, ...]:
        return tuple(subscription.product_id for subscription in self.subscriptions)

    @property
    def is_sold(self) -> bool:
        return bool(self.subscriptions)


@dataclass(frozen=True)
class FreePlanGrant:
    """The data the free plan gives (`plans.free` of `plans.json`).

    Attributes:
        welcome_gb: Data granted once at sign-up, in GB (`welcomeGb`)
        recurring_mb: Data granted again at every reset, in MB (`recurringMb`)
        recurring_ttl_days: Days between two resets (`recurringTtlDays`)
    """

    # The fields of `plans.free` the grant is made of, by attribute.
    FIELDS: ClassVar[dict[str, str]] = {
        "welcome_gb": "welcomeGb", "recurring_mb": "recurringMb", "recurring_ttl_days": "recurringTtlDays"}

    welcome_gb: int
    recurring_mb: int
    recurring_ttl_days: int

    @classmethod
    def of(cls, plan: Plan) -> "FreePlanGrant":
        """The grant of the free plan's parameters; KeyError naming the field the plan lacks."""
        values = plan.parameters.values
        missing = [name for name in cls.FIELDS.values() if name not in values]
        if missing:
            raise KeyError(f"plans.{Plans.FREE} has no {', '.join(missing)}")
        # Integers: operator.index refuses 1.5 instead of rounding it.
        return cls(**{attribute: operator.index(values[name]) for attribute, name in cls.FIELDS.items()})


@dataclass(frozen=True)
class Plans:
    # The key of the free plan in the document.
    FREE: ClassVar[str] = "free"

    plans: dict[str, Plan]  # in the order of the document: lowest first

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Plans":
        return cls(plans={name: Plan.from_document(plan) for name, plan in document["plans"].items()})

    @property
    def free_grant(self) -> FreePlanGrant:
        """What the free plan gives: the welcome grant and the recurring one.

        KeyError when the document has no free plan or the plan lacks one of the grant's fields.
        """
        if self.FREE not in self.plans:
            raise KeyError(f"plans.json has no plans.{self.FREE}")
        return FreePlanGrant.of(self.plans[self.FREE])


@dataclass(frozen=True)
class ReferralPremium:
    """The premium a person's referral code gives (`referredPremiumDays`, `referrerPremiumDays` and
    `referrerRewardsPerYear` of `referral`): periods of the subscription of `partners.followerPremiumTrial`, at its
    reported price.

    Attributes:
        referred_premium_days: Days the account that entered the code gets at its first VPN connection, once per
            device
        referrer_premium_days: Days the referrer gets when that account makes its first paid purchase
        referrer_rewards_per_year: Most referrer rewards one account earns in a calendar year (UTC)
        referred_joined_from: The code gives its days only to an account that signed up at or after this moment
            (UTC, `referredJoinedFrom`); None: to any account
    """

    referred_premium_days: int
    referrer_premium_days: int
    referrer_rewards_per_year: int
    referred_joined_from: Optional[datetime] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> Optional["ReferralPremium"]:
        """The premium of a `referral` block; None when the block gives none (it has none of the three keys)."""
        if "referredPremiumDays" not in document:
            return None
        return cls(referred_premium_days=int(document["referredPremiumDays"]),
                   referrer_premium_days=int(document["referrerPremiumDays"]),
                   referrer_rewards_per_year=int(document["referrerRewardsPerYear"]),
                   referred_joined_from=utc_moment(document.get("referredJoinedFrom")))


def utc_moment(value: Optional[str]) -> Optional[datetime]:
    """A moment of the catalogue (`YYYY-MM-DD`, midnight UTC, or `YYYY-MM-DDTHH:MM:SSZ`) as an aware UTC datetime;
    None for None."""
    if value is None:
        return None
    moment = datetime.fromisoformat(value.removesuffix("Z"))
    return moment.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Referral:
    """The referral and gift rewards (`referral` of `plans.json`).

    Attributes:
        reward_gb: The reward of an invitation, in GB
        parameters: Every number of the block, the reward included, in the order of the document
        premium: The premium a person's referral code gives; None when the catalogue gives none
    """

    reward_gb: int
    parameters: Parameters
    premium: Optional[ReferralPremium] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Referral":
        return cls(reward_gb=document["rewardGb"], parameters=Parameters.from_document(document),
                   premium=ReferralPremium.from_document(document))


@dataclass(frozen=True)
class Voucher:
    """How a voucher key's redemption is registered with Adapty (`voucher` of `plans.json`).

    Attributes:
        reported_price: Price of one redemption as Adapty records it
        reported_currency: ISO 4217 currency of `reported_price`
    """

    reported_price: float
    reported_currency: str

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Voucher":
        return cls(reported_price=float(document["reportedPrice"]), reported_currency=document["reportedCurrency"])


@dataclass(frozen=True)
class PaymentMethod:
    """A way to pay outside the app stores and Stripe (`paymentMethods` of `plans.json`).

    The id means nothing to the code: a product names it in `stores.external` with its price there, and a service
    finds who takes the payment by it. Without such a provider the method is shown and cannot be paid with yet.

    Attributes:
        id: Id of the method, as `stores.external` of a product names it
        adapty_store: The Adapty custom store a payment with the method is registered in; it knows each product
            under its `stores.customStore` id
        labels: The name a buyer sees, by locale; always in `DEFAULT_LOCALE`
    """

    # The locale of the label shown where the buyer's locale has none.
    DEFAULT_LOCALE: ClassVar[str] = "en"

    id: str
    adapty_store: str
    labels: dict[str, str]

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "PaymentMethod":
        return cls(id=document["id"], adapty_store=document["adaptyStore"], labels=dict(document["labels"]))

    @classmethod
    def all_of(cls, plans: dict[str, Any]) -> tuple["PaymentMethod", ...]:
        """The methods of a `plans.json` document, in its order; none when it has no `paymentMethods`."""
        return tuple(cls.from_document(method) for method in plans.get("paymentMethods", ()))

    def label(self, locale: Optional[str]) -> str:
        """The name of the method in the language of ``locale`` (`pt-BR` reads as `pt`), else in `DEFAULT_LOCALE`."""
        language = (locale or self.DEFAULT_LOCALE).replace("_", "-").split("-")[0].lower()
        return self.labels.get(language, self.labels[self.DEFAULT_LOCALE])


def discounted_stars(price_stars: int, percent: int) -> int:
    """A Stars price less ``percent``, rounded half up to a whole Star, at least 1."""
    return max(1, (price_stars * (100 - percent) * 2 + 100) // 200)


@dataclass(frozen=True)
class FollowerDiscount:
    """The discount on the first paid purchase of an account that entered a partner's code
    (`partners.followerDiscount` of `plans.json`). A rail whose id is None sells at the full price.

    Attributes:
        percent: Percent off the price of the account's first paid purchase
        stripe_coupon_id: Stripe coupon (`percent_off` = `percent`, `duration` once) the site's checkout applies
        app_store_offer_id: App Store subscription offer a follower is given (an offer code), on each discounted
            subscription
        play_offer_id: Google Play developer-determined offer id, the same on each discounted base plan
        telegram_stars: The Mini App sells the first month for Stars at the discount, once, without renewal
    """

    percent: int
    stripe_coupon_id: Optional[str]
    app_store_offer_id: Optional[str]
    play_offer_id: Optional[str]
    telegram_stars: bool

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "FollowerDiscount":
        return cls(percent=int(document["percent"]),
                   stripe_coupon_id=document["stripeCouponId"],
                   app_store_offer_id=document["appStoreOfferId"],
                   play_offer_id=document["playOfferId"],
                   telegram_stars=bool(document["telegramStars"]))

    def discounted_stars(self, price_stars: int) -> int:
        """A Stars price less `percent`, rounded half up to a whole Star, at least 1."""
        return discounted_stars(price_stars, self.percent)


@dataclass(frozen=True)
class FollowerPremiumTrial:
    """The subscription period an account gets free for entering a partner's code, once per account
    (`partners.followerPremiumTrial` of `plans.json`). It is registered with Adapty like a voucher redemption.

    Attributes:
        product_id: Config product id (`id` of `products.json`) of the subscription the period is of
        days: Length of the period, in days
        reported_price: Price of the period as Adapty records it
        reported_currency: ISO 4217 currency of `reported_price`
    """

    product_id: str
    days: int
    reported_price: float
    reported_currency: str

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "FollowerPremiumTrial":
        return cls(product_id=document["productId"], days=int(document["days"]),
                   reported_price=float(document["reportedPrice"]), reported_currency=document["reportedCurrency"])


@dataclass(frozen=True)
class Partners:
    """How a partner's (a promo campaign's) sales are counted and paid (`partners` of `plans.json`).

    Attributes:
        attribution_window_days: An account is a partner's when it entered the partner's code at most this many
            days before its first paid purchase
        campaign_prefix: Promo campaigns whose id starts with it are partners
        full_share_payments: How many first payments of an account are shared at `full_share_percent`
        full_share_percent: Percent of the net revenue of each of those payments owed to the partner
        later_share_percent: Percent of the net revenue of each later payment owed to the partner
        minimum_payout_usd: Least share, in USD, paid out at once
        payout_delay_days: Days after a payment before its share is payable
        payout_within_days: Days within which a partner's payout request is paid
        code_bonus_package: `internalPackageId` of the one-time package an account gets for entering the code of a
            partner who signed up by himself (when it gets no `follower_premium_trial`)
        follower_discount: The discount on the first paid purchase of an account that entered a partner's code;
            None when the catalogue gives none
        follower_premium_trial: The subscription period an account gets free for entering a partner's code, once;
            None when the catalogue gives none
        terms_version: Version of the Partner Terms a partner accepts to get a code (e.g. "1.0"); None when the
            catalogue asks for no acceptance
    """

    attribution_window_days: int
    campaign_prefix: str
    full_share_payments: int
    full_share_percent: float
    later_share_percent: float
    minimum_payout_usd: float
    payout_delay_days: int
    payout_within_days: int
    code_bonus_package: str
    follower_discount: Optional[FollowerDiscount] = None
    follower_premium_trial: Optional[FollowerPremiumTrial] = None
    terms_version: Optional[str] = None

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "Partners":
        return cls(attribution_window_days=int(document["attributionWindowDays"]),
                   campaign_prefix=document["campaignPrefix"],
                   full_share_payments=int(document["fullSharePayments"]),
                   full_share_percent=float(document["fullSharePercent"]),
                   later_share_percent=float(document["laterSharePercent"]),
                   minimum_payout_usd=float(document["minimumPayoutUsd"]),
                   payout_delay_days=int(document["payoutDelayDays"]),
                   payout_within_days=int(document["payoutWithinDays"]),
                   code_bonus_package=document["codeBonusPackage"],
                   follower_discount=(FollowerDiscount.from_document(document["followerDiscount"])
                                      if "followerDiscount" in document else None),
                   follower_premium_trial=(FollowerPremiumTrial.from_document(document["followerPremiumTrial"])
                                           if "followerPremiumTrial" in document else None),
                   terms_version=document.get("termsVersion"))

    def is_partner(self, campaign_id: str) -> bool:
        """The campaign is a partner's."""
        return campaign_id.startswith(self.campaign_prefix)

    def share_percent(self, payment_number: int) -> float:
        """The percent owed on an account's ``payment_number``-th payment (1 is the first)."""
        return self.full_share_percent if payment_number <= self.full_share_payments else self.later_share_percent
