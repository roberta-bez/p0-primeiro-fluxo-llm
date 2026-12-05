from src.erros import ErroAplicacao


CAMPOS_ESPERADOS = [
    "Cliente:",
    "Itens:",
    "Data/Horário:",
    "Entrega/Retirada:",
    "Observações:",
]


def validar_entrada(texto: str) -> str:
    texto = texto.strip()
    if not texto:
        raise ErroAplicacao("a mensagem não pode estar vazia.")
    return texto


def validar_resposta(resposta: str) -> str:
    resposta = resposta.strip()
    if not resposta:
        raise ErroAplicacao("o modelo devolveu uma resposta vazia. Tente novamente.")
    ausentes = [campo for campo in CAMPOS_ESPERADOS if campo not in resposta]
    if ausentes:
        raise ErroAplicacao(
            "a resposta do modelo veio em formato inesperado "
            f"(campos ausentes: {', '.join(ausentes)}). Tente novamente."
        )
    return resposta