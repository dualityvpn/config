# Changelog

The version is `package.json` `version`; it is the only one. A release is the
git tag `v<version>`; consumers pin that tag.

## Unreleased

## 9.2.0

A person's referral code can give its month of premium only to accounts that signed
up from a date; an account that signed up earlier gets the code's traffic package.

Added
- Optional `referredJoinedFrom` in the `referral` block of `plans.json`: `YYYY-MM-DD`
  (midnight UTC) or `YYYY-MM-DDTHH:MM:SSZ`; absent or null, the premium goes to any
  account, as before. Only with `referredPremiumDays`. It is text, so it is no
  parameter and does not reach the apps as a constant.
- `ReferralPremium.referred_joined_from`: an aware UTC datetime, None without the key;
  `referredJoinedFrom` in `index.d.ts`. The example catalogue: `2027-01-01T00:00:00Z`.

## 9.1.0

A catalogue can give a month of premium for a person's referral code in place of
its traffic package: to the account that enters the code at its first VPN
connection, and to the referrer when that account first pays.

Added
- Optional `referredPremiumDays`, `referrerPremiumDays` (integers, 1..366) and
  `referrerRewardsPerYear` (an integer, >= 1) in the `referral` block of
  `plans.json`: all three or none. A catalogue without them gives no premium
  (the code gives its packages, as before). The periods are of the subscription
  of `partners.followerPremiumTrial` at its reported price; rule
  `ReferralPremiumHasATrial`: a catalogue with them has that block.
- `ReferralPremium`, `Referral.premium` (None without the keys),
  `InstalledConfig.referral()`; the three keys in `index.d.ts`. As numbers of
  `referral` they reach the apps as constants. The example catalogue: 30, 30, 12.

App strings for the invite reward: a month of Premium instead of free traffic.

Added
- `Dashboard.LimitExhausted.Invite.Title`, `.Description`, `.Button`: the invite offer
  on the traffic limit card.
- `Referral.Free.Month` (the badge) and `Referral.Rules` (one free month per device
  for the friend).
- `Referral.Steps.Link`, `.Connect`, `.Subscribe`: how the invite works, in three steps.
- `Referral.Invited.Empty`, `Referral.Claim`: the empty list and the claim button.

Changed
- `Referral.Subtitle` and `Referral.Free.Title` describe the month of Premium.

The store copy says only what the service does.

Changed
- Store descriptions, all locales: "strict no-logs policy, we never track, store
  or sell your activity" is now "no browsing logs: our VPN servers do not record
  the sites you visit"; "high speed, no throttling" is now "encrypted connection
  over TLS"; the App Store Free plan line no longer offers a Premium trial (the
  trials belong to the subscriptions) and reads as the Google Play one.
- Promotional texts (current and `promotional_text/`): no "zero logs" and no
  "blazing-fast"; the Premium 7-day trial stays.
- English descriptions: the "whether you're..." opener is replaced; the Basic
  yearly in-app purchase description loses its exclamation mark in every locale
  that had one.

## 9.0.0

A product's id in the custom stores, where the backend registers the sales it
makes itself (Telegram Stars, vouchers, payment methods), is named for what it
is; the custom store of a payment method is the catalogue's.

Changed (breaking)
- `products.json`: `stores.customStore` (a string, required) replaces the
  store id it had before under another key. A catalogue with the old key fails
  the schema check.
- `plans.json`: a payment method requires `adaptyStore` (`[a-z][a-z0-9_]*`), the
  Adapty custom store its payments are registered in, under each product's
  `stores.customStore` id. Rule `PaymentMethodStoresAreCustom`: it is none of
  the stores of `Store`.
- `Stores.custom_store`, `CatalogEntry.custom_store_product_id` and
  `Product.store_product_ids` replace the former names; `Store` lost the member
  of that store: a purchase in a payment method's store resolves by the store's
  name (`resolve_product(custom_store_id, method.adapty_store)`).
- `CatalogBuilder(products, payment_methods=())` and
  `ProductCatalog(entries, payment_methods=())`: every entry resolves under its
  custom store id in each method's store.

