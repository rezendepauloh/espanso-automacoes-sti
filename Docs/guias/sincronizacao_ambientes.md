🌐 **Language / Idioma:** **English** | [Português (PT-BR)](sincronizacao_ambientes.pt-BR.md)

# 🔄 Environment Synchronization Guide (`sync.sh` & `sync.ps1`)

> **Full provisioning of the Espanso + Kando + native GUIs ecosystem on Windows 10/11 and Linux (Pop!_OS COSMIC).**

---

<!-- doc-ref: scripts/kando/sync_kando_windows.py::transform_command_string -->
<!-- doc-ref: scripts/kando/sync_kando_windows.py::restore_latest_backup -->

## 🪟 Windows 10/11 (`sync.ps1`)

The [`sync.ps1`](../../sync.ps1) script replicates the automated `sync.sh` workflow on Windows:

```powershell
# Build sti-forms.exe, install, create .env (if missing), update Kando, and restart Espanso:
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -Build
```

### Executed Steps:
1. **Build & Install (`.NET 8 + WPF-UI`):**
   - Runs `dotnet publish gui/windows/StiForms/StiForms.csproj -c Release -r win-x64 --no-self-contained` and installs to `%LOCALAPPDATA%\Programs\StiForms\sti-forms.exe`.
2. **`.env` Provisioning:**
   - If `.env` does not exist at the root, creates an initial copy from [`.env.example`](../../.env.example).
3. **Espanso Link (`%APPDATA%\espanso`):**
   - Checks if `%APPDATA%\espanso` already points to the repository; otherwise, creates a backup and creates a `Junction` pointing to the repository.
4. **Kando Backup & Migration ([`sync_kando_windows.py`](../../scripts/kando/sync_kando_windows.py)):**
   - Saves a timestamped backup + `.latest.json` of `%APPDATA%\Kando\menus.json` and `config.json` inside `scripts/kando/json/backup_windows/` (ignored by Git).
   - Updates legacy commands (`chamar_*.ps1`, `arrumar.ps1`, `maiuscula.ps1`, `minuscula.ps1`, `limpa_pdf.ps1`) to call `"%LOCALAPPDATA%\Programs\StiForms\sti-forms.exe" --action <action> [--paste]` directly, keeping other menus intact.
   - Updates old user paths and fixes references from `janelas.ps1` to `helpers\janelas.ps1`.
5. **Espanso Restart:** Runs `espanso restart`.

### Useful `sync.ps1` Options:
```powershell
# Only rebuild and install sti-forms.exe (without touching Kando or restarting Espanso):
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -Build -SkipKando -NoRestart

# Sync Kando/Espanso without rebuilding C# (uses already installed binary):
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1

# Restore the latest Kando backup if needed:
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -RestoreKando

# Skip Kando synchronization:
pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -Build -SkipKando
```

---

## 🐧 Linux Pop!_OS / COSMIC (`sync.sh`)

```bash
./sync.sh --build
```

1. Builds `gui/cosmic/` (`cargo build --release`) and installs to `~/.local/bin/sti-forms`.
2. Installs icon and `.desktop` file (`br.dev.rezendepauloh.StiForms`).
3. Creates symlink `~/.local/bin/chamar_espanso_acao -> scripts/kando/calls/chamar_acao.sh`.
4. Ensures `~/.config/espanso` points to the repository and restarts Espanso.
