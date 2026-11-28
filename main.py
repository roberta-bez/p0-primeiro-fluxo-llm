import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

INSTRUCAO = (
    "Você ajuda a organizar pedidos recebidos por WhatsApp em um pequeno negócio. "
    "Extraia os dados da mensagem e responda exatamente neste formato, sem texto extra:\n"
    "Cliente: <nome, ou 'não informado'>\n"
    "Itens: <o que foi pedido e quantidades, ou 'não informado'>\n"
    "Data/Horário: <quando, ou 'não informado'>\n"
    "Entrega/Retirada: <entrega, retirada ou 'não informado'>\n"
    "Observações: <pedidos especiais, ou 'não informado'>\n"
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
    texto = input("Cole a mensagem do cliente: ").strip()
    if not texto:
        print("Nenhuma entrada fornecida.")
        return
    try:
        print("\n" + extrair_dados(texto))
    except Exception as erro:
        print(f"Erro ao consultar o LLM: {erro}")


if __name__ == "__main__":
    main()