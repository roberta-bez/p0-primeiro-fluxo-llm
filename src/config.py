import os
from dataclasses import dataclass, field
from dotenv import load_dotenv
from src.erros import ErroAplicacao

TEMPERATURA_PADRAO = 0.0
MAX_TOKENS_PADRAO = 1024
TIMEOUT_PADRAO = 30.0

@dataclass(frozen=True)
class Configuracao:
    api_key: str = field(repr=False)
    modelo: str
    temperatura: float = TEMPERATURA_PADRAO
    max_tokens: int = MAX_TOKENS_PADRAO
    timeout: float = TIMEOUT_PADRAO


def _ler_numero(nome, padrao, tipo, minimo, maximo=None):
    bruto = os.getenv(nome)
    if bruto is None or not bruto.strip():
        return padrao
    try:
        valor = tipo(bruto.strip())
    except ValueError:
        raise ErroAplicacao(f"{nome} deve ser um número válido.") from None
    if valor < minimo or (maximo is not None and valor > maximo):
        limite = f"entre {minimo} e {maximo}" if maximo is not None else f"maior ou igual a {minimo}"
        raise ErroAplicacao(f"{nome} deve estar {limite}.")
    return valor



def carregar_configuracao() -> tuple[str, str]:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    modelo = os.getenv("GEMINI_MODEL")
    faltando = [
        nome 
        for nome, valor in [("GEMINI_API_KEY", api_key), ("GEMINI_MODEL",   modelo)]
        if not valor
    ]
    if faltando:
        raise ErroAplicacao(
            f"variáveis de ambiente ausentes: {', '.join(faltando)}."
            " Copie .env.example para .env e preencha os valores."
        )
    return Configuracao(
        api_key=api_key,
        modelo=modelo,
        # [C04] Parâmetros ajustáveis sem tocar no código.
        temperatura=_ler_numero("GEMINI_TEMPERATURE", TEMPERATURA_PADRAO, float, 0.0, 2.0),
        max_tokens=_ler_numero("GEMINI_MAX_TOKENS", MAX_TOKENS_PADRAO, int, 1),
        timeout=_ler_numero("GEMINI_TIMEOUT", TIMEOUT_PADRAO, float, 1.0),
    )