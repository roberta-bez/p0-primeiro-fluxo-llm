# Relatório de Execução - P0 Primeiro Fluxo com LLM

## 1. Evolução por nível

**Básico:** desenvolvimento da primeira versão funcional de uma aplicação de linha de comando (CLI) em Python que recebe a mensagem de um cliente enviada por WhatsApp, envia ao Gemini e organiza o pedido em cinco campos: Cliente, Itens, Data/Horário, Entrega/Retirada e Observações. O programa ficava em um único `main.py`. A chave de API e o modelo foram colocados em variáveis de ambiente (`.env`), e as dependências foram declaradas em `requirements.txt`. O trabalho foi integrado à `main` por pull request.

**Intermediário:** reorganização do código em módulos dentro de `src/`, com uma responsabilidade por arquivo (configuração, preparação da solicitação, chamada ao modelo, validação da entrada e da resposta, fluxo principal). Foi criado o tipo `ErroAplicacao`, cuja mensagem já é destinada ao usuário, e o programa passou a tratar entrada vazia, credencial ausente ou inválida, modelo inexistente, limite de uso, indisponibilidade, falha de conexão, timeout, resposta vazia e resposta fora do formato, sem exibir traceback. Também foram criados testes automatizados com integração simulada (`unittest` e `unittest.mock`).

**Avançado:** consolidação do projeto por meio da configuração de temperatura, limite de tokens e timeout pelo `.env` (com valores padrão e validação de intervalo), implementação de registro de execução com o módulo `logging` (apenas eventos, tamanhos, tempos e códigos de erro), ampliação dos testes para 36 casos (todos sem chamada real ao LLM), documentação das versões do Python e das bibliotecas, validação em ambiente limpo, produção deste relatório e gravação do vídeo de demonstração. O histórico do Git registra essa evolução nas branches e pull requests `feature/fluxo-basico`, `feature/intermediario` e `feature/avancado`.

## 2. Decisões principais

### Decisões que cabem a você

| Decisão                                          | Escolha                                                                                                                                                                                              |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Qual problema será resolvido                     | Organizar pedidos recebidos por WhatsApp, que chegam em mensagens soltas e informais                                                                                                                 |
| Quem possui essa necessidade                     | Pequenos vendedores e prestadores de serviço (bolos, marmitas, serviços) que montam o pedido relendo a conversa                                                                                      |
| Qual será a entrada                              | Mensagem do cliente em linguagem natural, colada em uma linha no terminal                                                                                                                            |
| Qual será a saída                                | Texto com cinco campos: Cliente, Itens, Data/Horário, Entrega/Retirada e Observações. Campos ausentes aparecem como "não informado"                                                                  |
| Por que um LLM é adequado                        | Cada cliente escreve de um jeito, com abreviações, gírias e informações fora de ordem. Regras fixas ou expressões regulares não cobrem essa variação                                                 |
| Como será utilizada a interface do LLM escolhido | Pela biblioteca oficial `google-genai`, com chave de API do Google AI Studio                                                                                                                         |
| Quais parâmetros serão configurados              | **Obrigatórios:** `GEMINI_API_KEY` e `GEMINI_MODEL`.                                                                                                                                                 |
| Como o código será organizado                    | `src/` com os módulos da aplicação, `tests/` com os testes, e na raiz `README.md`, `RELATORIO_EXECUCAO.md`, `requirements.txt` e `.env.example`                                                      |
| Quais erros receberão tratamento específico      | Configuração ausente ou inválida, credencial inválida, modelo inexistente, limite de uso, indisponibilidade do serviço, timeout, falha de conexão, resposta vazia e resposta fora do formato         |
| Quais casos serão utilizados nos testes          | Situação comum, entrada incompleta, mensagem sem pedido, fora do escopo, tentativa de desviar o formato, mais de um pedido na mesma mensagem, mudança de ideia do cliente e as falhas técnicas acima |

### Decisões dentro do projeto

