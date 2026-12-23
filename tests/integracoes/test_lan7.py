"""Fechamento da OS no 7LAN: só conta como fechada depois da resposta do servidor."""

import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from nvr_audit_engine.integracoes import lan7

SITE = "https://ticket.exemplo.com.br"


class PaginaFalsa:
    """Página em que cada espera avança o relógio e dispara os eventos agendados."""

    def __init__(self, eventos):
        self.url = f"{SITE}/tickets/1"
        self.eventos = eventos  # [(instante em ms, evento, objeto)]
        self.ouvintes = {}
        self.agora = 0
        self.cliques = []

    def on(self, evento, ouvinte):
        self.ouvintes[evento] = ouvinte

    def remove_listener(self, evento, ouvinte):
        assert self.ouvintes.pop(evento) is ouvinte

    def click(self, seletor):
        self.cliques.append(seletor)

    def wait_for_timeout(self, ms):
        ate = self.agora + ms
        for instante, evento, objeto in self.eventos:
            if self.agora < instante <= ate:
                self.ouvintes[evento](objeto)
        self.agora = ate


def requisicao(caminho="/api/appointments", metodo="POST", site=SITE):
    return SimpleNamespace(method=metodo, url=f"{site}{caminho}")


def resposta(req, status=200):
    return SimpleNamespace(request=req, status=status)


class ConfirmarGravacaoTests(unittest.TestCase):
    def confirmar(self, eventos):
        page = PaginaFalsa(eventos)
        try:
            lan7._clicar_e_confirmar_gravacao(page, "botao")
        finally:
            self.assertEqual(page.cliques, ["botao"])
            self.assertEqual(page.ouvintes, {})  # não deixa ouvinte para trás
        return page

    def test_espera_a_resposta_da_gravacao(self):
        req = requisicao()
        page = self.confirmar([(100, "request", req), (8000, "response", resposta(req, 201))])

        self.assertGreaterEqual(page.agora, 8000)

    def test_espera_gravacoes_em_cadeia(self):
        apontamento, fechamento = requisicao(), requisicao("/api/tickets/1", "PATCH")
        page = self.confirmar([
            (100, "request", apontamento),
            (500, "response", resposta(apontamento)),
            (1200, "request", fechamento),
            (6000, "response", resposta(fechamento)),
        ])

        self.assertGreaterEqual(page.agora, 6000)

    def test_api_em_subdominio_irmao_conta(self):
        req = requisicao(site="https://api.exemplo.com.br")

        self.confirmar([(100, "request", req), (300, "response", resposta(req))])

    def test_erro_queda_ou_silencio_nao_confirmam(self):
        req = requisicao()
        leitura = requisicao(metodo="GET")
        de_fora = requisicao(site="https://metricas.exemplo.net")
        casos = {
            "HTTP 422": [(100, "request", req), (300, "response", resposta(req, 422))],
            "requisição interrompida": [(100, "request", req), (300, "requestfailed", req)],
            "sem resposta no prazo": [(100, "request", req)],
            "nenhuma gravação foi enviada": [
                (100, "request", leitura), (200, "response", resposta(leitura)),
                (100, "request", de_fora), (200, "response", resposta(de_fora)),
            ],
        }
        for mensagem, eventos in casos.items():
            with self.subTest(mensagem), self.assertRaisesRegex(
                lan7.GravacaoNaoConfirmada, mensagem
            ):
                self.confirmar(eventos)


class FechamentoTests(unittest.TestCase):
    def criar(self, confirmacao, **opcoes):
        with (
            tempfile.NamedTemporaryFile(suffix=".png") as evidencia,
            patch.object(lan7, "sync_playwright", MagicMock()),
            patch.object(lan7, "_clicar_e_confirmar_gravacao", side_effect=confirmacao),
            patch.object(lan7, "logger"),
        ):
            return lan7.criar_ticket_7lan("Escola A", evidencia.name, **opcoes)

    def test_operador_que_recusa_criar_a_os_marca_cancelada(self):
        resultado = self.criar(None, confirmar=lambda pergunta: False)

        self.assertTrue(resultado.cancelada)
        self.assertFalse(resultado.salvar_clicado or resultado.criada)

    def test_gravacao_confirmada_conclui_a_os(self):
        self.assertTrue(self.criar(None).concluida)

    def test_gravacao_nao_confirmada_deixa_a_os_como_aberta(self):
        resultado = self.criar(lan7.GravacaoNaoConfirmada("HTTP 500"))

        self.assertTrue(resultado.criada and resultado.anexada)
        self.assertFalse(resultado.fechada or resultado.concluida)
        self.assertEqual(resultado.erro, "HTTP 500")


if __name__ == "__main__":
    unittest.main()
