🌐 **Language / Idioma:** **English** | [Português (PT-BR)](rich_text_vs_texto_puro_espanso.pt-BR.md)

# ⚠️ Issue: HTML Expansion (`html:`) in Plain Text Fields

> **Status:** Open (for future analysis)  
> **Context:** Espanso triggers with HTML output (such as `:ola` and `:devolu` in `match/ola.yml`)

---

## 🔍 Problem Description

When triggering `html:`-configured Espanso matches (e.g., `:ola`) inside applications or editors that do not handle content as *rich text* (such as VS Code editing `.html` or `.txt` files, terminals, and plain text fields), Espanso injects the literal HTML string with visible tags (`<strong>`, `<br />`, etc.) instead of plain text formatted with line breaks.

---

## 🧠 Root Cause and Technical Limitations

1. **Pasting responsibility:** The native GUI (`sti-forms` on COSMIC/Windows) only collects form fields and returns the data to the Python script (`dispatcher.py`), which prints HTML to `stdout`. **Espanso** decides the insertion format for the clipboard/active window based on the `html:` or `replace:` key defined in `match/*.yml`.
2. **Wayland isolation:** On Linux (Pop!_OS COSMIC / Wayland), neither `sti-forms` nor external scripts can inspect the focused widget/control inside another window to detect whether the target field accepts *rich text* (`contenteditable` / HTML) or only plain text.

---

## 💡 Alternatives for Future Evaluation

1. **Parallel triggers for plain text:** Create variants (e.g., `:olatxt`) using `replace:` in Espanso and stripping HTML tags (`<br />` → `\n`, removing `<strong>`, etc.) in the Python script.
2. **App-specific configs in Espanso:** Use `filter_exec` / `filter_title` in Espanso settings to change or disable `html:` behavior in code editors and terminals, keeping it only in browsers and messaging/email clients (Teams, Outlook, etc.).
