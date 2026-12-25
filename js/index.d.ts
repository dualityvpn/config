// Types for the `duality-config` npm package (js/index.mjs). Server/Node only:
// the data is read with node:fs from the files shipped in the package.

export interface Product {
  id: string;
  name: string;
  accessLevel: string;
  internalPackageId: string;
  productType: string;
  priceUSD: number;
  periodMonths?: number;
  ttlDays: number | null;
  fallbackPackageId?: string;
  features: string[];
  gbLimit: number | null;
  unlimited?: boolean;
  /** Free trial of a new subscriber per store (ISO 8601 duration, e.g. "P14D"); null where there is none. */
  trial: { appStore: string | null; playStore: string | null; playStoreOfferId?: string } | null;
  stores: {
    appStore?: string;
    playStore?: string;
    /** Id in the Adapty custom stores of the sales the backend makes itself: Telegram Stars, vouchers, payment methods. */
    customStore?: string;
    stripe?: {
      productId: string;
      priceId: string;
      supersededPriceIds?: string[];
      /** The copy of the product in Stripe test mode, for integration tests. */
      testMode?: { productId: string; priceId: string };
    };
    /** Pseudo product id under which the Adapty dashboard grants this product by hand. */
    adapty?: string;
    /** Only on products the Telegram bot sells (monthly subscriptions); the price of 30 days in Telegram Stars (XTR). */
    telegramStars?: { priceStars: number };
    /** The price of one period with each payment method of `PlansDoc.paymentMethods` that sells the product, by method id. */
    external?: Record<string, ExternalPrice>;
  };
}

/** The price of one period of a product with a payment method outside the stores and Stripe. */
export interface ExternalPrice {
  price: number;
  /** ISO 4217. */
  currency: string;
}

/** A way to pay outside the stores and Stripe; the id means nothing to the code. */
export interface PaymentMethod {
  id: string;
  /** The Adapty custom store a payment with the method is registered in, under each product's `stores.customStore`. */
  adaptyStore: string;
  /** The name a buyer sees, by locale; `en` is always there. */
  labels: Record<string, string>;
}

export interface PlanEntry {
  name: string;
  accessLevel: string;
  bandwidthModel?: string;
  features: string[];
  maxDevices: number;
  servers?: number;
  subscriptions?: Array<{
    period: string;
    productId: string;
    gbPerMonth: number | null;
    unlimited: boolean;
  }>;
  [key: string]: unknown;
}

/** The free plan (plans.json `plans.free`): what it gives and how much. */
export interface FreePlan extends PlanEntry {
  accessLevel: 'free';
  /** Data granted once at sign-up, in GB. */
  welcomeGb: number;
  /** Data granted again at every reset, in MB. */
  recurringMb: number;
  /** Days between two resets of the recurring grant. */
  recurringTtlDays: number;
  /** Whether the backend enforces the free plan's data cap. */
  enforcementEnabled?: boolean;
  servers: number;
}

export interface Referral {
  rewardGb: number;
  referrerRewardGb: number;
  referredRewardGb: number;
  codeExpiryDays: number;
  maxActiveCodesPerUser: number;
  deferredRewardExpiryDays: number;
  /** Days of premium an account that entered a person's referral code gets at its first VPN connection, once per
   * device; absent (with the two below): the code gives no premium. */
  referredPremiumDays?: number;
  /** Days of premium the referrer gets when that account makes its first paid purchase. */
  referrerPremiumDays?: number;
  /** Most referrer rewards one account earns in a calendar year (UTC). */
  referrerRewardsPerYear?: number;
  /** The premium goes only to an account that signed up at or after this moment, UTC (`YYYY-MM-DD` or
   * `YYYY-MM-DDTHH:MM:SSZ`); absent or null: to any account. */
  referredJoinedFrom?: string | null;
}

/** How a partner's (a promo campaign's) sales are counted and paid (`partners` of `plans.json`). */
export interface Partners {
  attributionWindowDays: number;
  campaignPrefix: string;
  fullSharePayments: number;
  fullSharePercent: number;
  laterSharePercent: number;
  minimumPayoutUsd: number;
  payoutDelayDays: number;
  payoutWithinDays: number;
  /** internalPackageId of the one-time package an account gets for entering a self-signed-up partner's code (without followerPremiumTrial). */
  codeBonusPackage: string;
  /** The discount on a follower's first paid purchase; absent: none. */
  followerDiscount?: FollowerDiscount;
  /** The subscription period a follower gets free for entering the code, once per account; absent: none. */
  followerPremiumTrial?: FollowerPremiumTrial;
  /** Version of the Partner Terms a partner accepts to get a code (e.g. "1.0"); absent: no acceptance asked. */
  termsVersion?: string;
}

/** The subscription period an account gets free for entering a partner's code (`partners.followerPremiumTrial`). */
export interface FollowerPremiumTrial {
  /** Config product id (`id` in products.json) of the subscription the period is of. */
  productId: string;
  /** Length of the period, in days. */
  days: number;
  /** Price of the period as Adapty records it. */
  reportedPrice: number;
  /** ISO 4217 currency of reportedPrice. */
  reportedCurrency: string;
}

