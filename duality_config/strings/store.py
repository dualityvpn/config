"""The store copy, typed, its config numbers filled: the texts the store limits apply to."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class LimitedText:
    """A text of the store copy and the limit of its store.

    Attributes:
        path: Where the text is in its document (`googlePlay.title`)
        store: The store whose limit applies (`appStore`, `googlePlay`)
        limit_name: The limit's name in `store.json` `limits`
        text: The text, config numbers filled
        limit: The most characters the store takes
    """

    path: str
    store: str
    limit_name: str
    text: str
    limit: int

    @property
    def fits(self) -> bool:
        return len(self.text) <= self.limit


@dataclass(frozen=True)
class AppStoreLimits:
    name: int
    subtitle: int
    keywords: int
    promotional_text: int
    description: int
    whats_new: int
    in_app_purchase_name: int
    in_app_purchase_description: int

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "AppStoreLimits":
        return cls(name=document["name"], subtitle=document["subtitle"], keywords=document["keywords"],
                   promotional_text=document["promotionalText"], description=document["description"],
                   whats_new=document["whatsNew"], in_app_purchase_name=document["inAppPurchaseName"],
                   in_app_purchase_description=document["inAppPurchaseDescription"])


@dataclass(frozen=True)
class GooglePlayLimits:
    title: int
    short_description: int
    full_description: int
    whats_new: int

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "GooglePlayLimits":
        return cls(title=document["title"], short_description=document["shortDescription"],
                   full_description=document["fullDescription"], whats_new=document["whatsNew"])


@dataclass(frozen=True)
class StoreLimits:
    """The character limits of `store.json` `limits`."""

    app_store: AppStoreLimits
    google_play: GooglePlayLimits

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "StoreLimits":
        return cls(app_store=AppStoreLimits.from_document(document["appStore"]),
                   google_play=GooglePlayLimits.from_document(document["googlePlay"]))


@dataclass(frozen=True)
class InAppPurchase:
    """The name and description of an in-app purchase in one store locale."""

    product_id: str  # config product id (`premium_yearly`): a product of the catalogue
    name: str
    description: str


@dataclass(frozen=True)
class StoreListing:
    """The listing of one store locale (`localizations/store/locales/<locale>.json`), numbers filled.

    `description` and `whats_new` are the App Store's; the Google Play texts are `play_*`.
    """

    locale: str
    description: str
    whats_new: str
    subtitle: str
    keywords: str
    promotional_text: str
    play_title: str
    play_short_description: str
    play_full_description: str
    play_whats_new: str
    in_app_purchases: tuple[InAppPurchase, ...] = ()

    @classmethod
    def from_document(cls, locale: str, document: dict[str, Any]) -> "StoreListing":
        """`document`: the locale's file with the config numbers filled in."""
        app_store, play = document["appStore"], document["googlePlay"]
        return cls(
            locale=locale,
            description=document["description"],
            whats_new=document["whatsNew"],
            subtitle=app_store["subtitle"],
            keywords=app_store["keywords"],
            promotional_text=app_store["promotionalText"],
            play_title=play["title"],
            play_short_description=play["shortDescription"],
            play_full_description=play["fullDescription"],
            play_whats_new=play["whatsNew"],
            in_app_purchases=tuple(InAppPurchase(product_id, purchase["name"], purchase["description"])
                                   for product_id, purchase in document.get("inAppPurchases", {}).items()),
        )

    def limited_texts(self, limits: StoreLimits) -> tuple[LimitedText, ...]:
        """Every listing text with the limit of its store, named by its place in the document."""
        app_store, play = limits.app_store, limits.google_play
        return (
            LimitedText("appStore.subtitle", "appStore", "subtitle", self.subtitle, app_store.subtitle),
            LimitedText("appStore.keywords", "appStore", "keywords", self.keywords, app_store.keywords),
            LimitedText("appStore.promotionalText", "appStore", "promotionalText", self.promotional_text,
                        app_store.promotional_text),
            LimitedText("description", "appStore", "description", self.description, app_store.description),
            LimitedText("whatsNew", "appStore", "whatsNew", self.whats_new, app_store.whats_new),
            LimitedText("googlePlay.title", "googlePlay", "title", self.play_title, play.title),
            LimitedText("googlePlay.shortDescription", "googlePlay", "shortDescription",
                        self.play_short_description, play.short_description),
            LimitedText("googlePlay.fullDescription", "googlePlay", "fullDescription",
                        self.play_full_description, play.full_description),
            LimitedText("googlePlay.whatsNew", "googlePlay", "whatsNew", self.play_whats_new, play.whats_new),
        )


@dataclass(frozen=True)
class ReleaseText:
    """One `localizations/store/<kind>/<key>.json`: a release's texts, or the release whose texts it reuses.

    Attributes:
        kind: The directory: `whats_new` or `promotional_text`
        key: The file's name (`ios-1.0.10`)
        same_as: The key whose texts the release reuses; None when it has its own
        texts: Its own texts by store locale, numbers filled; empty with `same_as`
    """

    # The kinds, each a directory of localizations/store/.
    WHATS_NEW = "whats_new"
    PROMOTIONAL_TEXT = "promotional_text"
    KINDS = (WHATS_NEW, PROMOTIONAL_TEXT)

    kind: str
    key: str
    same_as: Optional[str]
    texts: dict[str, str]

    def limit(self, limits: AppStoreLimits) -> int:
        """The App Store limit of the kind: release notes or promotional text."""
        return limits.whats_new if self.kind == self.WHATS_NEW else limits.promotional_text


@dataclass(frozen=True)
class StoreCopy:
    """
    Attributes:
        app_name: The app's store name
        limits: The character limits of both stores
        listings: The listing of every store locale, in locale order
        release_texts: Every release text of both kinds, kind by kind, in key order
        accepted_iap_descriptions_over_limit: Store locales whose in-app purchase descriptions are
            over the limit until the owner shortens them (`overLimitAccepted`)
    """

    app_name: str
    limits: StoreLimits
    listings: tuple[StoreListing, ...]
    release_texts: tuple[ReleaseText, ...]
    accepted_iap_descriptions_over_limit: frozenset[str]

    def release_text(self, kind: str, key: str) -> Optional[ReleaseText]:
        return next((text for text in self.release_texts if text.kind == kind and text.key == key), None)
