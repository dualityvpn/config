"""The catalog the process runs with, typed and read once."""
from __future__ import annotations

from typing import ClassVar, Optional

import duality_config

from .access_levels import AccessLevels
from .builder import CatalogBuilder
from .documents import CatalogDocuments
from .plans import Partners, PaymentMethod, Plans, Referral, Voucher
from .product import Product
from .product_catalog import ProductCatalog


class InstalledConfig:
    """
    The catalog of `duality_config.catalog_dir()`: the example shipped with the package, or the
    service's own when DUALITY_CONFIG_CATALOG names one. Built on first use and kept for the process.
    """

    _catalog: ClassVar[Optional[ProductCatalog]] = None
    _access_levels: ClassVar[Optional[AccessLevels]] = None

    @classmethod
    def products(cls) -> list[Product]:
        return [Product.from_document(product) for product in duality_config.products()]

    @classmethod
    def plans(cls) -> Plans:
        return Plans.from_document(duality_config.plans())

    @classmethod
    def voucher(cls) -> Voucher:
        """How a voucher redemption is registered with Adapty. KeyError when `plans.json` lacks `voucher`."""
        return Voucher.from_document(duality_config.plans()["voucher"])

    @classmethod
    def partners(cls) -> Partners:
        """How a partner's sales are counted and paid. KeyError when `plans.json` lacks `partners`."""
        return Partners.from_document(duality_config.plans()["partners"])

    @classmethod
    def referral(cls) -> Referral:
        """The referral rewards. KeyError when `plans.json` lacks `referral`."""
        return Referral.from_document(duality_config.plans()["referral"])

    @classmethod
    def payment_methods(cls) -> tuple[PaymentMethod, ...]:
        """The payment methods outside the stores and Stripe; none when `plans.json` has no `paymentMethods`."""
        return PaymentMethod.all_of(duality_config.plans())

    @classmethod
    def documents(cls) -> CatalogDocuments:
        """Products, plans, referral rewards and paywalls: every document of the catalogue, typed.

        Raises CatalogNotFound when the catalogue lacks `paywalls.json`.
        """
        return CatalogDocuments.from_documents(
            duality_config._products_doc(), duality_config._plans_doc(), duality_config._paywalls_doc())

    @classmethod
    def catalog(cls) -> ProductCatalog:
        if cls._catalog is None:
            cls._catalog = CatalogBuilder(cls.products(), cls.payment_methods()).build()
        return cls._catalog

    @classmethod
    def access_levels(cls) -> AccessLevels:
        if cls._access_levels is None:
            cls._access_levels = AccessLevels.of(cls.plans())
        return cls._access_levels

    @classmethod
    def forget(cls) -> None:
        """Drop everything read, so the next use reads again (after DUALITY_CONFIG_CATALOG changed).

        The package's own documents too: products, plans, paywalls and the values strings are filled from.
        """
        duality_config._forget_catalog()
        cls._catalog = None
        cls._access_levels = None
