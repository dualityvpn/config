// duality-config: Duality VPN's products, plans, prices and strings as a
// live-read package (ESM). Consumers read values at runtime and never copy
// prices or product ids into their own code.
//
//   import { priceUsd, product, products, referral } from 'duality-config';
//   priceUsd('example.basic.month');       // by config id or any store id
//   product({ id: 'basic_yearly' }).stores.stripe.priceId;
//   plans().plans.free.welcomeGb;
//   string('Referral.Free.GB', 'ru');      // the number comes from the catalogue
//   string('Referral.Success.YourID', 'en', { arg1: 'AB12' });
//   strings('de');
//   storeListing('de-DE').googlePlay.shortDescription;  // store copy, numbers filled
//   storeWhatsNew()['ios-1.0.10'].ru;
//
// The catalogue (products, plans, paywalls) is read from catalogDir(), the one
// place that decides where it is: DUALITY_CONFIG_CATALOG, else the example
// catalogue shipped here; strings and store copy from the localizations/
// shipped in this package. The string rules mirror duality_config/strings/ (Template, BoundCopy, BindingContext);
// tests/test_parity.py holds the two implementations to identical output.

import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join, resolve as resolvePathOnDisk } from 'node:path';

// The package root (this file is in js/): examples/ and localizations/ are read from there.
const _dir = join(dirname(fileURLToPath(import.meta.url)), '..');

function _load(relative) {
  return JSON.parse(readFileSync(join(_dir, relative), 'utf8'));
}

let _productsDoc;
let _plansDoc;
let _paywallsDoc;

// Environment variable naming the directory of the catalogue a service runs with.
const CATALOG_ENV = 'DUALITY_CONFIG_CATALOG';
/** The documents of a catalogue. */
export const CATALOG_FILES = Object.freeze(['products.json', 'plans.json', 'paywalls.json']);
// What a directory named by DUALITY_CONFIG_CATALOG must hold to be one; paywalls.json
// is required where it is read (paywalls()). Same rule as the Python package.
const REQUIRED_CATALOG_FILES = CATALOG_FILES.slice(0, 2);

/** The catalogue's directory does not exist or lacks a document of the catalogue. */
export class CatalogNotFound extends Error {}

const isFile = (path) => existsSync(path) && statSync(path).isFile();

/**
 * The directory the catalogue is read from; the one place that decides it.
 * The directory named by DUALITY_CONFIG_CATALOG when it is set (a service with
 * its own products and prices), else the example catalogue this package ships
 * (exampleCatalogPath()). A named directory must exist and hold products.json
 * and plans.json; otherwise CatalogNotFound names the directory and the
 * missing document.
 */
export function catalogDir() {
  const own = process.env[CATALOG_ENV];
  if (!own) return exampleCatalogPath();
  const directory = resolvePathOnDisk(own);
  if (!existsSync(directory) || !statSync(directory).isDirectory()) {
    throw new CatalogNotFound(`${CATALOG_ENV}=${own}: ${directory} is not a directory`);
  }
  const missing = REQUIRED_CATALOG_FILES.filter((name) => !isFile(join(directory, name)));
  if (missing.length) {
    throw new CatalogNotFound(
      `the catalogue in ${directory} has no ${missing.join(', ')} (${CATALOG_ENV}=${own})`,
    );
  }
  return directory;
}

/**
 * The path of one document of the catalogue (a name of CATALOG_FILES) in
 * catalogDir(). Throws CatalogNotFound when the directory does not hold it.
 */
export function catalogPath(name) {
  if (!CATALOG_FILES.includes(name)) {
    throw new Error(`'${name}' is not a document of the catalogue (${CATALOG_FILES.join(', ')})`);
  }
  const directory = catalogDir();
  if (!isFile(join(directory, name))) {
    throw new CatalogNotFound(`the catalogue in ${directory} has no ${name}`);
  }
  return join(directory, name);
}

const _loadCatalog = (name) => JSON.parse(readFileSync(catalogPath(name), 'utf8'));

/**
 * Directory of the example catalogue: invented values in the full shape of a
 * catalogue (the config ids, plan keys, placement names and tags code relies
 * on; invented store ids, prices and numbers). The catalogue read when
 * DUALITY_CONFIG_CATALOG is not set.
 */
export function exampleCatalogPath() {
  return join(_dir, 'examples', 'minimal');
}

const productsDoc = () => (_productsDoc ??= _loadCatalog('products.json'));
const plansDoc = () => (_plansDoc ??= _loadCatalog('plans.json'));
const paywallsDoc = () => (_paywallsDoc ??= _loadCatalog('paywalls.json'));

export class ProductNotFound extends Error {}

/**
 * The package version (package.json `version`): the only version there is.
 * Data files carry no version of their own; this is the tag consumers pin.
 */
export function version() {
  return String(_load('package.json').version);
}

/** All products (products.json of the catalogue). */
export function products() {
  return productsDoc().products.slice();
}

/** The plans document (free/basic/premium/oneTime): plans.json of the catalogue. */
export function plans() {
  return plansDoc();
}

