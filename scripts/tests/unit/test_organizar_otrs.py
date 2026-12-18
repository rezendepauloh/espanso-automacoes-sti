#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes unitários offline para scripts/kando/automacao/organizar_otrs.py."""

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "kando" / "automacao"))

import organizar_otrs as mod  # noqa: E402


SAMPLE_QUEUE_HTML = """
<table class="TableSmall">
  <tr class="MasterAction">
    <td><a href="/otrs/index.pl?Action=AgentTicketZoom;TicketID=465124">46464731</a></td>
    <td><div title="[GARANTIA] CPUs para garantia">[GARANTIA] CPUs para garantia</div></td>
    <td>CETI::STI::Nível 1::Manutenção::Garantia</td>
  </tr>
  <tr class="MasterAction">
    <td><a href="/otrs/index.pl?Action=AgentTicketZoom;TicketID=465999">46467511</a></td>
    <td><div title="Alteração de layout - 2ª PJ Bela Vista - STI">Alteração de layout - 2ª PJ Bela Vista - STI</div></td>
    <td>CETI::STI::Nível 1::Manutenção</td>
  </tr>
</table>
"""

SAMPLE_FREETEXT_HTML = """
<form name="compose" action="/otrs/index.pl" method="post">
  <input type="hidden" name="ChallengeToken" value="tok123" />
  <input type="hidden" name="TicketID" value="465999" />
  <input type="hidden" name="FormID" value="999.111" />
  <input type="text" name="Title" value="Alteração de layout - 2ª PJ Bela Vista - STI" />
  <select name="TypeID">
    <option value="">-</option>
    <option value="1" selected="selected">Incidente</option>
    <option value="9">[STI] - Solicitação de Serviços</option>
  </select>
  <select name="ServiceID">
    <option value="" selected="selected">-</option>
    <option value="928">050203. Instalação após mudança de local</option>
    <option value="950">Acionar garantia</option>
    <option value="960">Telefone</option>
  </select>
  <select name="SLAID">
    <option value="" selected="selected">-</option>
    <option value="2">Conforme planejado</option>
  </select>
  <select name="NewPriorityID">
    <option value="2" selected="selected">2 - Baixo</option>
    <option value="3">3 - Médio</option>
  </select>
  <select name="DynamicField_Unidade">
    <option value="" selected="selected">-</option>
    <option value="CampoGrandeDMP">Campo Grande - DMP</option>
    <option value="CampoGrandePGJ">Campo Grande - PGJ</option>
    <option value="CampoGrandeRicardoBrandao">Campo Grande - Ricardo Brandão</option>
    <option value="BelaVista">Bela Vista</option>
  </select>
</form>
"""


class TestOrganizarOtrs(unittest.TestCase):
    def test_classify_ticket_rules(self):
        self.assertEqual(mod.classify_ticket("Alteração de layout - 2ª PJ"), "MUDANÇA")
        self.assertEqual(mod.classify_ticket("CPUs para garantia"), "GARANTIA")
        self.assertEqual(mod.classify_ticket("Telefone não funciona"), "TELEFONIA FIXA")
        self.assertEqual(mod.classify_ticket("Envio de computadores para doação"), "DOAÇÃO")
        self.assertEqual(mod.classify_ticket("Configuração de CPUs"), "CONFIGURAÇÃO")

    def test_build_tagged_title_preserves_existing_tag_and_cleans_noise(self):
        self.assertEqual(
            mod.build_tagged_title("[GARANTIA] CPUs para garantia", "GARANTIA", normalize_case=False),
            "[GARANTIA] CPUs para garantia",
        )
        self.assertEqual(
            mod.build_tagged_title("Telefone não funciona", "TELEFONIA FIXA", normalize_case=False),
            "[TELEFONIA FIXA] Telefone não funciona",
        )
        self.assertEqual(
            mod.build_tagged_title("Alteração de layout - 2ª PJ Bela Vista - STI", "MUDANÇA", normalize_case=False),
            "[MUDANÇA] 2ª PJ Bela Vista",
        )
        self.assertEqual(
            mod.normalize_institutional_terms("Pgj - transportes - Decom - Coordenação ci - seplange - gabinete da 1ª pj - ricardo brandão 2"),
            "PGJ - TRANSPORTE - DECOM - Coordenação CI - SEPLANGE - Gabinete da 1ª PJ - Ricardo Brandão 2",
        )

    def test_generic_title_detection_and_summary(self):
        self.assertTrue(mod.is_generic_title("URGENTE"))
        self.assertTrue(mod.is_generic_title("Urgente!"))
        self.assertFalse(mod.is_generic_title("Telefone não funciona"))
        portal_desc = (
            "Telefone/Ramal: 2831\n"
            "Título do Pedido: URGENTE\n"
            "Descrição do Pedido: Existem fiacoes da minha maquina que estao com mau-contato.\n"
            "Desde ja, agradeco."
        )
        clean_desc = mod.extract_request_description(portal_desc)
        summary = mod.summarize_description_to_title(clean_desc)
        self.assertEqual(summary, "Existem fiacoes da minha maquina que estao com mau-contato")
        self.assertEqual(mod.classify_ticket(summary, "", clean_desc), "MANUTENÇÃO")

    def test_parse_queue_tickets(self):
        tickets = mod.parse_queue_tickets(SAMPLE_QUEUE_HTML)
        self.assertEqual(len(tickets), 2)
        self.assertEqual(tickets[0].ticket_id, "465124")
        self.assertEqual(tickets[1].ticket_number, "46467511")
        self.assertIn("Manutenção", tickets[1].queue)

    def test_prepare_freetext_payload_applies_defaults_and_service(self):
        payload, changes = mod.prepare_freetext_payload(
            SAMPLE_FREETEXT_HTML,
            new_title="[MUDANÇA] 2ª PJ Bela Vista",
            tag="MUDANÇA",
        )
        self.assertEqual(payload["Action"], "AgentTicketFreeText")
        self.assertEqual(payload["Subaction"], "Store")
        self.assertEqual(payload["Title"], "[MUDANÇA] 2ª PJ Bela Vista")
        self.assertEqual(payload["TypeID"], "9")
        self.assertEqual(payload["NewPriorityID"], "3")
        self.assertEqual(payload["ServiceID"], "928")
        self.assertEqual(payload["SLAID"], "2")
        self.assertEqual(payload["DynamicField_Unidade"], "BelaVista")
        self.assertIn("Title", changes)
        self.assertIn("TypeID", changes)
        self.assertIn("ServiceID", changes)
        self.assertEqual(changes["DynamicField_Unidade"], "Bela Vista")


if __name__ == "__main__":
    unittest.main()
