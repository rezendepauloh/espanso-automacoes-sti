# 🤖 AGENTS.md — Diretrizes para Agentes de IA & Engenharia Autônoma

> **Instruções operacionais, restrições arquiteturais e protocolo de trabalho para Antigravity, Claude Code, Gemini e assistentes de código que operam neste repositório.**  
> *Leia com atenção antes de realizar qualquer alteração em scripts, formulários, regras do Espanso ou documentação.*

---

## 🎯 1. Filosofia e Visão Geral do Sistema

O **Espanso Automações STI (MPMS)** é um ecossistema de produtividade, formatação contextual e automação de chamados técnicos para a Secretaria de Tecnologia da Informação do Ministério Público de Mato Grosso do Sul.

O sistema opera de forma **híbrida e multiplataforma** tanto em **Linux (Pop!_OS COSMIC Wayland / X11)** quanto em **Windows 10/11**, integrando:
1. **Espanso**: Expansor de texto via matchers YAML (`match/`), variáveis dinâmicas e formulários (`forms/`).
2. **Motor NLP em Python**: Análise linguística com spaCy, expansão de mais de 340 siglas institucionais e resolução de templates HTML.
3. **PowerShell & Bash**: Utilitários de manipulação de clipboard, limpeza de quebra de linha de PDFs e acionadores de atalhos.
4. **Kando Pie Menu & CopyQ**: Interfaces rápidas de disparo visual e sanitização de histórico.

---

## 🏗️ 2. Arquitetura Modular e Organização de Diretórios