/** The paywalls document (placements, title tag, tags): paywalls.json of the catalogue. */
export function paywalls() {
  return paywallsDoc();
}

/** Referral/gift reward config (rewardGb, referrer/referred, expiry, limits). */
export function referral() {
  return plansDoc().referral ?? {};
}

function storeIds(p) {
  const s = p.stores ?? {};
  const ids = new Set();
  for (const k of ['appStore', 'playStore', 'customStore']) {
    if (s[k]) ids.add(s[k]);
  }
  if (s.stripe?.productId) ids.add(s.stripe.productId);
  return ids;
}

function stripePriceIds(p) {
  const s = p.stores?.stripe ?? {};
  return [...(s.priceId ? [s.priceId] : []), ...(s.supersededPriceIds ?? [])];
}

/**
 * Resolve a product by config id, any store product id, or stripe price id.
 * `stripePriceId` matches the current price id and every superseded one
 * (stores.stripe.supersededPriceIds).
 */
export function product({ id, storeProductId, stripePriceId } = {}) {
  for (const p of productsDoc().products) {
    if (id != null && p.id === id) return p;
    if (storeProductId != null && storeIds(p).has(storeProductId)) return p;
    if (stripePriceId != null && stripePriceIds(p).includes(stripePriceId)) return p;
  }
  throw new ProductNotFound(
    `product(id=${id}, storeProductId=${storeProductId}, stripePriceId=${stripePriceId})`,
  );
}

function resolve(identifier) {
  for (const p of productsDoc().products) {
    if (p.id === identifier || storeIds(p).has(identifier)) return p;
  }
  throw new ProductNotFound(identifier);
}

/** Canonical USD price by config id or any store product id. */
export function priceUsd(identifier) {
  return Number(resolve(identifier).priceUSD);
}

/** Stripe price id by config id or any store product id. */
export function stripePriceId(identifier) {
  return String(resolve(identifier).stores.stripe.priceId);
}

/**
 * Stripe price ids a product was sold on before its current one, by config id
 * or any store product id. Deactivated in Stripe, but existing subscribers
 * still renew on them. Empty when the price was never replaced.
 */
export function supersededStripePriceIds(identifier) {
  return (resolve(identifier).stores.stripe.supersededPriceIds ?? []).map(String);
}

// --- Localized strings -------------------------------------------------------

export class LocaleNotFound extends Error {}
export class StringNotFound extends Error {}
export class BindingError extends Error {}

// Placeholders are %@ and %1$@ (iOS style) or a top-level {name}. An ICU
// plural/select construct such as {count, plural, one {day} other {days}} is
// not a placeholder: the whole balanced block, including the {day} inside it,
// is left verbatim for the client's ICU runtime.
const PERCENT = /%(?:(\d+)\$)?@/g;
const NAME = /^[A-Za-z_][A-Za-z0-9_]*$/;

// Rebuild a template, passing each placeholder through a callback:
// onPercent(position | undefined, original) and onName(name, original).
function mapPlaceholders(template, onPercent, onName) {
  let out = '';
  let plain = '';
  const flush = () => {
    out += plain.replace(PERCENT, (original, position) => onPercent(position, original));
    plain = '';
  };
  const n = template.length;
  let i = 0;
  while (i < n) {
    if (template[i] === '{') {
      let depth = 0;
      let j = i;
      for (; j < n; j++) {
        if (template[j] === '{') depth++;
        else if (template[j] === '}' && --depth === 0) break;
      }
      if (j < n) {
        const block = template.slice(i, j + 1);
        const inner = block.slice(1, -1);
        flush();
        out += NAME.test(inner) ? onName(inner, block) : block;
        i = j + 1;
        continue;
      }
    }
    plain += template[i];
    i++;
  }
  flush();
  return out;
}

const has = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
const isObject = (v) => typeof v === 'object' && v !== null && !Array.isArray(v);

let _context;
function context() {
  return (_context ??= {
    plans: plansDoc().plans ?? {},
    referral: plansDoc().referral ?? {},
    products: Object.fromEntries(productsDoc().products.map((p) => [p.id, p])),
  });
}

function resolvePath(path) {
  let node = context();
  for (const part of path.split('.')) {
    if (!isObject(node) || !has(node, part)) {
      throw new BindingError(`config path '${path}' does not exist (at '${part}')`);
    }
    node = node[part];
  }
  if (node === null || typeof node === 'object') {
    throw new BindingError(`config path '${path}' does not hold a single value`);
  }
  return node;
}

function substitute(entry, values, seen) {
  const template = typeof entry === 'string' ? entry : (entry.value ?? '');
  const params = typeof entry === 'string' ? [] : (entry.parameters ?? []);
  const nameAt = (i) => params[i]?.name || `arg${i + 1}`;
  let bare = 0;
  const fill = (name, original) => {
    if (seen && !seen.includes(name)) seen.push(name);
    return has(values, name) ? String(values[name]) : original;
  };
  const onPercent = (position, original) =>
    fill(position !== undefined ? nameAt(Number(position) - 1) : nameAt(bare++), original);
  return mapPlaceholders(template, onPercent, fill);
}

