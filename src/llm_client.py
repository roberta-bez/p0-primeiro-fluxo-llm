import logging
import time

import httpx
from google import genai
from google.genai import errors, types

from src.erros import ErroAplicacao

log = logging.getLogger("pedidos")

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


def chamar_llm(config, solicitacao: dict) -> str:
    inicio = time.perf_counter()
    try:
        client = genai.Client(
            api_key=config.api_key,
            http_options=types.HttpOptions(timeout=int(config.timeout * 1000)),
        )
        resposta = client.models.generate_content(model=config.modelo, **solicitacao)
        texto = resposta.text or ""
        uso = getattr(resposta, "usage_metadata", None)
        tokens = getattr(uso, "total_token_count", None)
        log.info(
            "chamada concluída em %.2fs; resposta com %d caracteres; tokens=%s",
            time.perf_counter() - inicio, len(texto), tokens,
        )
        return texto
    except httpx.TimeoutException:
        log.error("timeout após %.1fs", config.timeout)
        raise ErroAplicacao(
            f"o serviço não respondeu em {config.timeout:g} segundos. Tente novamente."
        ) from None
    except httpx.TransportError:
        log.error("falha de conexão")
        raise ErroAplicacao(
            "falha de conexão. Verifique sua internet e tente novamente."
        ) from None
    except errors.APIError as erro:
        log.error("erro da API (código %s)", getattr(erro, "code", None))
        raise ErroAplicacao(traduzir_erro_api(erro)) from None
    except Exception as erro:
        log.error("erro inesperado (%s)", type(erro).__name__)
        raise ErroAplicacao(
            f"erro inesperado ao consultar o LLM ({type(erro).__name__})."
        ) from None