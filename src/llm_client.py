import httpx
from google import genai
from google.genai import errors, types
from src.erros import ErroAplicacao

TIMEOUT_SEGUNDOS = 30

def traduzir_erro_api(erro: errors.APIError) -> str:
    codigo = getattr(erro, "code", None)
    mensagem = str(erro).lower()
    if codigo in (401, 403) or "api key" in mensagem:
        return "chave de API inválida ou sem permissão. Verifique o GEMINI_API_KEY no .env."
    if codigo == 404:
        return "modelo não encontrado. Verifique o GEMINI_MODEL no .env."
    if codigo == 429:
        return "limite de uso de serviço atingindo. Tente novamente em alguns instantes."
    if codigo is not None and codigo >= 500:
        return "o serviço do Gemini está indisponível no momento. Tente novamente mais tarde."
    return f"o serviço recusou a solicitação (código {codigo})."


def chamar_llm(api_key: str, modelo: str, solicitacao: dict) -> str:
    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(TIMEOUT_SEGUNDOS * 1000)),
        )
        resposta = client.models.generate_content(model=modelo, **solicitacao)
        return resposta.text or ""
    except httpx.TimeoutException:
        raise ErroAplicacao(
            f"o serviço não respondeu em {TIMEOUT_SEGUNDOS} segundos. Tente novamente."
        ) from None
    except httpx.TransportError:
        raise ErroAplicacao(
            "falha de conexão. Verifique sua internet e tente novamente."
        ) from None
    except errors.APIError as erro:
        raise ErroAplicacao(traduzir_erro_api(erro)) from None
    except Exception as erro:
        raise ErroAplicacao(
            f"erro inesperado ao consultar o LMM ({type(erro).__name__})."
        ) from None
