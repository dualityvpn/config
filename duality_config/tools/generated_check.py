"""Checks of what the generators make of a configuration: it is made, it parses, it compiles where a compiler is."""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from duality_config.rules import Violation
from duality_config.strings import AppStrings

from .generators.ios_config import SwiftConfig
from .generators.orchestrator import Generation


class GeneratedOutputCheck:
    """Runs every generator in memory and checks the files; best-effort where a tool of the system is needed."""

    def __init__(self, generation: Generation, root: Path):
        """
        Args:
            generation: The generators over the configuration checked
            root: The directory holding `localizations/`
        """
        self.generation = generation
        self.root = root
        self.passed: list[str] = []  # the checks that ran and passed
        self.skipped: list[str] = []  # the checks a missing system tool skipped

    def check(self) -> list[Violation]:
        try:
            files = {platform: self.generation.files(platform) for platform in Generation.PLATFORMS}
        except (ValueError, LookupError) as e:
            return [Violation("generators", f"the generators failed: {e}")]
        return self.json_parses(files) + self.ios_strings_lint(files["ios"]) + self.swift_compiles(files["ios"])

    @staticmethod
    def json_parses(files: dict[str, dict[str, str]]) -> list[Violation]:
        violations = []
        for platform in Generation.PLATFORMS:
            for name, text in files[platform].items():
                if name.endswith((".json", ".arb")):
                    try:
                        json.loads(text)
                    except json.JSONDecodeError as e:
                        violations.append(Violation(name, f"Generated {name}: invalid JSON - {e}"))
        return violations

    def _run_on(self, name: str, text: str, command: list[str]) -> subprocess.CompletedProcess[str]:
        """Runs a system tool on the text written to a file of this name."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / name
            path.write_text(text, encoding="utf-8")
            return subprocess.run([*command, str(path)], capture_output=True, text=True)

    def ios_strings_lint(self, ios: dict[str, str]) -> list[Violation]:
        """The reference locale's .strings is well-formed (macOS plutil)."""
        text = ios.get(f"{AppStrings.REFERENCE_LOCALE}.lproj/Localizable.strings")
        if text is None:
            return []
        try:
            result = self._run_on("Localizable.strings", text, ["plutil", "-lint"])
        except FileNotFoundError:
            self.skipped.append("plutil not available - skipped iOS .strings lint")
            return []
        if result.returncode != 0:
            return [Violation("ios", f"Generated iOS strings failed plutil: {result.stdout or result.stderr}")]
        self.passed.append(f"iOS {AppStrings.REFERENCE_LOCALE}.lproj/Localizable.strings is well-formed")
        return []

    def swift_compiles(self, ios: dict[str, str]) -> list[Violation]:
        """DualityConfig.swift type-checks (the Swift toolchain)."""
        try:
            result = self._run_on(SwiftConfig.FILE_NAME, ios[SwiftConfig.FILE_NAME], ["swiftc", "-typecheck"])
        except FileNotFoundError:
            self.skipped.append(f"swiftc not available - skipped iOS {SwiftConfig.FILE_NAME} compile check")
            return []
        if result.returncode != 0:
            return [Violation("ios", f"Generated {SwiftConfig.FILE_NAME} failed swiftc: {result.stderr or result.stdout}")]
        self.passed.append(f"iOS {SwiftConfig.FILE_NAME} compiles")
        return []
