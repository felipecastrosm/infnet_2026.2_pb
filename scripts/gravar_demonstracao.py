"""Grava as respostas do modelo real para o modo demonstração (caminho leve, sem torch).

Faz pela API as mesmas requisições que as telas do app fazem com os valores padrão, para
que quem rodar o projeto sem o modelo veja respostas reais do Qwen3-1.7B:

- Painel, consultor com IA: as 10 capitais com consumo de 300 kWh/mês e tarifa de
  R$ 0,95 (avaliação completa) e as 5 perguntas prontas do campo "O que você quer saber?"
  para Recife (a cidade inicial do formulário);
- Painel, chat da recomendação: cada sugestão como primeira pergunta e a sequência das três;
- Pergunte ao Solar Viável: os 4 exemplos de perguntas;
- Notícias do setor e Resumo e sentimento: resumo (60 palavras) e sentimento para quem
  quer instalar (com e sem justificativa) de todas as notícias com texto;
- Potencial de longo prazo: o relatório das 10 capitais com os parâmetros padrão.

Uso:
    1. rm -f data/llm_demonstracao/respostas_gravadas.json
    2. SOLAR_LLM_MODO=gravar uvicorn src.api.main:app --port 8020     (com torch e o modelo)
    3. SOLAR_API_URL=http://127.0.0.1:8020 python scripts/gravar_demonstracao.py

Para conferir a gravação, suba a API com SOLAR_LLM_MODO=demo e rode o mesmo script com
--verificar: ele repete as requisições e falha se alguma não for atendida pela gravação.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.llm.gravacao import ARQUIVO_PADRAO  # noqa: E402

URL = os.environ.get("SOLAR_API_URL", "http://127.0.0.1:8000").rstrip("/")

# Iguais aos das telas (paginas/painel.py e paginas/assistente.py).
OBJETIVOS = [
    "Em quanto tempo o investimento se paga?",
    "Me preocupa o inverno: a geração cai muito?",
    "Qual o impacto ambiental da instalação?",
    "Minha cidade é boa para solar em comparação com outras capitais?",
    "O que as notícias dizem sobre tarifas e regras para quem instala?",
]
SUGESTOES_CHAT = ["Por que a viabilidade ficou assim?", "Quais meses geram menos energia?", "E em Fortaleza, seria melhor?"]
EXEMPLOS_ASSISTENTE = [
    "Quanto um sistema de 5 kWp gera por mês em Curitiba?",
    "Qual capital tem a maior irradiação solar?",
    "O que é o leilão de baterias?",
    "Quanto da expansão da matriz elétrica em 2026 veio da energia solar?",
]
PEDIDO_AGENTE = {"consumo_kwh_mes": 300, "tarifa": 0.95, "ligacao": "bifasica", "custo_kwp": 3000,
                 "potencia_kwp": None, "reajuste_tarifa": 0.0}
PEDIDO_RELATORIO = {"potencia_kwp": 5.0, "desempenho": 0.80, "tarifa": 0.90}

CENARIOS = [
    {"pagina": "Painel: consultor com IA", "exemplo": "Qualquer uma das 10 capitais com os valores iniciais (300 kWh/mês, R$ 0,95/kWh, avaliação completa)."},
    {"pagina": "Painel: consultor com IA", "exemplo": "Recife (PE) com os valores iniciais e qualquer pergunta pronta do campo \"O que você quer saber?\"."},
    {"pagina": "Painel: chat da recomendação", "exemplo": "Depois de uma recomendação com os valores iniciais: qualquer sugestão como primeira pergunta, ou as três em ordem."},
    {"pagina": "Pergunte ao Solar Viável", "exemplo": "Os 4 exemplos de perguntas, como primeira pergunta da conversa (4 trechos consultados)."},
    {"pagina": "Notícias do setor", "exemplo": "Botão \"Resumir e avaliar com IA\" em qualquer notícia."},
    {"pagina": "Resumo e sentimento", "exemplo": "Uma notícia coletada: resumo de 60 palavras ou sentimento para quem quer instalar (com ou sem justificativa)."},
    {"pagina": "Potencial de longo prazo", "exemplo": "Gerar relatório de qualquer capital com os parâmetros iniciais da barra lateral (5 kWp, 0,80, R$ 0,90)."},
]

falhas: list[str] = []
contagem = {"ok": 0}


def post(caminho: str, corpo: dict | None = None) -> dict | None:
    inicio = time.perf_counter()
    r = requests.post(URL + caminho, json=corpo, timeout=600)
    rotulo = f"POST {caminho} {json.dumps(corpo, ensure_ascii=False)[:90] if corpo else ''}"
    if r.status_code >= 400:
        falhas.append(f"{rotulo} -> HTTP {r.status_code}: {r.json().get('mensagem', r.text)[:160]}")
        print(f"  FALHOU  {rotulo} -> HTTP {r.status_code}")
        return None
    contagem["ok"] += 1
    print(f"  ok {time.perf_counter() - inicio:5.1f} s  {rotulo}")
    return r.json()


def conversa_da_recomendacao(rec_id: str, perguntas: list[str]) -> None:
    conv = post("/conversas", {"recomendacao_id": rec_id})
    for p in perguntas:
        if conv is None or post(f"/conversas/{conv['id']}/mensagens", {"pergunta": p}) is None:
            return


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verificar", action="store_true", help="só confere (API em SOLAR_LLM_MODO=demo)")
    args = parser.parse_args()

    status = requests.get(URL + "/llm/status", timeout=10).json()
    esperado = "demo" if args.verificar else "gravar"
    if status.get("modo") != esperado:
        sys.exit(f"A API em {URL} está no modo {status.get('modo')!r}; suba-a com SOLAR_LLM_MODO={esperado}.")
    while status["estado"] != "pronto":
        if status["estado"] in ("erro", "desativado"):
            sys.exit(f"Modelo indisponível: {status.get('erro')}")
        print("Aguardando o modelo...")
        time.sleep(3)
        status = requests.get(URL + "/llm/status", timeout=10).json()

    capitais = sorted(c["cidade"] for c in requests.get(URL + "/painel", params={"consumo_kwh_mes": 300, "tarifa": 0.95}, timeout=60).json()["capitais"])
    inicio = time.time()

    print("Painel: consultor com IA e chat da recomendação")
    for cidade in capitais:
        rec = post("/agente/recomendar", {**PEDIDO_AGENTE, "cidade": cidade, "objetivo": ""})
        if rec:
            conversa_da_recomendacao(rec["id"], SUGESTOES_CHAT)
            for s in SUGESTOES_CHAT[1:]:
                conversa_da_recomendacao(rec["id"], [s])
    for objetivo in OBJETIVOS:
        rec = post("/agente/recomendar", {**PEDIDO_AGENTE, "cidade": "Recife (PE)", "objetivo": objetivo})
        if rec:
            conversa_da_recomendacao(rec["id"], SUGESTOES_CHAT[:1])

    print("Pergunte ao Solar Viável")
    for exemplo in EXEMPLOS_ASSISTENTE:
        conv = post("/conversas")
        if conv:
            post(f"/conversas/{conv['id']}/mensagens", {"pergunta": exemplo, "k": 4})

    print("Notícias: resumo e sentimento")
    noticias = requests.get(URL + "/noticias", params={"limite": 500, "incluir_texto": True}, timeout=60).json()
    for n in noticias:
        if not n.get("texto") or n.get("n_palavras", 0) <= 50:
            continue
        texto = f"{n['titulo']}. {n['texto']}"
        post("/processar_texto", {"texto": texto, "tarefa": "resumo", "max_palavras": 60})
        for justificar in (False, True):
            post("/processar_texto", {"texto": texto, "tarefa": "sentimento", "ponto_de_vista": "setor_solar", "justificar": justificar})

    print("Potencial de longo prazo: relatórios")
    for cidade in capitais:
        post("/llm/relatorio", {**PEDIDO_RELATORIO, "cidade": cidade})

    print(f"\n{contagem['ok']} requisições atendidas, {len(falhas)} falhas, em {time.time() - inicio:.0f} s.")
    for f in falhas:
        print("  -", f)
    if not args.verificar:
        dados = json.loads(ARQUIVO_PADRAO.read_text(encoding="utf-8"))
        dados["cenarios"] = CENARIOS
        ARQUIVO_PADRAO.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Gravação: {len(dados['respostas'])} respostas do modelo em {ARQUIVO_PADRAO.relative_to(RAIZ)}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
