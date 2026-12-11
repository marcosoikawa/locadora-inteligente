import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from openai import OpenAIError

from web import app


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.chat = TestClient(app)
        self.addCleanup(self.chat.close)
        self.create = AsyncMock(return_value=SimpleNamespace(status="completed", output_text="Proposta simulada."))
        app.state.client = SimpleNamespace(responses=SimpleNamespace(create=self.create))

    def test_preserva_turnos_e_encaminha_a_nova_pergunta(self):
        resposta = self.chat.post("/api/chat", json={
            "pergunta": "Para quatro dias.",
            "historico": [{"pergunta": "Preciso de um SUV.", "resposta": "Por quantos dias?"}],
        })
        self.assertEqual(resposta.json(), {"resposta": "Proposta simulada."})
        self.create.assert_awaited_once_with(input=[
            {"role": "user", "content": "Preciso de um SUV."},
            {"role": "assistant", "content": "Por quantos dias?"},
            {"role": "user", "content": "Para quatro dias."},
        ], store=False)

    def test_recusa_mensagem_em_branco_sem_chamar_agente(self):
        resposta = self.chat.post("/api/chat", json={"pergunta": "   ", "historico": []})
        self.assertEqual(resposta.status_code, 422)
        self.create.assert_not_awaited()

    def test_expõe_falha_do_agente_sem_vazar_detalhes(self):
        self.create.side_effect = OpenAIError("detalhe interno")
        with self.assertLogs("web", "ERROR"):
            resposta = self.chat.post("/api/chat", json={"pergunta": "Quero um SUV.", "historico": []})
        self.assertEqual(resposta.status_code, 502)
        self.assertNotIn("detalhe interno", resposta.text)
