import json
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

CATALOGO = json.loads(Path(__file__).with_name("catalogo.json").read_text(encoding="utf-8"))
GRUPOS = {item["grupo"]: item for item in CATALOGO}


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    acao: Literal["proposta", "catalogo", "saudacao", "fora_do_escopo"]
    dias: int | None
    retirada: str | None
    devolucao: str | None
    grupos: list[Literal["AM", "B", "BS", "EA", "CA", "SU", "SV", "SG"]]
    automatico: bool
    limite_diario_centavos: int | None
    limite_total_centavos: int | None
    pagamento: Literal["qualquer", "antecipado", "retirada"]


def reais(centavos: int) -> str:
    parte_inteira, resto = divmod(centavos, 100)
    return f"R$ {parte_inteira:,}".replace(",", ".") + f",{resto:02d}"


def periodo(pedido: Pedido) -> int | None:
    if pedido.dias is not None:
        return pedido.dias
    if pedido.retirada and pedido.devolucao:
        return (date.fromisoformat(pedido.devolucao) - date.fromisoformat(pedido.retirada)).days
    return None


def responder(pedido: Pedido) -> str:
    if pedido.acao == "saudacao":
        return ("Olá. Posso recomendar veículos e simular o custo da locação. "
                "Informe o período da viagem e, se desejar, o número de passageiros e suas preferências.")
    if pedido.acao == "fora_do_escopo":
        return ("Este atendimento é dedicado a simulações de locação de veículos. "
                "Não realizo reservas, pagamentos ou consultas de disponibilidade real.")
    if pedido.acao == "catalogo":
        return "Catálogo demonstrativo — diárias no pagamento antecipado:\n\n" + "\n".join(
            f"• {item['grupo']} — {item['categoria']}: {reais(item['antecipado'])}/dia"
            for item in CATALOGO
        ) + "\n\nOs modelos de cada grupo são exemplos; não há garantia de disponibilidade."

    try:
        dias = periodo(pedido)
    except ValueError:
        return "Por favor, confirme as datas de retirada e devolução para calcular a proposta."
    if dias is None:
        return "Para calcular a proposta, informe o número de diárias ou as datas de retirada e devolução."
    if not 1 <= dias <= 365:
        return "Informe um período de 1 a 365 diárias, com devolução após a retirada."
    if any(limite is not None and limite <= 0
           for limite in (pedido.limite_diario_centavos, pedido.limite_total_centavos)):
        return "Para aplicar o orçamento, informe um limite maior que zero."

    meios = ("antecipado", "retirada") if pedido.pagamento == "qualquer" else (pedido.pagamento,)
    diarios = "diária" if dias == 1 else "diárias"
    blocos = [f"Proposta simulada · {dias} {diarios}"]
    for codigo in dict.fromkeys(pedido.grupos):
        carro = GRUPOS[codigo]
        if pedido.automatico and not carro["automatico"]:
            continue
        precos = []
        for meio in meios:
            diaria = carro[meio]
            total = diaria * dias
            if pedido.limite_diario_centavos is not None and diaria > pedido.limite_diario_centavos:
                continue
            if pedido.limite_total_centavos is not None and total > pedido.limite_total_centavos:
                continue
            modalidade = "Pagamento antecipado" if meio == "antecipado" else "Pagamento na retirada"
            precos.append(f"{modalidade}: {reais(diaria)}/dia · total de {reais(total)}")
        if precos:
            modelos = ", ".join(carro["modelos"])
            blocos.append(
                f"{len(blocos)}. {carro['categoria']} · Grupo {codigo}\n"
                f"{carro['perfil']}\nModelos de referência: {modelos} ou similares.\n" + "\n".join(precos)
            )
        if len(blocos) == 4:
            break
    if len(blocos) == 1:
        return ("Não encontrei uma opção no catálogo simulado que atenda aos critérios informados. "
                "Você pode indicar um grupo alternativo ou ajustar o orçamento ou as preferências.")
    blocos.append("Valores fictícios, sem taxas, proteções ou opcionais. Esta simulação não confirma disponibilidade nem constitui reserva.")
    return "\n\n".join(blocos)