```text
.
├── config/                         # Configurações do motor Espanso
│   ├── default.yml                 # Configuração compartilhada (gatilhos, toggle)
│   ├── linux.yml                   # Backend Wayland (EVDEV, layout us-intl)
│   └── windows.yml                 # Backend nativo do Windows
├── Docs/                           # Central unificada de documentação técnica
│   ├── README.md                   # Índice central da documentação
│   ├── arquitetura/                # Guias de arquitetura (GUIs nativas, portabilidade, migração)
│   ├── guias/                      # Manuais práticos (atendimento, sincronização)
│   ├── issues/                     # Registro de compatibilidade (%CONFIG%)
│   └── testes/                     # Guia da suíte de testes e barreira Docs as Code
├── forms/                          # Esquemas JSON/YAML para formulários dinâmicos (sti-forms / EDF)
│   ├── analisador.yml              # Coleta IP/hostname para diagnóstico de máquina
│   ├── celular.yml                 # Pesquisa de suporte celular/telefonia
│   ├── devolucao_chamado.yml       # Despacho técnico de devolução de chamado
│   ├── diaria_viagem.yml           # Cálculo de diárias e roteiro de viagens
│   ├── manutencao.yml              # Limpeza remota de perfis e manutenção
│   ├── ola.yml                     # Saudação e cabeçalho mestre de atendimento
│   ├── remove_profiles.yml         # Remoção de contas de usuário órfãs
│   ├── transporte_material.yml     # Trâmite de equipamentos e periféricos
│   ├── transporte_urbano.yml       # Deslocamento urbano de servidores
│   └── transporte_viagem.yml       # Deslocamento intermunicipal de equipe
├── gui/                            # Interfaces gráficas nativas de formulários
│   ├── cosmic/                     # GUI nativa Linux (Rust + libcosmic -> sti-forms)
│   └── windows/                    # GUI nativa Windows (.NET 8 + WPF-UI Fluent Mica -> sti-forms.exe)
├── icons/                          # Ativos gráficos dos menus Kando e CopyQ
├── match/                          # Definições de triggers e substituições do Espanso
│   ├── admin_scripts.yml           # Atalhos para rotinas elevadas
│   ├── base.yml                    # Expansões estáticas comuns
│   ├── celular.yml                 # Respostas padronizadas de telefonia
│   ├── clipboard.yml               # ;arrumar, ;maiuscula, ;minuscula, ;parenteses
│   ├── ola.yml                     # Gatilhos :ola e :devolu
│   ├── transporte_material.yml     # Gatilho :transdevo
│   ├── transporte_urbano.yml       # Gatilho :transporte
│   └── transporte_viagem.yml       # Gatilhos :viagem e :diaria
├── scripts/                        # Lógica de negócio e executores
│   ├── copyq/                      # Comandos JavaScript para a área de transferência
│   ├── kando/                      # Integração do menu radial
│   │   ├── automacao/              # Scripts de automação pessoal/operacional (organizar_provas.ps1, organizar_otrs.py)
│   │   ├── calls/                  # Wrappers chamadores (chamar_acao.sh, chamar_gatilho.sh e chamar_*.ps1)
│   │   ├── helpers/                # Scripts auxiliares de janelas (janelas.ps1, invisivel.vbs)
│   │   ├── workspaces/             # Automação de janelas e abas do Explorer/Nautilus
│   │   └── sync_kando_windows.py   # Migrador/backup seguro de menus.json do Kando 3.0 no Windows
│   ├── lib/                        # Núcleo compartilhado
│   │   ├── dicionario.json         # Base central de dados com mais de 340 siglas
│   │   ├── dicionario.ps1          # Converte dicionario.json em Hashtable no PowerShell
│   │   ├── dictionary.py           # Loader de dicionario.json em dict Python
│   │   ├── form_runner.py          # Renderizador de formulários fallback (GTK3/Zenity) no Linux
│   │   ├── utils.ps1               # Invoke-TextCorrection e Clean-PdfText
│   │   └── utils.py                # Motor NLP spaCy, .env loader, fix_text_with_ai e run_edf_form
│   ├── powershell/                 # Scripts utilitários em PowerShell
│   ├── python/                     # Despachantes e geradores de texto dinâmicos
│   │   ├── celular.py              # Respostas de telefonia móvel
│   │   ├── devolucao_chamado.py    # Notificação de devolução técnica
│   │   ├── diaria_viagem.py        # Algoritmo de datas, dias úteis e comarcas
│   │   ├── dispatcher.py           # Despachante principal (:ola)
│   │   ├── env_snippet.py          # Expansor de snippets dinâmicos a partir do .env
│   │   ├── executar_admin.py       # Execução assíncrona de rotinas administrativas
│   │   ├── ia_arrumar.py           # Corretor ortográfico inteligente do clipboard
│   │   ├── maiuscula.py            # Caixa alta multiplataforma
│   │   ├── master_fix_kando.py     # Sincronizador de paths nos configs do Kando
│   │   ├── material.py             # Resposta padronizada de solicitação de material
│   │   ├── minuscula.py            # Caixa baixa multiplataforma
│   │   ├── respostas.py            # Resolvedor modular de templates de e-mail
│   │   ├── run_script.py           # Executor auxiliar de scripts Python
│   │   ├── test_ai.py              # Script interativo de teste manual do corretor NLP
│   │   ├── transporte_material.py  # Despacho de transporte/devolução de materiais
│   │   ├── transporte_urbano.py    # Despacho de transporte urbano
│   │   ├── transporte_viagem.py    # Despacho de transporte intermunicipal
│   │   └── update_kando_ai.py      # Utilitário de atualização de ações de IA no Kando
│   ├── tests/                      # Suíte de Testes Automatizados
│   │   ├── run_all.py              # Orquestrador unificado ANSI colorido
│   │   ├── rodar_testes.ps1        # Wrapper PowerShell para Windows e Linux
│   │   ├── test_library.ps1        # Testes de funções puras PowerShell
│   │   ├── unit/                   # test_cross_platform.py, test_docs_as_code.py, test_nlp_and_templates.py,
│   │   │                           # test_organizar_otrs.py, test_organizar_provas.py, test_powershell_lib.py,
│   │   │                           # test_security_and_env.py, test_syntax.py, test_versioning.py,
│   │   │                           # test_windows_gui_and_sync.py
│   │   └── integration/            # test_cosmic_forms_e2e.py, test_forms_and_matches.py, test_kando_and_scripts.py
│   └── textos/                     # Templates HTML de respostas rápidas
├── .env.example                    # Modelo de variáveis locais (sem dados sensíveis)
├── sync.ps1                        # Sincronizador Windows (Build C# + .env + Espanso + Kando)
├── sync.sh                         # Sincronizador Linux (Build Rust + .env + Espanso + Kando)
├── tests -> scripts/tests          # Link simbólico para execução conveniente a partir da raiz
├── AGENTS.md                       # Este guia para assistentes autônomos
└── README.md                       # Documentação geral do repositório
```

