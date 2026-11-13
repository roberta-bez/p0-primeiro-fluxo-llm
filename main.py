import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

INSTRUCAO = (
    "Você extrai dados de descrições de eventos. "
    "Responda exatamente neste formato, sem texto extra:\n"
    "Data: <data e horário, ou 'não informado'>\n"
    "Local: <local, ou 'não informado'>\n"
    "Assunto: <assunto do evento em poucas palavras, ou 'não informado'>\n"
    "Nunca invente informações que não estejam no texto."
)


def verificar_configuracao():
    faltando = [
        nome
        for nome, valor in [("GEMINI_API_KEY", API_KEY), ("GEMINI_MODEL", MODEL)]
        if not valor
    ]
    if faltando:
        print(f"Erro: variáveis de ambiente ausentes: {', '.join(faltando)}")
        print("Copie .env.example para .env e preencha os valores.")
        sys.exit(1)


def extrair_dados(texto: str) -> str:
    client = genai.Client(api_key=API_KEY)
    resposta = client.models.generate_content(
        model=MODEL,
        contents=texto,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCAO,
            temperature=0,
        ),
    )
    return (resposta.text or "").strip()


def main():
    verificar_configuracao()
    texto = input("Descreva o evento: ").strip()
    if not texto:
        print("Nenhuma entrada fornecida.")
        return
    try:
        print("\n" + extrair_dados(texto))
    except Exception as erro:
        print(f"Erro ao consultar o LLM: {erro}")


if __name__ == "__main__":
    main()