| Decisão                                         | Alternativa considerada                             | Justificativa                                                                                                                                                     |
| ----------------------------------------------- | --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Usar a biblioteca oficial `google-genai`        | Montar a requisição HTTP manualmente com `requests` | A biblioteca já cuida de endereço, autenticação e formato da chamada, o que reduz o código a escrever e a manter. Em troca, o projeto fica ligado a esse provedor |
| Separar o código em módulos dentro de `src/`    | Manter um único `main.py` com funções separadas     | O enunciado do Intermediário pede responsabilidades separadas, e os módulos permitem testar cada parte isoladamente                                               |
| Criar o tipo `ErroAplicacao`                    | Deixar cada função lançar seus próprios erros       | Todas as falhas previstas chegam ao `main()` com mensagem pronta, e um único ponto as exibe como `Erro: ...` e encerra com código 1, sem traceback                |
| Manter a temperatura configurável, com padrão 0 | Fixar a temperatura no código                       | O padrão 0 favorece respostas estáveis para uma tarefa de extração, e a configuração permite experimentar sem alterar o código                                    |
| Registrar nos logs apenas metadados             | Registrar a mensagem do cliente e a resposta        | Os pedidos contêm nome e endereço, que são dados pessoais. O log guarda tamanhos, tempos, tokens e códigos de erro                                                |
| Usar `unittest` com `unittest.mock`             | Usar `pytest`                                       | Faz parte da biblioteca padrão e não exige dependência adicional                                                                                                  |
| Ler o modelo de `GEMINI_MODEL`                  | Fixar o modelo no código                            | Trocar de modelo, ou reagir a um modelo descontinuado, não exige alterar o código                                                                                 |

## 3. Testes e resultados

### Testes simulados

Executados com `py -m unittest discover -s tests -t . -v`, sem internet e sem chave de API. A chamada ao Gemini é substituída por falhas fabricadas com `unittest.mock`.

| Grupo                     | Situação                                                                                        | Resultado esperado                                        | Resultado obtido |
| ------------------------- | ----------------------------------------------------------------------------------------------- | --------------------------------------------------------- | ---------------- |
| Configuração              | Variáveis válidas, valores padrão e valores vindos do ambiente                                  | Carregar a configuração corretamente                      | Aprovado         |
| Configuração              | Chave ausente; modelo ausente                                                                   | Informar qual variável falta                              | Aprovado         |
| Configuração              | `GEMINI_MAX_TOKENS=abc`; `GEMINI_TEMPERATURE=9`                                                 | Rejeitar valor não numérico e valor fora do intervalo     | Aprovado         |
| Configuração              | `repr` do objeto de configuração                                                                | Não exibir a chave                                        | Aprovado         |
| Entrada                   | Texto vazio; só espaços; texto válido com espaços nas pontas                                    | Rejeitar os dois primeiros e limpar o terceiro            | Aprovado         |
| Preparação da solicitação | Configuração com temperatura 0,7 e 300 tokens                                                   | Solicitação com os parâmetros da configuração             | Aprovado         |
| Tradução de erros da API  | Códigos 401, 403, 404, 429 e 503                                                                | Mensagem compreensível para cada código                   | Aprovado         |
| Chamada ao modelo         | Timeout simulado, também com valor vindo da configuração                                        | Informar que o tempo limite foi excedido                  | Aprovado         |
| Chamada ao modelo         | Falha de conexão simulada                                                                       | Informar falha de comunicação                             | Aprovado         |
| Chamada ao modelo         | Erro não previsto simulado                                                                      | Informar erro inesperado, sem traceback                   | Aprovado         |
| Chamada ao modelo         | Credencial inválida simulada (resposta 400) e serviço indisponível (503)                        | Mensagens de chave inválida e de indisponibilidade        | Aprovado         |
| Resposta                  | Vazia; sem nenhum rótulo; com um campo faltando; válida                                         | Rejeitar as três primeiras e aceitar a válida             | Aprovado         |
| Logs                      | Chamada bem-sucedida; entrada vazia; erro da API; resposta rejeitada                            | Registrar só metadados, nunca chave nem conteúdo          | Aprovado         |
| Fluxo principal           | Fluxo completo; entrada vazia sem chamar o LLM; configuração ausente; cancelamento pelo usuário | Resultado correto ou encerramento controlado com código 1 | Aprovado         |
| Fluxo principal           | Execução completa com entrada que contém um nome e uma chave de teste                           | O log não contém o nome nem a chave                       | Aprovado         |

