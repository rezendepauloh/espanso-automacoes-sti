🌐 **Language / Idioma:** **English** | [Português (PT-BR)](compatibilidade_config_espanso.pt-BR.md)

# 🚨 Compatibility Log: `%CONFIG%` Variable Resolution in Espanso

> **Technical issue tracking document and contingency plan for script execution on Linux (Pop!_OS) and Windows.**

---

## 📌 Context

When running the `:ola` trigger on Windows after a `git pull`, Espanso returned the error message:
```text
[Espanso]: An error occurred during rendering, please examine the logs for more information.
```

Inspecting the logs at `%LOCALAPPDATA%\espanso\espanso.log` revealed:
```text
python: can't open file 'C:\Users\<user>\AppData\Local\Programs\Espanso\$CONFIG\scripts\python\dispatcher.py': [Errno 2] No such file or directory
```

The Espanso binary on Windows did not expand the Unix-style variable (`$CONFIG`) passed as an element of the `params.args` array.

---

## 🛠️ Applied Solution

Replaced all occurrences of `$CONFIG` with `%CONFIG%` across all trigger files:
- `match/ola.yml`
- `match/celular.yml`
- `match/clipboard.yml`
- `match/admin_scripts.yml`
- `match/transporte_material.yml`
- `match/transporte_urbano.yml`
- `match/transporte_viagem.yml`

Espanso's internal engine documentation defines `%CONFIG%` as the native identifier for interpolating the user's configuration folder in its executables.

---

## 🧪 Validation Plan on Pop!_OS (Linux)

When testing on **Pop!_OS**, run the following check procedure:

1. Update the repository with `git pull`.
2. Restart Espanso:
   ```bash
   espanso restart
   ```
3. Open a terminal or text editor and type:
   ```text
   :ola
   ```
4. Verify that the graphical form (`sti-forms` / `form_runner.py`) opens normally.

### ⚠️ If a path error occurs on Pop!_OS:
If Espanso on Linux shows a similar error with `%CONFIG%`:
1. Open the Linux logs:
   ```bash
   espanso log
   ```
2. If the log reports a file-not-found error with `%CONFIG%`, the definitive, 100% OS-agnostic alternative is to use a generic dispatcher or the `cmd` parameter instead of `args`, invoke via a script on `PATH`, or read `ESPANSO_CONFIG_DIR`.
