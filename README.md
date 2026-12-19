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
[Google Play](https://play.google.com/store/apps/details?id=com.fprojects.duality&referrer=utm_source%3Dgithub%26utm_medium%3Dreadme%26utm_campaign%3Dopen-source%26utm_content%3Dconfig)

[Backend](https://github.com/dualityvpn/backend) ·
[Site](https://github.com/dualityvpn/site) ·
[iOS and macOS](https://github.com/dualityvpn/ios) ·
[Android and Windows](https://github.com/dualityvpn/flutter) ·
**Config** ·
[Node](https://github.com/dualityvpn/node)

</div>

This repository holds the code and the strings that the backend, the site, the Telegram bot and
the iOS and Android apps read instead of keeping copies. The product catalogue (products, prices,
plans, paywalls) is read from a directory the consumer names in `DUALITY_CONFIG_CATALOG`; the only
catalogue here is an invented example in `examples/minimal`, read when none is named.

## Features

- Catalogue: products with USD price, period, free trials and store ids; free, basic and premium
  plans, one-time data packs, referral rewards; Adapty paywall placements.
- Strings: app strings in 21 locales (ar de el en es fr hi hy id it ja kk ky pl pt ro ru tr uk uz
  vi), one dictionary for both apps; App Store and Google Play copy in 21 store locales.
- Two packages, one API: Python `duality_config` and npm `duality-config` (ESM, Node only) return
  the same values. The published packages have no dependencies.
- Generators for iOS (`.strings`, `DualityConfig.swift`), Flutter (`.arb`, `product_config.dart`)
  and Adapty paywall exports, and a validator for a catalogue and the strings.
- `fetch/fetch.sh`, the build download script the backend, site, iOS and Flutter repositories copy.

## Quickstart

Install from a git tag:

```
duality-config @ git+https://github.com/dualityvpn/config.git@vX.Y.Z   # Python
"duality-config": "github:dualityvpn/config#vX.Y.Z"                    # npm (package.json)
```

```python
from duality_config import string
string("Paywall.Feature.3", "de")   # "Bis zu 6 Geräte"   6 = plans.premium.maxDevices
```

Work on the repository (the same checks CI runs):

```bash
pip install --group dev        # the dev group of pyproject.toml (pip 25.1 or later; or: uv sync)
python -m duality_config.tools.validate --all
python -m pytest tests -q
python -m duality_config.tools.check_packages
```

## Documentation

The documentation is in the [wiki](https://github.com/dualityvpn/config/wiki):

- [Architecture](https://github.com/dualityvpn/config/wiki/Architecture) and [Install](https://github.com/dualityvpn/config/wiki/Install)
- [Package API](https://github.com/dualityvpn/config/wiki/Package-API), [Typed Catalog](https://github.com/dualityvpn/config/wiki/Typed-Catalog), [One Dictionary](https://github.com/dualityvpn/config/wiki/One-Dictionary)
- [Catalogue](https://github.com/dualityvpn/config/wiki/Catalogue): `DUALITY_CONFIG_CATALOG`, the example, checking your own
- [Generators](https://github.com/dualityvpn/config/wiki/Generators), [Paywalls](https://github.com/dualityvpn/config/wiki/Paywalls), [fetch.sh](https://github.com/dualityvpn/config/wiki/Fetch-Script)
- [Changing Things](https://github.com/dualityvpn/config/wiki/Changing-Things), [Tests](https://github.com/dualityvpn/config/wiki/Tests), [Release](https://github.com/dualityvpn/config/wiki/Release)
- [Built On](https://github.com/dualityvpn/config/wiki/Built-On), [Privacy and security facts](https://github.com/dualityvpn/config/wiki/Privacy-and-security-facts)
- [CHANGELOG.md](CHANGELOG.md): what each version added. The first public version is 1.21.1.

Other repositories: [backend](https://github.com/dualityvpn/backend) ·
[site](https://github.com/dualityvpn/site) · [ios](https://github.com/dualityvpn/ios) ·
[flutter](https://github.com/dualityvpn/flutter) · [node](https://github.com/dualityvpn/node)

## Licence

[GPL-3.0](LICENSE).

The licence covers the code and the data files. The Duality VPN name, logo and artwork are not
licensed under it; no artwork is in this repository.
