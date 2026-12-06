# Solar Viável

**Vale a pena instalar energia solar?** O Solar Viável responde essa pergunta para
residências e pequenos negócios no Brasil. O usuário informa cidade, consumo e tarifa; um
**agente de IA** escolhe as análises, calcula sobre dados reais de irradiação e recomenda
quanto instalar, em quanto tempo o investimento se paga e quanto CO₂ deixa de ser emitido.
Um **chat com memória** responde as dúvidas seguintes.

Projeto de Bloco (Infnet), pilar **ambiental e social do ESG**, alinhado ao **ODS 7**
(Energia limpa e acessível, metas 7.1 e 7.2) e ao **ODS 13** (Ação contra a mudança global
do clima, meta 13.2).

| | |
|---|---|
| **App online** | <https://solar-viavel-pb.streamlit.app> (modo demonstração, sem instalar nada) |
| **Código e artefatos** | <https://github.com/felipecastrosm/infnet_2026.2_pb> |
| **Artefatos TDSP e CRISP-DM** | [Project Charter](docs/project/project_charter.md) · [Data Summary Report](docs/data_report/data_summary_report.md) · [Metodologia (CRISP-DM x TDSP)](docs/methodology.md) |
| **Apresentação** | [Apresentação da solução](docs/apresentacao_solucao.md) (problema, solução, insights, ESG/ODS, limitações) |

