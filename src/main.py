import sys
from src.config import carregar_configuracao
from src.erros import ErroAplicacao
from src.llm_client import chamar_llm
from src.organizer import validar_entrada, validar_resposta
from src.prompt import preparar_solicitacao


def ler_entrada() -> str:
    return input("Cole a mensagem do cliente: ")

def exibir_resultado(resposta: str) -> None:
    print("\n" + resposta)


def main() -> None:
    try:
        api_key, modelo = carregar_configuracao()
        texto = validar_entrada(ler_entrada())
        solicitacao = preparar_solicitacao(texto)
        resposta = validar_resposta(
            chamar_llm(api_key, modelo, solicitacao)
        )
        exibir_resultado(resposta)
    except ErroAplicacao as erro:
        print(f"Erro: {erro}")
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        print("\nEntrada cancelda.")
        sys.exit(1)

if __name__ == "__main__":
    main()