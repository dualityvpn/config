"""Every output of the catalogue in use, by platform: what `python -m duality_config.tools.generate` writes."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import duality_config
from duality_config.catalog import CatalogDocuments, InstalledConfig
from duality_config.strings import LocalizationsReader

from .dart_config import DartConfig
from .flutter_arb import FlutterArb
from .ios_config import SwiftConfig
from .ios_strings import IosStrings


class Generator(Protocol):
    def files(self) -> dict[str, str]:
        """The files the generator makes, by their path under the platform's directory."""


class ExampleCatalogRefused(Exception):
    """A release build resolved the package's example catalogue."""


class Generation:
    """The generators of each platform over one catalogue and one set of localisation documents."""

    PLATFORMS = ("ios", "flutter")

    def __init__(self, documents: CatalogDocuments, reader: LocalizationsReader):
        self.documents = documents
        self.reader = reader

    @classmethod
    def of_catalog_in_use(cls) -> "Generation":
        """The catalogue `duality_config.catalog_dir()` resolves and the localisation documents the package has."""
        return cls(InstalledConfig.documents(), LocalizationsReader(duality_config._data_root()))

    @staticmethod
    def resolve_catalog(require_own: bool) -> Path:
        """The catalogue the generators read, with all of its documents; never the example when `require_own`.

        Raises CatalogNotFound (a missing directory or document) or ExampleCatalogRefused.
        """
        for name in duality_config.CATALOG_FILES:
            duality_config.catalog_path(name)
        catalog = duality_config.catalog_dir()
        if require_own and catalog.resolve() == Path(duality_config.example_catalog_path()).resolve():
            raise ExampleCatalogRefused(f"the catalogue is the package's example ({catalog}); a release build needs "
                                        f"its own: set {duality_config.CATALOG_ENV} to its directory")
        return catalog

    def generators(self, platform: str) -> tuple[Generator, ...]:
        """The generators of one platform (a name of PLATFORMS)."""
        return {"ios": self.ios, "flutter": self.flutter}[platform]()

    def ios(self) -> tuple[Generator, ...]:
        """The iOS app: its strings in every app locale, and its Swift constants."""
        return IosStrings(self.reader.app_strings()), SwiftConfig(self.documents)

    def flutter(self) -> tuple[Generator, ...]:
        """The Flutter app: its ARB files in every app locale, and its Dart constants."""
        return FlutterArb(self.reader.app_strings()), DartConfig(self.documents)

    def files(self, platform: str) -> dict[str, str]:
        """Every file of one platform by its path under the platform's directory."""
        found: dict[str, str] = {}
        for generator in self.generators(platform):
            found.update(generator.files())
        return found

    def write(self, platform: str, directory: Path) -> list[Path]:
        """Writes the platform's files under `directory`; the paths written, in order."""
        written = []
        for relative, text in self.files(platform).items():
            path = directory / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            written.append(path)
        return written
