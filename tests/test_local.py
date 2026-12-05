import logging
import os
import unittest
from unittest.mock import patch

from src.config import Configuracao, carregar_configuracao
from src.erros import ErroAplicacao
from src.main import main
from src.prompt import preparar_solicitacao

RESPOSTA_VALIDA = (
    "Cliente: Roberta\nItens: 2 bolos\nData/Horário: sexta\n"
    "Entrega/Retirada: retirada\nObservações: não informado"
)
BASE = {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "modelo"}


class TestParametrosConfiguraveis(unittest.TestCase):
    @patch("src.config.load_dotenv")
    def test_padroes(self, _):
        with patch.dict(os.environ, BASE, clear=True):
            c = carregar_configuracao()
        self.assertEqual((c.temperatura, c.max_tokens, c.timeout), (0.0, 1024, 30.0))

    @patch("src.config.load_dotenv")
    def test_valores_do_ambiente(self, _):
        amb = {**BASE, "GEMINI_TEMPERATURA": "x", "GEMINI_TEMPERATURE": "0.5",
               "GEMINI_MAX_TOKENS": "200", "GEMINI_TIMEOUT": "10"}
        with patch.dict(os.environ, amb, clear=True):
            c = carregar_configuracao()
        self.assertEqual((c.temperatura, c.max_tokens, c.timeout), (0.5, 200, 10.0))

    @patch("src.config.load_dotenv")
    def test_valor_nao_numerico(self, _):
        with patch.dict(os.environ, {**BASE, "GEMINI_MAX_TOKENS": "abc"}, clear=True):
            with self.assertRaises(ErroAplicacao):
                carregar_configuracao()

    @patch("src.config.load_dotenv")
    def test_fora_do_intervalo(self, _):
        with patch.dict(os.environ, {**BASE, "GEMINI_TEMPERATURE": "9"}, clear=True):
            with self.assertRaises(ErroAplicacao):
                carregar_configuracao()


class TestPreparacaoDaSolicitacao(unittest.TestCase):
    def test_usa_parametros_da_configuracao(self):
        config = Configuracao("k", "m", 0.7, 300, 30.0)
        sol = preparar_solicitacao("quero 1 bolo", config)
        self.assertEqual(sol["contents"], "quero 1 bolo")
        self.assertEqual(sol["config"].temperature, 0.7)
        self.assertEqual(sol["config"].max_output_tokens, 300)


class TestLogsSemDadosSensiveis(unittest.TestCase):
    @patch("src.config.load_dotenv")
    @patch("src.main.exibir_resultado")
    @patch("src.main.chamar_llm", return_value=RESPOSTA_VALIDA)
    @patch("src.main.ler_entrada", return_value="Oi, sou a Júlia, quero 3 tortas")
    @patch("src.main.configurar_logger", return_value=logging.getLogger("pedidos"))
    def test_log_nao_expoe_chave_nem_entrada(self, _log, _entrada, _llm, _exibir, _env):
        amb = {"GEMINI_API_KEY": "SEGREDO123", "GEMINI_MODEL": "modelo"}
        with patch.dict(os.environ, amb, clear=True):
            with self.assertLogs("pedidos", level="DEBUG") as capturado:
                main()
        texto_log = "\n".join(capturado.output)
        self.assertNotIn("SEGREDO123", texto_log)
        self.assertNotIn("Júlia", texto_log)
        self.assertIn("execução concluída", texto_log)


if __name__ == "__main__":
    unittest.main()