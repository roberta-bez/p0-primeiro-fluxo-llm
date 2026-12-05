import logging

from src.erros import ErroAplicacao

log = logging.getLogger("pedidos")

CAMPOS_ESPERADOS = [
    "Cliente:",
    "Itens:",
    "Data/Horário:",
    "Entrega/Retirada:",
    "Observações:",
]


def validar_entrada(texto: str) -> str:
    """Recusa entrada vazia antes de qualquer chamada ao modelo."""
    texto = texto.strip()
    if not texto:
        log.warning("entrada rejeitada: vazia")
        raise ErroAplicacao("a mensagem não pode estar vazia.")
    return texto


def validar_resposta(resposta: str) -> str:
    """Confere a resposta do modelo e registra só o motivo da rejeição.

    Nunca vai para o log o texto da resposta nem os campos ausentes
    com seu conteúdo: o pedido contém nome e endereço (dado pessoal).
    """
    resposta = resposta.strip()
    if not resposta:
        log.warning("resposta rejeitada: vazia")
        raise ErroAplicacao("o modelo devolveu uma resposta vazia. Tente novamente.")
    ausentes = [campo for campo in CAMPOS_ESPERADOS if campo not in resposta]
    if ausentes:
        log.warning("resposta rejeitada: campos ausentes (%d)", len(ausentes))
        raise ErroAplicacao(
            "a resposta do modelo veio em formato inesperado "
            f"(campos ausentes: {', '.join(ausentes)}). Tente novamente."
        )
    return resposta