**Resultado geral:** 36 testes executados com sucesso, utilizando unittest, com duração total de 0,42 segundo.

### Testes reais

Executados com `py -m src.main`, com o Gemini de verdade.

| Teste               | Situação                         | Resultado esperado                              | Resultado obtido                                                                      |
| ------------------- | -------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------- |
| Pedido completo     | `.env` correto e pedido fictício | Cinco campos preenchidos                        | Aprovado. O log da execução registrou 5,29 s, resposta de 116 caracteres e 874 tokens |
| Entrada vazia       | Enter sem texto                  | Mensagem de erro sem chamada ao LLM             | `Erro: a mensagem não pode estar vazia.`                                              |
| Credencial ausente  | `GEMINI_API_KEY=`                | Mensagem de variável ausente                    | `Erro: variáveis de ambiente ausentes: GEMINI_API_KEY...`                             |
| Credencial inválida | `GEMINI_API_KEY=chave_falsa_123` | Mensagem de chave inválida, sem repetir a chave | `Erro: chave de API inválida ou sem permissão...`                                     |
| Modelo inexistente  | `GEMINI_MODEL=modelo-nao-existe` | Mensagem de modelo não encontrado               | `Erro: modelo não encontrado...` O log registrou "erro da API (código 404)"           |

O timeout, a indisponibilidade do serviço, a resposta vazia e a resposta fora do formato são difíceis de provocar com o serviço real e foram verificados apenas nos testes simulados.

## 4. Falhas e limitações

### Falhas

As falhas abaixo estão agrupadas por tipo. Todas foram identificadas durante o desenvolvimento e corrigidas.

| O que ocorreu                                 | Como foi identificado                                       | Como foi tratado                                                               | Por que permanece como ponto de atenção                                       |
| --------------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| Erros de digitação em nomes e sintaxe         | Mensagens de `AttributeError`, `ImportError`, `SyntaxError` | Correção dos nomes. Passei a olhar a aba Problemas do editor antes de executar | Qualquer nome digitado errado volta a causar erro. Mitigação: testes e editor |
| Falso positivo da validação de resposta       | Mensagem mostrou rótulo escrito errado ("Retiradada")       | Correção da constante `CAMPOS_ESPERADOS` em `src/organizer.py`                 | Conferir primeiro as constantes de comparação antes de culpar o modelo        |
| Teste de falha antes da etapa estar integrada | Terminal mostrava mensagens de versão parcial               | Integrei todas as funções na `main()` completa e repeti os testes              | Um teste de falha só vale se a função já faz parte do fluxo executado         |
| Código antigo sobrando                        | Avisos do editor                                            | Função antiga foi apagada                                                      | Ao refatorar, procurar nomes antigos no projeto inteiro                       |
| Ambiente e dependências                       | Traceback e avisos do editor                                | `httpx` declarado no `requirements.txt`; uso de `py` no Windows                | O README precisa deixar claro o uso de `py` no Windows                        |
| Constante de teste como tupla                 | `AttributeError: 'tuple' object has no attribute 'strip'`   | Removi a vírgula sobrante na constante `RESPOSTA_VALIDA`                       | O traceback mostra onde o erro estourou, não necessariamente onde ele nasceu  |

### Limitações

- A aplicação funciona apenas pelo terminal e não possui interface gráfica, integração com a API do WhatsApp, banco de dados, autenticação de usuários ou implantação em nuvem.
- A mensagem precisa ser colada em uma única linha, por causa do `input()`.
- Uma mensagem com mais de um pedido não é separada em pedidos distintos. Tudo entra nos mesmos cinco campos.
- Datas relativas ("sexta", "amanhã") não são convertidas em datas reais.
- Mensagens ambíguas dependem da interpretação do modelo.
- A validação confere apenas a presença dos cinco rótulos, não a correção do conteúdo.
- A disponibilidade e o desempenho dependem do Gemini. Há um único modelo configurado e nenhuma repetição automática da chamada.
- O modelo pode variar a redação entre execuções, mesmo com temperatura 0.