Added
- `PaymentMethod.adapty_store`; `ProductCatalog.get_payment_method(method_id)`,
  `payment_method_stores` and `custom_stores` (Telegram Stars, vouchers and the
  methods' stores). `customStore` and `PaymentMethod.adaptyStore` in
  `index.d.ts`. The example catalogue: `example_method` in `example_store`.

## 8.4.0

A catalogue can sell its products with payment methods outside the app stores and
Stripe, at a price of their own.

Added
- An optional `paymentMethods` array in `plans.json`: `id` (`[a-z][a-z0-9_]*`,
  opaque to the code) and `labels`, the name a buyer sees by locale (`en`
  required). A catalogue without it has none.
- An optional `stores.external` block on a product in `products.json`: by method
  id, `price` (> 0) and `currency` (ISO 4217) of one period. A method not named
  there does not sell the product. The validator refuses a method id that is not
  in `paymentMethods` and a method listed twice (`ExternalPricesNameAMethod`).
- `PaymentMethod` (`label(locale)`, by the locale's language, English where it
  has none),
  `InstalledConfig.payment_methods()`, `CatalogDocuments.payment_methods`;
  `ExternalPrice`, `Stores.external_prices`,
  `CatalogEntry.external_prices` / `external_price(method_id)` (on the entry of a
  product as it is sold), `ProductCatalog.get_external_products(method_id)` and
  `get_external_product(method_id, config_product_id)`. `PaymentMethod`,
  `ExternalPrice`, `PlansDoc.paymentMethods` and `stores.external` in
  `index.d.ts`. The example catalogue: `example_method`, priced in EUR on the
  four subscriptions.

## 8.3.0

A catalogue can name the version of the Partner Terms a partner accepts to get a
code.

Added
- An optional `termsVersion` string in the `partners` block of `plans.json`
  (`major.minor`, e.g. `"1.0"`). A catalogue without it asks for no acceptance.
- `Partners.terms_version` (None without it); `termsVersion` in `index.d.ts`.
  The example catalogue: `"1.0"`.

## 8.2.0

A catalogue can give the accounts that enter a partner's code a subscription
period free, once per account, in place of the code's package.

Added
- An optional `followerPremiumTrial` block in the `partners` block of
  `plans.json`: `productId` (the config product id of the subscription),
  `days` (an integer, 1..366), and `reportedPrice` (>= 0) / `reportedCurrency`,
  the price Adapty records for the period. A catalogue without it gives none
  (the code gives `codeBonusPackage`, as before); one with it must have every
  field.
- `FollowerPremiumTrial`, `Partners.follower_premium_trial` (None without the
  block); `FollowerPremiumTrial` in `index.d.ts`. The example catalogue: 30 days
  of `premium_monthly`, reported at 0 USD.

## 8.1.0

A catalogue can give the accounts that enter a partner's code a discount on their
first paid purchase, and say on which payment rail it is set up.

Added
- An optional `followerDiscount` block in the `partners` block of `plans.json`:
  `percent` (an integer, 1..99), `stripeCouponId`, `appStoreOfferId` and
  `playOfferId` (a string, or null where that rail sells at the full price) and
  `telegramStars` (a boolean). A catalogue without it gives no discount; one
  with it must have every field.
- `FollowerDiscount`, `Partners.follower_discount` (None without the block) and
  `FollowerDiscount.discounted_stars` (and `discounted_stars(price, percent)`,
  for an invoice made at an earlier percent). `FollowerDiscount` in `index.d.ts`. The
  example catalogue: 50 %, an example Stripe coupon and Play offer, no App Store
  offer, Stars on.

## 8.0.0

A partner can sign up by himself in the customer bot; the code he gets gives the
accounts that enter it a package the catalogue names.

Changed (breaking)
- The `partners` block of `plans.json` requires `codeBonusPackage` (a string,
  the `internalPackageId` of a one-time package). A catalogue without it fails
  the schema check.

Added
- `Partners.code_bonus_package`, `CatalogDocuments.partners`.
- Rule `PartnerCodePackageIsSold`: a one-time product gives that package.
- `Partners` in `index.d.ts`, and `PlansDoc.partners`. The example catalogue:
  `SMALL`.

## 7.0.0

A catalogue says within how many days a partner's payout request is paid.

Changed (breaking)
- The `partners` block of `plans.json` requires `payoutWithinDays` (an integer,
  >= 1). A catalogue without it fails the schema check.

Added
- `Partners.payout_within_days`. The example catalogue: 7 days.

## 6.1.0

The strings of the apps' "Set up a router" screen, opened from the side menu: what
a VPN on the router does, which routers it works with, and the link to the guide
on the site.

Added
- 6 app strings in every locale (311 -> 317 keys): `Router.Title` (the menu row and
  the screen's title), `Router.Description`, `Router.Supported` (OpenWrt for now),
  `Router.Computer` (the setup is done from a computer), `Router.OpenGuide` and
  `Router.SendLink` (the two buttons). The row's badge is the existing
  `Settings.New`.

## 6.0.0

A catalogue says how a partner's (a promo campaign's) sales are counted and paid.

Changed (breaking)
- `plans.json` requires a `partners` block: `attributionWindowDays` (an integer,
  >= 1), `campaignPrefix` (a string), `fullSharePayments` (an integer, >= 0),
  `fullSharePercent` and `laterSharePercent` (0..100), `minimumPayoutUsd` (>= 0)
  and `payoutDelayDays` (an integer, >= 0). A catalogue without it fails the
  schema check.

Added
- `Partners` and `InstalledConfig.partners()`: the block, typed. The example
  catalogue: 30 days, `creator_`, 100 % of the first 2 payments of an account,
  30 % of the later ones, 20 USD, 45 days.

## 5.1.0

The strings of the one "Enter a code" field of the apps: a voucher key, a referral
code or a promo code, sent as typed to the backend's `POST /v1/code/redeem`.

Added
- 15 app strings in every locale (296 -> 311 keys): `Code.Title`, `Code.Description`,
  `Code.Placeholder`, `Code.Redeem`; the answers `Code.Voucher.Redeemed` (`plan`,
  `date`, filled by the app) and `Code.Referral.Applied`; one `Code.Error.*` per
  refusal: `NotFound` (15001, 13201, 13202), `AlreadyRedeemed` (15002),
  `Unavailable` (15004), `ActiveSubscription` (15008: the key can be redeemed once
  the current subscription ends), `TooManyAttempts` (429), `OwnCode` (13203),
  `Expired` (13204), `AlreadyUsed` (13205, 13206), `UnlimitedTraffic` (13301).
  Any other failure shows the apps' existing `NetworkError.*` strings.

## 5.0.0

A catalogue says how a voucher redemption is registered with Adapty.

Changed (breaking)
- `plans.json` requires a `voucher` block: `reportedPrice` (a number, >= 0) and
  `reportedCurrency` (ISO 4217). A catalogue without it fails the schema check.

Added
- `Voucher` and `InstalledConfig.voucher()`: the block, typed. The example
  catalogue reports 0.01 USD.

## 4.1.0

A store for voucher keys: a reseller sells a key outside the app and the backend
registers its redemption with Adapty as a purchase of a custom store. No data
file, schema, string or npm accessor changes: the entries are derived from the ids
every catalogue already has, so the example and an operator catalogue both get them.

Added
- `Store.VOUCHER` (`voucher`). Every subscription as it is sold resolves under
  it by its custom store product id, as a Telegram Stars purchase does
  (`resolve_product(custom_store_id, "voucher")`); a one-time product, a manual
  grant and a Stripe test-mode copy do not.
- `ProductCatalog.get_voucher_products()` and `get_voucher_product(config_id)`:
  the subscriptions a voucher can give.

## 4.0.0

The package no longer ships the operator's catalogue. Without `DUALITY_CONFIG_CATALOG` it reads
its example (`examples/minimal`), whose ids and prices are invented; a consumer that sells
something sets the variable to its own catalogue's directory. The strings and the store copy
stay; the site plan copy, which nothing read, is removed.

Removed (breaking)
- `config/products.json`, `config/plans.json`, `config/paywalls.json`: the operator's catalogue,
  from the repository, the wheel (`duality_config/_data/config/`) and the npm tarball. The
  default of `catalog_dir()` / `catalogDir()` is `example_catalog_path()` /
  `exampleCatalogPath()`; both keep their names and return the same directory as before.
- The site plan copy: `localizations/site/plans.source.json`, `site_strings()` and
  `site_locales()` (Python), `siteStrings()` and `siteLocales()` (npm), the type `StringTree`,
  the `site` generator platform (`SiteMessages`, `messages.plans.json`, `Generation.site()`,
  `--platforms site`), `PlanCopySource`, `LocalizationsReader.plan_copy_source()`, the `site`
  and `localeSets` sections of the API dump, and their tests.
- `BoundCopy` per-locale labels (`source.<key>` bindings, `labels`, `BoundCopy.from_document`):
  only the site copy used them.
- `plans.free.gbPerWeek`: from the schema and the example. Only the site copy read it. The free
  plan's schema now names every field it has (`additionalProperties: false`), and `welcomeGb`,
  `recurringMb` and `recurringTtlDays` are required. The generated constants lose
  `DualityConfig.Plans.Free.gbPerWeek` (Swift) and `ConfigFreePlan.gbPerWeek` (Dart); neither app
  used them.
- `localizations/adapty/` (the English export of the operator's Adapty paywall, with its element
  and product ids) and `LocalizationsReader.adapty_template()`.
  `python -m duality_config.tools.generators.adapty_csv` requires `--template`.
- `tests/test_operator_catalogue.py` and the `operator` test marker.

Changed (breaking)
- In-app purchase copy (`localizations/store/locales/*.json` `inAppPurchases`, returned by
  `store_listing()` / `storeListing()`) is keyed by config product id (`premium_yearly`) instead
  of App Store product id. Each entry's former key is its product's `stores.appStore` in the
  operator's catalogue. `InAppPurchase.product_id` is the config id. The texts are unchanged.

Added
- `FreePlanGrant` (`duality_config.catalog`) and `Plans.free_grant`: what the free plan gives,
  typed (`welcome_gb`, `recurring_mb`, `recurring_ttl_days`, integers); `KeyError` names a
  missing field or a missing free plan.
- npm: `FreePlan`, the type of `plans().plans.free` (`welcomeGb`, `recurringMb`,
  `recurringTtlDays` as numbers); `Product.trial.playStoreOfferId`.
- Rules: `PlayTrialsNameTheirOffer` (a Google Play trial and its `playStoreOfferId` go together),
  `InAppPurchasesNameProducts` (every in-app purchase key is a product of the catalogue in use).
- The example has an Adapty manual grant for Basic (`example_manual_grant_basic`) as well as for
  Premium.

Unchanged: every accessor not named above, the app strings and the store texts, and the output of
the `ios` and `flutter` generators for a given catalogue, byte for byte (for a catalogue without
`gbPerWeek`, without that constant).

Migration
- Operator (private catalogue): remove `plans.free.gbPerWeek` from `plans.json`; 4.0.0 rejects
  the field (`validate --catalog` fails on it). Run
  `python -m duality_config.tools.validate --all --catalog DIR` and
  `DUALITY_CONFIG_CATALOG=DIR python -m pytest tests -m catalogue` against it. Keep the Adapty
  export with the catalogue and pass it with `--template`.
- Backend: set `DUALITY_CONFIG_CATALOG` wherever a real catalogue is meant (the deploy already
  does). Read the free plan's grant from `Plans.free_grant` instead of `Plan.parameters.values`.
- Site: the production image already sets the variable for the build and the server; a clone
  without the private catalogue shows the example's prices. `plans().plans.free` is typed, so the
  zod schema of the free plan can go.
- iOS and Android: no change; both name the catalogue explicitly. The stand-in constants
  generated from the example lose `gbPerWeek`.
- Store toolkit: set `DUALITY_CONFIG_CATALOG` to the private catalogue for every command that
  reads prices, products or the store copy's numbers; a key of `inAppPurchases` is a config
  product id (its App Store id is `product(id=key)["stores"]["appStore"]`).

## 3.1.0

The kill switch exists again in both apps, so the strings for it are added and the
store copy says what it does. No key is renamed or removed.

Added
- `Settings.KillSwitch.Title` and `Settings.KillSwitch.Description` (both apps:
  the iOS and macOS switch "Kill switch", which blocks traffic outside the VPN
  while the VPN is on, including when the connection drops; local network devices
  stay reachable).
- `Settings.KillSwitch.SystemDescription` (Android only: the app cannot block by
  itself, the system's Always-on VPN with Block connections without VPN does; the
  row opens the system VPN settings). The system setting names are written as
  Android's own settings show them in each language; on some phones the maker
  names them differently.

Changed
- Store copy (`localizations/store`): one feature line about the kill switch in
  every description and Google Play full description, after the free plan line.
  The App Store `description` says there is a kill switch setting that blocks
  traffic outside the VPN while the VPN is on; the Google Play `fullDescription`
  says the app works with Android's Always-on VPN and its option to block
  connections without VPN. "DNS leak protection", "your real IP stays hidden,
  always" and `unblock` stay out. Nothing is pushed to the stores by this release.
- kk, ky, uz, hy, hi still need a native reader.

## 3.0.1

Copy fixes in every locale. Two keys change (see the map below); no placeholder
or API change.

Changed
- `SignUp.Subtitle` states what the screen is for ("Create an account to use
  Duality VPN.") instead of promising an internet without borders.
- The terms document has one name, "Terms of Service", in each locale the term
  its Settings row already used. English and Indonesian write the document
  names in title case in Settings and on the paywall too (`Settings.PrivacyPolicy`,
  `Paywall.Privacy`, `Paywall.Terms`). Hindi `SignUp.Registration.ToC` takes the
  name with "स्वीकार करता हूँ" (the new name cannot stand before "से").
- The dashboard greeting is one string, "Welcome to Duality VPN", in every
  locale (the two-part "Welcome" + "to duality.vpn" could not be grammatical in
  Japanese, Turkish, Kazakh, Kyrgyz, Uzbek or Hindi). `SignIn.Welcome.Subtitle`
  names the brand as "Duality VPN" in every locale ("Log in to Duality VPN").
- Store copy (`localizations/store`): no kill switch (neither app has one) and no
  unblocking or "stream freely": the kill switch feature line is gone from every
  description and Google Play full description; `unblock` and its translations,
  and `kill,switch`, are gone from the App Store keywords; the Google Play short
  descriptions that offered unblocked sites and the promotional texts (current
  and the 1.0.6 and 1.0.7 records) no longer say so, and lose their exclamation
  marks. Nothing is pushed to the stores by this release.
- kk, ky, uz, hy, hi still need a native reader.

Renamed or merged keys (old -> new)

  | Was | Is |
  |---|---|
  | `SignUp.Registration.TermsAndConditions` | `Settings.TermsOfService` |
  | `Dashboard.Welcome.Subtitle` | `Dashboard.Welcome.Title` (the whole greeting; `SignUp.Welcome` is no longer shown before it) |
## 3.0.0

The Telegram bot's plan copy is removed: nothing read it. The bot keeps its own
messages and takes only prices and products from this package.

Removed (breaking)
- `localizations/telegram/plans.source.json` (the bot's `plans` strings, en and ru).
- `telegram_strings(locale)` and `telegram_locales()` (Python),
  `telegramStrings(locale)` and `telegramLocales()` (npm).
- The generator platform `telegram` (`<locale>.plans.json`): the `TelegramStrings`
  generator, `Generation.telegram()` and the `telegram` choice of
  `generate --platforms`.
- The validator's check that the generated Telegram referral reward shows the
  catalogue's number (`GeneratedOutputCheck.telegram_reward_renders`).
- The `telegram` sections of the API dump (`tools/dump_api.py`, `tools/dump_api.mjs`).

Unchanged: the Telegram Stars prices of the catalogue (`stores.telegramStars`,
`TelegramStars`, `get_telegram_stars_products`), the site copy and every output of
the `ios`, `flutter` and `site` generators, byte for byte.

## 2.0.1

Content only: no key, placeholder or API change.

Changed
- Sign-up consent lines (`SignUp.Registration.ToC`, `.Privacy`, `.Bandwidth`) in
  every locale: plain sentences. The Privacy line is only an agreement with the
  linked document ("I agree to the %1$@."); it no longer says anything about data
  disclosed to third parties. The document names (`SignUp.Registration.TermsAndConditions`,
  `.PrivacyPolicy`, `.BandwidthPolicy`) are standalone titles in every locale
  (iOS shows them as titles too); where a language needs another case in the
  sentence, the sentence names the document in quotes (ru, uk, pl, el) or attaches
  the case ending to the fixed name (tr, kk, ky, uz, hy).
- A wrong product name removed from 15 locales.
- Review of all 21 locales: the 32 machine-translated strings of 2.0.0 and the
  rest of each file (terminology, platform wording, grammar, ICU plural forms,
  typography, exclamation marks and filler removed). English: broken or
  inconsistent strings fixed (`Biometric.buttonTitle.logout`,
  `Fields.Password_Confirm.Title`, `SignUp.Subtitle`, sentence case, "e-mail",
  the routing texts and others). `Dashboard.Traffic.Available` has no trailing
  space in any locale (the Android app adds it).
- kk, ky, uz, hy, hi still need a native reader.

## 2.0.0

One dictionary for both apps: the iOS and the Android app read the same keys, in
the same 21 locales, and every locale has every key.

Removed (breaking)
- The Flutter alias layer: `localizations/app/aliases/flutter.json`,
  `duality_config.strings.FlutterAliases`, `LocalizationsReader.flutter_aliases()`
  and the rule `PaywallStringsHaveNoFlutterAlias`. The ARB key of a string is its
  key in lower camel case, one rule for every key: `FlutterArb.arb_key`
  (`Dashboard.ButtonTitle.Connect` -> `dashboardButtonTitleConnect`). Every getter
  of the Android app changes name once.
- Partial locales: the `fallback` metadata (the schema now rejects it),
  `AppLocale.fallback`, `AppStrings.complete` / `partial` / `with_fallback` /
  `untranslated` / `without_fallback`, the rule `PartialLocalesHaveTheirFallback`
  and `validate --untranslated`. The 15 locales that were partial have every key.
- The platform policy: `localizations/platforms.json`, its schema, `AppPlatforms`,
  `platform_locales()` (Python) and `platformLocales()` (npm). Both apps ship every
  locale of `locales()`.
- `duality_config._l10n`: its functions are typed classes of
  `duality_config.strings`: `Template` (one string: placeholders in both
  notations, one-pass substitution, literal numbers), `BindingContext` (config
  paths and `BindingError`), `BoundCopy` (the site, bot and store copy filled from
  their bindings; `PlanCopySource.copy`). `BindingError` is still importable from
  `duality_config`. Every rendering of every surface is byte for byte what 1.27.0
  renders for the same dictionary.
- `localizations/app/variants/` (A/B copy that nothing read, keyed by keys that
  no longer exist).
- The validator's check of a sibling `duality-flutter` checkout's ARB keys.
- 205 app string keys: the `Flutter.*` keys (each merged into the shared key
  that says the same thing, given a feature's name, or removed as unused), keys
  with the same text and meaning merged into one, and keys neither app shows.
  The bindings of the removed `Subscriptions.Basic.description4`,
  `Subscriptions.Premium.description4/5` and `Subscriptions.Bandwidth.*` went with
  them.

Added
- `python -m duality_config.tools.string_usage --ios DIR --android DIR`: for every
  key, the locales that lack it and whether the iOS app, the Android app or this
  package's paywall and Adapty exports reference it; exits 1 for a key missing in a
  locale or referenced by no one. `tests/test_string_usage.py` runs it on the app
  checkouts named by `DUALITY_IOS_DIR` and `DUALITY_ANDROID_DIR`.
- The rule `KeysNameNoPlatform` (no key starts with `iOS`, `macOS`, `Android`,
  `Flutter`); `LocalesHaveTheReferenceKeys` (every locale has exactly English's
  keys) is part of `validate --all`.
- Machine translations of the strings only the Android app had into the 15
  locales that lacked them (32 strings each), not yet reviewed by native speakers.

Changed
- English: `FieldsErrors.Email.IsEmpty`, `FieldsErrors.Password.IsEmpty`,
  `FieldsErrors.Password.PasswordsDontMatch` and
  `FieldsErrors.Password.TooLowPrivacy` take the Android wording; the speed and
  ping strings take a `String` (the text the app formats).

Renamed or merged keys (old -> new)

<details>
<summary>85 keys</summary>

  | Was | Is |
  |---|---|
  | `Account.Change_Email` | `ChangeEmail.Title` |
  | `Account.RestoreAlert.Button.Done` | `Common.Done` |
  | `Account.Subscription.Date.NextReset` | `Account.Subscription.Description.NextReset` |
  | `Account.Subscription.Date.RenewalDate` | `Account.Subscription.Description.RenewalDate` |
  | `Account.Subscription.SubscriptionType.Premium` | `Common.Premium` |
  | `ChangeLanguage.RestartRequired.Cancel` | `Common.Cancel` |
  | `ChangePassword.CurrentPassword` | `Account.Your_Current_Password` |
  | `ClientVersion.alert.button.title` | `Common.Update` |
  | `Common.Disconnect` | `Dashboard.ButtonTitle.Disconnect` |
  | `Dashboard.ButtonTitle.Premium` | `Common.Premium` |
  | `Dashboard.ButtonTitle.Routing` | `Routing.routing.title` |
  | `Dashboard.Traffic.GB` | `Common.GB` |
  | `Dashboard.Traffic.MB` | `Common.MB` |
  | `Flutter.Auth.AboutThatMyData` | `SignUp.Registration.Privacy` |
  | `Flutter.Auth.DontHaveAnAccount` | `SignIn.NoAccount.Prompt` |
  | `Flutter.Auth.DontReceiveTheEmail` | `RecoverAccount.Resend.Prompt` |
  | `Flutter.Auth.EmailMustIncludeAt` | `FieldsErrors.Email.RegexFailed` |
  | `Flutter.Auth.IAgreeWith` | `SignUp.Registration.ToC` |
  | `Flutter.Auth.PasswordMustBe` | `FieldsErrors.Password.TooLowPrivacy` |
  | `Flutter.Auth.PasswordsDoNotMatch` | `FieldsErrors.Password.PasswordsDontMatch` |
  | `Flutter.Auth.PleaseEnterYourEmail` | `FieldsErrors.Email.IsEmpty` |
  | `Flutter.Auth.PleaseEnterYourPassword` | `FieldsErrors.Password.IsEmpty` |
  | `Flutter.Auth.ResendEmail` | `RecoverAccount.Resend.Button` |
  | `Flutter.Auth.SignUpWithApple` | `SignUp.WithApple` |
  | `Flutter.Auth.SignUpWithEmail` | `SignUp.WithEmail` |
  | `Flutter.Auth.SignUpWithGoogle` | `SignUp.WithGoogle` |
  | `Flutter.Common.Decline` | `Common.Decline` |
  | `Flutter.Common.Retry` | `Common.Retry` |
  | `Flutter.Dashboard.Available` | `Dashboard.Traffic.Available` |
  | `Flutter.Dashboard.Disconnecting` | `Dashboard.ButtonTitle.Disconnecting` |
  | `Flutter.Dashboard.NextResetInDays` | `Dashboard.Traffic.NextResetInDays` |
  | `Flutter.Dashboard.NextResetInHours` | `Dashboard.Traffic.NextResetInHours` |
  | `Flutter.Dashboard.Status` | `Account.Subscription.Description.Status` |
  | `Flutter.Dashboard.WelcomeToVpn` | `Dashboard.Welcome.Subtitle` |
  | `Flutter.Dashboard.YourGbAreExhausted` | `Dashboard.LimitExhausted.Description` |
  | `Flutter.Errors.AcceptVpnPrivacyPolicy` | `PolicyAcceptance.Vpn.Title` |
  | `Flutter.Errors.CouldntLoadProducts` | `subscription.error_product_fetch_failed` |
  | `Flutter.Errors.EmptySecureStorage` | `Errors.EmptySecureStorage` |
  | `Flutter.Errors.EmptyServerList` | `Errors.EmptyServerList` |
  | `Flutter.Errors.NoInternetText` | `NetworkError.noInternet` |
  | `Flutter.Errors.NoInternetTitle` | `NetworkError.Title` |
  | `Flutter.Errors.NoVpnPrivacyPolicy` | `Errors.NoVpnPrivacyPolicy` |
  | `Flutter.Errors.TrafficNotAvailable` | `Errors.TrafficNotAvailable` |
  | `Flutter.Errors.UnauthorizedServer` | `NetworkError.unauthorized` |
  | `Flutter.Errors.UnknownApi` | `NetworkError.invalidResponse` |
  | `Flutter.Notifications.WeStronglyRecommend` | `Notification.Recommendation.Title` |
  | `Flutter.Plans.ConnectionSpeedUnitsKb` | `Dashboard.ConnectedInformation.SpeedKbps` |
  | `Flutter.Plans.GigabytesCount` | `Common.GB` |
  | `Flutter.Plans.NoLogging` | `Subscriptions.Feature.NoLogs` |
  | `Flutter.Plans.PingForTimeMs` | `Dashboard.ConnectedInformation.PingMs` |
  | `Flutter.Profile.AccountNotVerified` | `Account.NotVerified` |
  | `Flutter.Referral.InvitationToDualityVpn` | `Referral.Share.InvitationTitle` |
  | `Flutter.Referral.TryDualityVpn` | `Referral.Share.Subject` |
  | `Flutter.Routing.CustomizeWhichDirections` | `RoutingOnboarding.ExcludeEverything.Description` |
  | `Flutter.Routing.EmptyList` | `Routing.EmptyList` |
  | `Flutter.Routing.EnterRuleName` | `CustomRouting.name.placeholder` |
  | `Flutter.Routing.UnnamedRule` | `Routing.UnnamedRule` |
  | `Flutter.Settings.AboutBandwidthPolicyAgreement` | `SignUp.Registration.Bandwidth` |
  | `Flutter.Settings.BandwidthPolicy` | `SignUp.Registration.BandwidthPolicy` |
  | `Flutter.Subscriptions.PurchasePending` | `Subscriptions.PurchasePending` |
  | `Menu.Account` | `Account.Title` |
  | `Menu.Refer` | `Referral.Title` |
  | `Menu.Settings` | `Settings.Title` |
  | `Network.routing` | `Routing.routing.title` |
  | `PolicyAcceptance.Error.accept` | `PolicyAcceptance.Button.accept` |
  | `Referral.Invited.GB` | `Common.GB` |
  | `Referral.Invited.Premium` | `Common.Premium` |
  | `Routing.Custom_Routing.description` | `Network.CustomRouting.Description` |
  | `Routing.Custom_Routing.title` | `Network.CustomRouting.Title` |
  | `Routing.Custom_Routing.your_rules.exclude_all` | `CustomRouting.mainServer.excludeAll.title` |
  | `RoutingOnboarding.DirectTraffic.Title` | `Routing.EmptyState.Feature2.title` |
  | `RoutingOnboarding.ExcludeCountries.Title` | `Routing.EmptyState.Feature1.title` |
  | `RoutingOnboarding.Header` | `Routing.routing.title` |
  | `RoutingOnboarding.Information.Title` | `Network.CustomRouting.Description` |
  | `Settings.Language` | `ChangeLanguage.Title` |
  | `Settings.Network` | `Network.title` |
  | `SignUp.Registration.Welcome.Subtitle` | `SignUp.Subtitle` |
  | `Subscriptions.Basic.description4` | `Subscriptions.Feature.UpTo` |
  | `Subscriptions.Free.Basic` | `Account.Subscription.SubscriptionType.Basic` |
  | `Subscriptions.Free.Premium` | `Common.Premium` |
  | `Subscriptions.Package.Monthly.Basic` | `Subscriptions.Package.Unlimited` |
  | `Subscriptions.Package.Monthly.Premium` | `Subscriptions.Package.Unlimited` |
  | `Subscriptions.Package.Year.Basic` | `Subscriptions.Package.Unlimited` |
  | `Subscriptions.Package.Year.Premium` | `Subscriptions.Package.Unlimited` |
  | `Subscriptions.Premium.description4` | `Subscriptions.Feature.UpTo` |

</details>

Removed keys: <details><summary>120 keys</summary>

`Account.ButtonTitle.Change`, `Account.DeleteAlert.Buttons.Delete`, `Account.Subscription.Button.Package`, `Account.Subscription.NetworkLimit`, `Biometric.buttonTitle.login`, `Biometric.buttonTitle.save`, `Biometric.title`, `Common.Phone`, `CustomRouting.cancelButton.title`, `CustomRouting.direction.instruction`, `CustomRouting.exclusion.instruction`, `CustomRouting.mainServer.excludeAll.description`, `CustomRouting.selectedRule`, `CustomRouting.server`, `Dashboard.InformationConnected`, `Dashboard.NetworkTitle`, `FAQ.DataCollection.description`, `FAQ.DataCollection.title`, `FAQ.SlowConnection.title`, `FAQ.SupportSection`, `FAQ.Works.description`, `FAQ.Works.title`, `FAQ.email`, `FAQ.title`, `Fields.Fullname.Title`, `Fields.Username.Title`, `FieldsErrors.Username.InvalidParameters`, `Flutter.Auth.Authorization`, `Flutter.Auth.BiometricSignIn`, `Flutter.Auth.CreateAccount`, `Flutter.Auth.DontReceiveEmail`, `Flutter.Auth.EnterThePhoneNumber`, `Flutter.Auth.LogInWithGoogle`, `Flutter.Auth.PasswordShouldInclude`, `Flutter.Auth.RecoverAccount`, `Flutter.Auth.SentVerificationCode`, `Flutter.Auth.SignUpWithPhone`, `Flutter.Common.Search`, `Flutter.Countries.Russia`, `Flutter.Countries.UnitedStates`, `Flutter.Dashboard.NetworkStatusInformation`, `Flutter.Dashboard.RemainingTraffic`, `Flutter.Dashboard.SelectServerLocation`, `Flutter.Dashboard.UnknownConnection`, `Flutter.Misc.Faq`, `Flutter.Misc.NetworkPrivacy`, `Flutter.Misc.SelectLocation`, `Flutter.Plans.GetPackage`, `Flutter.Plans.UnlimitedTraffic`, `Flutter.Profile.SignOut`, `Flutter.Profile.SignOutConfirmation`, `Flutter.Routing.YourRuleName`, `Flutter.Settings.BiometricSettings`, `Flutter.Settings.Configure`, `Menu.FAQ`, `Menu.issue`, `Network.CustomRouting.AddButton.Title`, `Network.CustomRouting.Alert.Title`, `Network.InternetBar.Description`, `Network.InternetBar.Title`, `Network.LocalNetwork.Description`, `Network.LocalNetwork.Title`, `Network.privacy`, `Notification.Header`, `Notification.Message.Close_vpn_connect`, `Referral.Button.Title`, `Referral.Error.NoUserID`, `Referral.Free.Subtitle`, `Referral.QR.FileName`, `Referral.QR.SaveImage`, `Referral.QR.Saved`, `Referral.QR.SavedToPhotos`, `Referral.Success.LinkCopied`, `Referral.Success.YourID`, `ReportAProblem.Button.send`, `ReportAProblem.LoadFile.Error.fileToLarge`, `ReportAProblem.LoadFile.Error.multipleFilesNotAllowed`, `ReportAProblem.LoadFile.Error.unsupportedFileType`, `ReportAProblem.LoadFile.Error.uploadFailed`, `ReportAProblem.linkFile`, `ReportAProblem.linkLogs`, `ReportAProblem.max`, `ReportAProblem.placeholder`, `ReportAProblem.screenshot`, `ReportAProblem.text.error`, `ReportAProblem.title`, `ReportAProblem.whatHappened`, `Routing.Custom_Routing.your_rules`, `SelectedServer.customRouting.createButton.title`, `SelectedServer.customRouting.title`, `SelectedServer.title`, `ShortCut.DisableVPN`, `ShortCut.EnableVPN`, `Subscriptions.Bandwidth.Large`, `Subscriptions.Bandwidth.Medium`, `Subscriptions.Bandwidth.Small`, `Subscriptions.Basic.title`, `Subscriptions.Feature.Unlimited`, `Subscriptions.Free.Period`, `Subscriptions.Free.ShotrMonth`, `Subscriptions.Free.SubscriptionPlan`, `Subscriptions.Free.p1`, `Subscriptions.Free.p2`, `Subscriptions.Free.p3`, `Subscriptions.MonthlyLimit`, `Subscriptions.OneTime.description`, `Subscriptions.OneTime.title`, `Subscriptions.OneTimePayment.description`, `Subscriptions.OneTimePayment.informationCollected`, `Subscriptions.OneTimePayment.moreAbout`, `Subscriptions.OneTimePayment.title`, `Subscriptions.Paid.p1`, `Subscriptions.Paid.p2`, `Subscriptions.Paid.p3`, `Subscriptions.Paid.p4`, `Subscriptions.Premium.description2`, `Subscriptions.Premium.description5`, `Subscriptions.Premium.title`, `Subscriptions.Yearly.savings`, `Subscriptions.button.Restore_Purchases`

</details>

## 1.27.0

Changed
- The tools live in the package and run as modules, from the repository root or
  anywhere the package is importable. `scripts/` and `generators/` are gone:

  | Was | Is |
  |---|---|
  | `python scripts/validate.py ...` | `python -m duality_config.tools.validate ...` |
  | `python scripts/generate_all.py ...` | `python -m duality_config.tools.generate ...` |
  | `python scripts/check_packages.py` | `python -m duality_config.tools.check_packages` |
  | `python scripts/dump_api.py`, `node scripts/dump_api.mjs` | `python -m duality_config.tools.dump_api`, `node duality_config/tools/dump_api.mjs` |
  | `python generators/adapty/export_tsv.py` | `python -m duality_config.tools.generators.adapty_tsv` |
  | `python generators/adapty/localize_csv.py` | `python -m duality_config.tools.generators.adapty_csv` |

  The single generators (`generators/ios/generate_strings.py`, ...) have no
  command line of their own any more: `generate --platforms <platform>` runs them.
  The options of `generate` (`--platforms`, `--all`, `--output-dir`, `--dry-run`,
  `--require-own-catalog`) and of `validate` are as before, and the generated
  files are byte for byte what 1.26.0 generates.
- The generators read the typed catalogue and typed views of the strings, and run
  in one process (no subprocess per file).
- The validator is a set of rules, one class each (`duality_config.rules`), run
  after the schemas over the typed configuration. It now prints every failure it
  finds: the generator failures it detected before without saying which, and a
  schema failure instead of a traceback (a missing `priceId`, a file that is not
  JSON). `--products`, `--plans`, `--localizations`, `--check-consistency` print
  their failures too; `--check-consistency` checks the catalogue's schemas first.
  `--check-duplicates` prints a missing or extra key as a failure (`- de: Missing 1
  keys`) and the keys a partial locale takes from its fallback as a notice.
- The tables the validator held in code are data: the length of each `Paywall.*`
  string and the claims each locale's paywall copy must not make are
  `localizations/app/rules/paywall.json`; the store locales whose in-app purchase
  descriptions are over the limit until shortened are `store.json`
  `overLimitAccepted.inAppPurchaseDescription`. Both have schemas.
- Locale lists are data, not code: which app locales a platform ships is
  `localizations/platforms.json` (iOS: every locale; Flutter: the complete ones),
  complete and partial come from each locale's `fallback`, and the site's and the
  bot's locales are those of their `plans.source.json`.
- `duality_config.catalog.Plan` carries its subscriptions, one-time packages and
  parameters; `subscription_product_ids` is a property (construct a `Plan` with
  `subscriptions=(Subscription(...),)`).
- The generators' hash lock (`generators/output.lock.json`, `--check`,
  `--write-lock`) is removed: the generated files are tracked by the consumers,
  where a change shows in the consumer's diff. A test runs every generator on the
  shipped and on the example catalogue and checks every expected file is written.
- The wheel ships `schema/` (under `duality_config/_data/schema`), so the validator
  runs from an installed package; it also ships `duality_config.rules` and
  `duality_config.tools`. Importing `duality_config` imports neither; the
  validator imports jsonschema when it runs and says so when it is missing.

Added
- `platform_locales(platform)` / `platformLocales(platform)`, `site_locales()` /
  `siteLocales()`, `telegram_locales()` / `telegramLocales()`: the locales a
  platform ships and those of the site's and the bot's plan copy, so a consumer
  asks the package instead of keeping its own list. In the parity dump.
- Typed models: `Paywalls` (`Placement`, `PaywallProduct`, `PaywallTag`),
  `Referral`, `Subscription`, `OneTimePackage`, `Parameters`, `Trial`, and the
  product fields `product_type`, `gb_limit`, `unlimited`, `trial`;
  `CatalogDocuments` (`InstalledConfig.documents()`): every document of the
  catalogue, typed.
- `duality_config.strings`: typed views of the localisation documents (app
  locales and entries, platforms, Flutter aliases, store copy, paywall rules).
- `python -m duality_config.tools.check_packages` also checks that the wheel's own
  tools generate from the data the wheel ships, outside the repository.

## 1.26.0

Changed
- `examples/minimal` is a whole catalogue of neutral values: the three documents
  (`products.json`, `plans.json`, `paywalls.json`) with the same config ids, plan
  keys, paywall placement names and tags as the operator's catalogue, and
  invented store ids (`example.basic.month`), Stripe ids (`prod_example_...`,
  `price_example_...`), prices, plan numbers and placement ids. It has one Stripe
  test-mode copy, one superseded price, one Telegram Stars price and one Adapty
  manual grant, so those paths can be tested on it. `strings()`, the store copy,
  the bot strings, `validate.py` and every generator work on it. It had one
  product before: a consumer test that expects exactly one product or entry of
  the example has to take the product it needs by id.
- The parity dump covers the three documents of the example.

Added
- `validate.py` rule: a manual grant id (`stores.adapty`) belongs to one product
  and is no store id, and an access level has at most one manual grant.
- Test markers: `catalogue` for the rules every catalogue satisfies (they pass on
  the shipped catalogue and with `DUALITY_CONFIG_CATALOG=examples/minimal`),
  `operator` for the values of the operator's own catalogue
  (`tests/test_operator_catalogue.py`). Registered in `pyproject.toml`, with
  `--strict-markers`.

The default is unchanged: without the variable the catalogue in `config/` is read.

## 1.25.0

Added
- `catalog_dir()` / `catalogDir()`: the one place that decides where the
  catalogue is read from: the directory `DUALITY_CONFIG_CATALOG` names, else the
  catalogue shipped in the package. `catalog_path(name)` / `catalogPath(name)`
  gives one of its documents (`CATALOG_FILES`: `products.json`, `plans.json`,
  `paywalls.json`).
- `CatalogNotFound`: raised at once when `DUALITY_CONFIG_CATALOG` names a
  directory that does not exist or lacks `products.json` or `plans.json`, and
  when a document that is read (`paywalls.json`) is not there. The message names
  the directory and the document.
- `paywalls()` in both packages; `config/paywalls.json` ships in the wheel, the
  sdist and the npm package, and the Python/npm parity dump covers it.
- `validate.py --catalog DIR`: validate another catalogue (the generators it
  runs read the same one).
- `generate_all.py --require-own-catalog`: fails when the catalogue in use is
  the package's example, for release builds of the apps.

Changed
- Every tool reads the catalogue through `catalog_dir()`: `generate_all.py` (all
  platforms), the iOS, Flutter, site and Telegram generators (their `--products`,
  `--plans`, `--paywalls` default to the catalogue's), the Adapty exports,
  `validate.py` and the tests. With `DUALITY_CONFIG_CATALOG` set they all read
  that directory; before, the generators and `validate.py` read `config/`.
- `InstalledConfig.forget()` also drops the paywalls and the values the strings
  are filled from.

The default is unchanged: without the variable the catalogue in `config/` is read.

## 1.24.0

Added
- `duality_config.catalog` (Python): products and plans as typed objects
  (`Product`, `Plans`), the catalog of a service with its lookups by store id,
  Stripe price, config id and access level (`ProductCatalog`, built by
  `CatalogBuilder`), the paid access levels and their order (`AccessLevels`),
  and `InstalledConfig`, which gives all of them for the catalogue in use.
  A Python service reads these instead of parsing the documents itself.

## 1.23.0

Added
- The one-product example catalogue (`examples/minimal`) ships in both packages;
  `example_catalog_path()` / `exampleCatalogPath()` gives its directory, so a
  consumer's tests read it instead of keeping a copy.

## 1.22.0

Added
- `stores.stripe.testMode` (`productId`, `priceId`): the copy of a product in
  Stripe test mode, on every product.
- `stores.adapty` on `premium_monthly` and `basic_monthly`: the pseudo product
  id under which the Adapty dashboard grants the product by hand.

A backend reads both from here instead of naming products in its own code.

## 1.21.1

The first release of this repository. Earlier versions were not public.

- Products, prices and plans (`config/`), with JSON schemas.
- App strings in 21 locales, the site's and the Telegram bot's plan strings,
  App Store and Google Play copy.
- A Python package and an npm package with the same API.
- Generators for iOS, Flutter, the site, the Telegram bot and Adapty.
- `DUALITY_CONFIG_CATALOG`: a service with its own products reads them from its
  own directory (`examples/minimal`).
