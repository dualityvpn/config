"""Build both packages and check the BUILT artifacts, not the checkout.

  1. build the wheel, install it alone into a fresh venv, import it from outside the repository
     and dump every accessor (`python -m duality_config.tools.dump_api`);
  2. `npm pack`, unpack the tarball, load its js/index.mjs and dump the same (`dump_api.mjs`);
  3. fail unless wheel == tarball == checkout, and the wheel's version is the package.json version.

The Python-only tooling (`duality_config.rules`, `duality_config.tools`) has no npm twin, so it is
checked on the wheel alone: importing `duality_config` must not import it, and the wheel's own
generators must run from outside the repository on the data the wheel ships.

This catches a data file missing from the wheel or from npm `files`, which the in-checkout tests
cannot see. No network: the wheel is installed with --no-index, and `npm pack` only tars local
files. Building the wheel needs the `build` package and hatchling (CI installs them); pass
--wheel / --tarball to check artifacts built elsewhere. Run from a checkout:

    python -m duality_config.tools.check_packages
    python -m duality_config.tools.check_packages --wheel dist/*.whl --tarball duality-config-*.tgz
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tarfile
import tempfile
import venv
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn, Optional

import duality_config


class PackageCheckFailed(Exception):
    """A built package is not what the checkout is."""


@dataclass(frozen=True)
class WheelProbe:
    """What the installed wheel says about itself, printed as JSON by PROBE inside its venv.

    Attributes:
        file: Where `duality_config` was imported from
        bundled: The data files are bundled under `duality_config/_data/`
        dist: The distribution's version
        api: What `duality_config.version()` returns
        entries: Entries of the catalog `duality_config.catalog` builds
        tools_imported: Importing `duality_config` imported the rules or the tools
    """

    file: str
    bundled: bool
    dist: str
    api: str
    entries: int
    tools_imported: bool

    PROBE = (
        "import json, sys, duality_config, importlib.metadata as m, pathlib;"
        "tools = any(name.startswith(('duality_config.tools', 'duality_config.rules')) for name in sys.modules);"
        "from duality_config.catalog import InstalledConfig;"
        "root = pathlib.Path(duality_config.__file__).parent;"
        "print(json.dumps({'file': str(root), 'bundled': (root / '_data').is_dir(),"
        " 'dist': m.version('duality-config'), 'api': duality_config.version(),"
        " 'entries': len(InstalledConfig.catalog().products), 'tools_imported': tools}))"
    )

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "WheelProbe":
        return cls(file=document["file"], bundled=document["bundled"], dist=document["dist"], api=document["api"],
                   entries=document["entries"], tools_imported=document["tools_imported"])


class PackageCheck:
    """Builds or takes the wheel and the npm tarball of a checkout and compares what each returns."""

    def __init__(self, repo: Path, work: Path):
        """
        Args:
            repo: The checkout the packages are built from
            work: An empty directory for the builds, the venv and the unpacked tarball
        """
        self.repo = repo
        self.work = work

    @staticmethod
    def fail(message: str) -> NoReturn:
        raise PackageCheckFailed(message)

    def run(self, command: list[Any], **kwargs: Any) -> str:
        result = subprocess.run([str(c) for c in command], capture_output=True, text=True, **kwargs)
        if result.returncode != 0:
            self.fail(f"{' '.join(str(c) for c in command)}\n{result.stdout}{result.stderr}")
        return result.stdout

    def build_wheel(self) -> Path:
        out = self.work / "dist"
        self.run([sys.executable, "-m", "build", "--wheel", "--outdir", out, self.repo])
        return next(out.glob("*.whl"))

    def pack_npm(self) -> Path:
        out = self.work / "dist"
        self.run(["npm", "pack", "--pack-destination", out], cwd=self.repo)
        return next(out.glob("*.tgz"))

    def package_version(self) -> str:
        return duality_config.version()

    def dump_from_wheel(self, wheel: Path) -> dict[str, Any]:
        env_dir = self.work / "venv"
        venv.EnvBuilder(with_pip=True).create(env_dir)
        python = env_dir / ("Scripts" if sys.platform == "win32" else "bin") / "python"
        self.run([python, "-m", "pip", "install", "--quiet", "--no-index", "--no-deps", wheel])
        outside = self.work / "outside"
        outside.mkdir()
        probe = WheelProbe.from_document(json.loads(self.run([python, "-c", WheelProbe.PROBE], cwd=outside)))
        if str(self.repo) in probe.file and str(env_dir) not in probe.file:
            self.fail(f"imported the checkout, not the wheel: {probe.file}")
        if not probe.bundled:
            self.fail("the installed wheel has no duality_config/_data/")
        expected = self.package_version()
        if not (probe.dist == probe.api == expected):
            self.fail(f"version mismatch: wheel {probe.dist}, version() {probe.api}, package.json {expected}")
        if not probe.entries:
            self.fail("duality_config.catalog of the installed wheel built an empty catalog")
        if probe.tools_imported:
            self.fail("importing duality_config imported duality_config.rules or duality_config.tools")
        print(f"✓ wheel {wheel.name} installs, imports from {probe.file}, version {expected}")
        self.run([python, "-m", "duality_config.tools.generate", "--all", "--output-dir", outside / "generated"],
                 cwd=outside)
        generated = sum(1 for path in (outside / "generated").rglob("*") if path.is_file())
        print(f"✓ the wheel's own tools import without the repository and generate {generated} files from its data")
        return json.loads(self.run([python, "-m", "duality_config.tools.dump_api"], cwd=outside))

    def dump_from_tarball(self, tarball: Path) -> dict[str, Any]:
        target = self.work / "npm"
        with tarfile.open(tarball) as archive:
            if sys.version_info >= (3, 12):
                archive.extractall(target, filter="data")
            else:
                archive.extractall(target)
        entry = target / "package" / "js" / "index.mjs"
        dump = json.loads(self.run(["node", self.repo / "duality_config" / "tools" / "dump_api.mjs", entry],
                                   cwd=self.work))
        print(f"✓ npm tarball {tarball.name} loads from {entry.parent}")
        return dump

    @staticmethod
    def checkout_dump() -> dict[str, Any]:
        from .dump_api import ApiDump
        return json.loads(json.dumps(ApiDump().dump()))

    @staticmethod
    def differing_sections(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
        return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))

    def compare(self, wheel: Optional[Path], tarball: Optional[Path]) -> int:
        (self.work / "dist").mkdir()
        from_wheel = self.dump_from_wheel(wheel or self.build_wheel())
        from_npm = self.dump_from_tarball(tarball or self.pack_npm())
        from_checkout = self.checkout_dump()

        failed = False
        for name, a, b in [("wheel vs npm tarball", from_wheel, from_npm),
                           ("wheel vs checkout", from_wheel, from_checkout)]:
            diff = self.differing_sections(a, b)
            if diff:
                failed = True
                print(f"✗ {name}: sections differ: {', '.join(diff)}")
            else:
                print(f"✓ {name}: identical")
        if not failed:
            n_strings = sum(len(locale["strings"]) for locale in from_wheel["app"].values())
            print(f"✓ {len(from_wheel['products'])} products, {n_strings} strings in {len(from_wheel['locales'])} "
                  f"locales and the store copy of {len(from_wheel['store']['locales'])} store locales "
                  f"agree across both packages")
        return 1 if failed else 0

    @classmethod
    def main(cls) -> int:
        parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
        parser.add_argument("--wheel", type=Path, help="check this wheel instead of building one")
        parser.add_argument("--tarball", type=Path, help="check this npm tarball instead of packing one")
        args = parser.parse_args()
        # In a checkout the package's data root is the repository root.
        repo = duality_config._data_root()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                return cls(repo, Path(tmp)).compare(args.wheel.resolve() if args.wheel else None,
                                                    args.tarball.resolve() if args.tarball else None)
            except PackageCheckFailed as e:
                print(f"✗ {e}")
                return 1


if __name__ == "__main__":
    sys.exit(PackageCheck.main())