let _appBindings;
const _appDocs = new Map();

function configValues(key) {
  _appBindings ??= _load('localizations/app/bindings/config.json').bindings;
  const out = {};
  for (const [name, path] of Object.entries(_appBindings[key] ?? {})) out[name] = resolvePath(path);
  return out;
}

function appDoc(locale) {
  if (!locales().includes(locale)) {
    throw new LocaleNotFound(`'${locale}' (app locales: ${locales().join(', ')})`);
  }
  if (!_appDocs.has(locale)) _appDocs.set(locale, _load(`localizations/app/${locale}.json`).strings);
  return _appDocs.get(locale);
}

/** Locales of the app strings (one localizations/app/<locale>.json each). */
export function locales() {
  return jsonFiles('localizations/app');
}

/**
 * Every app string of a locale, keyed by canonical key. Placeholders the config
 * holds a value for (see localizations/app/bindings/config.json) are filled in;
 * runtime placeholders stay as written (%@, %1$@, {name}).
 */
export function strings(locale) {
  const out = {};
  for (const [key, entry] of Object.entries(appDoc(locale))) {
    out[key] = substitute(entry, configValues(key));
  }
  return out;
}

/**
 * One app string with config values filled in and `params` applied. `params`
 * are the runtime placeholders by name: the string's parameters[].name (or
 * icuPlaceholders[].name), else arg1, arg2, ... in order. Throws for a name the
 * string does not have, or one the config already fills.
 */
export function string(key, locale, params = {}) {
  const doc = appDoc(locale);
  if (!has(doc, key)) throw new StringNotFound(key);
  const entry = doc[key];
  const fromConfig = configValues(key);
  const names = [];
  substitute(entry, {}, names);
  for (const name of Object.keys(params)) {
    if (has(fromConfig, name)) {
      throw new Error(`${key}: '${name}' is filled from the config, do not pass it`);
    }
    if (!names.includes(name)) {
      throw new Error(`${key}: no placeholder '${name}' (has: ${names.join(', ') || 'none'})`);
    }
  }
  return substitute(entry, { ...params, ...fromConfig });
}

// --- Store listings ----------------------------------------------------------

// Fill the nested copy of one locale (`byLocale[locale]`) from the store bindings.
function storeFill(byLocale, locale) {
  const values = {};
  for (const [name, path] of Object.entries(storeDoc().bindings ?? {})) {
    values[name] = String(resolvePath(path));
  }
  const walk = (node) => {
    if (typeof node === 'string') {
      return mapPlaceholders(node, (_position, original) => original,
        (name, original) => (has(values, name) ? values[name] : original));
    }
    if (Array.isArray(node)) return node.map(walk);
    if (isObject(node)) return Object.fromEntries(Object.entries(node).map(([k, v]) => [k, walk(v)]));
    return node;
  };
  return walk(byLocale[locale]);
}

let _storeDoc;
const storeDoc = () => (_storeDoc ??= _load('localizations/store/store.json'));

function jsonFiles(relative) {
  return readdirSync(join(_dir, relative))
    .filter((f) => f.endsWith('.json'))
    .map((f) => f.slice(0, -'.json'.length))
    .sort();
}

// Every localizations/store/<kind>/<key>.json as {key: {locale: text}}. A file
// holding `same_as` instead of `texts` has the texts of that key.
function storeTexts(kind) {
  const docs = {};
  for (const key of jsonFiles(`localizations/store/${kind}`)) {
    docs[key] = _load(`localizations/store/${kind}/${key}.json`);
  }
  const out = {};
  for (const [key, doc] of Object.entries(docs)) {
    const texts = has(doc, 'same_as') ? docs[doc.same_as].texts : doc.texts;
    out[key] = Object.fromEntries(Object.keys(texts).map((locale) => [locale, storeFill(texts, locale)]));
  }
  return out;
}

/** The app's store name, used where a locale has no title of its own. */
export function storeAppName() {
  return storeDoc().appName;
}

/**
 * Store locales (one localizations/store/locales/<locale>.json each): one key
 * for both stores (en-US, ru-RU, tr).
 */
export function storeLocales() {
  return jsonFiles('localizations/store/locales');
}

/**
 * The store copy of one locale, config numbers filled: description (App Store
 * description), whatsNew, appStore, googlePlay (with the Google Play full
 * description), metadata, and inAppPurchases by config product id where the
 * locale has them.
 */
export function storeListing(locale) {
  if (!storeLocales().includes(locale)) {
    throw new LocaleNotFound(`'${locale}' (store locales: ${storeLocales().join(', ')})`);
  }
  return storeFill({ [locale]: _load(`localizations/store/locales/${locale}.json`) }, locale);
}

/** Release notes by key (<app>-<version>, e.g. ios-1.0.10), each {locale: text}. */
export function storeWhatsNew() {
  return storeTexts('whats_new');
}

/** Promotional texts by key (e.g. v1.0.7), each {locale: text}. */
export function storePromotionalTexts() {
  return storeTexts('promotional_text');
}
