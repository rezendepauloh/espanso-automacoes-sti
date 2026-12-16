🌐 **Language / Idioma:** **English** | [Português (PT-BR)](plano_migracao_gui_nativa.pt-BR.md)

# 🚀 Migration Plan: Native GUI (`libcosmic` on Linux & C# on Windows)

> **Incremental roadmap to replace `form_runner.py` (GTK3/Zenity) with a native Rust + `libcosmic` interface on Pop!_OS/COSMIC, replace `EDF.exe` with a native C# GUI on Windows, unify Kando calls, and eliminate hardcoded sensitive data via `.env`.**

---

## 🎯 1. Objective and Strategy (Smooth Migration)

Business logic, HTML formatting, date calculations, templates, and the spaCy NLP engine in `scripts/python/` and `scripts/lib/` **will be preserved**. The refactoring focuses solely on replacing the graphical interface and dispatch layer:

| Platform | Current Engine (Legacy) | New Native Engine | Directory |
| :--- | :--- | :--- | :--- |
| **Linux (Pop!_OS / COSMIC)** | [`scripts/lib/form_runner.py`](../../scripts/lib/form_runner.py) (GTK3 / Zenity) | Native app in **Rust + `libcosmic`** | [`gui/cosmic/`](../../gui/cosmic/README.md) |
| **Windows 10/11** | `EDF.exe` + PowerShell `SendKeys()` | Native app in **C# (.NET 8 + WPF-UI Fluent Mica)** | [`gui/windows/`](../../gui/windows/README.md) |

---

## 🔍 2. Current State Diagnosis (Why Migrate?)

Issues identified in the current codebase audit:

1. **Limitations of `form_runner.py`:**
   - Only renders `ComboBoxText` (all `enum`s), `TextView` (`type: array`), and plain `Entry`.
   - Ignores settings already present in `forms/*.yml`:
     - `options.format: radio` (`devolucao_chamado.yml`, `transporte_urbano.yml`)
     - `options.multi: true` / `rows` / `placeholder` (`celular.yml`, `transporte_viagem.yml`)
     - `format: date` (`transporte_urbano.yml`, `transporte_viagem.yml`, `diaria_viagem.yml`)
     - `type: integer` (`analisador.yml`)
     - `HorizontalLayout` and `required` field validation
   - **Nested rules bug in `ola.yml`:** `parse_uischema_rules` overwrites the parent container rule (`tipo == "📦 Material"`) with the child control rule (`tipo_material == "permanente"`) on the `patrimonio` field.
   - **`hora_hoje` bug on Linux:** in `scripts/lib/utils.py` (`run_edf_form`), the return to `run_gui_form` happens before the block that rounds the suggested time (+30 min) for `transporte_urbano`.
2. **Fragmented Kando flow outside the repository:**
   - `scripts/kando/calls/chamar_gatilho.sh` delegates to `~/.local/bin/chamar_espanso_acao` (outside Git), mixing Bash + inline Python + `kando-cosmic-helper` + `copyq` + `wl-copy` + `evdev`.
3. **Hardcoded sensitive and personal data in the repository:**
   - Full names of staff and contractors in `forms/transporte_viagem.yml`, `forms/diaria_viagem.yml`, and `forms/transporte_urbano.yml`.
   - Hardcoded extensions/locations/routes in templates and Python scripts (`transporte_urbano.py`, `transporte_viagem.py`, `diaria_viagem.py`).
   - Hardcoded Windows usernames in `scripts/python/master_fix_kando.py` and personal links in `scripts/kando/README.md`.
   - Direct argument interpolation in PowerShell strings in `scripts/powershell/run_admin_script.ps1`.

---

## 🧩 3. Control Mapping (`forms/*.yml` → `libcosmic`)

