🌐 **Language / Idioma:** **English** | [Português (PT-BR)](README.pt-BR.md)

# 🛸 Espanso, Kando & CopyQ — STI Automations (MPMS)

> **Cross-platform productivity suite, native dynamic forms, and IT ticket automation for Windows 10/11 (`.NET 8 + WPF-UI Fluent Mica`) and Linux Pop!_OS COSMIC (`Rust + libcosmic`).**

---

## 🎯 Overview

**Espanso STI Automations** accelerates technical support at the Information Technology Secretariat (MPMS) with contextual text expansions, native dynamic forms, an NLP-powered linguistic corrector, and direct integration with the **Kando** radial menu and **CopyQ**.

### Architectural Pillars

1. **Native Graphical Interfaces (Zero Electron, Zero `SendKeys()`):**
   - **Windows 10/11 (`gui/windows/`):** [`sti-forms.exe`](gui/windows/README.md) in **C# 12 (.NET 8) + WPF-UI 4.3 (Fluent Mica)** + **YamlDotNet**, with native `CF_HTML` clipboard support, `HWND` focus restoration, and pasting via Win32 `SendInput`.
   - **Linux Pop!_OS / COSMIC (`gui/cosmic/`):** [`sti-forms`](gui/cosmic/README.md) in **Rust + `libcosmic`** (native Wayland), with fallback to [`form_runner.py`](scripts/lib/form_runner.py).
2. **Single Forms Contract & Security (`.env` + `forms/*.yml`):**
   - Both GUIs read the same YAML schemas (`schema`, `uischema`, `data`, `SHOW`/`HIDE` rules) and interpolate sensitive variables (extensions, teams, destinations, URLs) from the local `.env` file (see [`.env.example`](.env.example)).
