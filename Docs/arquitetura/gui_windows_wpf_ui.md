🌐 **Language / Idioma:** **English** | [Português (PT-BR)](gui_windows_wpf_ui.pt-BR.md)

# 🪟 Windows Native GUI Architecture (`gui/windows/`)

> **Fluent Mica interface in .NET 8 + C# 12 + WPF-UI 4.3.0, replacing `EDF.exe` and eliminating PowerShell `SendKeys()` in Kando.**

---

<!-- doc-ref: scripts/lib/utils.py::_find_windows_forms_binary -->
<!-- doc-ref: scripts/kando/sync_kando_windows.py::sync_kando_files -->

## 🎯 1. Motivation

Before the migration:
- Espanso forms relied on the external `EDF.exe` binary (heavy and without direct code control).
- **Kando** radial menu shortcuts triggered `pwsh.exe` → `System.Windows.Forms.SendKeys('^% ')` → `Sleep 200ms` → Espanso search bar → Python → `EDF.exe`.

With [`sti-forms.exe`](../../gui/windows/README.md):
- **Instant native startup** with **Fluent Mica** styling (aligned with `AmbientesHub`).
- **Same contract** as the Linux Rust version ([`gui/cosmic/`](../../gui/cosmic/README.md)): reads `forms/*.yml`, interpolates `.env`, and emits `===FIELD:...===` / `--json`.
- **Direct execution from Kando (`--action`)** with `CF_HTML` + plain text clipboard and pasting via Win32 `SendInput`.

---

## 🧩 2. Dual Flow (`Espanso` vs `Kando`)

### Flow A — Via Espanso (`:ola`, `:transporte`, etc.)
1. Espanso triggers `python "%CONFIG%/scripts/python/dispatcher.py"`.
2. [`scripts/lib/utils.py`](../../scripts/lib/utils.py) (`run_edf_form`) detects `sti-forms.exe` on Windows (`_find_windows_forms_binary`) and runs it with `--form-config`.
3. `MainWindow` renders the form with nested `SHOW`/`HIDE` rules, validation, and shortcuts (`Esc` cancels, `Enter` submits).
4. `sti-forms.exe` prints `===FIELD:...=== ... ===END===` in UTF-8 to `stdout` and Python returns the HTML for Espanso to paste.

### Flow B — Via Kando (`sti-forms.exe --action <action> --paste`)
1. [`Win32Helper`](../../gui/windows/StiForms/Services/Win32Helper.cs) immediately captures the `HWND` of the focused window (`GetForegroundWindow()`).
2. [`ActionRunner`](../../gui/windows/StiForms/Services/ActionRunner.cs) executes the target Python script (or native C# [`PdfCleaner`](../../gui/windows/StiForms/Services/PdfCleaner.cs) for `limpa_pdf`).
3. [`ClipboardService`](../../gui/windows/StiForms/Services/ClipboardService.cs) simultaneously writes **CF_HTML** (with exact UTF-8 byte offsets to support accents and emojis in Teams/Outlook) and **UnicodeText**.
4. `Win32Helper` restores focus to the original `HWND` (`SetForegroundWindow` + `AttachThreadInput`) and sends `Ctrl+V` via Win32 `SendInput`.

---

## 🔐 3. Security and Validations

- Personal variables and lists (`|`) are isolated in `.env` (with `.env.example` fallback for tests).
- Administrative forms (`analisador`, `manutencao`, `remove_profiles`) validate `computer_name`, `output_folder`, and `users_to_purge` against shell metacharacters before execution.
- Administrative actions (`--action analisador`, `manutencao`, `removeruser`) trigger `executar_admin.py` without overwriting the clipboard or pasting text into the active editor.
