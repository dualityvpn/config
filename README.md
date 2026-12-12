<div align="center">

<img src="https://dualityvpn.io/icon-192.png" width="96" height="96" alt="Duality VPN">

# Duality VPN config

The reader of Duality VPN's product catalogue and its interface strings, as one installable
package for Python and npm.

[![Licence: GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)
![Node 18+](https://img.shields.io/badge/node-18%2B-339933.svg)

<sub>The apps that use it</sub><br>
<a href="https://apps.apple.com/app/apple-store/id6752567973?pt=128119500&ct=github-config&mt=8"><img src="https://tools.applemediaservices.com/api/badges/download-on-the-app-store/black/en-us?size=250x83" alt="Download on the App Store" height="40"></a>
<a href="https://dualityvpn.io/download?utm_source=github&utm_medium=readme&utm_campaign=open-source&utm_content=config"><img src="https://play.google.com/intl/en_us/badges/static/images/badges/en_badge_web_generic.png" alt="Get it on Google Play" height="60"></a>

[Website](https://dualityvpn.io/?utm_source=github&utm_medium=readme&utm_campaign=open-source&utm_content=config) ·
[App Store](https://apps.apple.com/app/apple-store/id6752567973?pt=128119500&ct=github-config&mt=8) ·
[Google Play](https://dualityvpn.io/download?utm_source=github&utm_medium=readme&utm_campaign=open-source&utm_content=config)

[Backend](https://github.com/dualityvpn/backend) ·
[Site](https://github.com/dualityvpn/site) ·
[iOS and macOS](https://github.com/dualityvpn/ios) ·
[Android and Windows](https://github.com/dualityvpn/flutter) ·
**Config** ·
[Node](https://github.com/dualityvpn/node)

</div>

This repository holds the code and the strings that the backend, the site, the Telegram bot and
the iOS and Android apps read instead of keeping copies, and is one of the six repositories linked
above that the running service is built from. The product catalogue (products, prices, plans,
paywalls) is read from a directory the consumer names; the only catalogue in this repository is
an invented example, read when none is named (see [Catalogue](#catalogue)).

## Features

| What | Mechanism |
|---|---|
| Catalogue | read from the directory `DUALITY_CONFIG_CATALOG` names: products with USD price, period, free trials and store ids; free, basic and premium plans, one-time data packs, referral rewards; Adapty paywall placements. Without the variable, the example in `examples/minimal` ([Catalogue](#catalogue)) |
| Strings | app strings in 21 locales, one dictionary for both apps, every key in every locale; App Store and Google Play copy in 21 store locales |
| Two packages, one API | Python `duality_config` and npm `duality-config` (ESM, Node only) return the same values; the tests compare every accessor |
| Numbers in one place | a string that quotes a config number holds a placeholder bound to the config path; the tests reject literal numbers |
| Typed catalog | Python only: products, plans and the free plan's grant as typed objects with the lookups of a purchase |
| Generators | iOS `.strings` and `DualityConfig.swift`, Flutter `.arb` and `product_config.dart`, Adapty exports ([Generators](#generators)); a validator holds a catalogue and the strings to their rules ([Tests](#tests)) |
| Build downloads | `fetch/fetch.sh`, the one script the backend, site, iOS and Flutter repositories copy to `scripts/fetch.sh` to put in place what their `downloads.lock` lists ([fetch.sh](#fetchsh)) |

## How it works

```
examples/minimal/           the example catalogue, read when DUALITY_CONFIG_CATALOG is not set:
  products.json               7 products: price, store ids (App Store, Play, Stripe, custom stores), free trials
  plans.json                  free / basic / premium / one-time packs, referral rewards
  paywalls.json               Adapty paywall placements, their products, the custom tags of the layouts
localizations/app/          app strings of both apps, 21 locales (ar de el en es fr hi hy id it ja kk ky
                            pl pt ro ru tr uk uz vi), the same keys in each
  bindings/config.json      which placeholder of which string is filled from the catalogue
  rules/paywall.json        the longest each Paywall.* string may be, the claims each locale must not make
localizations/store/        App Store and Google Play copy
  store.json                app name, store character limits, placeholder bindings
  locales/<locale>.json     listing, and in-app purchase copy by config product id, 21 store locales
  whats_new/                release notes, one file per <app>-<version>
  promotional_text/         promotional text per release
schema/                     JSON Schemas for the above
duality_config/             the Python package:
  catalog/                    the catalogue as typed objects and its lookups
  strings/                    typed views of the localisation documents
  rules/                      the rules a configuration must satisfy, one class each
  tools/                      validate, generate (generators/: one module per output), check_packages, dump_api
index.mjs, index.d.ts       the npm package and its types
tests/                      pytest suite
```

- Consumers read values at runtime and never copy an id, a price or a number.
- The data has one copy. The wheel bundles `examples/minimal/`, `localizations/`, `schema/` and
  `package.json` under `duality_config/_data/` with the same relative paths (and the tools:
  `duality_config.rules`, `duality_config.tools`, which importing `duality_config` does not load);
  in a checkout the package reads the repository root. The npm package lists the same files in `package.json`
  `files`.
- The catalogue is read from one place: `catalog_dir()` / `catalogDir()` (see
  [Catalogue](#catalogue)). The packages, the generators, the Adapty exports, the validator and
  the tests all go through it.
- There is one version: `version` in `package.json`. `pyproject.toml` reads it, `version()` returns
  it, and no data file has a version of its own.
- The published packages have no dependencies.

## Install

Both packages are installed from a git tag.

```
# Python (requirements.txt / pyproject)
duality-config @ git+https://github.com/dualityvpn/config.git@vX.Y.Z
```

```json
"duality-config": "github:dualityvpn/config#vX.Y.Z"
```

## Package API

### Products, prices, plans

| Python | npm | Returns |
|---|---|---|
| `products()` | `products()` | all products |
| `product(id=..., store_product_id=..., stripe_price_id=...)` | `product({ id, storeProductId, stripePriceId })` | one product; raises `ProductNotFound` |
| `price_usd(identifier)` | `priceUsd(identifier)` | canonical USD price |
| `stripe_price_id(identifier)` | `stripePriceId(identifier)` | current Stripe price id |
| `superseded_stripe_price_ids(identifier)` | `supersededStripePriceIds(identifier)` | replaced Stripe price ids |
| `plans()` | `plans()` | the plans document |
| `referral()` | `referral()` | referral rewards |
| `paywalls()` | `paywalls()` | the paywalls document (placements, tags) |
| `version()` | `version()` | the package version |
| `catalog_dir()` | `catalogDir()` | the directory the catalogue is read from; raises `CatalogNotFound` |
| `catalog_path(name)` | `catalogPath(name)` | one document of it (`CATALOG_FILES`); raises `CatalogNotFound` |
| `example_catalog_path()` | `exampleCatalogPath()` | directory of `examples/minimal`, the default catalogue |

`identifier` is the config product id or any store product id. `product(stripe_price_id=...)`
matches the current or a superseded price id.

### Strings

| Python | npm | Returns |
|---|---|---|
| `locales()` | `locales()` | app locales |
| `strings(locale)` | `strings(locale)` | every app string, `{key: text}` |
| `string(key, locale, **params)` | `string(key, locale, params)` | one app string |

```python
from duality_config import string, strings

string("Referral.Free.GB", "en")                       # "Free 5 GB"   5 = referral.rewardGb (the example)
string("Paywall.Feature.3", "de")                      # "Bis zu 6 Geräte"   6 = plans.premium.maxDevices
string("Subscriptions.Feature.UpTo", "en", count=4)    # "Up to 4 devices"  runtime value
string("ChangeLanguage.RestartRequired.Message", "en", arg1="German")   # "To apply German language, ..."
strings("ja")["Common.GB"]                             # "GB"
```

```js
import { string, strings } from 'duality-config';

string('Referral.Free.GB', 'en');                       // 'Free 5 GB' with the example
string('Subscriptions.Feature.UpTo', 'en', { count: 4 });
```

Rules, identical in both packages:

- A placeholder the catalogue holds a value for is filled from the catalogue in use. Which ones
  is data, not code: `localizations/app/bindings/config.json` for the app strings,
  `localizations/store/store.json` `bindings` for the store copy. Passing such a placeholder
  yourself is an error.
- Every other placeholder is a runtime value. Pass it by name: the string's `parameters[].name`
  (or `icuPlaceholders[].name`); a `%@` without declared parameters is `arg1`, `arg2`, ... in
  order. A name the string does not have is an error. A placeholder you do not pass stays as
  written (`%1$@`, `{count}`).
- ICU plural/select blocks (`{count, plural, one {day} other {days}}`, two Flutter strings) are
  returned verbatim; the client's ICU runtime evaluates them.
- Unknown key: `StringNotFound`. Unknown locale: `LocaleNotFound`. A binding to a config path that
  does not exist: `BindingError`. There is no fallback to English: every locale has every key.

### Store copy

| Python | npm | Returns |
|---|---|---|
| `store_app_name()` | `storeAppName()` | the app's store name |
| `store_locales()` | `storeLocales()` | store locales (`en-US`, `ru-RU`, `tr`, ...) |
| `store_listing(locale)` | `storeListing(locale)` | the copy of one store locale |
| `store_whats_new()` | `storeWhatsNew()` | `{<app>-<version>: {locale: text}}` |
| `store_promotional_texts()` | `storePromotionalTexts()` | `{key: {locale: text}}` |

```python
from duality_config import store_listing, store_whats_new

listing = store_listing("ru-RU")
listing["description"]                    # App Store description
listing["googlePlay"]["fullDescription"]  # Google Play full description
listing["googlePlay"]["whatsNew"]         # Google Play release notes, "" for none
listing["appStore"]["keywords"]
listing["googlePlay"]["shortDescription"] # "... Premium до 6 устройств"   6 = plans.premium.maxDevices
listing["inAppPurchases"]["bandwidth_small"]["name"]   # by config product id
store_whats_new()["ios-1.0.10"]["ru"]
```

A store locale has one key for both stores; mapping it to the App Store and Google Play language
codes is left to the tooling that pushes the copy. The in-app purchase copy is keyed by config
product id (`premium_yearly`), never by a store id: the tooling that pushes it finds the store's id
in the catalogue (`product(id=...)["stores"]["appStore"]`), and the validator fails a key that is
no product of the catalogue in use. The release texts (`texts` by App Store locale
code, or `same_as` another key) are returned with `same_as` resolved. Placeholders are filled from
the config as declared in `store.json` `bindings`; the store limits in `store.json` `limits` apply
to the filled text (the validator). The store locales whose in-app purchase descriptions are over
the limit until the owner shortens them are `store.json` `overLimitAccepted`: reported, not failed.

### One dictionary

The iOS and the Android app read the same keys from `localizations/app/`, in the same locales, and
every locale has every key: the apps ship all of them and show no English in another language. A
key names a feature, never an app (no `Flutter.*`, no `iOS.*`); a string only one app shows has a
feature's name like the others. Two keys with the same text and the same meaning are one key; the
same words in different roles (an action and the heading of its confirmation) stay two. The
`Paywall.*` keys are the paywall's own copy, with its own rules ([Paywalls](#paywalls)), even
where an app screen says the same words.

Each app names a key its own way, mechanically: SwiftGen makes `Loc.Dashboard.ButtonTitle.connect`
of `Dashboard.ButtonTitle.Connect`, the Flutter generator `dashboardButtonTitleConnect` (the key in
lower camel case, `FlutterArb.arb_key`). There is no table of names.

The validator and the tests hold every locale to English's keys and reject a key that names a
platform. Whether every key is shown by an app is a property of the apps' code, so it is checked
against their checkouts, not against a list kept here:

```bash
python -m duality_config.tools.string_usage --ios ../ios --android ../android
DUALITY_IOS_DIR=../ios DUALITY_ANDROID_DIR=../android python -m pytest tests/test_string_usage.py
```

It prints one row per key (the locales that lack it; whether iOS, Android, or this package's
paywall and Adapty exports reference it) and exits 1 when a locale lacks a key or no one references
one. iOS references are read from the app's SwiftGen output and Swift sources, Android references
from its Dart sources through the same `arb_key` rule the generator uses.

### Typed catalog (Python)

`duality_config.catalog` gives the same products and plans as typed objects, with the lookups a
service does on a purchase. The npm package does not have this module.

```python
from duality_config.catalog import InstalledConfig

catalog = InstalledConfig.catalog()
entry = catalog.resolve_product("prod_...", "stripe", base_plan_id="price_...")
entry.access_level, entry.internal_package_id, entry.price_usd

catalog.get_by_config_product_id("premium_monthly")
catalog.get_by_stripe_price_id("price_...")   # current or superseded
catalog.get_telegram_stars_products()
catalog.get_voucher_products()                # the subscriptions a voucher key can give
catalog.get_manual_grant_by_access_level("premium")

levels = InstalledConfig.access_levels()      # paid levels of the plans, lowest first
levels.is_paid("premium"); levels.highest(["basic", "premium"])

grant = InstalledConfig.plans().free_grant    # FreePlanGrant of plans.free
grant.welcome_gb, grant.recurring_mb, grant.recurring_ttl_days
```

The npm package types the same fields: `plans().plans.free` is a `FreePlan` (`welcomeGb`,
`recurringMb`, `recurringTtlDays`, numbers).

| Name | What it is |
|---|---|
| `InstalledConfig` | `products()`, `plans()`, `documents()`, `catalog()`, `access_levels()` of the catalogue in use (`DUALITY_CONFIG_CATALOG`, else the example), read once per process; `forget()` makes it read again |
| `ProductCatalog` | lookups by store product id, Stripe price, config id and access level; the payment methods and their stores (`get_payment_method`, `payment_method_stores`), every custom store (`custom_stores`); built by `CatalogBuilder` |
| `CatalogEntry` | one sellable form of a product. A product gives up to three: as it is sold, as it is granted by hand from the Adapty dashboard (`stores.adapty`), and as its Stripe test-mode copy (`stores.stripe.testMode`) |
| `AccessLevels` | the paid access levels and their order: `is_paid`, `rank`, `highest` |
| `CatalogDocuments` | every document of a catalogue, typed: `products`, `plans`, `referral`, `paywalls` |
| `FreePlanGrant` | what the free plan gives: `welcome_gb`, `recurring_mb`, `recurring_ttl_days` (`Plans.free_grant`; `KeyError` naming a missing field) |
| `Product`, `Stores`, `Stripe`, `StripeTestMode`, `TelegramStars`, `ExternalPrice`, `PaymentMethod`, `Trial`, `Plan`, `Plans`, `Subscription`, `OneTimePackage`, `Parameters`, `Referral`, `Paywalls`, `Placement`, `PaywallProduct`, `PaywallTag` | the documents as typed objects |
| `Store` | store names of a purchase event: `app_store`, `play_store`, `stripe`, `telegram_stars`, `adapty`, `voucher`; a payment method's custom store is the catalogue's (`adaptyStore` of the method) |

For Stripe, `resolve_product` tries the price id (`base_plan_id`) first, then the product id; for
the other stores the product id alone. Telegram Stars, vouchers and the payment methods are reported
under the product's custom store id (`stores.customStore`): `telegram_stars` resolves the products
with a Stars price, `voucher` every subscription as it is sold (not a one-time product, a manual
grant or a test-mode copy), a payment method's `adaptyStore` every entry.

## fetch.sh

`fetch/fetch.sh` puts in place what a repository's `downloads.lock` lists: public files checked by
SHA-256, public archives, the operator's private assets (or the stand-ins from `placeholders/`) and
the private payment providers. How a lock file is written, and every variable the script reads,
are in the comment at its top.

It is not part of the Python or npm package. The backend, site, iOS and Flutter repositories each
hold a byte-for-byte copy as `scripts/fetch.sh`, because a build runs it first, on a fresh clone,
before anything else is downloaded. Each of them has a CI job that compares its copy with
`fetch/fetch.sh` on `main` here and fails when they differ. CI here runs `shellcheck` and `sh -n`
on it.

To change it: edit `fetch/fetch.sh` here, merge, then copy it over `scripts/fetch.sh` in each of the
four repositories in one pull request per repository.

## Generators

```bash
python -m duality_config.tools.generate --all                       # into generated/<platform>/
python -m duality_config.tools.generate --platforms ios --output-dir /path/out
python -m duality_config.tools.generate --all --dry-run             # list the files, write none
python -m duality_config.tools.generate --all --require-own-catalog # a release build of an app
```

Run from the repository root, or with the package importable (`PYTHONPATH=<checkout>`, or the
installed wheel). Platforms: `ios`, `flutter`.

The generators read the catalogue `catalog_dir()` resolves, so with `DUALITY_CONFIG_CATALOG` set
they generate for that catalogue, and without it for the example. `--require-own-catalog` fails
when the catalogue in use is the package's example: a release build of an app passes it so that it
never ships example ids. A missing directory or document fails before anything is generated.

| Platform | Output | Placeholders |
|---|---|---|
| iOS | `<locale>.lproj/Localizable.strings` for every app locale, `DualityConfig.swift` | kept (`%1$@`); the app fills them at runtime |
| Flutter | `intl_<locale>.arb` for every app locale (getter = key in lower camel case), `product_config.dart` | kept (`{count}`); the app fills them at runtime |

Generated files are not committed here; the apps commit them, so a change to a
string, a config number or a generator shows in their diff. The tests run every generator on the
catalogue in use and check that every file is written.

`DualityConfig.swift` has one `DualityConfig.Product` case per product (raw value = App Store
product id, with `gbLimit`, `internalPackageId` and the App Store free `trial`), every numeric or
boolean field of each plan and of `referral` as a constant (`DualityConfig.Plans.Basic.maxDevices`,
`DualityConfig.Referral.rewardGb`), and the paywalls (`DualityConfig.Paywall`).

`product_config.dart` has every product (config id, Play Store id, access level, period, GB,
Google Play free trial) as `enum ConfigProduct`, the same plan and referral constants
(`ConfigBasicPlan.maxDevices`, `ConfigReferral.rewardGb`), and the paywalls
(`ConfigPaywallPlacement`, `ConfigPaywall`).

Each app commits its file, fills the placeholders from it and keeps no product id, plan number or
placement id of its own. Both apps get the same constants under the same names: which fields
become constants and how a config name becomes an identifier is decided once, in
`duality_config/tools/generators/app_config.py`. Every plan of `plans.json` is emitted, with every
field that is an integer, a boolean or a decimal number; strings, lists and nested objects are not,
so a plan without such a field (`oneTime`) has no block. A name that would be a reserved word of
the target language, or two names that would become one identifier, fail the generator.

## Paywalls

The Adapty paywall layouts hold no text. Every text element is a custom tag (`<PW_TITLE/>`,
`<PW_F1/>`, ...) that the app fills at runtime with an app string in the device's language; prices
come from Adapty's own product tags (`<PROD_PRICE/>`), so the amount shown is always the store's.

`paywalls.json` of the catalogue holds:

| Field | Content |
|---|---|
| `placements` | per placement name (`onboarding` on the first Connect, `trafficOut` when the free traffic is used up): the Adapty placement id, its products in display order with the one highlighted first, the key of its title, and the id of the Adapty paywall assigned to it (null until there is one) |
| `titleTag` | `PW_TITLE`, which each placement maps to its own title |
| `tags` | every other tag a layout contains and the `Paywall.*` key it shows. A tag with `product` (the trial line, the saving badge) has runtime placeholders the app fills from that product in the store; it resolves to an empty string where the product has no such offer |

The generators turn it into `DualityConfig.Paywall` (Swift; tag -> string key, `Placement` cases
with the placement id as raw value) and `ConfigPaywallPlacement` / `ConfigPaywall` (Dart; tag ->
ARB key, the getter name on `S`). `placement.tags` is the full map for one placement, title
included.

The free trial of each subscription is `trial` in `products.json`, per store, as the store has it
(`{"appStore": "P14D", "playStore": null}`), or null. A Google Play trial names the offer that
carries it (`playStoreOfferId`).

The validator holds the `Paywall.*` copy to these rules, in every locale (the lengths and the
claims are data: `localizations/app/rules/paywall.json`):

- every key exists in every locale and has a length in `maxLength`;
- each string fits its length in `maxLength` (template characters; a title 40, a feature 40, a
  button 24);
- no claim of its locale's `forbiddenClaims`, written per language: "unlimited", "without
  limits", "free VPN", "all devices" and their translations. Premium has no traffic limit and the
  copy says so in those words; the device count is `{premiumDevices}`, bound to `plans.premium.maxDevices`;
- no number (no server count); a number the config holds is a binding;
- every `Paywall.*` key is shown by a tag or a title, and every key a tag names exists.

### Adapty exports

To fill a layout's fallbacks once, export the English texts in Adapty's localisation import
format:

```bash
python -m duality_config.tools.generators.adapty_tsv   # -> dist/adapty/paywall_fallback_en.tsv
```

UTF-8, tab-separated, columns `id` (the tag), `Screen` (the placement id) and `en`; config numbers
are filled in. The tags the app fills from the store get an empty fallback. `dist/` is not
committed.

The texts live in the paywall itself, in every locale, so changing one needs no app release. The
legacy Builder exports a locale as `en.csv` (columns `id`, `name`, `value`); that English export of
the paywall built with tags is the template. It holds the paywall's own element and product ids,
so it is kept with the operator's catalogue, not here. To change a text, edit the app strings,
then:

```bash
python -m duality_config.tools.generators.adapty_csv --placement <placement id> --template en.csv
# -> dist/adapty/<placement id>/<locale>.csv; in Adapty: Localization > Import, all files at once
```

Both exports read the paywalls of the catalogue in use (`--paywalls` names another file).

In the export a custom tag reads `</PW_F1/>` and a product tag `</PRICE/>` (`<PROD_PRICE/>`) or
`</OFFER_NUMBER_OF_PERIOD/>` (`<OFFER_FULL_DURATION/>`). Tag rows and their `-adp-fallback` rows
get the locale's text, the trial line keeps its product tags, link texts get
`Paywall.Terms/Privacy/Restore`, prices and URLs are copied. `</PW_SAVE/>` stays a tag the apps
fill from the store prices. A locale must exist in the paywall before its file is imported; Adapty
has no Armenian, so `hy.csv` is not imported. If the layout changes, export `en.csv` again (before
importing English texts over the tags) and replace the template.

## Tests

CI (`.github/workflows/ci.yml`) runs these on every push and pull request, on Python 3.10 and 3.13
with Node 20. Run them locally the same way:

```bash
pip install -r requirements-dev.txt
python -m duality_config.tools.validate --all        # schemas, the rules, generator output parses
python -m duality_config.tools.validate --all --catalog /path/to/catalog   # the same for another catalogue
python -m pytest tests -q                              # on the example catalogue
python -m duality_config.tools.check_packages          # build wheel + npm tarball, compare the built packages
```

The tests cover:

- schema validity; no inner versions;
- every product has every store id; a store id or Stripe price id belongs to exactly one product;
- a Google Play trial names its offer; the in-app purchase copy names products of the catalogue;
- every locale has exactly English's keys, English's placeholders and parameter declarations, and
  no key names a platform;
- no literal number in a string unless it is on an explicit allowlist with a reason
  (`tests/test_localizations.py`, and `tests/test_store_localizations.py` for the store copy, whose
  allowlist also names the copy that contradicts the config);
- every binding resolves and the rendered string follows a changed config value;
- the paywall copy rules and `paywalls.json` consistency (`tests/test_paywalls.py`);
- a manual grant id belongs to one product, and an access level has one grant;
- the store copy fits the store limits;
- generator output equals what the packages return;
- the npm package returns exactly what the Python package returns for every product, identifier,
  price id, string and store text.

The tests marked `catalogue` state rules every catalogue satisfies (schemas, unique ids, products
and plans agree, Stars payout close to the USD price, trials, paywalls, strings and generator
output follow the catalogue, Python/npm parity); they run on the catalogue in use, so they hold an
operator's own catalogue to the same rules ([Checking a catalogue](#checking-a-catalogue)). Tests
without the marker do not depend on the catalogue (strings, store copy, packaging) or are about
the example itself. No test pins a value of one catalogue.

`check_packages.py` repeats the comparison on the built wheel (installed alone in a fresh venv) and
the packed npm tarball, which is what catches a data file missing from a package. Nothing in CI or
the tests uses any store API; whether the ids exist in the stores is not checked here.

## Catalogue

The catalogue is three documents in one directory: `products.json`, `plans.json` and
`paywalls.json` (`CATALOG_FILES`; schemas in `schema/`). This repository has no catalogue of a
service: the operator keeps its own elsewhere, and each consumer names the directory.

| Key | Where | What it does |
|---|---|---|
| `DUALITY_CONFIG_CATALOG` | environment of the consuming process, or of a tool | directory of the catalogue that both packages and every tool read. Unset or empty: `examples/minimal`, the example shipped in both packages |

Where the catalogue is read from is decided in one place, `catalog_dir()` (npm `catalogDir()`):
the directory the variable names, else `example_catalog_path()` / `exampleCatalogPath()`. When the
variable is set:

- the directory must exist and hold `products.json` and `plans.json`, or the first read fails
  with `CatalogNotFound` naming the directory and the missing document;
- `paywalls.json` is required where it is read: `paywalls()`, the validator, the generators
  and the Adapty exports fail at start with `CatalogNotFound` without it. A service that reads
  products and plans only can keep those two documents.

`python -m duality_config.tools.validate --catalog DIR` overrides the variable for one run (and
for the generators that run starts). `InstalledConfig.forget()` drops everything read, so a
process that changes the variable reads the new directory. The strings and the store copy always
come from this package; their numbers are filled from the catalogue in use.

A consumer that sells something real sets the variable in every environment that shows or
charges a price (production, staging, release builds); without it, it runs on the example's
invented prices and ids. A release build of an app passes `--require-own-catalog` to the
generators, which then refuse the example.

### The example catalogue

`examples/minimal` is a catalogue of the full shape with invented values; it is the default. It
has the config ids code relies on (seven products, and what each gives: access level, type,
period, backend package), the plan keys (`free`, `basic`, `premium`, `oneTime`), the placement
names (`onboarding`, `trafficOut`) and the paywall tags; the store copy quotes the sizes of the
three data packs by config id (`store.json` `bindings`). Every store id, Stripe id, manual grant,
offer id, placement id and paywall id contains `example`; prices and numbers are invented.

It holds each optional shape once or more, so code paths and consumers' tests can select a product
by what it is: a Stripe test-mode copy, a superseded price, a Telegram Stars price (a monthly
subscription), an Adapty manual grant for Basic and for Premium, subscriptions with an App Store
trial and with a Google Play-only trial, and three one-time data packs.

### Checking a catalogue

```bash
python -m duality_config.tools.validate --all --catalog /path/to/catalog   # schemas, rules, generators
DUALITY_CONFIG_CATALOG=/path/to/catalog python -m pytest tests -m catalogue
DUALITY_CONFIG_CATALOG=/path/to/catalog python -m duality_config.tools.generate --all --require-own-catalog
```

The first two hold a catalogue to the rules the example passes. What only one catalogue can
state (that its trials are what the stores have, which product the bot sells, which paywall a
placement shows) belongs with that catalogue.

## Changing things

| Change | Steps |
|---|---|
| A price or a store id | Edit `products.json` of the catalogue (the operator's own directory; the example only to change the example). Stripe prices are immutable, so when `stores.stripe.priceId` changes, move the previous value into `stores.stripe.supersededPriceIds` in the same commit and never remove entries from that list: subscriptions bought earlier keep renewing on the old id. Then update the stores and Adapty. |
| A Telegram Stars price | A product the Telegram bot sells has `stores.telegramStars.priceStars`: the price of one period in Stars, sold as a Telegram Stars subscription that renews every 30 days. Telegram has no other subscription period, so only a product with `periodMonths` 1 may carry it. A product without the block is not sold for Stars. The bot and the backend identify the product by its config `id`. The Stars price is its own number, not derived from `priceUSD`: pick it so the payout (about $0.013 per Star) matches `priceUSD`. |
| A payment method outside the stores and Stripe | Add it to `paymentMethods` of `plans.json` (an `id` and its `labels`, `en` at least), and to each product it sells a price under `stores.external.<id>` (`price` of one period, `currency`). The id means nothing to the code: a service shows the method with its label and price, and takes the payment only once a provider for that id is installed. A product without the method's price is not sold with it. |
| A plan number (devices, GB, referral reward) | Edit `plans.json` of the catalogue (and `gbLimit` in `products.json` for data packs; the validator checks they agree). Strings follow through their bindings, the apps through their generated config file. |
| A string | Edit `localizations/app/<locale>.json` in every locale; a new key gets a feature's name and a translation in each. If it contains a number the config holds, use a placeholder and add a line to `localizations/app/bindings/config.json`. Regenerate both apps; a key no app shows any more is removed (`tools.string_usage`). |
| Store copy | Edit `localizations/store/locales/<locale>.json`, or add `whats_new/<app>-<version>.json` for a release. A device count or data-pack size is a placeholder bound in `store.json`, never the number. The App Store `description` and the Google Play `googlePlay.fullDescription` are separate texts: the Play one has no Premium trial (not confirmed on Android), so a change to one usually belongs in the other too. The same goes for `whatsNew` (App Store) and `googlePlay.whatsNew` (Google Play; empty pushes no notes). Run `python -m duality_config.tools.validate` (limits) and the tests (numbers). |
| A language | Add `localizations/app/<locale>.json` with every key and a `forbiddenClaims` list in `localizations/app/rules/paywall.json`. Both apps pick it up from the data: the generators write every locale. The Android app lists it by its ARB file; its language picker needs a `ChangeLanguage.*` name for it. |
| The build download script | Edit `fetch/fetch.sh` and copy it to the four repositories ([fetch.sh](#fetchsh)). |
| A paywall | Edit `paywalls.json` of the catalogue: a placement, its products, a tag. A new tag needs its `Paywall.*` string in every locale and a length in `localizations/app/rules/paywall.json` `maxLength`. A free trial changed in a store: update `trial` in `products.json`. |

## Releasing

1. Bump `version` in `package.json`; add a section to `CHANGELOG.md`.
2. Merge to `main` with CI green.
3. Tag `vX.Y.Z` on `main` and push the tag.
4. Bump the tag in each consumer.

Nothing is published from CI; a release is the git tag. Semantic versioning: major for a removed
or renamed accessor, key or field; minor for additions; patch for corrected values.

## Built on

The published packages import the Python and Node standard libraries only. The tools below build
and check the repository (`requirements-dev.txt`, `pyproject.toml`).

| Component | What it does here | Upstream | Licence |
|---|---|---|---|
| Hatchling | builds the wheel and bundles the data files | [pypa/hatch](https://github.com/pypa/hatch) | MIT |
| build | builds the wheel in `check_packages.py` | [pypa/build](https://github.com/pypa/build) | MIT |
| jsonschema | validates the data against `schema/` | [python-jsonschema/jsonschema](https://github.com/python-jsonschema/jsonschema) | MIT |
| pytest | runs `tests/` | [pytest-dev/pytest](https://github.com/pytest-dev/pytest) | MIT |
| JSON Schema | format of `schema/*.schema.json` | [json-schema.org](https://json-schema.org) | see upstream |

Formats the generators write for: [Flutter ARB](https://github.com/google/app-resource-bundle)
files, Apple `.strings` files, and the localisation import files of [Adapty](https://adapty.io)
paywalls.

## Privacy and security facts

- The repository holds no catalogue of a service: no real price, store id, Stripe id, manual grant
  id, placement id or paywall id. The example's are invented. A catalogue's ids are identifiers,
  not credentials, but the operator keeps them outside this repository.
- The repository holds no API key, token or password, and no code that calls a store, Stripe,
  Adapty or Telegram. The packages read local JSON files and the `DUALITY_CONFIG_CATALOG` variable.
- Whether a catalogue's ids exist in the stores, and whether the stores charge its prices, is not
  checked by anything in this repository.

## Documentation

- [CHANGELOG.md](CHANGELOG.md): what each version added. The first public version is 1.21.1.

## Licence

[GPL-3.0](LICENSE).

The licence covers the code and the data files. The Duality VPN name, logo and artwork are not
licensed under it; no artwork is in this repository.
