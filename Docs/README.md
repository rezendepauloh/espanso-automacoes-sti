🌐 **Language / Idioma:** **English** | [Português (PT-BR)](README.pt-BR.md)

# 📚 Technical Documentation Hub — Espanso STI Automations (MPMS)

> **Unified technical documentation covering engineering, architecture, practical guides, and Linux/Windows portability for the automation and support system.**

---

## 🗂️ Documentation Structure and Map

```text
Docs/
├── README.md                                  # This unified central index
│
├── 📖 guias/                                  # Practical usage guides and routines
│   ├── atendimento_e_respostas_rapidas.md     # :ola form, dispatcher, and templates
│   └── sincronizacao_ambientes.md             # sync.sh (Linux) and sync.ps1 (Windows + Kando)
│
├── 🏛️ arquitetura/                            # Core engineering decisions
│   ├── gui_windows_wpf_ui.md                  # Windows native GUI (.NET 8 + WPF-UI + Win32)
│   ├── formularios_dinamicos_e_runner.md      # Cross-platform flow (sti-forms / sti-forms.exe)
│   ├── portabilidade_linux_windows.md         # Cross-platform standards and %CONFIG% note
│   └── plano_migracao_gui_nativa.md           # Roadmap and checklist for Rust/libcosmic and C# migration
│
├── 🧪 testes/                                 # Software quality and integrity
│   └── suite_de_testes_automatizados.md       # Running Python, PowerShell, and xUnit (.NET 8)
│
└── 🚨 issues/                                 # Compatibility log and pending items
    ├── compatibilidade_config_espanso.md      # %CONFIG% vs $CONFIG behavior log
    └── rich_text_vs_texto_puro_espanso.md     # html: expansion in plain text fields (Wayland/editors)
```

---

## 🚀 Most Used Quick Links

### 1. Installation and Synchronization

- **Sync Windows (`sync.ps1`) and Linux (`sync.sh`):** [Synchronization Guide](guias/sincronizacao_ambientes.md)
- **Critical Note on `%CONFIG%` vs `$CONFIG`:** [Portability Guide](arquitetura/portabilidade_linux_windows.md)
- **Path Resolution Issue Log:** [%CONFIG% Compatibility Issue](issues/compatibilidade_config_espanso.md)
- **HTML vs Plain Text Issue Log:** [HTML Expansion in Plain Text Fields](issues/rich_text_vs_texto_puro_espanso.md)

### 2. Native Graphical Interfaces & Support

- **Windows Native GUI (.NET 8 + WPF-UI Fluent Mica):** [Windows GUI Architecture](arquitetura/gui_windows_wpf_ui.md)
- **Dynamic Forms Engine (Linux & Windows):** [Dynamic Forms and Runners](arquitetura/formularios_dinamicos_e_runner.md)
- **Migration Plan and Checklist:** [Native GUI Migration Plan](arquitetura/plano_migracao_gui_nativa.md)
- **How the `:ola` master form works:** [Support and Quick Responses](guias/atendimento_e_respostas_rapidas.md)

### 3. Testing and Quality

- **How to run Python, PowerShell, and xUnit (`dotnet test`):** [Automated Test Suite](testes/suite_de_testes_automatizados.md)
