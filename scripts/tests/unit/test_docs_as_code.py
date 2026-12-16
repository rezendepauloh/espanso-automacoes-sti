# -*- coding: utf-8 -*-
"""
Testes Unitários: Barreira Automática de Documentação ("Docs as Code").
Garante que documentação, links, títulos, referências doc-ref, variáveis .env,
flags CLI e inventário de módulos/testes permaneçam sincronizados com o código.
"""

import ast
import glob
import os
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
DOCS_DIR = ROOT_DIR / "Docs"
SCRIPTS_DIR = ROOT_DIR / "scripts"
TESTS_DIR = SCRIPTS_DIR / "tests"
FORMS_DIR = ROOT_DIR / "forms"
README_PATH = ROOT_DIR / "README.md"
DOCS_README_PATH = DOCS_DIR / "README.md"
AGENTS_PATH = ROOT_DIR / "AGENTS.md"
TEST_GUIDE_PATH = DOCS_DIR / "testes" / "suite_de_testes_automatizados.md"
ENV_EXAMPLE_PATH = ROOT_DIR / ".env.example"

# Variáveis de runtime/override opcionais que não pertencem ao template .env.example
ENV_ALLOWLIST = {"STI_FORMS_BIN"}


def _strip_fenced_code_blocks(text: str) -> str:
    """Remove blocos cercados ```...``` e ~~~...~~~ preservando quebras de linha."""
    lines = text.splitlines()
    out = []
    in_fence = False
    fence_char = ""
    for line in lines:
        stripped = line.lstrip()
        if not in_fence:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = True
                fence_char = stripped[:3]
                out.append("")
                continue
            out.append(line)
        else:
            if stripped.startswith(fence_char):
                in_fence = False
                fence_char = ""
            out.append("")
    return "\n".join(out)


def _strip_inline_code(text: str) -> str:
    """Remove trechos de código inline `...` para evitar falsos positivos de links."""
    return re.sub(r"`[^`\n]+`", "", text)


def _iter_markdown_files() -> list[Path]:
    """Retorna README.md, README.pt-BR.md, AGENTS.md e todos os arquivos Docs/**/*.md."""
    files = []
    for base in (README_PATH, ROOT_DIR / "README.pt-BR.md", AGENTS_PATH):
        if base.is_file():
            files.append(base)
    if DOCS_DIR.is_dir():
        files.extend(sorted(DOCS_DIR.rglob("*.md")))
    return files


def _python_has_symbol(file_path: Path, symbol: str) -> bool:
    """Verifica via AST se um arquivo Python define função, classe ou constante no escopo."""
    source = file_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(file_path))

    # Suporta Classe.metodo ou simbolo simples
    if "." in symbol:
        cls_name, attr_name = symbol.split(".", 1)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == cls_name:
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == attr_name:
                        return True
        return False

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == symbol:
                return True
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == symbol:
                    return True
    return False


def _generic_has_symbol(file_path: Path, symbol: str) -> bool:
    """Verifica via regex se um arquivo Rust/Bash/PowerShell/C# define o símbolo."""
    content = file_path.read_text(encoding="utf-8", errors="ignore")
    esc = re.escape(symbol)
    suffix = file_path.suffix.lower()

    if suffix == ".rs":
        pattern = rf"\b(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:fn|struct|enum|trait|type|const|static|mod)\s+{esc}\b"
        return re.search(pattern, content) is not None
    if suffix == ".sh":
        pattern = rf"(?:^\s*function\s+{esc}\b|^\s*{esc}\s*\(\s*\))"
        return re.search(pattern, content, re.MULTILINE) is not None
    if suffix == ".ps1":
        pattern = rf"^\s*(?:function|filter|class)\s+{esc}\b"
        return re.search(pattern, content, re.MULTILINE | re.IGNORECASE) is not None
    if suffix == ".cs":
        pattern = rf"\b(?:class|struct|interface|enum|record|void|Task|string|bool|int|var|[A-Za-z0-9_<>\[\]?]+)\s+{esc}\b"
        return re.search(pattern, content) is not None

    return re.search(rf"\b{esc}\b", content) is not None