**Dados:** clima diário da [NASA POWER API](https://power.larc.nasa.gov/) (API),
irradiação de longo prazo do [SunData (CRESESB/CEPEL)](https://cresesb.cepel.br/index.php?section=sundata)
(página dinâmica, Selenium), notícias da ABSOLAR e do Canal Solar (Beautiful Soup) e dados
enviados pelo usuário. **IA:** modelo de linguagem **Qwen3-1.7B** da HuggingFace, executado
localmente, com agente de decisão e memória conversacional. **Tecnologias:** Streamlit,
FastAPI, Transformers e PyTorch.

![Painel do Solar Viável](docs/evidencias/telas/02_consultor_agente.png)

## Como avaliar o projeto

Há três caminhos. O **caminho leve** é o recomendado para a correção: não precisa de GPU,
PyTorch nem do download do modelo.

| Caminho | Instala | Tempo | LLM |
|---|---|---|---|
| **1. Online** | nada | imediato | modo demonstração: respostas gravadas do Qwen3-1.7B real |
| **2. Leve (local)** | `requirements.txt` (~300 MB, sem PyTorch) | ~2 min | modo demonstração, igual ao online |
| **3. Completo (local)** | `requirements-llm.txt` + modelo de ~4 GB | ~10 min | modelo real na máquina, qualquer pergunta |

**O que é o modo demonstração.** Quando o PyTorch não está instalado, a API usa respostas
que o **modelo real** deu para os exemplos do app, gravadas por
[`scripts/gravar_demonstracao.py`](scripts/gravar_demonstracao.py) em
[`data/llm_demonstracao/respostas_gravadas.json`](data/llm_demonstracao/respostas_gravadas.json).
Todo o resto roda de verdade: coleta, cálculos, API, agente (ferramentas, ordem das
decisões, conferência dos números), memória e painel. Só a inferência do modelo é trocada
pela gravação. Exemplos cobertos (também listados no app, no aviso do topo das páginas de IA):

- **Painel:** qualquer uma das 10 capitais com os valores iniciais do formulário; Recife com
  qualquer pergunta pronta; as sugestões do chat da recomendação;
- **Pergunte ao Solar Viável:** os 4 exemplos de perguntas;
- **Notícias do setor** e **Resumo e sentimento:** resumo e sentimento de qualquer notícia coletada;
- **Potencial de longo prazo:** relatório de qualquer capital com os parâmetros iniciais.

Fora desses exemplos, a API responde `503 resposta_nao_registrada` explicando como ligar o
modelo real. Nenhuma resposta é inventada.

### Caminho 2: leve (recomendado)

Requer **Python 3.12** e Git.

```bash
git clone https://github.com/felipecastrosm/infnet_2026.2_pb.git
cd infnet_2026.2_pb
python3.12 -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py               # abre http://localhost:8501
```

O app sobe a API FastAPI sozinho (em uma thread) e a consome por HTTP. Para ver a
documentação da API, rode também `uvicorn src.api.main:app` em outro terminal e abra
<http://127.0.0.1:8000/docs>. Todos os dados coletados já estão versionados em `data/`.

### Caminho 3: completo, com o modelo real

```bash
pip install -r requirements-llm.txt        # acrescenta torch e transformers
hf download Qwen/Qwen3-1.7B                # uma vez, ~4 GB em ~/.cache/huggingface
uvicorn src.api.main:app                   # terminal 1: API; o modelo carrega em segundo plano
streamlit run app.py                       # terminal 2: app
```

Com o PyTorch instalado, o modo `auto` passa a usar o modelo real. Para forçar um modo,
defina `SOLAR_LLM_MODO` (`real`, `demo` ou `gravar`).

- **GPU:** NVIDIA (instale antes o PyTorch com CUDA: <https://pytorch.org/get-started/locally/>)
  ou Apple Silicon (MPS, já incluído no pacote padrão). Sem GPU, roda na CPU, mais devagar.
- **Modelo menor**, para máquinas com pouca memória: `hf download Qwen/Qwen2.5-0.5B-Instruct`
  (~1 GB) e `SOLAR_LLM_MODELO=Qwen/Qwen2.5-0.5B-Instruct uvicorn src.api.main:app`. Ele é
  rápido, mas foi pior nas tarefas do projeto (não cita as fontes e erra mais o sentimento);
  ver [a comparação dos modelos](docs/llm_escolha_modelo.md).
- Depois do download, `HF_HUB_OFFLINE=1` garante que nada é consultado na internet.
- Detalhes de ambiente, bibliotecas e ajustes de hardware: [docs/llm_integracao_local.md](docs/llm_integracao_local.md).

### Problemas comuns

| Sintoma | Causa e solução |
|---|---|
| `pip` falha ao instalar o `torch` ou o `transformers` | Python diferente de 3.12 (o Transformers 5 exige ≥ 3.10). Crie o ambiente com `python3.12 -m venv .venv` |
| Aviso "Modo demonstração" no app | Esperado no caminho leve. Para o modelo real, siga o caminho 3 |
| `503 resposta_nao_registrada` | A pergunta não está entre as gravadas. Use um dos exemplos listados no app ou o caminho 3 |
| "API indisponível" ao abrir o app | A porta 8000 está ocupada por outro programa. Use outra: `SOLAR_API_URL=http://127.0.0.1:8010 streamlit run app.py` |
| Modelo em `erro` em *Modelo local (LLM)* | Modelo não baixado com `HF_HUB_OFFLINE=1` ou falta de memória. Rode `hf download Qwen/Qwen3-1.7B` ou use o modelo menor |
| Respostas lentas (30 s ou mais) | Modelo real na CPU. Use GPU, o modelo menor ou o modo demonstração |
| `503 modelo_carregando` logo após subir a API | O modelo leva alguns segundos para carregar; a página mostra o estado e um botão *Atualizar* |
| Coleta do CRESESB falha | O scraper com Selenium precisa do Google Chrome; o chromedriver é baixado pelo Selenium Manager. A coleta não é necessária para rodar o app |
| Windows: `Activate.ps1` bloqueado | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, ou use `.venv\Scripts\activate.bat` no cmd |

O que cada TP acrescentou está em [docs/historico_entregas.md](docs/historico_entregas.md).

## Páginas do app

| Seção do menu | Página | O que faz | Rotas da API |
|---|---|---|---|
| (início) | **Painel** | Ciclo de ciência de dados, consultor com IA (agente + chat com memória), panorama das capitais e setor solar com IA | `/painel`, `/agente/recomendar`, `/conversas`, `/noticias/ia`, `/irradiacao-longo-prazo` |
| Inteligência artificial | Pergunte ao Solar Viável | Chat **com memória**: entende "e em Manaus?", mostra a pergunta reescrita e o que lembra; fontes citadas | `/llm/status`, `/conversas` |
| Inteligência artificial | Resumo e sentimento | Resumo ou sentimento de uma notícia coletada ou de um texto qualquer; mostra o JSON da resposta | `/llm/status`, `/noticias`, `/processar_texto` |
| Inteligência artificial | Modelo local (LLM) | Estado do modelo (modo, hardware, memória, limites), como a integração funciona, corpus e recuperação de contexto | `/llm/status`, `/llm/carregar`, `/llm/corpus`, `/llm/contexto` |
| Análises detalhadas | Clima e geração | Compara locais e períodos; estima geração e economia; consulta ao vivo à NASA | `/locais`, `/clima`, `/clima/ao-vivo` |
| Análises detalhadas | Potencial de longo prazo | Ano típico mês a mês, efeito da inclinação, NASA x CRESESB e **relatório de viabilidade gerado pelo LLM** | `/irradiacao-longo-prazo`, `/estimativa`, `/clima/resumo`, `/llm/relatorio` |
| Análises detalhadas | Notícias do setor | Nuvem de palavras, frequências, publicações por semana, manchetes, textos e **resumo + sentimento com o LLM** | `/noticias`, `/processar_texto` |
| Dados e projeto | Meus dados | Envio de CSV ou medição avulsa, gestão das medições e downloads | `POST/GET/DELETE /medicoes` e outras |
| Dados e projeto | Explorar a API | Lista as rotas (OpenAPI) e envia requisições | todas |
| Dados e projeto | Sobre o projeto | Problema, objetivo, arquitetura e inspirações | n/a |

## Estrutura do projeto

```
.
├── app.py                                   # entrada do Streamlit: menu de navegação e conexão com a API
├── paginas/                                 # uma página por funcionalidade (painel.py é a inicial)
├── requirements.txt                         # caminho leve (sem PyTorch)
├── requirements-llm.txt                     # caminho completo: + torch e transformers
├── requirements-dev.txt                     # + pytest
├── .streamlit/config.toml
├── docs/
│   ├── apresentacao_solucao.md              # apresentação e argumentação da solução
│   ├── agente_e_memoria.md                  # agente consultor e memória conversacional
│   ├── evidencias/                          # chamadas reais com o modelo carregado e telas do painel
│   ├── api.md                               # rotas da API e formato dos erros
│   ├── llm_escolha_modelo.md                # justificativa da escolha do modelo
│   ├── llm_integracao_local.md              # ambiente, bibliotecas, hardware, modos e erros
│   ├── llm_planejamento.md                  # plano de uso de LLMs (escrito no TP3)
│   ├── historico_entregas.md                # o que cada TP acrescentou
│   ├── avaliacao/                           # resultados da comparação de modelos
│   ├── methodology.md                       # CRISP-DM x TDSP
│   ├── project/project_charter.md
│   └── data_report/data_summary_report.md
├── data/
│   ├── raw/                                 # dados coletados (NASA, CRESESB, notícias)
│   ├── processed/                           # corpus para LLM, notícias com IA (medições e conversas ficam fora do Git)
│   ├── llm_demonstracao/                    # respostas gravadas do modelo real (modo demonstração)
│   └── avaliacao/                           # notícias rotuladas e perguntas para avaliar os modelos
├── src/
│   ├── api/                                 # FastAPI: main.py (rotas e erros), schemas.py (Response Models)
│   ├── llm/                                 # servico, tarefas, agente, memoria, gravacao (modo demonstração)
│   ├── api_client.py                        # cliente HTTP usado pelo app
│   ├── repositorio.py                       # leitura/gravação dos arquivos de dados (usado pela API)
│   ├── ui.py                                # funções comuns às páginas (cache, barra lateral, avisos)
│   ├── data_acquisition/                    # nasa_power_client, cresesb_sundata (Selenium), absolar_scraper, canalsolar_scraper
│   └── data_processing/                     # climate.py, text.py, llm_prep.py, viabilidade.py
├── scripts/                                 # gravar_demonstracao.py, registrar_chamadas_reais.py, capturar_telas.py
└── tests/                                   # API, LLM (modelo falso), modo demonstração, parsers e páginas do app
```

## Coleta de dados, gravação e testes

Os dados já estão no repositório; os scripts abaixo refazem cada etapa (rode a partir da raiz).

```bash
python src/data_acquisition/nasa_power_client.py             # 10 capitais, últimos 365 dias
python -m src.data_acquisition.cresesb_sundata               # Selenium: longo prazo (use --mostrar para ver o Chrome)
python -m src.data_acquisition.absolar_scraper               # notícias + texto completo (acumula)
python -m src.data_acquisition.canalsolar_scraper            # notícias + texto completo (acumula)
python -m src.data_processing.llm_prep                       # regera o corpus para LLM
python -m src.llm.avaliacao                                  # compara os modelos candidatos (precisa deles no cache)
python -m src.llm.enriquecer_noticias                        # resumo e sentimento das notícias novas, em lote
python scripts/registrar_chamadas_reais.py                   # chamadas reais à API com o modelo (API no ar)
python scripts/capturar_telas.py                             # telas do painel (API e app no ar)
```

Gravar de novo o modo demonstração (precisa do caminho completo):

```bash
rm -f data/llm_demonstracao/respostas_gravadas.json
SOLAR_LLM_MODO=gravar uvicorn src.api.main:app --port 8020   # terminal 1
SOLAR_API_URL=http://127.0.0.1:8020 python scripts/gravar_demonstracao.py
# conferir: suba a API com SOLAR_LLM_MODO=demo e rode o script com --verificar
```

Testes (funcionam nos dois caminhos; o LLM é substituído por um modelo falso):

```bash
pip install -r requirements-dev.txt
pytest                                       # 123 testes
SOLAR_TESTAR_LLM=1 pytest -m llm             # ponta a ponta com o modelo real (caminho completo)
```

## Deploy (Streamlit Community Cloud)

A versão online (<https://solar-viavel-pb.streamlit.app>) roda no [Streamlit Community Cloud](https://share.streamlit.io) a partir
deste repositório (branch `main`, arquivo `app.py`, Python 3.12). Cuidados que permitem o
deploy:

- **Um único processo:** o Community Cloud executa só o Streamlit, então o app sobe a API
  FastAPI internamente (thread) e continua consumindo-a por HTTP. Para usar uma API
  hospedada à parte, defina `SOLAR_API_URL`.
- **Sem GPU e com ~1 GB de memória:** o `requirements.txt` não inclui PyTorch nem o modelo,
  então a instalação é rápida e o LLM entra em modo demonstração automaticamente.
- **Sistema de arquivos temporário:** medições enviadas e conversas são gravadas em
  `data/processed/` e somem quando o app reinicia; os dados coletados vêm do repositório.
- **Sem segredos:** nenhuma chave de API é necessária (NASA POWER é aberta e o LLM é local).

## Fluxo de Git

Branch `main` estável, com commits pequenos e descritivos, um por parte da entrega
(`git log --oneline`). A entrega final parte do histórico completo do TP5 e acrescenta o
modo demonstração, as metas de impacto, a documentação final e o deploy.
