"""The catalogue as typed objects (products, plans, paywalls), and the lookups a service needs over them.

    from duality_config.catalog import InstalledConfig

    catalog = InstalledConfig.catalog()
    catalog.resolve_product("example.basic.month", "app_store").access_level
    InstalledConfig.plans().free_grant.welcome_gb
    catalog.get_by_stripe_price_id("price_...")          # current or superseded
    InstalledConfig.access_levels().highest(["basic", "premium"])

Python only: the npm package has the plain accessors of `duality_config`.
"""
from .access_levels import AccessLevels
from .builder import CatalogBuilder
from .documents import CatalogDocuments
from .entry import CatalogEntry
from .installed import InstalledConfig
from .paywalls import PaywallProduct, Paywalls, PaywallTag, Placement
from .plans import (FollowerDiscount, FollowerPremiumTrial, FreePlanGrant, OneTimePackage, Parameter, Parameters,
                    Partners, PaymentMethod, Plan, Plans, Referral, ReferralPremium, Subscription, Voucher,
                    discounted_stars)
from .product import ExternalPrice, Product, Stores, Stripe, StripeTestMode, TelegramStars, Trial
from .product_catalog import ProductCatalog
from .store import Store

__all__ = [
    "AccessLevels",
    "CatalogBuilder",
    "CatalogDocuments",
    "CatalogEntry",
    "ExternalPrice",
    "FollowerDiscount",
    "FollowerPremiumTrial",
    "FreePlanGrant",
    "InstalledConfig",
    "OneTimePackage",
    "Parameter",
    "Parameters",
    "Partners",
    "PaymentMethod",
    "PaywallProduct",
    "PaywallTag",
    "Paywalls",
    "Placement",
    "Plan",
    "Plans",
    "Product",
    "ProductCatalog",
    "Referral",
    "ReferralPremium",
    "Store",
    "Stores",
    "Stripe",
    "StripeTestMode",
    "Subscription",
    "TelegramStars",
    "Trial",
    "Voucher",
    "discounted_stars",
]
