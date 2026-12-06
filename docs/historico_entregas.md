# Histórico das entregas (TP3 a TP5)

O que cada etapa do Projeto de Bloco acrescentou ao Solar Viável, com o requisito do enunciado, como foi atendido e onde está no repositório. A visão consolidada da entrega final está no [README](../README.md).

## Novidades do TP5 (entrega final)

| Requisito | Como foi atendido | Onde |
|---|---|---|
| Artefatos do TDSP completos | Charter: como dados, IA e engenharia de prompts resolvem o problema, técnicas de prompt, metas do TP5, resultados e impacto em ESG/ODS. Data Summary Report: notícias com IA, premissas com fonte e a **linhagem dos dados** da coleta ao painel | [Charter](project/project_charter.md) (2.3, 2.4, 12), [DSR](data_report/data_summary_report.md) (7.2 a 7.4, 11), [Metodologia](methodology.md) |
| Caminho escolhido: **agente inteligente** (Opção 3) + **memória conversacional** (Opção 1) | Agente: a cada passo o LLM escolhe (por decodificação restrita) uma de 7 ferramentas que calculam sobre os dados (dimensionamento, payback com Fio B, sazonalidade, CO₂, benchmark, notícias); depois escreve a recomendação, com os números conferidos. Memória: janela de 3 trocas, resumo pelo LLM, fatos lembrados e reescrita da pergunta com exemplos | `src/llm/agente.py`, `src/data_processing/viabilidade.py`, `src/llm/memoria.py`, [docs](agente_e_memoria.md) |
| Uso dos dados coletados pela IA | As 54 notícias resumidas e classificadas em lote pelo LLM; irradiação do CRESESB e da NASA em todas as ferramentas do agente; simulações calculadas na hora para o chat | `src/llm/enriquecer_noticias.py`, `data/processed/noticias_ia.csv` |
| **Dashboard final** com IA | Painel (página inicial): as 5 etapas do ciclo com números; aba *Consultor com IA* (formulário de 3 campos, indicadores, recomendação, passos do agente, saldo em 25 anos, geração x consumo, benchmark, notícias e chat com memória); *Panorama das capitais*; *Setor solar com IA*; *Como funciona* | `paginas/painel.py`, telas em [docs/evidencias/telas](evidencias/telas/) |
| API | 9 rotas novas: `POST /agente/recomendar`, `/conversas` (criar, consultar, mensagem, apagar), `GET /painel`, `GET /noticias/ia` e outras; todas com Response Model | `src/api/main.py`, `src/api/schemas.py`, [docs/api.md](api.md) |
| Apresentação e argumentação | Problema, solução, ciclo, insights com dados reais, uso da IA, ESG/ODS e limitações | [docs/apresentacao_solucao.md](apresentacao_solucao.md) |
| **Feedback do TP4: chamada real com o modelo carregado** | Script que chama a API em execução com o Qwen3-1.7B carregado e salva requisições, respostas, tempos e tokens; telas do painel capturadas com o modelo real | `scripts/registrar_chamadas_reais.py`, [docs/evidencias/chamadas_reais_api.md](evidencias/chamadas_reais_api.md), `scripts/capturar_telas.py` |
| Testes | 116 testes (23 novos: ferramentas, decisões do agente, guardrails, verificação de números, memória, reescrita, persistência, painel) | `tests/test_tp5.py` |

## Novidades do TP4

| Requisito | Como foi atendido | Onde |
|---|---|---|
| Escolha do modelo LLM local (desempenho, custo computacional, acessibilidade) | 5 modelos da HuggingFace (0,5 B a 4 B parâmetros) e um classificador BERT comparados **nas tarefas do projeto**, rodando nesta máquina: memória, velocidade, acurácia de sentimento, resumos, perguntas e relatórios. Escolhido: **Qwen3-1.7B** | [docs/llm_escolha_modelo.md](llm_escolha_modelo.md), `src/llm/avaliacao.py`, `docs/avaliacao/` |
| Integração com FastAPI no ambiente local | Modelo baixado uma vez (`hf download`) e executado com **Transformers + PyTorch** (GPU CUDA/Apple MPS ou CPU), carregado em segundo plano quando a API sobe; funciona offline (`HF_HUB_OFFLINE=1`) | `src/llm/servico.py`, [docs/llm_integracao_local.md](llm_integracao_local.md) |
| Rota `POST /processar_texto` | **Resumo** ou **sentimento** (com probabilidades e justificativa) de um texto; mais `POST /llm/perguntar` (perguntas com fontes), `POST /llm/relatorio` (relatório com checagem dos números), `GET /llm/status` e `POST /llm/carregar` | `src/api/main.py`, `src/llm/tarefas.py` |
| Response Models | Toda rota declara `response_model`; respostas do LLM com resultado, modelo usado e custo (tokens, tempo, cache); união discriminada resumo/sentimento | `src/api/schemas.py` |
| Tratamento robusto de erros | Formato único `RespostaErro` (status, código, mensagem, sugestão, detalhes) para **toda** a API; 413, 422 (mensagens em português), 502, 503 (carregando, ocupado, sem memória, falha na carga, desativado, com `Retry-After`), 504 (prazo) e 500 | `src/llm/erros.py`, handlers em `src/api/main.py`, `ui.aviso_llm` |
| Aplicação usa o LLM | Páginas *Pergunte ao Solar Viável* (chat) e *Resumo e sentimento*; botão *Resumir e avaliar com IA* nas notícias; *Gerar relatório* no potencial de longo prazo; página *Modelo local* com o estado do modelo | `paginas/` |
| Testes | 93 testes (49 novos): cada cenário de erro, Response Models, tarefas e páginas, com um modelo falso; teste opcional com o modelo real | `tests/test_llm.py`, `tests/test_app.py` |

## Novidades do TP3

| Requisito | Como foi atendido | Onde |
|---|---|---|
| Múltiplas páginas com menu de navegação | 7 páginas em 4 seções (`st.navigation`); parâmetros da barra lateral preservados ao trocar de página | `app.py`, `paginas/`, `src/ui.py` |
| API com FastAPI (GET e POST), documentada | 15 rotas: locais, clima, consulta ao vivo, longo prazo, estimativa, notícias, medições (POST/GET/DELETE) e LLM; Swagger em `/docs` | `src/api/`, [docs/api.md](api.md) |
| Aplicação integrada à API | O app não lê `data/` diretamente: todas as páginas consultam e enviam dados por HTTP; a página *Explorar a API* testa qualquer rota | `src/api_client.py`, `paginas/` |
| Web scraping de página dinâmica (Selenium) | Preenche o formulário do SunData (envio por JavaScript) para as 10 capitais | `src/data_acquisition/cresesb_sundata.py`, salvo em `data/raw/cresesb_sundata_capitais.csv` |
| Mais dados com Beautiful Soup | Texto completo, data e tags das matérias do Canal Solar; coletas acumuladas (54 notícias, 51 com texto) | `src/data_acquisition/canalsolar_scraper.py`, `absolar_scraper.py` |
| Documentação atualizada | Charter (problema reavaliado, metas, escopo, riscos) e Data Summary Report (novas fontes) | `docs/` |
| Preparação para LLM | Corpus em trechos + fichas de local, recuperação de contexto e prompt; plano dos casos de uso | `src/data_processing/llm_prep.py`, `paginas/ia.py`, [docs/llm_planejamento.md](llm_planejamento.md) |

