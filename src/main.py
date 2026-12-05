import sys

from src.config import carregar_configuracao
from src.erros import ErroAplicacao
from src.llm_client import chamar_llm
from src.logger import configurar_logger
from src.organizer import validar_entrada, validar_resposta
from src.prompt import preparar_solicitacao


def ler_entrada() -> str:
    return input("Cole a mensagem do cliente: ")

def exibir_resultado(resposta: str) -> None:
    print("\n" + resposta)


def main() -> None:
    log = configurar_logger()
    log.info("execução iniciada")
    try:
        config = carregar_configuracao()
        # Só parâmetros não sensíveis vão para o log. A chave nunca.
        log.info(
            "configuração carregada: modelo=%s temperatura=%s max_tokens=%s timeout=%s",
            config.modelo, config.temperatura, config.max_tokens, config.timeout,
        )
        texto = validar_entrada(ler_entrada())
        # Registra só o tamanho da entrada, nunca o conteúdo.
        log.info("entrada validada (%d caracteres)", len(texto))
        solicitacao = preparar_solicitacao(texto, config)
        resposta = validar_resposta(chamar_llm(config, solicitacao))
        exibir_resultado(resposta)
        log.info("execução concluída com sucesso")
    except ErroAplicacao as erro:
        # ErroAplicacao tem mensagem controlada por nós, sem segredos.
        log.error("execução encerrada com erro: %s", erro)
        print(f"Erro: {erro}")
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        # Cancelar não deve mostrar traceback.
        log.warning("execução cancelada pelo usuário")
        print("\nEntrada cancelada.")
        sys.exit(1)

if __name__ == "__main__":
    main()