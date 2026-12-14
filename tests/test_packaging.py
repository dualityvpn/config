"""Both packages ship the data they read, and the npm types match the npm exports."""
import json
import re
import shutil
import subprocess

import pytest

from conftest import REPO, load


def shipped_data_files():
    return sorted(p.relative_to(REPO).as_posix() for directory in ("examples/minimal", "localizations")
                  for p in (REPO / directory).rglob("*.json"))


def test_the_repository_holds_no_catalogue_but_the_example():
    assert not (REPO / "config").exists()
    catalogues = {p.parent.relative_to(REPO).as_posix() for p in REPO.rglob("products.json")
                  if not p.relative_to(REPO).parts[0].startswith(".")}
    assert catalogues == {"examples/minimal"}


def test_wheel_bundles_the_example_strings_and_the_version_file():
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert '"config/' not in pyproject
    for source, target in [("localizations", "duality_config/_data/localizations"),
                           ("examples/minimal", "duality_config/_data/examples/minimal"),
                           ("package.json", "duality_config/_data/package.json")]:
        assert f'"{source}" = "{target}"' in pyproject


def test_npm_files_list_ships_the_example_and_strings():
    files = load("package.json")["files"]
    assert sorted(files) == sorted(["js", "examples/minimal", "localizations"])


def test_npm_pack_contains_every_data_file():
    npm = shutil.which("npm")
    if npm is None:
        pytest.skip("npm is not installed")
    out = subprocess.run([npm, "pack", "--dry-run", "--json", "--offline"], cwd=REPO,
                         capture_output=True, text=True, check=True)
    packed = {f["path"] for f in json.loads(out.stdout)[0]["files"]}
    assert set(shipped_data_files()) <= packed
    assert {"js/index.mjs", "js/index.d.ts", "package.json"} <= packed
    assert not any(p.startswith(("tests/", "duality_config/", ".github/")) for p in packed)


def test_type_declarations_cover_exactly_the_module_exports():
    exported = set(re.findall(r"^export (?:async )?(?:function|class) (\w+)",
                              (REPO / "js" / "index.mjs").read_text(encoding="utf-8"), flags=re.M))
    declared = set(re.findall(r"^export (?:function|class) (\w+)",
                              (REPO / "js" / "index.d.ts").read_text(encoding="utf-8"), flags=re.M))
    assert declared == exported


def test_python_and_npm_export_the_same_accessors():
    import duality_config
    snake = lambda name: re.sub(r"(?<!^)([A-Z])", r"_\1", name).lower()
    exported = set(re.findall(r"^export (?:function|class) (\w+)",
                              (REPO / "js" / "index.mjs").read_text(encoding="utf-8"), flags=re.M))
    functions = {snake(n) for n in exported if n[0].islower()}
    classes = {n for n in exported if n[0].isupper()}
    python = set(duality_config.__all__)
    assert functions == {n for n in python if n[0].islower()}
    assert classes == {n for n in python if n[0].isupper()}
