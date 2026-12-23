"""Endereço aberto pelo navegador no print do calendário."""

import unittest
from unittest.mock import MagicMock, patch

from nvr_audit_engine.nvr.web import captura


class EnderecoDaCapturaTests(unittest.TestCase):
    def url_aberta(self, endereco, esquema):
        with (
            patch.object(captura, "sync_playwright") as playwright,
            patch.object(captura, "NVR_SCHEME", esquema),
            patch.object(captura, "logger"),
        ):
            page = MagicMock()
            page.goto.side_effect = RuntimeError("para depois de abrir")
            navegador = playwright.return_value.start.return_value.chromium.launch.return_value
            navegador.new_page.return_value = page
            self.assertIsNone(
                captura.capturar_print_nvr(endereco, "Escola A", 2026, 10, headless=True)
            )
        return page.goto.call_args.args[0]

    def test_respeita_o_esquema_configurado_e_o_do_endereco(self):
        self.assertEqual(self.url_aberta("192.0.2.20", "http"), "http://192.0.2.20")
        self.assertEqual(self.url_aberta("192.0.2.20", "https"), "https://192.0.2.20")
        self.assertEqual(self.url_aberta("https://nvr.local:444", "http"), "https://nvr.local:444")


if __name__ == "__main__":
    unittest.main()
