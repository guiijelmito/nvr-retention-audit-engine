"""Caminhos lidos do ambiente."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


class PastaEvidenciasTests(unittest.TestCase):
    def pasta(self, valor: str, cwd: str) -> Path:
        """PASTA_EVIDENCIAS calculada por um processo iniciado em `cwd`."""
        ambiente = {
            **os.environ, "PASTA_EVIDENCIAS": valor, "PYTHONPATH": str(RAIZ), "PYTHONUTF8": "1",
        }
        resultado = subprocess.run(
            [sys.executable, "-c",
             "from nvr_audit_engine import config; print(config.PASTA_EVIDENCIAS)"],
            cwd=cwd, env=ambiente, capture_output=True, text=True, encoding="utf-8", check=True,
        )
        return Path(resultado.stdout.strip())

    def test_relativa_parte_da_raiz_do_projeto_e_absoluta_e_mantida(self):
        with tempfile.TemporaryDirectory() as outra_pasta:
            absoluta = Path(outra_pasta) / "evidencias"
            casos = {
                "Evidencias_NVR_escolas": RAIZ / "Evidencias_NVR_escolas",
                "": RAIZ / "Evidencias_NVR_escolas",
                str(absoluta): absoluta,
            }
            for valor, esperado in casos.items():
                with self.subTest(valor=valor):
                    self.assertEqual(self.pasta(valor, outra_pasta), esperado)


if __name__ == "__main__":
    unittest.main()
