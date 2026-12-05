import os
from dotenv import load_dotenv
from src.erros import ErroAplicacao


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
    return api_key, modelo