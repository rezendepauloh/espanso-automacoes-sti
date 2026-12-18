#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Organizador automático de títulos e Campos Livres de chamados no OTRS::ITSM 6.

Fluxo:
1. Autentica no OTRS via HTTP (requests.Session) usando credenciais DPAPI (credenciais.xml)
   ou variáveis de ambiente (.env).
2. Lê os chamados em "Minhas Filas" (Action=AgentTicketQueue).
3. Classifica cada chamado sem tag [TAG] no título (LEIAUTE, GARANTIA, TELEFONIA, DOAÇÃO, etc.).
4. Abre Action=AgentTicketFreeText;TicketID=<id>, preserva campos existentes e aplica os padrões:
   - Tipo: "[STI] - Solicitação de Serviços"
   - Prioridade: "3 - Médio"
   - Serviço: mapeado pela classificação (Mudança/Leiaute, Garantia, Telefone) quando vazio
   - Acordo de Nível de Serviço (SLA): única opção disponível para o serviço selecionado
   - Unidade: preservada (ou em branco)
5. Envia o POST (Subaction=Store) em lote após prévia (ou direto com --auto).
"""

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
from bs4 import BeautifulSoup

# Proteção de stream UTF-8 (regra do repositório)
if sys.stdout and hasattr(sys.stdout, "encoding") and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from lib.utils import fix_text_with_ai, load_env  # noqa: E402


# Padrões de campos obrigatórios no OTRS
DEFAULT_TYPE_LABEL = "[STI] - Solicitação de Serviços"
DEFAULT_PRIORITY_LABEL = "3 - Médio"

# Mapeamento Tag -> texto esperado no dropdown "Serviço"
TAG_TO_SERVICE_LABEL: Dict[str, str] = {
    "MUDANÇA": "050203. Instalação após mudança de local",
    "GARANTIA": "Acionar garantia",
    "TELEFONIA FIXA": "Telefone",
    "MANUTENÇÃO": "050201. Reparo/manutenção/limpeza",
    "CONFIGURAÇÃO": "0701. Configuração",
}

# Regras de classificação (ordem de prioridade)
CLASSIFICATION_RULES: List[Tuple[str, List[str]]] = [
    ("GARANTIA", [
        r"\bgarantia\b",
        r"\bacionar\s+garantia\b",
        r"::garantia\b",
    ]),
    ("MUDANÇA", [
        r"\bleiaute\b",
        r"\blayout\b",
        r"\bmudan[çc]a\s+de\s+local\b",
        r"\brealoca[çc][ãa]o\b",
        r"\bremanejamento\b",
    ]),
    ("TELEFONIA FIXA", [
        r"\btelefone\b",
        r"\btelefonia\b",
        r"\bramal\b",
        r"\bpabx\b",
        r"\bvoip\b",
        r"\baparelho\s+telef[ôo]nico\b",
    ]),
    ("DOAÇÃO", [
        r"\bdoa[çc][ãa]o\b",
        r"\bdoar\b",
        r"\bdescarte\b",
    ]),
    ("IMPRESSORA", [
        r"\bimpressora\b",
        r"\btoner\b",
        r"\bscanner\b",
        r"\bpapercut\b",
    ]),
    ("CONFIGURAÇÃO", [
        r"\bconfigura[çc][ãa]o\s+de\s+cpu",
        r"\bpreparar\b",
        r"\bformata[çc][ãa]o\b",
        r"\bhd\s*/\s*ssd\b",
        r"\bssd\b",
        r"\bworkspace\b",
    ]),
    ("MANUTENÇÃO", [
        r"\bfia[çc][õoãa]e?s?\b",
        r"\bcabeamento\b",
        r"\bmau[\s-]contato\b",
        r"\bdesligando\b",
        r"\bn[ãa]o\s+liga\b",
        r"\bcomputador\b",
        r"\bm[áa]quina\b",
        r"\bmonitor\b",
        r"\bfonte\b",
        r"\bmanuten[çc][ãa]o\b",
    ]),
]

EXISTING_TAG_RE = re.compile(r"^\s*\[[^\]]+\]")

# Títulos genéricos que exigem leitura do corpo do chamado para gerar título real
GENERIC_TITLES_RE = re.compile(
    r"^\s*(?:urgente!?|ajuda!?|socorro!?|chamado|solicita[çc][ãa]o|sem\s+t[íi]tulo|problema|erro|suporte|ti|sti)\s*$",
    flags=re.IGNORECASE,
)

# Normalização garantida de siglas e termos institucionais nos títulos
TITLE_TERM_NORMALIZATION: List[Tuple[str, str]] = [
    (r"\bpgj\b", "PGJ"),
    (r"\bdecom\b", "DECOM"),
    (r"\bseplange\b", "SEPLANGE"),
    (r"\bgecoc\b", "GECOC"),
    (r"\bci\b", "CI"),
    (r"\bpj\b", "PJ"),
    (r"\bdmp\b", "DMP"),
    (r"\bsti\b", "STI"),
    (r"\bceti\b", "CETI"),
    (r"\bmpms\b", "MPMS"),
    (r"\btransportes?\b", "TRANSPORTE"),
    (r"\bgabinete\b", "Gabinete"),
    (r"\bricardo\s+brand[ãa]o\b", "Ricardo Brandão"),
]

GREETING_PREFIX_RE = re.compile(
    r"^\s*(?:ol[áa]|oi|bom\s+dia|boa\s+tarde|boa\s+noite|prezados?(?:\s+senhores?)?|caros?|senhores?)[\s,!.:;-]*",
    flags=re.IGNORECASE,
)


def is_generic_title(title: str) -> bool:
    return bool(GENERIC_TITLES_RE.match((title or "").strip()))


def normalize_institutional_terms(text: str) -> str:
    """Garante caixa correta para siglas e termos institucionais do MPMS."""
    result = text
    for pattern, replacement in TITLE_TERM_NORMALIZATION:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def extract_request_description(raw_text: str) -> str:
    """
    Se o artigo #1 seguir o template do portal ('Descrição do Pedido: ...'),
    retorna apenas o texto após 'Descrição do Pedido:' para evitar ruído de metadados
    como 'Telefone/Ramal:'.
    """
    if not raw_text:
        return ""
    m = re.search(r"Descri[çc][ãa]o\s+do\s+Pedido\s*:\s*(.*)", raw_text, flags=re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    return raw_text


def summarize_description_to_title(description: str, max_len: int = 75) -> str:
    """Extrai uma primeira frase objetiva da descrição de um chamado com título genérico."""
    description = extract_request_description(description)
    if not description:
        return ""
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in description.splitlines()]
    useful = []
    for ln in lines:
        if not ln:
            continue
        cleaned = GREETING_PREFIX_RE.sub("", ln).strip()
        if not cleaned or len(cleaned) < 4:
            continue
        # Ignora linhas de assinatura/rodapé comuns
        if re.match(r"^(?:att\.?|atenciosamente|grato|obrigad[oa]|enviado\s+do)", cleaned, flags=re.IGNORECASE):
            break
        useful.append(cleaned)
        if len(" ".join(useful)) >= max_len:
            break

    if not useful:
        return ""

    raw = " ".join(useful)
    # Pega a primeira sentença se houver ponto/exclamação/interrogação
    first_sentence = re.split(r"(?<=[.!?])\s+", raw)[0].strip().rstrip(".")
    if len(first_sentence) > max_len:
        first_sentence = first_sentence[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"

    first_sentence = normalize_institutional_terms(first_sentence)
    if first_sentence and first_sentence[0].islower():
        first_sentence = first_sentence[0].upper() + first_sentence[1:]
    return first_sentence


@dataclass
class TicketRow:
    ticket_id: str
    ticket_number: str
    title: str
    queue: str = ""


def has_tag_prefix(title: str) -> bool:
    return bool(EXISTING_TAG_RE.match(title or ""))


def classify_ticket(title: str, queue: str = "", description: str = "") -> Optional[str]:
    """Classifica um chamado e retorna o nome da TAG (sem colchetes) ou None."""
    haystack = f"{title} {queue} {description}".lower()
    for tag, patterns in CLASSIFICATION_RULES:
        for pat in patterns:
            if re.search(pat, haystack, flags=re.IGNORECASE):
                return tag
    return None


def clean_ticket_title_text(title: str, normalize_case: bool = True) -> str:
    """
    Remove ruídos recorrentes ('Alteração de layout/leiaute', '- STI' no final)
    e normaliza caixa alta usando fix_text_with_ai (mesmo motor do ;arrumar).
    """
    text = (title or "").strip()
    if not text:
        return ""

    # Remove "Alteração de layout" / "Alteração de leiaute" e separadores adjacentes
    text = re.sub(r"\baltera[çc][ãa]o\s+de\s+(?:leiaute|layout)\b", "", text, flags=re.IGNORECASE)
    # Remove " - STI" no final do título
    text = re.sub(r"\s*[-–/]\s*STI\s*$", "", text, flags=re.IGNORECASE)
    # Limpa hifens duplicados ou soltos nas pontas
    text = re.sub(r"\s*[-–]\s*(?:[-–]\s*)+", " - ", text)
    text = re.sub(r"^\s*[-–]+\s*", "", text)
    text = re.sub(r"\s*[-–]+\s*$", "", text)
    text = re.sub(r"\s{2,}", " ", text).strip()

    if normalize_case and text:
        # Só aplica fix_text_with_ai se o texto estiver predominantemente em caixa alta
        letters = [c for c in text if c.isalpha()]
        if letters and (sum(1 for c in letters if c.isupper()) / len(letters)) >= 0.6:
            text = fix_text_with_ai(text)
        text = normalize_institutional_terms(text)

    return text


def build_tagged_title(title: str, tag: Optional[str], normalize_case: bool = True) -> str:
    """Limpa o título, normaliza caixa alta (se aplicável) e adiciona [TAG] caso ainda não possua."""
    clean = (title or "").strip()
    if has_tag_prefix(clean):
        return clean

    cleaned_body = clean_ticket_title_text(clean, normalize_case=normalize_case)
    if not tag:
        return cleaned_body
    return f"[{tag}] {cleaned_body}" if cleaned_body else f"[{tag}]"


def decrypt_ps_credential_password(cred_xml_path: Path) -> str:
    """Descriptografa a senha de um arquivo Export-Clixml (PSCredential DPAPI) via PowerShell."""
    if not cred_xml_path.exists():
        raise FileNotFoundError(f"Arquivo de credenciais não encontrado: {cred_xml_path}")
    pwsh = shutil.which("pwsh") or shutil.which("powershell")
    if not pwsh:
        raise RuntimeError("PowerShell (pwsh/powershell) não encontrado para ler credenciais.xml.")

    ps_cmd = (
        f"$c = Import-Clixml -LiteralPath '{str(cred_xml_path)}'; "
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
        "Write-Output $c.GetNetworkCredential().Password"
    )
    proc = subprocess.run(
        [pwsh, "-NoProfile", "-Command", ps_cmd],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"Falha ao descriptografar credenciais.xml: {proc.stderr.strip()}")
    return proc.stdout.strip().splitlines()[-1]


def find_option_value(select_tag, target_label: str) -> Optional[str]:
    """Encontra o atributo value de uma <option> cujo texto contenha target_label (case-insensitive)."""
    if select_tag is None or not target_label:
        return None
    target_low = target_label.strip().lower()
    exact_match = None
    partial_match = None
    for opt in select_tag.find_all("option"):
        val = (opt.get("value") or "").strip()
        if not val:
            continue
        text = opt.get_text(" ", strip=True).lower()
        if text == target_low:
            exact_match = val
            break
        if target_low in text and partial_match is None:
            partial_match = val
    return exact_match or partial_match


def find_first_non_empty_option(select_tag) -> Optional[str]:
    """Retorna o value da primeira <option> não vazia (útil para SLA único)."""
    if select_tag is None:
        return None
    for opt in select_tag.find_all("option"):
        val = (opt.get("value") or "").strip()
        if val and val != "-":
            return val
    return None


def parse_queue_tickets(html: str) -> List[TicketRow]:
    """Extrai a lista de chamados da página Action=AgentTicketQueue."""
    soup = BeautifulSoup(html, "html.parser")
    tickets: List[TicketRow] = []
    seen_ids = set()

    for row in soup.select("tr.MasterAction"):
        link = row.select_one('a[href*="Action=AgentTicketZoom"][href*="TicketID="]')
        if not link:
            continue
        href = link.get("href", "")
        m = re.search(r"TicketID=(\d+)", href)
        if not m:
            continue
        ticket_id = m.group(1)
        if ticket_id in seen_ids:
            continue
        seen_ids.add(ticket_id)

        ticket_number = link.get_text(strip=True)

        # Título real na tabela (ignora célula de Prioridade/Flag)
        title = ""
        for td in row.find_all("td"):
            classes = " ".join(td.get("class") or [])
            if any(skip in classes for skip in ("Priority", "Checkbox", "Unread", "Star")):
                continue
            div_t = td.find("div", title=True)
            if div_t and div_t.get("title"):
                cand = div_t.get("title", "").strip()
                if not re.match(r"^\d+\s*-\s*", cand):
                    title = cand
                    break

        queue = ""
        for td in row.find_all("td"):
            txt = td.get_text(" ", strip=True)
            if "::" in txt:
                queue = txt
                break

        tickets.append(TicketRow(
            ticket_id=ticket_id,
            ticket_number=ticket_number,
            title=title,
            queue=queue,
        ))
    return tickets


def parse_freetext_form(html: str) -> Tuple[Dict[str, str], Dict[str, object]]:
    """
    Extrai os campos atuais do formulário AgentTicketFreeText e referências aos <select>.
    Retorna (payload_atual, selects_por_nome).
    """
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form", {"name": "compose"}) or soup.find("form", {"action": re.compile(r"index\.pl")})
    if not form:
        raise ValueError("Formulário AgentTicketFreeText não encontrado no HTML.")

    payload: Dict[str, str] = {}
    selects: Dict[str, object] = {}

    for inp in form.find_all("input"):
        name = inp.get("name")
        if not name:
            continue
        inp_type = (inp.get("type") or "text").lower()
        if inp_type in ("submit", "button", "reset", "file"):
            continue
        if inp_type in ("checkbox", "radio") and not inp.has_attr("checked"):
            continue
        payload[name] = inp.get("value") or ""

    for sel in form.find_all("select"):
        name = sel.get("name")
        if not name:
            continue
        selects[name] = sel
        selected = sel.find("option", selected=True)
        payload[name] = (selected.get("value") or "") if selected else ""

    for ta in form.find_all("textarea"):
        name = ta.get("name")
        if name:
            payload[name] = ta.get_text() or ""

    return payload, selects


# Aliases explícitos para inferir DynamicField_Unidade quando estiver vazio
UNIDADE_ALIASES: List[Tuple[str, str]] = [
    (r"\bpgj\b", "Campo Grande - PGJ"),
    (r"\bricardo\s+brand[ãa]o\b", "Campo Grande - Ricardo Brandão"),
    (r"\bdmp\b", "Campo Grande - DMP"),
    (r"\brua\s+da\s+paz\b", "Campo Grande - Rua da Paz"),
]


def infer_unidade_value(select_tag, text: str) -> Optional[Tuple[str, str]]:
    """
    Infere (value, label) para DynamicField_Unidade com base no título/descrição.
    Prioriza aliases explícitos (PGJ, Ricardo Brandão, etc.) e depois nomes de cidades/unidades
    presentes nas <option> do próprio dropdown do OTRS.
    """
    if select_tag is None or not text:
        return None

    # 1. Aliases explícitos
    for pattern, target_label in UNIDADE_ALIASES:
        if re.search(pattern, text, flags=re.IGNORECASE):
            val = find_option_value(select_tag, target_label)
            if val:
                return val, target_label

    # 2. Match direto com nomes de cidades/unidades do dropdown (mais longos primeiro)
    options = []
    for opt in select_tag.find_all("option"):
        val = (opt.get("value") or "").strip()
        label = opt.get_text(" ", strip=True)
        if val and val != "-" and len(label) >= 4:
            options.append((val, label))
    options.sort(key=lambda x: len(x[1]), reverse=True)

    text_low = text.lower()
    for val, label in options:
        if re.search(rf"\b{re.escape(label.lower())}\b", text_low):
            return val, label
    return None


def prepare_freetext_payload(
    html: str,
    new_title: str,
    tag: Optional[str],
    force_service: bool = False,
    context_text: str = "",
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    Prepara o payload completo para POST Subaction=Store em AgentTicketFreeText.
    Retorna (payload, resumo_alteracoes).
    """
    payload, selects = parse_freetext_form(html)
    changes: Dict[str, str] = {}

    payload["Action"] = "AgentTicketFreeText"
    payload["Subaction"] = "Store"

    # 1. Título
    if new_title and new_title != payload.get("Title", ""):
        payload["Title"] = new_title
        changes["Title"] = new_title

    # 2. Tipo: sempre "[STI] - Solicitação de Serviços"
    type_val = find_option_value(selects.get("TypeID"), DEFAULT_TYPE_LABEL)
    if type_val and payload.get("TypeID") != type_val:
        payload["TypeID"] = type_val
        changes["TypeID"] = DEFAULT_TYPE_LABEL

    # 3. Prioridade: sempre "3 - Médio"
    prio_val = find_option_value(selects.get("NewPriorityID"), DEFAULT_PRIORITY_LABEL)
    if prio_val and payload.get("NewPriorityID") != prio_val:
        payload["NewPriorityID"] = prio_val
        changes["NewPriorityID"] = DEFAULT_PRIORITY_LABEL

    # 4. Serviço: mapeado pela tag quando vazio (ou --force)
    service_label = TAG_TO_SERVICE_LABEL.get(tag or "", "")
    if service_label and (force_service or not payload.get("ServiceID")):
        svc_val = find_option_value(selects.get("ServiceID"), service_label)
        if svc_val and payload.get("ServiceID") != svc_val:
            payload["ServiceID"] = svc_val
            changes["ServiceID"] = service_label

    # 5. SLA: única opção disponível caso esteja vazio
    if not payload.get("SLAID"):
        sla_val = find_first_non_empty_option(selects.get("SLAID"))
        if sla_val:
            payload["SLAID"] = sla_val
            changes["SLAID"] = sla_val

    # 6. Unidade: infere a partir do título/descrição se estiver vazia
    if not payload.get("DynamicField_Unidade"):
        inferred = infer_unidade_value(
            selects.get("DynamicField_Unidade"),
            f"{new_title} {context_text}",
        )
        if inferred:
            u_val, u_label = inferred
            payload["DynamicField_Unidade"] = u_val
            changes["DynamicField_Unidade"] = u_label

    return payload, changes


