#!/usr/bin/env python3
"""Testes de versionamento SemVer e sincronização com manifestos."""

from pathlib import Path
import re
import subprocess
import unittest


REPO_ROOT = Path(__file__).resolve().parents[3]
VERSION_FILE = REPO_ROOT / "VERSION"
CARGO_TOML = REPO_ROOT / "gui" / "cosmic" / "Cargo.toml"
CSPROJ_FILE = REPO_ROOT / "gui" / "windows" / "StiForms" / "StiForms.csproj"

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
FUNCTIONAL_PREFIXES = ("scripts/", "forms/", "match/", "gui/", "config/")
FUNCTIONAL_FILES = {"sync.sh", "sync.ps1"}


class TestVersioning(unittest.TestCase):
    """Valida VERSION (SemVer), sincronização com manifestos e bump em mudanças."""

    def test_01_version_file_exists_and_is_semver(self) -> None:
        self.assertTrue(VERSION_FILE.is_file(), "Arquivo VERSION não encontrado na raiz.")
        version = VERSION_FILE.read_text(encoding="utf-8").strip()
        self.assertRegex(
            version,
            SEMVER_RE,
            f"VERSION deve estar no formato SemVer X.Y.Z, encontrado: {version!r}",
        )

    def test_02_cargo_toml_version_matches_version_file(self) -> None:
        expected = VERSION_FILE.read_text(encoding="utf-8").strip()
        cargo_text = CARGO_TOML.read_text(encoding="utf-8")
        match = re.search(r'^version\s*=\s*"([^"]+)"', cargo_text, re.MULTILINE)
        self.assertIsNotNone(match, "Campo version não encontrado em gui/cosmic/Cargo.toml.")
        self.assertEqual(
            match.group(1),
            expected,
            f"gui/cosmic/Cargo.toml ({match.group(1)}) está dessincronizado com VERSION ({expected}).",
        )

    def test_03_csproj_reads_version_dynamically(self) -> None:
        csproj_text = CSPROJ_FILE.read_text(encoding="utf-8")
        self.assertIn(
            "VERSION",
            csproj_text,
            "StiForms.csproj deve ler o arquivo VERSION dinamicamente.",
        )

    def test_04_code_changes_require_version_bump(self) -> None:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.skipTest("Repositório git indisponível para verificar diff.")

        changed_paths = []
        for line in result.stdout.splitlines():
            if len(line) < 4:
                continue
            path_part = line[3:].split(" -> ")[-1].strip()
            changed_paths.append(path_part)

        has_functional_change = any(
            (
                path in FUNCTIONAL_FILES
                or (
                    path.startswith(FUNCTIONAL_PREFIXES)
                    and not path.startswith("scripts/tests/")
                )
            )
            for path in changed_paths
        )

        if has_functional_change:
            self.assertIn(
                "VERSION",
                changed_paths,
                "Há alterações funcionais no working tree sem atualização do arquivo VERSION (SemVer).",
            )


if __name__ == "__main__":
    unittest.main()
