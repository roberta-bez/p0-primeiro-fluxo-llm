from google.genai import types

INSTRUCAO = (
    "Você ajuda a organizar pedidos recebidos por WhatsApp em um pequeno negócio. "
    "Extraia os dados da mensagem e responda exatamente neste formato, sem texto extra:\n"
    "Cliente: <nome, ou 'não informado'>\n"
    "Itens: <o que foi pedido e quantidades, ou 'não informado'>\n"
    "Data/Horário: <quando, ou 'não informado'>\n"
    "Entrega/Retirada: <entrega ou retirada; se houver endereço, inclua-o entre parênteses, ou 'não informado'>\n"
    "Observações: <pedidos especiais, ou 'não informado'>\n"
    "Nunca invente informações que não estejam no texto."
)


def preparar_solicitacao(texto: str, config) -> dict:
    return {
        "contents": texto,
        "config": types.GenerateContentConfig(
            system_instruction=INSTRUCAO,
            temperature=config.temperatura,
            max_output_tokens=config.max_tokens,
        ),
    }