class OtrsClient:
    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip("/")
        if not self.base_url.endswith("index.pl"):
            self.index_url = f"{self.base_url}/index.pl"
        else:
            self.index_url = self.base_url
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) STI-Automation/1.2",
        })

    def login(self) -> None:
        resp = self.session.post(
            self.index_url,
            data={
                "Action": "Login",
                "Lang": "pt_BR",
                "TimeZoneOffset": "240",
                "User": self.username,
                "Password": self.password,
            },
            allow_redirects=True,
            timeout=30,
        )
        resp.raise_for_status()
        if 'name="Action" value="Login"' in resp.text or "Login failed" in resp.text:
            raise RuntimeError("Falha no login do OTRS. Verifique usuário e senha.")

    def fetch_my_queues(self) -> List[TicketRow]:
        resp = self.session.get(
            f"{self.index_url}?Action=AgentTicketQueue",
            timeout=30,
        )
        resp.raise_for_status()
        return parse_queue_tickets(resp.text)

    def fetch_freetext_html(self, ticket_id: str) -> str:
        resp = self.session.get(
            f"{self.index_url}?Action=AgentTicketFreeText;TicketID={ticket_id}",
            timeout=30,
        )
        resp.raise_for_status()
        return resp.text

    def fetch_first_article_text(self, ticket_id: str) -> str:
        """Lê o texto do primeiro artigo (#1, menor ArticleID) do chamado."""
        zoom_resp = self.session.get(
            f"{self.index_url}?Action=AgentTicketZoom;TicketID={ticket_id}",
            timeout=30,
        )
        zoom_resp.raise_for_status()

        # Encontra ArticleIDs vinculados a este TicketID e escolhe o menor (artigo #1)
        article_ids = sorted({
            int(x)
            for x in re.findall(rf"TicketID={re.escape(ticket_id)}[^\"'\s>]*?ArticleID=(\d+)", zoom_resp.text)
        })
        if not article_ids:
            article_ids = sorted({int(x) for x in re.findall(r"ArticleID=(\d+)", zoom_resp.text)})

        target_html = zoom_resp.text
        if article_ids:
            first_id = article_ids[0]
            first_zoom = self.session.get(
                f"{self.index_url}?Action=AgentTicketZoom;TicketID={ticket_id};ArticleID={first_id}",
                timeout=30,
            )
            if first_zoom.status_code == 200 and "Erro - Chamado" not in first_zoom.text:
                target_html = first_zoom.text

        soup = BeautifulSoup(target_html, "html.parser")

        # 1. Tenta ler diretamente do corpo plain-text (.ArticleBody)
        body = soup.select_one(".ArticleBody, .ArticleMailContent")
        if body:
            txt = body.get_text("\n", strip=True)
            if txt and "Erro - Chamado" not in txt:
                return extract_request_description(txt)

        # 2. Fallback: iframe HTML do artigo selecionado
        iframe = soup.select_one('iframe[src*="AgentTicketArticleContent"]')
        if iframe and iframe.get("src"):
            src = iframe["src"]
            if src.startswith("/"):
                base_host = self.index_url.split("/otrs/")[0]
                article_url = f"{base_host}{src}"
            elif src.startswith("http"):
                article_url = src
            else:
                article_url = f"{self.index_url.rsplit('/', 1)[0]}/{src}"
            art_resp = self.session.get(article_url, timeout=30)
            if art_resp.status_code == 200 and "Erro - Chamado" not in art_resp.text:
                art_soup = BeautifulSoup(art_resp.text, "html.parser")
                return extract_request_description(art_soup.get_text("\n", strip=True))

        return ""

    def fetch_sla_for_service(
        self,
        ticket_id: str,
        service_id: str,
        challenge_token: str,
        type_id: str = "",
    ) -> Optional[str]:
        """Consulta AJAXUpdate do OTRS com ElementChanged=ServiceID para obter o SLA válido."""
        resp = self.session.post(
            self.index_url,
            data={
                "Action": "AgentTicketFreeText",
                "Subaction": "AJAXUpdate",
                "ElementChanged": "ServiceID",
                "TicketID": ticket_id,
                "TypeID": type_id,
                "ServiceID": service_id,
                "ChallengeToken": challenge_token,
            },
            timeout=20,
        )
        if resp.status_code != 200:
            return None
        try:
            data = resp.json()
            # OTRS 6 retorna dict: {"SLAID": [["", "-", ...], ["2", "Conforme planejado", ...]], ...}
            if isinstance(data, dict) and isinstance(data.get("SLAID"), list):
                for opt in data["SLAID"]:
                    if isinstance(opt, list) and opt:
                        val = str(opt[0]).strip()
                        if val and val != "-":
                            return val
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("Name") == "SLAID":
                        for opt in item.get("Data", []):
                            val = str(opt.get("Key", "")).strip()
                            if val and val != "-":
                                return val
        except Exception:
            return None
        return None

    def store_freetext(self, payload: Dict[str, str]) -> Tuple[bool, str]:
        """Envia o POST Subaction=Store e valida se o OTRS realmente salvou ou retornou erro de campo."""
        files = {k: (None, v) for k, v in payload.items()}
        resp = self.session.post(self.index_url, files=files, timeout=30)
        resp.raise_for_status()

        # Quando salva com sucesso, o OTRS fecha o popup (PopupClose) ou redireciona para AgentTicketZoom
        if "PopupClose" in resp.text or "AgentTicketZoom" in resp.url:
            return True, ""

        # Se devolveu o formulário com ServerError, extrai os campos que falharam na validação
        soup = BeautifulSoup(resp.text, "html.parser")
        err_fields = [
            el.get("name") or el.get("id") or "campo"
            for el in soup.select(".ServerError")
        ]
        if err_fields:
            return False, f"Campos obrigatórios inválidos/vazios: {', '.join(err_fields)}"

        if soup.find("form", {"name": "compose"}):
            return False, "OTRS devolveu o formulário sem salvar (verifique campos obrigatórios: Serviço/SLA)."

        return True, ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Organiza títulos e Campos Livres dos chamados no OTRS.")
    parser.add_argument("--auto", action="store_true", help="Aplica as alterações sem pedir confirmação.")
    parser.add_argument("--dry-run", action="store_true", help="Apenas simula e exibe o que seria alterado.")
    parser.add_argument("--force-service", action="store_true", help="Sobrescreve Serviço mesmo se já preenchido.")
    args = parser.parse_args()

    env = load_env()
    otrs_url = os.environ.get("STI_OTRS_URL") or env.get("STI_OTRS_URL") or "https://central.mpms.mp.br/otrs/index.pl"
    otrs_user = os.environ.get("STI_OTRS_USER") or env.get("STI_OTRS_USER") or ""
    cred_xml = os.environ.get("STI_OTRS_CRED_XML") or env.get("STI_OTRS_CRED_XML") or str(
        REPO_ROOT / "scripts" / "kando" / "credenciais" / "credenciais.xml"
    )
    otrs_pass = os.environ.get("STI_OTRS_PASSWORD") or ""

    if not otrs_user:
        print("ERRO: STI_OTRS_USER não configurado no .env.")
        return 1

    if not otrs_pass:
        try:
            otrs_pass = decrypt_ps_credential_password(Path(cred_xml))
        except Exception as exc:
            print(f"ERRO ao ler senha de {cred_xml}: {exc}")
            return 1

    client = OtrsClient(otrs_url, otrs_user, otrs_pass)
    print(f"🔑 Autenticando no OTRS ({otrs_url}) como '{otrs_user}'...")
    client.login()

    print("📥 Lendo chamados em 'Minhas Filas'...")
    tickets = client.fetch_my_queues()
    if not tickets:
        print("Nenhum chamado encontrado em Minhas Filas.")
        return 0

    planned = []
    for t in tickets:
        html = client.fetch_freetext_html(t.ticket_id)
        current_payload, _ = parse_freetext_form(html)
        real_title = (current_payload.get("Title") or t.title or "").strip()
        t.title = real_title

        description = ""
        working_title = real_title
        if is_generic_title(real_title):
            description = client.fetch_first_article_text(t.ticket_id)
            summary = summarize_description_to_title(description)
            if summary:
                working_title = summary

        tag = classify_ticket(working_title, t.queue, description)
        new_title = build_tagged_title(working_title, tag)
        payload, changes = prepare_freetext_payload(
            html,
            new_title=new_title,
            tag=tag,
            force_service=args.force_service,
            context_text=f"{real_title} {description}",
        )
        # Sempre que ServiceID mudar (ou SLAID estiver vazio com ServiceID preenchido), busca SLA via AJAX
        if payload.get("ServiceID") and ("ServiceID" in changes or not payload.get("SLAID")):
            sla = client.fetch_sla_for_service(
                t.ticket_id,
                payload["ServiceID"],
                payload.get("ChallengeToken", ""),
                type_id=payload.get("TypeID", ""),
            )
            if sla:
                payload["SLAID"] = sla
                changes["SLAID"] = sla

        if changes:
            planned.append((t, payload, changes))

    if not planned:
        print("✅ Todos os chamados já estão padronizados!")
        return 0

    print(f"\n📋 {len(planned)} chamado(s) com alterações planejadas:\n")
    for t, payload, changes in planned:
        print(f"• #{t.ticket_number} (ID {t.ticket_id})")
        print(f"    Atual : {t.title}")
        if "Title" in changes:
            print(f"    Novo  : {changes['Title']}")
        other = {k: v for k, v in changes.items() if k != "Title"}
        if other:
            print(f"    Campos: {other}")

    if args.dry_run:
        print("\n[DRY-RUN] Nenhuma alteração foi enviada ao OTRS.")
        return 0

    if not args.auto:
        resp = input("\nDeseja aplicar essas alterações no OTRS? [S/n]: ").strip().lower()
        if resp not in ("", "s", "sim", "y", "yes"):
            print("Operação cancelada pelo usuário.")
            return 0

    ok = 0
    for t, payload, _ in planned:
        try:
            saved, reason = client.store_freetext(payload)
            if saved:
                print(f"✔ Atualizado: #{t.ticket_number}")
                ok += 1
            else:
                print(f"✖ Não salvo: #{t.ticket_number} -> {reason}")
        except Exception as exc:
            print(f"✖ Erro em #{t.ticket_number}: {exc}")

    print(f"\n✅ Concluído: {ok}/{len(planned)} chamado(s) atualizado(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
