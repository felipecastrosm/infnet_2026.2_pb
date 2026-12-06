"""Testes da entrega final: modo demonstração (caminho leve, sem torch) e modos do LLM.

A gravação usa o backend falso de conftest.py no lugar do modelo real. Os dois últimos
testes usam o arquivo gravado de verdade com o Qwen3-1.7B (data/llm_demonstracao/) e
garantem que ele continua valendo para o código atual: se um prompt mudar, a resposta
gravada deixa de ser encontrada e o teste falha, avisando que é preciso gravar de novo.
"""

import dataclasses

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.llm import config as config_llm
from src.llm import erros, gravacao

from conftest import BackendFalso

client = TestClient(app)
MENSAGENS = [{"role": "system", "content": "Você é um assistente."}, {"role": "user", "content": "Fonte de 2026-12-06: resuma."}]
OPCOES = {"positivo": ["positivo"], "neutro": ["neutro"], "negativo": ["negativo"]}
NOTICIA = (
    "A fonte solar respondeu por grande parte da expansão da matriz elétrica brasileira em 2026, "
    "com novos gigawatts instalados em telhados e usinas de todo o país."
)


@pytest.fixture
def arquivo(tmp_path):
    return tmp_path / "respostas.json"


def test_gravar_e_reproduzir_sem_o_modelo(arquivo):
    real = BackendFalso(resposta="Resumo gravado.", probabilidades={"positivo": 0.8, "neutro": 0.15, "negativo": 0.05})
    gravador = gravacao.BackendGravador(real, gravacao.Gravacao(arquivo))
    g = gravador.gerar(MENSAGENS, 80, 30)
    p = gravador.pontuar(MENSAGENS, OPCOES)
    n = gravador.contar_tokens("um texto qualquer")
    gravador.gravacao.salvar()

    demo = gravacao.BackendDemonstracao(gravacao.Gravacao(arquivo))
    assert demo.nome == "modelo-falso/teste (respostas gravadas)"
    assert demo.gerar(MENSAGENS, 80, 30).texto == g.texto == "Resumo gravado."
    assert demo.pontuar(MENSAGENS, OPCOES) == p
    assert demo.contar_tokens("um texto qualquer") == n
    assert demo.info()["respostas"] == 2


def test_gravacao_vale_em_outro_dia_mas_nao_para_outro_prompt(arquivo):
    gravador = gravacao.BackendGravador(BackendFalso(resposta="ok"), gravacao.Gravacao(arquivo))
    gravador.gerar(MENSAGENS, 80, 30)
    demo = gravacao.BackendDemonstracao(gravacao.Gravacao(arquivo))

    outro_dia = [MENSAGENS[0], {"role": "user", "content": "Fonte de 2027-01-15: resuma."}]
    assert demo.gerar(outro_dia, 80, 30).texto == "ok"
    with pytest.raises(erros.RespostaNaoRegistrada) as exc:
        demo.gerar([MENSAGENS[0], {"role": "user", "content": "Outra pergunta"}], 80, 30)
    assert exc.value.status_code == 503 and "Outra pergunta" in exc.value.mensagem
    with pytest.raises(erros.RespostaNaoRegistrada):
        demo.gerar(MENSAGENS, 200, 30)  # outro limite de tokens é outra chamada


def test_demo_sem_arquivo_falha_ao_carregar(arquivo):
    with pytest.raises(erros.FalhaAoCarregarModelo):
        gravacao.BackendDemonstracao(gravacao.Gravacao(arquivo))


def test_modo_auto_usa_demo_sem_torch(monkeypatch):
    monkeypatch.setattr(config_llm, "bibliotecas_llm_instaladas", lambda: False)
    assert config_llm.ConfigLLM.resolver_modo("auto") == "demo"
    monkeypatch.setattr(config_llm, "bibliotecas_llm_instaladas", lambda: True)
    assert config_llm.ConfigLLM.resolver_modo("auto") == "real"
    assert config_llm.ConfigLLM.resolver_modo("DEMO") == "demo"
    with pytest.raises(ValueError):
        config_llm.ConfigLLM.resolver_modo("nuvem")


def test_api_no_modo_demo_responde_o_gravado_e_explica_o_resto(llm, arquivo):
    s, _ = llm
    gravador = gravacao.BackendGravador(BackendFalso(resposta="Resumo curto da notícia."), gravacao.Gravacao(arquivo))
    s.usar_backend(gravador)
    assert client.post("/processar_texto", json={"texto": NOTICIA, "tarefa": "resumo"}).status_code == 200

    s.config = dataclasses.replace(s.config, modo="demo")
    s.usar_backend(gravacao.BackendDemonstracao(gravacao.Gravacao(arquivo)))
    status = client.get("/llm/status").json()
    assert status["modo"] == "demo" and status["pronto"]
    assert status["demonstracao"]["respostas"] >= 1 and status["dispositivo"] == "gravação"

    r = client.post("/processar_texto", json={"texto": NOTICIA, "tarefa": "resumo"})
    assert r.status_code == 200 and r.json()["resultado"]["resumo"].startswith("Resumo curto")

    r = client.post("/processar_texto", json={"texto": NOTICIA + " Texto diferente.", "tarefa": "resumo"})
    assert r.status_code == 503
    corpo = r.json()
    assert corpo["erro"] == "resposta_nao_registrada" and "requirements-llm.txt" in corpo["sugestao"]


# ---------------------------------------------------------------------------
# A gravação real (Qwen3-1.7B) continua valendo para o código atual
# ---------------------------------------------------------------------------
@pytest.fixture
def demo_real(llm):
    if not gravacao.ARQUIVO_PADRAO.exists():
        pytest.skip("gravação do modo demonstração ainda não gerada")
    s, _ = llm
    s.config = dataclasses.replace(s.config, modo="demo")
    s.usar_backend(gravacao.BackendDemonstracao())
    return s


def test_gravacao_real_cobre_o_consultor_e_o_chat_do_painel(demo_real):
    pedido = {"cidade": "Recife (PE)", "consumo_kwh_mes": 300, "tarifa": 0.95, "ligacao": "bifasica", "custo_kwp": 3000,
              "potencia_kwp": None, "reajuste_tarifa": 0.0, "objetivo": ""}
    r = client.post("/agente/recomendar", json=pedido)
    assert r.status_code == 200, r.json()
    rec = r.json()
    assert rec["recomendacao"] and len(rec["passos"]) >= 3
    conversa = client.post("/conversas", json={"recomendacao_id": rec["id"]}).json()
    r = client.post(f"/conversas/{conversa['id']}/mensagens", json={"pergunta": "Por que a viabilidade ficou assim?"})
    assert r.status_code == 200, r.json()


def test_gravacao_real_cobre_resumo_e_sentimento_das_noticias(demo_real):
    noticia = next(n for n in client.get("/noticias", params={"limite": 500, "incluir_texto": True}).json() if n["n_palavras"] > 50)
    texto = f"{noticia['titulo']}. {noticia['texto']}"
    assert client.post("/processar_texto", json={"texto": texto, "tarefa": "resumo", "max_palavras": 60}).status_code == 200
    r = client.post("/processar_texto", json={"texto": texto, "tarefa": "sentimento", "ponto_de_vista": "setor_solar", "justificar": True})
    assert r.status_code == 200, r.json()
