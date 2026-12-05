import logging
import os
import unittest
from unittest.mock import MagicMock, patch

import httpx
from google.genai import errors

from src import main as app
from src.config import Configuracao, carregar_configuracao
from src.erros import ErroAplicacao
from src.llm_client import chamar_llm, traduzir_erro_api
from src.organizer import validar_entrada, validar_resposta

CONFIG = Configuracao("chave", "modelo", 0.0, 1024, 30.0)

RESPOSTA_VALIDA = (
  "Cliente: Roberta\n"
  "Itens: 2 bolos de chocolate\n"
  "Data/Horário: sexta, de manhã\n"
  "Entrega/Retirada: retirada\n"
  "Observações: não informado"
)

RESPOSTA_PESSOAL = RESPOSTA_VALIDA.replace("Roberta", "Maria Silva")


class ErroFalso(Exception):
  """Imita um erro da API, que só precisa ter o atributo code."""
  def __init__(self, code):
    super().__init__(f"erro {code}")
    self.code = code

def _erro(cls, codigo, status, msg):
    return cls(
        codigo,
        {"error": {"code": codigo, "status": status, "message": msg}}
  )

def _carregar(**extra):
  """[CONFIG] Carrega a configuração com um ambiente controlado."""
  ambiente = {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "modelo", **extra}
  with patch("src.config.load_dotenv"):
    with patch.dict(os.environ, ambiente, clear=True):
      return carregar_configuracao()
    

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

  def test_configuracao_completa(self):
    config = _carregar()
    self.assertEqual((config.api_key, config.modelo), ("x", "modelo"))

  def test_usa_valores_padrao(self):
    config = _carregar()
    self.assertEqual((config.temperatura, config.max_tokens, config.timeout), (0.0, 1024, 30.0))

  def test_sobrescreve_pelo_env(self):
    config = _carregar(GEMINI_TEMPERATURE="0.3", GEMINI_MAX_TOKENS="512", GEMINI_TIMEOUT="10")
    self.assertEqual((config.temperatura, config.max_tokens, config.timeout), (0.3, 512, 10.0))

  def test_valores_invalidos(self):
    casos = [
      ("GEMINI_TEMPERATURE", "5"),
      ("GEMINI_TEMPERATURE", "-1"),
      ("GEMINI_TEMPERATURE", "quente"),
      ("GEMINI_MAX_TOKENS", "0"),
      ("GEMINI_MAX_TOKENS", "muitos"),
      ("GEMINI_TIMEOUT", "0"),
      ("GEMINI_TIMEOUT", "-5"),
      ("GEMINI_TIMEOUT", "rapido"),
    ]
    for nome, valor in casos:
      with self.subTest(nome=nome, valor=valor):
        with self.assertRaises(ErroAplicacao) as ctx:
          _carregar(**{nome: valor})
        self.assertIn(nome, str(ctx.exception))

  def test_repr_nao_expoe_chave(self):
    # [C03] Se alguém imprimir a configuração, a chave não pode aparecer.
    config = Configuracao("CHAVE_SECRETA", "modelo", 0.0, 1024, 30.0)
    self.assertNotIn("CHAVE_SECRETA", repr(config))

class TestEntrada(unittest.TestCase):
  """ Entrada vazia é recusada antes de qualquer chamada ao modelo."""
  def test_entrada_vazia(self):
    with self.assertRaises(ErroAplicacao):
      validar_entrada("")

  def test_entrada_so_espacos(self):
    with self.assertRaises(ErroAplicacao):
      validar_entrada("  ")

  def test_entrada_valida(self):
    self.assertEqual(validar_entrada("  quero 1 bolo  "), "quero 1 bolo")

class TestResposta(unittest.TestCase):
  """Resposta vazia ou fora do formato é tratada."""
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
        chamar_llm(CONFIG, {})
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

  def test_timeout_usa_valor_da_config(self):
    config = Configuracao("chave", "modelo", 0.0, 1024, 5.0)
    with patch("src.llm_client.genai.Client", side_effect=httpx.TimeoutException("x")):
      with self.assertRaises(ErroAplicacao) as ctx:
        chamar_llm(config, {})
    self.assertIn("5 segundos", str(ctx.exception))


class TestCredencialSimulada(unittest.TestCase):
  """Credencial inválida e serviço indisponível, sem rede e sem chave."""

  def test_credencial_invalida(self):
    config = Configuracao("chave_falsa_123", "modelo", 0.0, 1024, 30.0)
    falha = _erro(errors.ClientError, 400, "INVALID_ARGUMENT", "API key not valid")
    with patch("src.llm_client.genai.Client", side_effect=falha):
      with self.assertRaises(ErroAplicacao) as ctx:
        chamar_llm(config, {})
    self.assertIn("chave de API inválida", str(ctx.exception))
    self.assertNotIn("chave_falsa_123", str(ctx.exception))

  def test_servico_indisponivel(self):
    falha = _erro(errors.ServerError, 503, "UNAVAILABLE", "overloaded")
    with patch("src.llm_client.genai.Client", side_effect=falha):
      with self.assertRaises(ErroAplicacao) as ctx:
        chamar_llm(CONFIG, {})
    self.assertIn("indisponível", str(ctx.exception))

