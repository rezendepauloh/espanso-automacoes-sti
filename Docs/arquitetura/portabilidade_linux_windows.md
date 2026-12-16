🌐 **Language / Idioma:** **English** | [Português (PT-BR)](portabilidade_linux_windows.pt-BR.md)

# 🏛️ Cross-Platform Portability Architecture (Linux & Windows)

> **Compatibility guidelines for the Espanso ecosystem between Windows 10/11 (STI / MPMS) and Linux (Pop!_OS COSMIC Wayland / X11).**

---

<!-- doc-ref: scripts/lib/utils.py::setup_utf8 -->
<!-- doc-ref: scripts/lib/utils.py::read_template -->

## 🎯 1. Cross-Platform Design Philosophy

The project is designed for seamless synchronization via Git between workstations of different natures:
1. **Windows 10/11**: Used on the physical MPMS network. Operates with support executable binaries (e.g., `sti-forms.exe` / `EDF.exe`), PowerShell, and the Windows Registry.
2. **Pop!_OS 22.04 / 24.04 (Linux)**: Used in personal/remote environments. Operates with Wayland/X11 (`EVDEV` backend), native Rust/Python utilities (`sti-forms` / `form_runner.py`), and `bash`.

---

## ⚠️ 2. Critical Note: `%CONFIG%` Variable on Linux and Windows

> [!WARNING]
> **ESPANSO BEHAVIOR WHEN EXPANDING PATH VARIABLES IN `params.args`**  
> In Espanso (v2.x), inside `type: script` blocks in `match/*.yml`, there is a crucial difference in how path variables are interpreted depending on the syntax used.

### The Problem Found:
- If we use `$CONFIG/scripts/...`, on **Linux** Espanso or the shell may expand `$CONFIG`, but on **Windows** Espanso does not substitute `$CONFIG` inside the `params.args` array. It passes the literal string `"$CONFIG/scripts/..."`, causing Python to fail to open a non-existent file:
  ```text
  python: can't open file 'C:\Users\...\AppData\Local\Programs\Espanso\$CONFIG\scripts\python\dispatcher.py': [Errno 2] No such file or directory
  ```
- For this reason, all `match/*.yml` files were standardized to use the official Espanso syntax:
  ```yaml
  vars:
    - name: resposta
      type: script
      params:
        args:
          - python
          - "%CONFIG%/scripts/python/dispatcher.py"
  ```

### 🔍 What to check when testing on Pop!_OS:
1. **`%CONFIG%` support on Linux**: Espanso's Rust core internally replaces `%CONFIG%` with the config path (`~/.config/espanso`).
2. **If `%CONFIG%` fails to expand on Pop!_OS**:
   - Check the Espanso log on Linux:
     ```bash
     espanso log
     ```
   - If Espanso on Linux treats `%CONFIG%` literally in your specific build, see the issue log in [`Docs/issues/compatibilidade_config_espanso.md`](../issues/compatibilidade_config_espanso.md) to apply the relative dispatcher or `ESPANSO_CONFIG_DIR` environment variable fallback.

---

## 📐 3. Code Rules for Path Separators

To ensure the code works on both operating systems without exceptions:

1. **PowerShell**:
   - Always use forward slashes `/` for includes and dot-sourcing:
     ```powershell
     # CORRECT:
     . "$PSScriptRoot/../lib/utils.ps1"
     
     # WRONG:
     . "$PSScriptRoot\..\lib\utils.ps1"
     ```
2. **Python**:
   - Always manipulate file paths using `pathlib.Path`:
     ```python
     from pathlib import Path
     base_dir = Path(__file__).resolve().parent.parent
     ```
3. **Python Subprocess Invocation**:
   - Never use `subprocess.run(["python", ...])`. Always use `sys.executable` so the same interpreter from the running environment is reused.
