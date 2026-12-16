🌐 **Idioma / Language:** [English](rich_text_vs_texto_puro_espanso.md) | **Português (PT-BR)**

# ⚠️ Issue: Expansão HTML (`html:`) em Campos de Texto Puro

> **Status:** Aberto (para análise futura)  
> **Contexto:** Gatilhos do Espanso com saída HTML (como `:ola` e `:devolu` em `match/ola.yml`)

---

## 🔍 Descrição do Problema

Ao acionar gatilhos configurados com `html:` no Espanso (ex.: `:ola`) dentro de aplicativos ou editores que não tratam o conteúdo como *rich text* (como o VS Code editando arquivos `.html` ou `.txt`, terminais e campos de texto puro), o Espanso injeta a string HTML literal com tags visíveis (`<strong>`, `<br />`, etc.) em vez de texto simples formatado com quebras de linha.

---

## 🧠 Causa Raiz e Limitações Técnicas

1. **Responsabilidade da colagem:** A GUI nativa (`sti-forms` no COSMIC/Windows) apenas coleta os campos do formulário e devolve os dados para o script Python (`dispatcher.py`), que imprime o HTML para o `stdout`. Quem decide o formato de inserção no clipboard/janela ativa é o **Espanso**, conforme a chave `html:` ou `replace:` definida no `match/*.yml`.
2. **Isolamento do Wayland:** No Linux (Pop!_OS COSMIC / Wayland), nem o `sti-forms` nem scripts externos conseguem inspecionar o widget ou controle focado dentro de outra janela para detectar se o campo de destino aceita *rich text* (`contenteditable` / HTML) ou apenas texto puro.

---

## 💡 Alternativas para Avaliação Futura

1. **Gatilhos paralelos para texto puro:** Criar variantes (ex.: `:olatxt`) usando `replace:` no Espanso e removendo tags HTML (`<br />` → `\n`, remoção de `<strong>`, etc.) no script Python.
2. **App-specific configs no Espanso:** Usar `filter_exec` / `filter_title` nas configurações do Espanso para alterar ou desativar o comportamento `html:` em editores de código e terminais, mantendo-o apenas em navegadores e clientes de mensagens/e-mail (Teams, Outlook, etc.).