class TestLogsSeguros(unittest.TestCase):

  def test_erro_da_api_nao_vaza_chave_no_log_nem_na_mensagem(self):
    config = Configuracao("CHAVE_SECRETA_123", "modelo", 0.0, 1024, 30.0)
    
    falha = _erro(errors.ClientError, 401, "UNAUTHENTICATED", "API key CHAVE_SECRETA_123 invalid")
    with patch("src.llm_client.genai.Client", side_effect=falha):
      with self.assertLogs("pedidos", level="INFO") as capturado:
        with self.assertRaises(ErroAplicacao) as ctx:
          chamar_llm(config, {})
    self.assertNotIn("CHAVE_SECRETA_123", "\n".join(capturado.output))
    self.assertNotIn("CHAVE_SECRETA_123", str(ctx.exception))

  def test_chamada_bem_sucedida_registra_so_metadados(self):
    resposta = MagicMock()
    resposta.text = RESPOSTA_PESSOAL
    resposta.usage_metadata.total_token_count = 42
    with patch("src.llm_client.genai.Client") as cliente:
      cliente.return_value.models.generate_content.return_value = resposta
      with self.assertLogs("pedidos", level="INFO") as capturado:
        texto = chamar_llm(CONFIG, {})
    saida = "\n".join(capturado.output)
    self.assertEqual(texto, RESPOSTA_PESSOAL)
    self.assertIn("42", saida)                 
    self.assertNotIn("Maria Silva", saida)     

  def test_resposta_rejeitada_nao_registra_conteudo(self):
    resposta = "Cliente: Maria Silva\nItens: 2 bolos"   
    with self.assertLogs("pedidos", level="WARNING") as capturado:
      with self.assertRaises(ErroAplicacao):
        validar_resposta(resposta)
    saida = "\n".join(capturado.output)
    self.assertNotIn("Maria Silva", saida)
    self.assertIn("campos ausentes", saida)

  def test_entrada_vazia_e_registrada(self):
    with self.assertLogs("pedidos", level="WARNING") as capturado:
      with self.assertRaises(ErroAplicacao):
        validar_entrada("   ")
    self.assertIn("entrada rejeitada", "\n".join(capturado.output))



class TestMain(unittest.TestCase):
  """Fluxo completo com tudo simulado."""

  def setUp(self):
    # Evita criar arquivos reais em logs/ durante os testes.
    patcher = patch("src.main.configurar_logger", return_value=logging.getLogger("pedidos"))
    patcher.start()
    self.addCleanup(patcher.stop)

  def _imprimido(self, p):
    return "\n".join(str(c.args[0]) for c in p.call_args_list)

  @patch("src.main.carregar_configuracao",
         side_effect=ErroAplicacao("variáveis de ambiente ausentes: GEMINI_API_KEY."))
  def test_encerra_com_codigo_1(self, _):
    with patch("builtins.print") as p:
      with self.assertRaises(SystemExit) as ctx:
        app.main()
    self.assertEqual(ctx.exception.code, 1)
    self.assertIn("Erro:", self._imprimido(p))

  @patch("src.main.chamar_llm", return_value=RESPOSTA_VALIDA)
  @patch("src.main.ler_entrada", return_value="Sou a Roberta, quero 2 bolos")
  @patch("src.main.carregar_configuracao", return_value=CONFIG)
  def test_fluxo_completo_exibe_o_pedido(self, *_):
    with patch("builtins.print") as p:
      app.main()
    self.assertIn(RESPOSTA_VALIDA, self._imprimido(p))

  @patch("src.main.chamar_llm")
  @patch("src.main.ler_entrada", return_value="   ")
  @patch("src.main.carregar_configuracao", return_value=CONFIG)
  def test_entrada_vazia_nao_chama_o_llm(self, _config, _entrada, chamada):
    with patch("builtins.print") as p:
      with self.assertRaises(SystemExit) as ctx:
        app.main()
    self.assertEqual(ctx.exception.code, 1)
    chamada.assert_not_called()
    self.assertIn("não pode estar vazia", self._imprimido(p))

  @patch("src.main.ler_entrada", side_effect=KeyboardInterrupt)
  @patch("src.main.carregar_configuracao", return_value=CONFIG)
  def test_cancelamento_nao_mostra_traceback(self, *_):
    with patch("builtins.print") as p:
      with self.assertRaises(SystemExit) as ctx:
        app.main()
    self.assertEqual(ctx.exception.code, 1)
    self.assertIn("cancelada", self._imprimido(p))

  @patch("src.main.chamar_llm", return_value=RESPOSTA_PESSOAL)
  @patch("src.main.ler_entrada", return_value="Sou a Maria Silva, quero 2 bolos")
  @patch("src.main.carregar_configuracao",
         return_value=Configuracao("CHAVE_SECRETA", "modelo", 0.0, 1024, 30.0))
  def test_log_nao_contem_dados_pessoais_nem_chave(self, *_):
    with self.assertLogs("pedidos", level="INFO") as capturado:
      with patch("builtins.print"):
        app.main()
    saida = "\n".join(capturado.output)
    self.assertNotIn("Maria Silva", saida)
    self.assertNotIn("CHAVE_SECRETA", saida)
    self.assertIn("execução concluída com sucesso", saida)


if __name__ == "__main__":
  unittest.main()