🌐 **Language / Idioma:** **English** | [Português (PT-BR)](formularios_dinamicos_e_runner.pt-BR.md)

# 🏛️ Dynamic Forms Engine (Native Linux & Windows GUI)

> **Cross-platform dialog rendering engineering with a unified contract over `forms/*.yml`.**

---

<!-- doc-ref: scripts/lib/utils.py::run_edf_form -->
<!-- doc-ref: scripts/lib/utils.py::resolve_form_data -->
<!-- doc-ref: scripts/lib/form_runner.py::run_gui_form -->
<!-- doc-ref: gui/cosmic/src/services/env_loader.rs::EnvStore -->

## 🏗️ Strategy by Operating System

The `run_edf_form()` function in [`scripts/lib/utils.py`](../../scripts/lib/utils.py) automatically selects the fastest available native renderer:

### 1. Windows 10/11 (`sti-forms.exe` → fallback `EDF.exe`)
1. **Priority 1 (`gui/windows/`):** [`sti-forms.exe`](gui_windows_wpf_ui.md) built in **C# (.NET 8) + WPF-UI 4.3.0 (Fluent Mica)**.
   - Located via `STI_FORMS_BIN`, `%LOCALAPPDATA%\Programs\StiForms\sti-forms.exe`, `gui/windows/bin/sti-forms.exe`, or `PATH`.
   - Reads `forms/*.yml` + `.env` directly and outputs `===FIELD:<field>=== ... ===END===` in UTF-8 to `stdout`.
2. **Legacy Fallback:** If `sti-forms.exe` has not been built yet (`sync.ps1 -Build`), it falls back to `C:\Program Files\Espanso Dynamic Forms\EDF.exe` (with a `.temp_*.yml` file resolved by Python).

### 2. Linux / Pop!_OS COSMIC (`sti-forms` → fallback `form_runner.py`)
1. **Priority 1 (`gui/cosmic/`):** `sti-forms` built in **Rust + `libcosmic`** (native Wayland).
   - Located at `gui/cosmic/target/release/sti-forms`, `~/.local/bin/sti-forms`, or `PATH`.
2. **Fallback:** [`scripts/lib/form_runner.py`](../../scripts/lib/form_runner.py) (GTK3 / PyGObject with Zenity fallback).

---

## 📋 Unified Input and Output Contract

- **Input:** `--form-config <path.yml>` or `--form <name>`
- **Output (`stdout`):**
  ```text
  ===FIELD:name===
  Entered value
  ===END===
  ```
- **JSON Mode (`--json`):** JSON object ordered by schema keys.
- **Inspection (`--dump-resolved`):** prints defaults and interpolated `.env` variables without opening a window.
- **Exit codes:** `0` when submitted (`Fill`), non-zero when canceled (`Esc` or window closed).