### Registros de execução (logs)

A configuração do registro fica em `src/logger.py`. Ele cria a pasta `logs/` automaticamente e grava os eventos em `logs/execucao.log`. O nível (`LOG_LEVEL`, padrão `INFO`) e a pasta (`LOG_DIR`, padrão `logs`) podem ser alterados pelo `.env`.

São registrados: início e fim da execução, parâmetros não sensíveis da configuração, tamanho da entrada, tempo da chamada, tamanho da resposta, total de tokens, motivo de rejeição e código/tipo de cada erro.

**Nunca** são registrados: a chave de API, o texto da mensagem do cliente, a resposta do modelo e a mensagem original de erro da biblioteca.

Trecho real de uma execução bem-sucedida:

```
2026-12-05 09:49:35,381 INFO execução iniciada
2026-12-05 09:49:35,382 INFO configuração carregada: modelo=gemini-3.5-flash temperatura=0.0 max_tokens=1024 timeout=30.0
2026-12-05 09:49:42,975 INFO entrada validada (78 caracteres)
2026-12-05 09:49:48,269 INFO chamada concluída em 5.29s; resposta com 116 caracteres; tokens=874
2026-12-05 09:49:48,271 INFO execução concluída com sucesso
```

Trecho real de uma execução com modelo inexistente:

```
2026-12-05 09:56:38,625 INFO execução iniciada
2026-12-05 09:56:38,626 INFO configuração carregada: modelo=modelo-nao-existe temperatura=0.0 max_tokens=1024 timeout=30.0
2026-12-05 09:56:48,642 INFO entrada validada (21 caracteres)
2026-12-05 09:56:50,070 ERROR erro da API (código 404)
2026-12-05 09:56:50,070 ERROR execução encerrada com erro: modelo não encontrado. Verifique o GEMINI_MODEL no .env.
```

A pasta `logs/` está no `.gitignore`.

## 5. Uso de IA no desenvolvimento

| Ferramenta utilizada | Tarefa delegada                                            | Resultado aproveitado                                     | Correções ou alterações realizadas                              | Forma de verificação                     |
| -------------------- | ---------------------------------------------------------- | --------------------------------------------------------- | --------------------------------------------------------------- | ---------------------------------------- |
| ChatGPT              | Diagnóstico dos erros de execução e de configuração        | Explicação da causa de cada erro e dos passos de correção | Apliquei as correções no meu código                             | Repetição do comando que falhava         |
| ChatGPT              | Proposta de organização do código em módulos               | Divisão por responsabilidades e tratamento de erros       | Adaptei os nomes, corrigi erros de digitação e ajustei o código | Testes simulados e execução real         |
| ChatGPT              | Estrutura e revisão do `README.md` e relatório de execução | Organização das seções e das tabelas de teste             | Preenchi com os resultados que observei                         | Conferência com o código e com os testes |

**Documentações consultadas:**

- [Docs - Gemini API | Google AI Studio](https://aistudio.google.com/docs)
- [Gemini 3.8 Flash - Gemini API | Google AI Studio](https://aistudio.google.com/docs/models/gemini-3.8-flash)
- [Gemini 3.5 Flash-Lite - Gemini API | Google AI Studio](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite)

## 6. Reflexão final

- **Principal aprendizado:**compreender o que é um LLM e como integrá-lo a uma aplicação Python. Esta foi a minha primeira experiência com esse tipo de implementação.
- **Competência mais desenvolvida:**competência de julgamento, pesquisa e avaliação. Essas habilidades foram essenciais para tomar decisões durante o desenvolvimento, buscar soluções que respeitassem a organização do código, além de investigar problemas e encontrar soluções para os erros encontrados.
- **Aspecto que ainda precisa ser aprimorado:**otimizar o funcionamento da aplicação, buscando reduzir o tempo de resposta e o consumo de tokens sem comprometer a qualidade da organização dos pedidos.