class TestDocsAsCode(unittest.TestCase):
    """Barreira automática de governança e integridade de documentação."""

    def test_01_no_orphan_docs(self):
        """Nenhum arquivo em Docs/ pode ficar órfão (deve estar indexado em Docs/README.md e README.md)."""
        self.assertTrue(DOCS_README_PATH.is_file(), "Docs/README.md não encontrado.")
        self.assertTrue(README_PATH.is_file(), "README.md não encontrado.")

        docs_readme = DOCS_README_PATH.read_text(encoding="utf-8")
        root_readme = README_PATH.read_text(encoding="utf-8")

        doc_files = sorted(
            p for p in DOCS_DIR.rglob("*.md")
            if p != DOCS_README_PATH and not p.name.endswith(".pt-BR.md")
        )
        self.assertGreaterEqual(len(doc_files), 5, "Deveriam existir pelo menos 5 guias em Docs/.")

        for doc in doc_files:
            rel_from_docs = doc.relative_to(DOCS_DIR).as_posix()
            rel_from_root = doc.relative_to(ROOT_DIR).as_posix()
            with self.subTest(doc=rel_from_root):
                self.assertIn(
                    rel_from_docs,
                    docs_readme,
                    f"Documento órfão: '{rel_from_docs}' não está indexado em Docs/README.md.",
                )
                self.assertIn(
                    rel_from_root,
                    root_readme,
                    f"Documento órfão: '{rel_from_root}' não está indexado em README.md.",
                )

    def test_02_all_docs_have_valid_h1(self):
        """Todos os arquivos .md em Docs/ devem possuir um título '# H1' válido."""
        for doc in sorted(DOCS_DIR.rglob("*.md")):
            rel = doc.relative_to(ROOT_DIR).as_posix()
            with self.subTest(doc=rel):
                cleaned = _strip_fenced_code_blocks(doc.read_text(encoding="utf-8"))
                has_h1 = re.search(r"^#\s+\S+", cleaned, re.MULTILINE) is not None
                self.assertTrue(has_h1, f"Arquivo '{rel}' não possui um título '# H1' válido.")

    def test_03_no_broken_relative_markdown_links(self):
        """Nenhum link Markdown relativo em README.md, AGENTS.md ou Docs/**/*.md pode estar quebrado."""
        link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
        ignored_prefixes = ("http://", "https://", "mailto:", "#", "file://")

        for md_file in _iter_markdown_files():
            rel_md = md_file.relative_to(ROOT_DIR).as_posix()
            cleaned = _strip_inline_code(_strip_fenced_code_blocks(md_file.read_text(encoding="utf-8")))
            for raw_target in link_re.findall(cleaned):
                target = raw_target.strip().split()[0].strip("<>")
                if not target or target.startswith(ignored_prefixes):
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part:
                    continue
                resolved = (md_file.parent / path_part).resolve()
                with self.subTest(source=rel_md, link=target):
                    self.assertTrue(
                        resolved.exists(),
                        f"Link relativo quebrado em '{rel_md}': '{target}' -> '{resolved}' não existe.",
                    )

    def test_04_all_test_files_documented(self):
        """Todos os arquivos de teste em scripts/tests/{unit,integration}/ devem estar listados no guia de testes e AGENTS.md."""
        self.assertTrue(TEST_GUIDE_PATH.is_file(), "Docs/testes/suite_de_testes_automatizados.md não encontrado.")
        guide_txt = TEST_GUIDE_PATH.read_text(encoding="utf-8")
        agents_txt = AGENTS_PATH.read_text(encoding="utf-8")

        test_files = []
        for sub in ("unit", "integration"):
            test_files.extend(sorted((TESTS_DIR / sub).glob("test_*.py")))

        self.assertGreaterEqual(len(test_files), 8)
        for tf in test_files:
            name = tf.name
            with self.subTest(test_file=name):
                self.assertIn(
                    name,
                    guide_txt,
                    f"Arquivo de teste '{name}' não está documentado em Docs/testes/suite_de_testes_automatizados.md.",
                )
                self.assertIn(
                    name,
                    agents_txt,
                    f"Arquivo de teste '{name}' não está documentado em AGENTS.md.",
                )

    def test_05_all_core_scripts_and_modules_documented(self):
        """Módulos principais em scripts/lib/, scripts/python/ e sincronizadores devem estar documentados."""
        combined_docs = (
            README_PATH.read_text(encoding="utf-8")
            + "\n"
            + AGENTS_PATH.read_text(encoding="utf-8")
        )

        core_files = [
            ROOT_DIR / "sync.sh",
            ROOT_DIR / "sync.ps1",
            SCRIPTS_DIR / "kando" / "sync_kando_windows.py",
        ]
        core_files.extend(sorted((SCRIPTS_DIR / "lib").glob("*.py")))
        core_files.extend(sorted((SCRIPTS_DIR / "python").glob("*.py")))

        for cf in core_files:
            if cf.name == "__init__.py":
                continue
            with self.subTest(module=cf.relative_to(ROOT_DIR).as_posix()):
                self.assertIn(
                    cf.name,
                    combined_docs,
                    f"Módulo/script '{cf.name}' não está documentado em README.md nem em AGENTS.md.",
                )

    def test_06_env_vars_documented_in_env_example(self):
        """Toda variável STI_* lida no código ou formulários deve estar documentada em .env.example."""
        self.assertTrue(ENV_EXAMPLE_PATH.is_file(), ".env.example não encontrado.")
        env_text = ENV_EXAMPLE_PATH.read_text(encoding="utf-8")
        documented_vars = set(re.findall(r"^\s*([A-Z][A-Z0-9_]*)\s*=", env_text, re.MULTILINE))

        used_vars = set()
        # 1. Placeholders ${STI_...} em forms/*.yml e scripts/textos/**/*.html
        for pattern_dir, ext in ((FORMS_DIR, "*.yml"), (SCRIPTS_DIR / "textos", "*.html")):
            for path in pattern_dir.rglob(ext):
                content = path.read_text(encoding="utf-8", errors="ignore")
                used_vars.update(re.findall(r"\$\{(STI_[A-Z0-9_]+)\}", content))

        # 2. Chamadas get_env("STI_...") / get_env_list("STI_...") em scripts/ (exceto tests/)
        for path in SCRIPTS_DIR.rglob("*.py"):
            if "tests" in path.parts:
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            used_vars.update(re.findall(r'get_env(?:_list)?\(\s*["\'](STI_[A-Z0-9_]+)["\']', content))

        missing = sorted(v for v in used_vars if v not in documented_vars and v not in ENV_ALLOWLIST)
        self.assertEqual(
            missing,
            [],
            f"Variáveis de ambiente usadas no código/formulários mas ausentes em .env.example: {missing}",
        )

    def test_07_doc_ref_comments_point_to_existing_symbols(self):
        """Referências <!-- doc-ref: caminho/arquivo::simbolo --> devem apontar para arquivo e símbolo reais."""
        doc_ref_re = re.compile(r"<!--\s*doc-ref:\s*([^:\s]+)::([^\s>]+)\s*-->")
        total_refs = 0

        for md_file in _iter_markdown_files():
            rel_md = md_file.relative_to(ROOT_DIR).as_posix()
            cleaned = _strip_inline_code(_strip_fenced_code_blocks(md_file.read_text(encoding="utf-8")))
            for rel_target, symbol in doc_ref_re.findall(cleaned):
                total_refs += 1
                target_path = (ROOT_DIR / rel_target).resolve()
                with self.subTest(source=rel_md, ref=f"{rel_target}::{symbol}"):
                    self.assertTrue(
                        target_path.is_file(),
                        f"doc-ref em '{rel_md}' aponta para arquivo inexistente: '{rel_target}'.",
                    )
                    if target_path.suffix.lower() == ".py":
                        found = _python_has_symbol(target_path, symbol)
                    else:
                        found = _generic_has_symbol(target_path, symbol)
                    self.assertTrue(
                        found,
                        f"doc-ref em '{rel_md}' aponta para símbolo inexistente '{symbol}' em '{rel_target}'.",
                    )

        self.assertGreaterEqual(
            total_refs,
            5,
            "Esperava-se pelo menos 5 anotações <!-- doc-ref: ... --> ativas nos guias de Docs/.",
        )

    def test_08_orchestrator_cli_flags_documented_in_readme(self):
        """Flags CLI de sync.sh (--flag) e sync.ps1 (-Switch) devem estar documentadas no README.md."""
        readme_txt = README_PATH.read_text(encoding="utf-8")

        # sync.sh flags (--...)
        sync_sh = (ROOT_DIR / "sync.sh").read_text(encoding="utf-8")
        sh_flags = set(re.findall(r'"(--[a-z][a-z0-9-]*)"', sync_sh))
        for flag in sorted(sh_flags):
            with self.subTest(orchestrator="sync.sh", flag=flag):
                self.assertIn(
                    flag,
                    readme_txt,
                    f"Flag '{flag}' de sync.sh não está documentada em README.md.",
                )

        # sync.ps1 switch parameters (-Build, -SkipKando, etc.)
        sync_ps1 = (ROOT_DIR / "sync.ps1").read_text(encoding="utf-8")
        param_block = re.search(r"param\s*\((.*?)\)", sync_ps1, re.DOTALL | re.IGNORECASE)
        if param_block:
            ps_switches = re.findall(r"\[switch\]\s*\$([A-Za-z0-9_]+)", param_block.group(1), re.IGNORECASE)
            for sw in sorted(ps_switches):
                flag = f"-{sw}"
                with self.subTest(orchestrator="sync.ps1", flag=flag):
                    self.assertIn(
                        flag,
                        readme_txt,
                        f"Flag '{flag}' de sync.ps1 não está documentada em README.md.",
                    )

    def test_09_bilingual_docs_parity(self):
        """Todo arquivo .md em inglês (README.md e Docs/**/*.md) deve ter seu par .pt-BR.md (e vice-versa)."""
        readme_pt = ROOT_DIR / "README.pt-BR.md"
        self.assertTrue(README_PATH.is_file(), "README.md não encontrado.")
        self.assertTrue(readme_pt.is_file(), "README.pt-BR.md não encontrado.")

        all_docs = sorted(p for p in DOCS_DIR.rglob("*") if p.is_file() and p.suffix.lower() == ".md")
        en_docs = {p for p in all_docs if not p.name.lower().endswith(".pt-br.md")}
        pt_docs = {p for p in all_docs if p.name.lower().endswith(".pt-br.md")}

        for en_doc in sorted(en_docs):
            expected_pt = en_doc.with_name(f"{en_doc.stem}.pt-BR.md")
            with self.subTest(en=en_doc.relative_to(ROOT_DIR).as_posix()):
                self.assertIn(
                    expected_pt,
                    pt_docs,
                    f"Tradução ausente: '{expected_pt.relative_to(ROOT_DIR).as_posix()}' para '{en_doc.relative_to(ROOT_DIR).as_posix()}'.",
                )

        for pt_doc in sorted(pt_docs):
            base_name = pt_doc.name[: -len(".pt-BR.md")] + ".md"
            expected_en = pt_doc.with_name(base_name)
            with self.subTest(pt=pt_doc.relative_to(ROOT_DIR).as_posix()):
                self.assertIn(
                    expected_en,
                    en_docs,
                    f"Original em inglês ausente: '{expected_en.relative_to(ROOT_DIR).as_posix()}' para '{pt_doc.relative_to(ROOT_DIR).as_posix()}'.",
                )


if __name__ == "__main__":
    unittest.main()