/** The discount on the first paid purchase of an account that entered a partner's code (`partners.followerDiscount`). */
export interface FollowerDiscount {
  /** Percent off the price of the first paid purchase, 1..99. */
  percent: number;
  /** Stripe coupon the site's checkout applies; null: full price on the site. */
  stripeCouponId: string | null;
  /** App Store subscription offer (an offer code) on each discounted subscription; null: full price. */
  appStoreOfferId: string | null;
  /** Google Play developer-determined offer id on each discounted base plan; null: full price. */
  playOfferId: string | null;
  /** The Mini App sells the first month for Stars at the discount, once, without renewal. */
  telegramStars: boolean;
}

export interface PlansDoc {
  plans: {
    free: FreePlan;
    basic: PlanEntry;
    premium: PlanEntry;
    oneTime: {
      packages: Array<{
        productId: string;
        name: string;
        gb: number;
        accessLevel: string;
        neverExpires: boolean;
      }>;
    };
  };
  referral: Referral;
  partners: Partners;
  paymentMethods?: PaymentMethod[];
}

export interface PaywallsDoc {
  /** The tag of the paywall title; each placement maps it to its own titleKey. */
  titleTag: string;
  placements: Array<{
    /** Adapty placement id, as the apps request it. */
    id: string;
    /** The placement's name in the generated code. */
    name: string;
    shownWhen: string;
    /** Id of the Adapty paywall assigned to the placement; null until there is one. */
    adaptyPaywallId: string | null;
    titleKey: string;
    /** Config product ids in display order; exactly one is highlighted. */
    products: Array<{ product: string; highlighted: boolean }>;
  }>;
  /** Every other tag of a layout and the Paywall.* key it shows; `product` where the store fills it. */
  tags: Array<{ tag: string; key: string; product?: string }>;
}

/** Directory of the example catalogue: invented values, full shape; the catalogue read without DUALITY_CONFIG_CATALOG. */
export function exampleCatalogPath(): string;

/** The documents of a catalogue. */
export const CATALOG_FILES: readonly ['products.json', 'plans.json', 'paywalls.json'];
/**
 * The directory the catalogue is read from: DUALITY_CONFIG_CATALOG when it is
 * set (it must hold products.json and plans.json), else the example catalogue
 * shipped in the package (exampleCatalogPath()). Throws CatalogNotFound naming the directory and the document.
 */
export function catalogDir(): string;
/** The path of one document of the catalogue in catalogDir(); throws CatalogNotFound without it. */
export function catalogPath(name: (typeof CATALOG_FILES)[number]): string;
/** The catalogue's directory does not exist or lacks a document of the catalogue. */
export class CatalogNotFound extends Error {}

export class ProductNotFound extends Error {}
export class LocaleNotFound extends Error {}
export class StringNotFound extends Error {}
export class BindingError extends Error {}

/** The package version (package.json `version`); data files have none of their own. */
export function version(): string;
export function products(): Product[];
export function plans(): PlansDoc;
export function referral(): Referral;
/** The paywalls document: Adapty placements, the title tag and the other tags of the layouts. */
export function paywalls(): PaywallsDoc;
export function product(query: {
  id?: string;
  storeProductId?: string;
  stripePriceId?: string;
}): Product;
/** Canonical USD price by config id or any store product id. */
export function priceUsd(identifier: string): number;
/** Current Stripe price id by config id or any store product id. */
export function stripePriceId(identifier: string): string;
/** Replaced Stripe price ids that existing subscribers still renew on. */
export function supersededStripePriceIds(identifier: string): string[];

/** Locales of the app strings. */
export function locales(): string[];
/** Every app string of a locale; config-held numbers filled in. */
export function strings(locale: string): Record<string, string>;
/** One app string; config-held numbers filled in, `params` applied by placeholder name. */
export function string(
  key: string,
  locale: string,
  params?: Record<string, string | number>,
): string;
/** Store copy of one locale (localizations/store/locales/<locale>.json), config numbers filled. */
export interface StoreListing {
  metadata: { language: string; note?: string };
  /** The App Store description and the Google Play full description. */
  description: string;
  whatsNew: string;
  appStore: { subtitle: string; keywords: string; promotionalText: string };
  googlePlay: { title: string; shortDescription: string };
  /** By config product id (`premium_yearly`); only in the locales that have in-app purchase copy. */
  inAppPurchases?: Record<string, { name: string; description: string }>;
}

/** The app's store name, used where a locale has no title of its own. */
export function storeAppName(): string;
/** Store locales: one key for both stores (en-US, ru-RU, tr). */
export function storeLocales(): string[];
export function storeListing(locale: string): StoreListing;
/** Release notes by key (<app>-<version>), each {locale: text}. */
export function storeWhatsNew(): Record<string, Record<string, string>>;
/** Promotional texts by key, each {locale: text}. */
export function storePromotionalTexts(): Record<string, Record<string, string>>;