| Desired "HTML" Type | YAML Declaration (`schema` / `uischema`) | `libcosmic` Widget |
| :--- | :--- | :--- |
| `<input text>` | `type: string` / `type: integer` | `widget::text_input` (with `placeholder`, numeric filter, and `required` validation) |
| `<textarea>` | `options.multi: true` | `widget::text_editor` |
| `<select>` | `enum: [...]` | `widget::dropdown` |
| `<input radio>` | `enum: [...]` + `options.format: radio` | `widget::radio` |
| `<input checkbox>` | `type: boolean` or selectable `type: array` | `widget::checkbox` (and interactive checklist with add/remove item buttons for `array`) |
| `<input date>` | `type: string` + `format: date` | `DD/MM/YYYY` date field with quick shortcuts (`Today`, `Tomorrow`) converting to `YYYY-MM-DD` |
| Layout & Conditions | `HorizontalLayout`, `VerticalLayout`, `rule` (`SHOW`/`HIDE`) | `widget::row` / `widget::column` with composite evaluation (parent + child) |

---

## 🔐 4. Security Architecture and Using `.env` with `.yml`

> **Does using `.env` with `.yml` files work?**  
> **Yes**, as long as interpolation is performed by the **form loader** (the Rust binary on Linux, the C# app on Windows, and `utils.py` during transition), because raw YAML parsers (`yaml.safe_load` / `serde_yaml`) do not expand environment variables on their own.

### How the `.env` + `.yml` pattern works:
1. The `.env` file lives at the project root (protected by `.gitignore`) and [`.env.example`](../../.env.example) is versioned with safe mock data.
2. In `forms/*.yml`, sensitive values or people lists are replaced by `${VAR}` references (valid YAML strings, maintaining 100% compatibility with syntax and schema tests in `scripts/tests/`):
   - **Simple strings:** `ramal: "${STI_RAMAL}"`
   - **Lists (`type: array`):** stored in `.env` separated by `|` (e.g., `STI_PASSAGEIROS_VIAGEM="Example Person 1|Example Person 2"`) and expanded by the runner into an options array when building the form.
3. Python scripts (`transporte_urbano.py`, `transporte_viagem.py`, `diaria_viagem.py`) also read extensions and defaults from `.env` instead of hardcoding them.
4. **Strict rule for the new GUI:**
   - Never write user-entered values to log files.
   - Validate identifiers (`computer_name`, IPs, usernames) in the UI before passing them to administrative scripts (`run_admin_script.ps1`).

---

## 🔗 5. Unified Integration (Espanso + Kando)

- **Via Espanso (`:ola`, `:viagem`, `:cel`, etc.):**
  `match/*.yml` → Python script (`scripts/python/*.py`) → `utils.run_edf_form()` → invokes native binary in `gui/cosmic/` → user fills form → stdout returned to Python → HTML text pasted by Espanso.
- **Via Kando (Radial Menu):**
  Kando calls the repository-versioned wrapper (or the Rust binary directly with an action flag, e.g., `--action ola --paste`), which captures the focused window via `kando-cosmic-helper focused`, opens the same native GUI, runs the Python generator, writes `text/html` and `text/plain` to the Wayland/CopyQ clipboard, restores focus, and injects `Ctrl+V`.

---

## ✅ 6. Progressive Migration Checklist

Check off each item (`[x]`) only after implementing and validating with `python3 tests/run_all.py` and real desktop testing.

### Phase 0 — Foundation, Directories, and Security (`.env`)
- [x] Document full plan and checklist in `Docs/arquitetura/plano_migracao_gui_nativa.md`
- [x] Create `gui/cosmic/` (Linux Rust) and `gui/windows/` (Windows C#) directories
- [x] Create `.env.example` at the root with safe mocks (no real data)
- [x] Create local `.env` (untracked) with real machine/team data
- [x] Implement `.env` reader + `${VAR}` interpolation in `scripts/lib/utils.py`
- [x] Migrate hardcoded data from `forms/*.yml` (`passageiros`, `local`, `destino`, etc.) and `scripts/python/*.py` (extensions, URLs, contacts) to `.env` variables
- [x] Sanitize personal references in `scripts/python/master_fix_kando.py`, `Docs/`, and `README.md`
- [x] Protect `scripts/powershell/run_admin_script.ps1` against argument injection

### Phase 1 — Base Structure of Rust + `libcosmic` App (`gui/cosmic/`)
- [x] Initialize Cargo crate in `gui/cosmic/` (reusing `workstation-hub` patterns)
- [x] Implement `forms/*.yml` parser (`schema`, `uischema`, `data`, `SHOW`/`HIDE` rules) + `.env` interpolator
- [x] Implement compatible `stdout` output (`JSON` and/or `===FIELD:...===` + `===END===`) and exit code `0` (confirm) / non-zero (cancel)
- [ ] Evaluate cold start time on COSMIC Wayland (centered floating window, automatic initial focus, `Esc` to cancel)

### Phase 2 — Full Widget and Rule Parity
- [x] `<input text>` (`widget::text_input`) with `placeholder`, `type: integer`, and `required` validation
- [x] `<textarea>` (`widget::text_editor`) for `options.multi: true`
- [x] `<select>` (`widget::dropdown`) for `enum`
- [x] `<input radio>` (`widget::radio`) for `options.format: radio`
- [x] `<input checkbox>` / `type: array` lists with checkbox selection + dynamic item add/remove
- [x] `<input date>` (`format: date`) with quick shortcuts (`Today` / `Tomorrow`) and `DD/MM/YYYY` ↔ `YYYY-MM-DD` conversion
- [x] `SHOW`/`HIDE` visibility engine respecting parent + child hierarchy (fixing the `patrimonio` case in `ola.yml`)
- [x] Support for `HorizontalLayout` (`widget::row`) and `VerticalLayout` (`widget::column`)
- [x] Dynamic `hora_hoje` calculation (+30 min rounded) working on Linux for `transporte_urbano`

### Phase 3 — Unified Integration with Espanso and Kando
- [x] Integrate `scripts/lib/utils.py` (`run_edf_form`) with the compiled `gui/cosmic/` binary (keeping safety fallback during tests)
- [x] Bring `~/.local/bin/chamar_espanso_acao` logic into the repository (calling native binary + `kando-cosmic-helper` + Wayland/CopyQ clipboard)
- [x] Update Kando shortcuts and `scripts/kando/calls/chamar_gatilho.sh` for the new flow

### Phase 4 — Form-by-Form Validation (Linux)
- [x] `:ola` (`forms/ola.yml` — `dropdown` + `HorizontalLayout` + nested `📦 Material` / `permanente` rules)
- [x] `:devolu` (`forms/devolucao_chamado.yml` — `radio`)
- [x] `:cel` (`forms/celular.yml` — `dropdown` + `textarea` + critical `SHOW` rule)
- [x] `:transporte` (`forms/transporte_urbano.yml` — `radio` + `date` + `hora_hoje` + `local`/`demandas`/`passageiros` arrays)
- [x] `:transdevo` (`forms/transporte_material.yml` — editable array)
- [ ] `:viagem` (`forms/transporte_viagem.yml` — `date` + `textarea` + arrays)
- [x] `:diaria` (`forms/diaria_viagem.yml` — `date` + arrays)
- [ ] `:analisar`, `:limpar`, `:deluser` (`analisador.yml`, `manutencao.yml`, `remove_profiles.yml` — *Windows-network-only PowerShell scripts*)

### Phase 5 — Final Cleanup and Windows Parity (`gui/windows/`)
- [ ] Remove `scripts/lib/form_runner.py` once all forms are 100% validated on COSMIC
- [ ] Update `scripts/tests/` with tests for the Rust binary (`cargo test`)
- [x] Implement native interface in **C# (.NET 8 + WPF-UI Fluent Mica)** in `gui/windows/` (`sti-forms.exe`) replacing `EDF.exe` and Kando `SendKeys()`
- [x] Create `sync.ps1` and `scripts/kando/sync_kando_windows.py` for build, backup, and automatic Kando 3.0 sync on Windows
- [x] Create xUnit test suite in `gui/windows/StiForms.Tests/` and Python integration tests in `scripts/tests/unit/test_windows_gui_and_sync.py`
