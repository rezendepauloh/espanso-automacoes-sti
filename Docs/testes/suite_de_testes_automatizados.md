🌐 **Language / Idioma:** **English** | [Português (PT-BR)](suite_de_testes_automatizados.pt-BR.md)

# 🧪 Automated Test Suite

> **Quality standard and continuous testing for syntax validation, forms, cross-platform integration, and native GUIs.**

---

## 🚀 How to Run the Tests

### On Windows (PowerShell):
```powershell
# Full suite (Python + PowerShell + xUnit C# .NET 8):
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/tests/rodar_testes.ps1 -IncludeDotnet

# Python suite only:
python scripts/tests/run_all.py

# C# xUnit suite only (gui/windows):
dotnet test gui/windows/StiForms.sln
```

### On Linux / Pop!_OS (Bash):
```bash
python3 tests/run_all.py
```

---

## 🗂️ Test Suite Structure

<!-- doc-ref: scripts/tests/run_all.py::run_suite -->
<!-- doc-ref: scripts/tests/unit/test_docs_as_code.py::TestDocsAsCode -->

```text
scripts/tests/
├── run_all.py                             # Main ANSI-colored runner with timing
├── rodar_testes.ps1                       # PowerShell wrapper (-IncludeDotnet to run xUnit)
├── test_library.ps1                       # Pure PowerShell function tests (utils.ps1)
│
├── unit/                                  # Unit Tests
│   ├── test_cross_platform.py             # Forward slash /, %CONFIG% paths, and OS validation
│   ├── test_docs_as_code.py               # Automated documentation barrier ("Docs as Code")
│   ├── test_nlp_and_templates.py          # spaCy NLP, JSON dictionary, dates/cities, and HTML templates
│   ├── test_organizar_otrs.py             # Kando automation script (organizar_otrs.py) OTRS ticket organizer
│   ├── test_organizar_provas.py           # Kando automation script (organizar_provas.ps1) PDF organizer
│   ├── test_powershell_lib.py             # Python runner for test_library.ps1 via pwsh
│   ├── test_security_and_env.py           # .env interpolation, sanitization, and no personal data
│   ├── test_syntax.py                     # Python AST, Bash, PowerShell, YAML, and JSON compilation
│   ├── test_versioning.py                 # SemVer (VERSION), Cargo.toml/csproj sync, and bump check
│   └── test_windows_gui_and_sync.py       # Validation of gui/windows, sync.ps1, and sync_kando_windows.py
│
└── integration/                           # Integration Tests
    ├── test_cosmic_forms_e2e.py           # Headless E2E of sti-forms binary and cargo test --offline
    ├── test_forms_and_matches.py          # Schema vs template and script integrity check
    └── test_kando_and_scripts.py          # Kando calls and Espanso config validation

gui/cosmic/tests/                          # Rust Suite (Cargo)
└── form_engine_tests.rs                   # EnvStore, FormLoader, SHOW/HIDE rules, and validation

gui/windows/StiForms.Tests/                # xUnit Suite (.NET 8)
└── StiFormsCoreTests.cs                   # EnvStore, FormLoader, RuleEngine, Validator, CF_HTML, and PdfCleaner
```

---

## 🛡️ Automated Documentation Barrier ("Docs as Code")

The [`test_docs_as_code.py`](../../scripts/tests/unit/test_docs_as_code.py) test acts as a continuous governance barrier and fails immediately if:
1. Any guide in `Docs/` becomes an orphan (not indexed in `Docs/README.md` and `README.md`).
2. Any `.md` file in `Docs/` lacks a valid `# H1` title.
3. Any relative Markdown link in `README.md`, `README.pt-BR.md`, `AGENTS.md`, or `Docs/**/*.md` is broken.
4. Any test file or core module is missing from the documentation.
5. Any `STI_*` configuration variable read in code/forms is missing from `.env.example`.
6. Any `<!-- doc-ref: path/file::symbol -->` annotation points to a non-existent file or symbol (validated via AST in Python and regex in Rust/Bash/PowerShell/C#).
7. Any CLI flag of the synchronizers (`sync.sh` / `sync.ps1`) is missing from `README.md`.
8. Any `.md` file (`README.md` or `Docs/**/*.md`) is missing its `.pt-BR.md` pair (or vice versa).