---

## ⚠️ 3. Regras Críticas de Engenharia (NÃO VIOLE)

1. **Portabilidade Universal de Separadores de Caminho**:
   - **NUNCA** use barras invertidas `\` para caminhos em dot-sourcing no PowerShell (ex: evite `. "$PSScriptRoot\..\lib\utils.ps1"`). Use sempre barras normais: `. "$PSScriptRoot/../lib/utils.ps1"`. O PowerShell aceita `/` tanto no Windows quanto no Linux.
   - Em Python, use sempre `pathlib.Path` ou `os.path.join`. Evite strings literais com `\` para caminhos de diretório.
   - Nos arquivos `match/*.yml`, use sempre `%CONFIG%/scripts/...`. O Espanso expande `%CONFIG%` dinamicamente em ambas as plataformas (Linux e Windows), enquanto `$CONFIG` no Windows não é interpretado e resulta em erro de path.

2. **Invocação Segura de Subprocessos Python**:
   - Dispatchers Python (`dispatcher.py`, `run_script.py`, etc.) **DEVEM** invocar `sys.executable` ao chamar scripts filhos via `subprocess`. Nunca use a string hardcoded `"python"`, pois em ambientes Linux ela pode não existir ou apontar para um binário inconsistente.

3. **Independência de Diretório Atual (CWD)**:
   - Funções que carregam arquivos (como `read_template()`, `run_edf_form()`, `load_dictionary()`) **NÃO** devem presumir que o usuário executou o comando a partir da pasta do script. Use `Path(__file__).resolve().parent` para calcular caminhos relativos ao arquivo físico.

4. **Compatibilidade de Formulários e `.env` (Linux vs Windows)**:
   - No Linux, `utils.py` prioriza o binário nativo **`sti-forms`** (Rust + `libcosmic` em `gui/cosmic/`), mantendo `form_runner.py` como fallback.
   - No Windows, `utils.py` prioriza o executável nativo **`sti-forms.exe`** (C# .NET 8 + WPF-UI Fluent Mica em `gui/windows/`), mantendo `EDF.exe` como fallback legado.
   - Toda alteração em `forms/*.yml` deve manter `schema.properties` e `template` consistentes, usando placeholders `${VAR}` (definidos em `.env.example` / `.env`) em vez de dados pessoais, ramais ou URLs hardcoded.
   - Ao alterar código Rust em `gui/cosmic/`, execute `./sync.sh --build` no Linux. Ao alterar código C# em `gui/windows/`, execute `pwsh -NoProfile -ExecutionPolicy Bypass -File sync.ps1 -Build` e `dotnet test gui/windows/StiForms.sln` no Windows.

5. **Proteção de Stream UTF-8 e Platform Flags**:
   - Nunca recrie cegamente `sys.stdout = io.TextIOWrapper(...)` se o stream já estiver em UTF-8. No Linux isso fecha o descritor de arquivo original. Use a proteção existente:
     ```python
     if sys.stdout and hasattr(sys.stdout, 'encoding') and sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
         sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
     ```
   - No PowerShell, proteja chamadas de `Add-Type -AssemblyName System.Windows.Forms` contra execução em ambientes Linux (`if ($IsLinux) { ... }`).

---

## 🔄 4. Ciclo Obrigatório de Toda Mudança (Checklist do Agente)

Antes de finalizar qualquer interação que envolva código, formulários ou configurações:

1. **Executar a Suíte Completa de Testes**:
   ```bash
   python3 tests/run_all.py
   ```
   - Todos os testes (unitários e de integração) **DEVEM** passar com 100% de sucesso.
   - Nenhuma entrega com falha ou regressão será aceita.

2. **Criar Testes para Novas Funcionalidades**:
   - Se criar um novo formulário em `forms/`, certifique-se de que ele respeita a sintaxe YAML e o schema testado por `test_forms_and_matches.py`.
   - Se criar um script ou dispatcher, adicione um caso de teste correspondente em `tests/unit/` ou `tests/integration/`.

3. **Verificar Permissões e Shebangs**:
   - Scripts executáveis em Python ou Bash devem conter shebang (`#!/usr/bin/env python3` ou `#!/bin/bash`) e permissão de execução `+x`.

4. **Atualizar Versionamento SemVer (`VERSION` + `Cargo.toml`)**:
   - Sempre que alterar arquivos funcionais (`scripts/`, `forms/`, `match/`, `gui/`, `config/`, `sync.sh`, `sync.ps1`), incremente `VERSION` seguindo SemVer (`X.Y.Z`) e mantenha `gui/cosmic/Cargo.toml` sincronizado (`StiForms.csproj` lê `VERSION` automaticamente):
     - **Patch (`0.0.X`)**: correções de bug, ajustes de texto, documentação ou refatorações internas sem novos recursos.
     - **Minor (`0.X.0`)**: nova funcionalidade compatível (novo formulário em `forms/`, novo gatilho em `match/`, novo script/comando).
     - **Major (`X.0.0`)**: mudança incompatível (*breaking change*), remoção/renomeação de gatilhos ou alteração estrutural grande.
   - O teste [`scripts/tests/unit/test_versioning.py`](scripts/tests/unit/test_versioning.py) valida o formato, a sincronização e bloqueia entregas funcionais sem bump em `VERSION`.

5. **Sincronizar Documentação & Barreira "Docs as Code"**:
   - Mantenha `README.md`, `Docs/README.md`, `AGENTS.md` e `.env.example` rigorosamente atualizados com novos atalhos, parâmetros, variáveis `STI_*` e mudanças de arquitetura.
   - **Documentação Bilíngue Obrigatória (Inglês + Português):** Toda nova documentação ou alteração em arquivos `.md` (`README.md` e `Docs/`) **DEVE** ser mantida sincronizada nos dois idiomas: **inglês** como padrão (`README.md`, `Docs/.../*.md`) e **português** com o sufixo `.pt-BR.md` (`README.pt-BR.md`, `Docs/.../*.pt-BR.md`), ambos com o seletor de idioma no topo.
   - O teste automático [`scripts/tests/unit/test_docs_as_code.py`](scripts/tests/unit/test_docs_as_code.py) valida continuamente: documentos órfãos em `Docs/`, títulos `# H1`, links Markdown relativos, inventário de módulos/testes, variáveis `STI_*` em `.env.example`, flags CLI de `sync.sh`/`sync.ps1`, referências `<!-- doc-ref: caminho/arquivo::simbolo -->` e a paridade bilíngue (`.md` ↔ `.pt-BR.md`).

### ✅ Definition of Done (DoD)

Antes de encerrar qualquer tarefa, verifique obrigatoriamente:
- [ ] Novos scripts executáveis (`.sh` / `.py`) possuem permissão `+x` (`chmod +x`) e shebang válido, quando aplicável.
- [ ] Se `git diff` alterou código funcional, `VERSION` foi incrementado (Patch/Minor/Major) e `gui/cosmic/Cargo.toml` está sincronizado.
- [ ] A suíte de testes (`python3 tests/run_all.py`) executou com **0 falhas e 0 erros**.
- [ ] Se `git diff` alterou comportamento visível, rode `rg 'doc-ref:' Docs/` e atualize os guias impactados.
- [ ] Conferência final executada com `git status -sb` e `git diff --stat`.
- [ ] **Nunca executar `git commit` nem `git push` automaticamente** — aguardar sempre a solicitação explícita do usuário.

---

## 🧪 5. Comandos Chave de Referência Rápida

| Objetivo | Comando |
| :--- | :--- |
| **Executar todos os testes (Linux/macOS)** | `python3 tests/run_all.py` |
| **Executar todos os testes (PowerShell)** | `pwsh scripts/tests/rodar_testes.ps1` |
| **Executar apenas testes unitários** | `python3 -m unittest discover -s scripts/tests/unit` |
| **Executar apenas testes de integração** | `python3 -m unittest discover -s scripts/tests/integration` |
| **Testar corretor NLP direto no terminal** | `python3 scripts/python/ia_arrumar.py` |
| **Testar despacho de viagem no terminal** | `python3 scripts/python/diaria_viagem.py` |

