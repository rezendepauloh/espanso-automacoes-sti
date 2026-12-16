🌐 **Language / Idioma:** **English** | [Português (PT-BR)](atendimento_e_respostas_rapidas.pt-BR.md)

# 📖 Practical Guide: Support and Quick Responses

> **Operating manual for the main user support triggers via Microsoft Teams and STI tickets.**

---

<!-- doc-ref: scripts/lib/utils.py::fix_text_with_ai -->
<!-- doc-ref: scripts/lib/utils.py::get_env -->

## 🎯 1. The Master Trigger `:ola`

The `:ola` trigger is the main entry point for starting technical interactions in Teams with MPMS staff.

### Operational Flow:
1. The user types `:ola` in any text box or Teams chat.
2. Espanso executes the dispatcher [`scripts/python/dispatcher.py`](../../scripts/python/dispatcher.py).
3. A form interface is displayed to collect ticket data:
   - **On Windows**: Launches the native executable `sti-forms.exe` (or fallback `C:\Program Files\Espanso Dynamic Forms\EDF.exe`) based on the [`forms/ola.yml`](../../forms/ola.yml) schema.
   - **On Linux**: Launches the native `sti-forms` (`libcosmic`) GUI or falls back to [`scripts/lib/form_runner.py`](../../scripts/lib/form_runner.py).
4. The final formatted text is injected directly into the conversation with the standard support header.

---

## 📦 2. Support Types Available in the Form

- **🐢 Lentidão (Slowness)**: Guidelines and evidence collection for workstation slowness.
- **🔊 HP - BIOS**: Instructions for HP machines showing startup/BIOS warnings.
- **📸 Pedir fotos do equipamento (Request equipment photos)**: Standard request with the support WhatsApp number and instructions.
- **⛔ Equipamento fora do domínio (Equipment off domain)**: Guidelines for reconnecting to the MPMS domain.
- **📞 Telefonia Fixa (Landline Telephony)**: Extension issues, wiring, and long-distance call unlocking.
- **📦 Material**: Dynamically expanded form for returning keyboards, mice, monitors, or parts to DMP.
