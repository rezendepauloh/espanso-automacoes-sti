#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes unitários para o script scripts/kando/automacao/organizar_provas.ps1."""

import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "kando" / "automacao" / "organizar_provas.ps1"


class TestOrganizarProvas(unittest.TestCase):
    def setUp(self):
        self.pwsh = shutil.which("pwsh") or shutil.which("powershell")
        if not self.pwsh:
            self.skipTest("PowerShell (pwsh/powershell) não encontrado no ambiente.")

    def test_script_exists(self):
        self.assertTrue(SCRIPT_PATH.exists(), f"Script não encontrado: {SCRIPT_PATH}")

    def test_organizes_matching_pdfs_by_mtime_and_ignores_others(self):
        with tempfile.TemporaryDirectory() as tmp:
            origem = Path(tmp) / "Downloads"
            destino = Path(tmp) / "Provas"
            origem.mkdir()
            destino.mkdir()

            # Arquivos que DEVEM ser movidos
            f_chamado = origem / "Chamado 46467725.pdf"
            f_solicitacao = origem / "Solicitação_ 126332 - 1797621554162.pdf"
            f_chamado.write_bytes(b"%PDF-1.4 chamado")
            f_solicitacao.write_bytes(b"%PDF-1.4 solicitacao")

            # Define datas de modificação distintas (Março/2025 e Dezembro/2026)
            ts_mar_2025 = datetime(2025, 3, 15, 10, 30).timestamp()
            ts_dez_2026 = datetime(2026, 12, 18, 16, 45).timestamp()
            os.utime(f_chamado, (ts_mar_2025, ts_mar_2025))
            os.utime(f_solicitacao, (ts_dez_2026, ts_dez_2026))

            # Arquivos que NÃO devem ser movidos
            f_outro_pdf = origem / "relatorio.pdf"
            f_txt = origem / "Chamado 999.txt"
            f_outro_pdf.write_bytes(b"%PDF-1.4 outro")
            f_txt.write_text("ignorar", encoding="utf-8")

            proc = subprocess.run(
                [
                    self.pwsh,
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(SCRIPT_PATH),
                    "-Origem",
                    str(origem),
                    "-Destino",
                    str(destino),
                    "-Silencioso",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, f"Erro ao executar script: {proc.stderr}\n{proc.stdout}")

            # Verifica que os PDFs de chamados foram movidos para Ano/MM - Mes
            dest_chamado = destino / "2025" / "03 - Março" / "Chamado 46467725.pdf"
            dest_solicitacao = destino / "2026" / "12 - Dezembro" / "Solicitação_ 126332 - 1797621554162.pdf"
            self.assertTrue(dest_chamado.exists(), f"Esperado em {dest_chamado}")
            self.assertTrue(dest_solicitacao.exists(), f"Esperado em {dest_solicitacao}")
            self.assertFalse(f_chamado.exists())
            self.assertFalse(f_solicitacao.exists())

            # Verifica que os demais arquivos permaneceram intocados
            self.assertTrue(f_outro_pdf.exists())
            self.assertTrue(f_txt.exists())


if __name__ == "__main__":
    unittest.main()
