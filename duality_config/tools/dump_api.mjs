#!/usr/bin/env node
// Print everything the npm package API returns, as JSON. Twin of
// duality_config/tools/dump_api.py; the two outputs must be identical.
//
//   node duality_config/tools/dump_api.mjs [path/to/js/index.mjs]   (default: this checkout)
import { fileURLToPath, pathToFileURL } from 'node:url';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const entry = process.argv[2] ? resolve(process.argv[2]) : join(here, '..', '..', 'js', 'index.mjs');
const dc = await import(pathToFileURL(entry).href);

function accepts(key, locale, name) {
  try {
    dc.string(key, locale, { [name]: 'x' });
    return true;
  } catch (e) {
    if (e instanceof dc.StringNotFound || e instanceof dc.LocaleNotFound) throw e;
    return false;
  }
}

const accessors = {};
for (const p of dc.products()) {
  const stripe = p.stores.stripe;
  const identifiers = [p.id, p.stores.appStore, p.stores.playStore, p.stores.customStore, stripe.productId];
  const priceIds = [stripe.priceId, ...(stripe.supersededPriceIds ?? [])];
  const byIdentifier = {};
  for (const i of identifiers) {
    byIdentifier[i] = {
      product: (i === p.id ? dc.product({ id: i }) : dc.product({ storeProductId: i })).id,
      priceUsd: dc.priceUsd(i),
      stripePriceId: dc.stripePriceId(i),
      supersededStripePriceIds: dc.supersededStripePriceIds(i),
    };
  }
  accessors[p.id] = {
    byIdentifier,
    byStripePriceId: Object.fromEntries(priceIds.map((i) => [i, dc.product({ stripePriceId: i }).id])),
  };
}

const app = {};
for (const locale of dc.locales()) {
  const raw = dc.strings(locale);
  const oneByOne = {};
  for (const key of Object.keys(raw)) {
    const params = {};
    for (const n of ['arg1', 'arg2', 'count', 'amount', 'value', 'speed', 'ping']) {
      if (accepts(key, locale, n)) params[n] = `<${n}>`;
    }
    oneByOne[key] = dc.string(key, locale, params);
  }
  app[locale] = { strings: raw, string: oneByOne };
}

// Recursively sort object keys so the output matches Python's sort_keys=True.
const sorted = (v) =>
  Array.isArray(v) ? v.map(sorted)
  : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, sorted(v[k])]))
  : v;

process.stdout.write(JSON.stringify(sorted({
  version: dc.version(),
  products: dc.products(),
  plans: dc.plans(),
  referral: dc.referral(),
  paywalls: dc.paywalls(),
  exampleCatalog: Object.fromEntries(dc.CATALOG_FILES.map(
    (name) => [name, JSON.parse(readFileSync(join(dc.exampleCatalogPath(), name), 'utf8'))])),
  accessors,
  locales: dc.locales(),
  app,
  store: {
    appName: dc.storeAppName(),
    locales: dc.storeLocales(),
    listing: Object.fromEntries(dc.storeLocales().map((l) => [l, dc.storeListing(l)])),
    whatsNew: dc.storeWhatsNew(),
    promotionalTexts: dc.storePromotionalTexts(),
  },
})));
