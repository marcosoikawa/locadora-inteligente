import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "locadora-inteligente"))
from propostas import Pedido, responder


def pedido(**kwargs):
    return Pedido.model_validate({
        "acao": "proposta",
        "dias": 3,
        "retirada": None,
        "devolucao": None,
        "grupos": ["AM"],
        "automatico": False,
        "limite_diario_centavos": None,
        "limite_total_centavos": None,
        "pagamento": "qualquer",
        **kwargs,
    })


class PropostaTest(unittest.TestCase):
    def test_datas_calculam_totais_das_duas_modalidades(self):
        resultado = responder(pedido(dias=None, retirada="2027-01-30", devolucao="2027-02-02"))
        self.assertIn("3 diárias", resultado)
        self.assertIn("R$ 59,44/dia · total de R$ 178,32", resultado)
        self.assertIn("R$ 60,65/dia · total de R$ 181,95", resultado)
        self.assertIn("não confirma disponibilidade", resultado)

    def test_orcamento_fixa_modalidade_e_descarta_grupos_incompativeis(self):
        resultado = responder(pedido(grupos=["SV", "CA", "EA"], automatico=True, limite_total_centavos=25668))
        self.assertIn("Grupo CA", resultado)
        self.assertIn("Grupo EA", resultado)
        self.assertNotIn("Grupo SV", resultado)
        self.assertNotIn("Pagamento na retirada", resultado)

    def test_informa_quando_nenhuma_tarifa_atende_ao_teto(self):
        resultado = responder(pedido(pagamento="retirada", limite_diario_centavos=6000))
        self.assertIn("Não encontrei", resultado)
        self.assertNotIn("R$", resultado)

    def test_solicita_periodo_sem_inventar_diarias(self):
        self.assertIn("informe o número de diárias", responder(pedido(dias=None)))
        self.assertIn("devolução após a retirada", responder(
            pedido(dias=None, retirada="2027-02-02", devolucao="2027-02-01")
        ))
