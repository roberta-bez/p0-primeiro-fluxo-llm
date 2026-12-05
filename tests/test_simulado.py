import os 
import unittest
from unittest.mock import patch

import httpx
from google.genai import errors

from src import main as app
from src.config import carregar_configuracao
from src.erros import ErroAplicacao
from src.llm_client import chamar_llm, traduzir_erro_api
from src.organizer import validar_entrada, validar_resposta

RESPOSTA_VALIDA = (
  "Cliente: Roberta\n"
  "Itens: 2 bolos de chocolate\n"
  "Data/Horário: sexta, de manhã\n"
  "Entrega/Retirada: retirada\n"
  "Observações: não informado"
)

class ErroFalso(Exception):
  """Imita um erro da API, que só precisa ter o atributo code."""
  def __init__(self, code):
    super().__init__(f"erro {code}")
    self.code = code

class TestConfiguracao(unittest.TestCase):
  @patch("src.config.load_dotenv")
  def test_credencial_ausente(self, _):
    with patch.dict(os.environ, {"GEMINI_MODEL": "modelo"}, clear=True):
      with self.assertRaises(ErroAplicacao) as ctx:
        carregar_configuracao()
    self.assertIn("GEMINI_API_KEY", str(ctx.exception))

  @patch("src.config.load_dotenv")
  def test_modelo_ausente(self, _):
    with patch.dict(os.environ, {"GEMINI_API_KEY": "x"}, clear=True):
      with self.assertRaises(ErroAplicacao) as ctx:
        carregar_configuracao()
    self.assertIn("GEMINI_MODEL", str(ctx.exception))

  @patch("src.config.load_dotenv")
  def test_configuracao_completa(self, _):
    ambiente = {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "modelo"}
    with patch.dict(os.environ, ambiente, clear=True):
      self.assertEqual(carregar_configuracao(), ("x", "modelo"))

class TestEntrada(unittest.TestCase):
  def test_entrada_vazia(self):
    with self.assertRaises(ErroAplicacao):
      validar_entrada("")

  def test_entrada_so_espacos(self):
    with self.assertRaises(ErroAplicacao):
      validar_entrada("  ")

  def test_entrada_valida(self):
    self.assertEqual(validar_entrada("  quero 1 bolo  "), "quero 1 bolo")

class TestResposta(unittest.TestCase):
  def test_resposta_vazia(self):
    with self.assertRaises(ErroAplicacao):
      validar_resposta("")

  def test_formato_inesperado(self):
    with self.assertRaises(ErroAplicacao):
      validar_resposta("Olá! Aqui está o seu pedido.")

  def test_campo_faltando(self):
    with self.assertRaises(ErroAplicacao):
      validar_resposta("Cliente: Roberta\nItens: 1 bolo")

  def test_resposta_valida(self):
    self.assertEqual(validar_resposta(RESPOSTA_VALIDA), RESPOSTA_VALIDA)

class TestTraducaoErroApi(unittest.TestCase):
  def test_codigos(self):
    casos = {
      401: "chave de API inválida",
      403: "chave de API inválida",
      404: "modelo não encontrado",
      429: "limite de uso",
      503: "indisponível",
    }
    for codigo, trecho in casos.items():
      with self.subTest(codigo=codigo):
        self.assertIn(trecho, traduzir_erro_api(ErroFalso(codigo)))

class TestChamadaLlm(unittest.TestCase):
  def _chamar_com_falha(self, falha):
    with patch("src.llm_client.genai.Client", side_effect=falha):
      with self.assertRaises(ErroAplicacao) as ctx:
        chamar_llm("chave", "modelo", {})
    return str(ctx.exception)

  def test_timeout(self):
    mensagem = self._chamar_com_falha(httpx.TimeoutException("lendo"))
    self.assertIn("não respondeu", mensagem)

  def test_falha_de_conexao(self):
    mensagem = self._chamar_com_falha(httpx.ConnectError("sem rede"))
    self.assertIn("falha de conexão", mensagem)

  def test_erro_inesperado(self):
    mensagem = self._chamar_com_falha(RuntimeError("algo"))
    self.assertIn("erro inesperado", mensagem)

def _erro(cls, codigo, status, msg):
    return cls(
        codigo,
        {"error": {"code": codigo, "status": status, "message": msg}}
  )

class TestCredencialSimulada(unittest.TestCase):
  def test_credencial_invalida(self):
    falha = _erro(errors.ClientError, 400, "INVALID_ARGUMENT", "API key not valid")
    with patch("src.llm_client.genai.Client", side_effect=falha):
      with self.assertRaises(ErroAplicacao) as ctx:
        chamar_llm("chave_falsa_123", "modelo", {})
    self.assertIn("chave de API inválida", str(ctx.exception))
    self.assertNotIn("chave_falsa_123", str(ctx.exception)) 

  def test_servico_indisponivel(self):
    falha = _erro(errors.ServerError, 503, "UNAVAILABLE", "overloaded")
    with patch("src.llm_client.genai.Client", side_effect=falha):
      with self.assertRaises(ErroAplicacao) as ctx:
        chamar_llm("chave", "modelo", {})
    self.assertIn("indisponível", str(ctx.exception))

class TestMain(unittest.TestCase):
  @patch("src.main.carregar_configuracao", side_effect=ErroAplicacao("variáveis de ambiente ausentes: GEMINI_API_KEY."))
  def test_encerra_com_codigo_1(self, _):
    with patch("builtins.print") as p:
      with self.assertRaises(SystemExit) as ctx:
        app.main()
    self.assertEqual(ctx.exception.code, 1)
    self.assertIn("Erro:", p.call_args[0][0])


if __name__ == "__main__":
  unittest.main()