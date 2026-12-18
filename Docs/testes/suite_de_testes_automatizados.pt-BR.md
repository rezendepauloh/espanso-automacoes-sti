🌐 **Idioma / Language:** [English](suite_de_testes_automatizados.md) | **Português (PT-BR)**

# 🧪 Suíte de Testes Automatizados

> **Padrão de qualidade e testes contínuos para validação de sintaxe, formulários, integração cross-platform e GUIs nativas.**

---

## 🚀 Como Executar os Testes

### No Windows (PowerShell):
```powershell
# Suíte completa (Python + PowerShell + xUnit C# .NET 8):
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/tests/rodar_testes.ps1 -IncludeDotnet

# Apenas suíte Python:
python scripts/tests/run_all.py

# Apenas suíte C# xUnit (gui/windows):
dotnet test gui/windows/StiForms.sln
```

### No Linux / Pop!_OS (Bash):
```bash
python3 tests/run_all.py
```

---

## 🗂️ Estrutura da Suíte de Testes

<!-- doc-ref: scripts/tests/run_all.py::run_suite -->
<!-- doc-ref: scripts/tests/unit/test_docs_as_code.py::TestDocsAsCode -->

```text
scripts/tests/
├── run_all.py                             # Runner principal ANSI colorido com cronometragem
├── rodar_testes.ps1                       # Wrapper PowerShell (-IncludeDotnet para rodar xUnit)
├── test_library.ps1                       # Testes de funções puras do PowerShell (utils.ps1)
│
├── unit/                                  # Testes Unitários
│   ├── test_cross_platform.py             # Validação de barras /, caminhos %CONFIG% e SO
│   ├── test_docs_as_code.py               # Barreira automática de documentação ("Docs as Code")
│   ├── test_nlp_and_templates.py          # NLP spaCy, dicionário JSON, datas/cidades e templates HTML
│   ├── test_organizar_otrs.py             # Script de automação Kando (organizar_otrs.py) de chamados OTRS
│   ├── test_organizar_provas.py           # Script de automação Kando (organizar_provas.ps1) de PDFs
│   ├── test_powershell_lib.py             # Executor Python para test_library.ps1 via pwsh
│   ├── test_security_and_env.py           # Interpolação .env, sanitização e ausência de dados pessoais
│   ├── test_syntax.py                     # Compilação AST Python, Bash, PowerShell, YAML e JSON
│   ├── test_versioning.py                 # SemVer (VERSION), sincronização Cargo.toml/csproj e bump em mudanças
│   └── test_windows_gui_and_sync.py       # Validação de gui/windows, sync.ps1 e sync_kando_windows.py
│
└── integration/                           # Testes de Integração
    ├── test_cosmic_forms_e2e.py           # E2E headless do binário sti-forms e cargo test --offline
    ├── test_forms_and_matches.py          # Checagem de integridade schema vs template e scripts
    └── test_kando_and_scripts.py          # Validação de chamadas Kando e configs Espanso

gui/cosmic/tests/                          # Suíte Rust (Cargo)
└── form_engine_tests.rs                   # EnvStore, FormLoader, regras SHOW/HIDE e validação

gui/windows/StiForms.Tests/                # Suíte xUnit (.NET 8)
└── StiFormsCoreTests.cs                   # EnvStore, FormLoader, RuleEngine, Validator, CF_HTML e PdfCleaner
```

---

## 🛡️ Barreira Automática de Documentação ("Docs as Code")

O teste [`test_docs_as_code.py`](../../scripts/tests/unit/test_docs_as_code.py) atua como barreira contínua de governança e falha imediatamente caso:
1. Algum guia em `Docs/` fique órfão (não indexado em `Docs/README.md` e `README.md`).
2. Algum arquivo `.md` em `Docs/` não possua um título `# H1` válido.
3. Exista qualquer link Markdown relativo quebrado em `README.md`, `AGENTS.md` ou `Docs/**/*.md`.
4. Algum arquivo de teste ou módulo principal não esteja listado na documentação.
5. Alguma variável de configuração `STI_*` lida no código/formulários não esteja documentada em `.env.example`.
6. Alguma anotação `<!-- doc-ref: caminho/arquivo::simbolo -->` aponte para um arquivo ou símbolo inexistente (validado via AST em Python e regex em Rust/Bash/PowerShell/C#).
7. Alguma flag CLI dos sincronizadores (`sync.sh` / `sync.ps1`) não esteja documentada no `README.md`.