3. **NLP Engine & Text Cleanup:**
   - Contextual spell-checking with [spaCy](https://spacy.io/) (`pt_core_news_sm`) and over 340 institutional acronyms in [`scripts/lib/dicionario.json`](scripts/lib/dicionario.json).
   - Smart PDF line-break cleaner (`limpa_pdf` native in C# via `--action` and in PowerShell).
4. **1-Command Sync & Test Suite:**
   - [`sync.sh`](sync.sh) on Linux and [`sync.ps1`](sync.ps1) on Windows build the native GUI, link Espanso, automatically back up/update **Kando**, and restart services.

---

## ⚡ Available Triggers and Actions

| Espanso Trigger | Kando Action (`--action`) | Description |
| :--- | :--- | :--- |
| `:ola` | `ola` | Master STI initial support form (BIOS, Slowness, Telephony, Material, Photos, Domain) |
| `:devolu` | `devolucao_chamado` | Standardized technical ticket/material return notification |
| `:cel` | `celular` | Standardized mobile telephony support responses |
| `:transporte` | `transporte_urbano` | Urban transport request with automatic time suggestion (`+30 min`) |
| `:transdevo` | `transporte_material` | Material return/movement dispatch to DMP |
| `:viagem` | `transporte_viagem` | Intercity transport request with date and district calculation |
| `:diaria` | `diaria_viagem` | Travel allowance request for outsourced team |
| `;arrumar` | `ia_arrumar` | Clipboard spell/context corrector via spaCy + STI dictionary |
| `;maiuscula` / `;minuscula` | `maiuscula` / `minuscula` | Quick clipboard case conversion |
| *(Kando / PS)* | `limpa_pdf` | Reconstructs paragraphs copied from legal PDFs |
| `:analisar` / `:limpar` / `:deluser` | `analisador` / `manutencao` / `removeruser` | Asynchronous dispatch of administrative PowerShell routines (Windows) |

---

## 📁 Repository Structure

```text
.
├── config/                         # Global and OS-specific Espanso configs
│   ├── default.yml                 # Global shortcuts (LEFT_ALT, CTRL+ALT+SPACE, clipboard_threshold: 0)
│   ├── linux.yml                   # EVDEV backend and us-intl layout (Pop!_OS COSMIC)
│   └── windows.yml                 # Windows 10/11 optimizations
├── Docs/                           # Unified technical documentation hub
├── forms/                          # Shared JSON Schema / UI Schema YAML schemas
├── gui/
│   ├── cosmic/                     # Native Linux GUI (Rust + libcosmic -> sti-forms)
│   └── windows/                    # Native Windows GUI (.NET 8 + WPF-UI Fluent Mica -> sti-forms.exe)
│       ├── StiForms.sln            # .NET 8 Solution (App + xUnit Tests)
│       ├── StiForms/               # WPF-UI Application + Win32 ActionRunner
│       └── StiForms.Tests/         # C# core xUnit unit tests
├── icons/                          # Kando and CopyQ icons
├── match/                          # Espanso triggers (using %CONFIG%/scripts/...)
├── scripts/
│   ├── copyq/                      # CopyQ JavaScript scripts
│   ├── kando/                      # Kando integration (calls/, helpers/, workspaces/, sync_kando_windows.py)
│   ├── lib/                        # Shared core (utils.py, utils.ps1, dicionario.json, form_runner.py)
│   ├── powershell/                 # PowerShell utilities (run_admin_script.ps1, limpa_pdf.ps1, etc.)
│   ├── python/                     # Dispatchers and HTML generators (dispatcher.py, diaria_viagem.py, etc.)
│   ├── tests/                      # Python + PowerShell test suite (run_all.py)
│   └── textos/                     # Modular HTML templates
├── .env.example                    # Local configuration template (no sensitive data)
├── AGENTS.md                       # Mandatory guidelines for AI agents
├── sync.ps1                        # Windows synchronizer (C# Build + .env + Espanso + Kando)
└── sync.sh                         # Linux synchronizer (Rust Build + .env + Espanso + Kando)
```

---

## 🚀 Quick Sync and Installation

### 🪟 Windows 10/11 (PowerShell)
```powershell
# Build sti-forms.exe, install to %LOCALAPPDATA%\Programs\StiForms\,
# create .env (if missing), back up/migrate Kando, and restart Espanso:
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -Build

# Additional options: -SkipKando (skip Kando migration) and -NoRestart (do not restart Espanso)
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -SkipKando -NoRestart
```
> If you need to revert the Kando menu change:
> ```powershell
> pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -RestoreKando
> ```

### 🐧 Linux Pop!_OS / COSMIC (Bash)
```bash
# Build sti-forms (Rust + libcosmic), install to ~/.local/bin/,
# link ~/.config/espanso and Kando, and restart Espanso:
./sync.sh --build
```

---

## 🧪 Automated Test Suite

### Python + PowerShell (Linux and Windows)
```powershell
# Windows:
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/tests/rodar_testes.ps1 -IncludeDotnet
```
```bash
# Linux / macOS:
python3 tests/run_all.py
```

### C# Unit Tests (xUnit — Windows)
```powershell
dotnet test gui/windows/StiForms.sln
```

---

## 📚 Technical Documentation (`Docs/`)

See the complete index in [`Docs/README.md`](Docs/README.md):
- [Windows Native GUI Architecture (`gui/windows/`)](Docs/arquitetura/gui_windows_wpf_ui.md)
- [Dynamic Forms Engine (`sti-forms.exe` / `sti-forms`)](Docs/arquitetura/formularios_dinamicos_e_runner.md)
- [Native GUI Migration Plan](Docs/arquitetura/plano_migracao_gui_nativa.md)
- [Linux & Windows Portability (`%CONFIG%`)](Docs/arquitetura/portabilidade_linux_windows.md)
- [Support & Quick Responses Guide](Docs/guias/atendimento_e_respostas_rapidas.md)
- [Environment Synchronization Guide (`sync.sh` & `sync.ps1`)](Docs/guias/sincronizacao_ambientes.md)
- [Compatibility Log (`%CONFIG%` vs `$CONFIG`)](Docs/issues/compatibilidade_config_espanso.md)
- [HTML Expansion in Plain Text Fields (`html:` vs plain text)](Docs/issues/rich_text_vs_texto_puro_espanso.md)
- [Automated Test Suite & Docs as Code](Docs/testes/suite_de_testes_automatizados.md)
