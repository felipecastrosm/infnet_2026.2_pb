"""Modo demonstração: respostas do LLM gravadas com o modelo real e reproduzidas sem ele.

O caminho completo do projeto exige PyTorch, Transformers e ~4 GB do Qwen3-1.7B. Para
avaliar o app em outra máquina (ou na nuvem, sem GPU), este módulo oferece um caminho
leve, sem nenhuma dessas dependências:

- `BackendGravador` envolve o modelo real e guarda, para cada chamada, a entrada (as
  mensagens do prompt) e a saída exata do modelo (texto, tokens e tempo, ou as
  probabilidades da decodificação restrita). É usado com `SOLAR_LLM_MODO=gravar`.
- `BackendDemonstracao` lê esse arquivo e devolve a mesma saída quando recebe o mesmo
  prompt. O restante do sistema (agente, ferramentas, conferência dos números, memória,
  API e painel) roda de verdade; só a inferência é substituída pela gravação.

A chave de cada resposta é o hash do prompt completo. Datas no formato AAAA-MM-DD são
trocadas por um marcador antes do hash, para que uma gravação continue valendo em outro
dia (as simulações do chat carregam a data de hoje como "data da fonte").

Um prompt que não foi gravado (outra cidade, outra pergunta) gera o erro 503
`resposta_nao_registrada`, que explica como usar o modelo real ou um modelo menor.
Nenhuma resposta é inventada.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.llm import erros
from src.llm.servico import Backend, Geracao

ARQUIVO_PADRAO = Path(__file__).resolve().parents[2] / "data" / "llm_demonstracao" / "respostas_gravadas.json"
_DATA = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def chave(tipo: str, **dados) -> str:
    """Hash estável de uma chamada (tipo + parâmetros), sem depender da data de hoje."""
    texto = json.dumps({"tipo": tipo, **dados}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(_DATA.sub("<data>", texto).encode("utf-8")).hexdigest()[:24]


def _resumo_prompt(mensagens: list[dict]) -> str:
    """Último pedido do usuário, encurtado: só para quem lê o arquivo gravado."""
    ultimo = next((m["content"] for m in reversed(mensagens) if m.get("role") == "user"), "")
    ultimo = " ".join(ultimo.split())
    return ultimo[:160] + ("..." if len(ultimo) > 160 else "")


class Gravacao:
    """Arquivo JSON com as respostas gravadas (carregado uma vez, salvo a cada nova resposta)."""

    def __init__(self, caminho: Path = ARQUIVO_PADRAO):
        self.caminho = Path(caminho)
        self._trava = threading.Lock()
        if self.caminho.exists():
            self.dados = json.loads(self.caminho.read_text(encoding="utf-8"))
        else:
            self.dados = {"modelo": None, "dispositivo": None, "dtype": None, "parametros": 0,
                          "gravado_em": None, "cenarios": [], "tokens": {}, "respostas": {}}

    def __len__(self) -> int:
        return len(self.dados["respostas"])

    def buscar(self, k: str) -> Optional[dict]:
        return self.dados["respostas"].get(k)

    def guardar(self, k: str, registro: dict) -> None:
        with self._trava:
            self.dados["respostas"][k] = registro
            self.salvar()

    def guardar_tokens(self, texto: str, n: int) -> None:
        with self._trava:
            self.dados["tokens"][chave("tokens", texto=texto)] = n

    def salvar(self) -> None:
        self.dados["gravado_em"] = datetime.now().isoformat(timespec="seconds")
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho.write_text(json.dumps(self.dados, ensure_ascii=False, indent=1), encoding="utf-8")


class BackendGravador:
    """Executa o modelo real e grava cada resposta (SOLAR_LLM_MODO=gravar)."""

    def __init__(self, real: Backend, gravacao: Gravacao):
        self.real, self.gravacao = real, gravacao
        self.nome, self.dispositivo, self.dtype, self.parametros = real.nome, real.dispositivo, real.dtype, real.parametros
        gravacao.dados.update(modelo=real.nome, dispositivo=real.dispositivo, dtype=real.dtype, parametros=real.parametros)

    def contar_tokens(self, texto: str) -> int:
        n = self.real.contar_tokens(texto)
        self.gravacao.guardar_tokens(texto, n)
        return n

    def gerar(self, mensagens: list[dict], max_novos_tokens: int, prazo_s: float) -> Geracao:
        g = self.real.gerar(mensagens, max_novos_tokens, prazo_s)
        self.gravacao.guardar(
            chave("gerar", mensagens=mensagens, max_novos_tokens=max_novos_tokens),
            {"tipo": "gerar", "pedido": _resumo_prompt(mensagens), "texto": g.texto, "tokens_entrada": g.tokens_entrada,
             "tokens_saida": g.tokens_saida, "tempo_s": round(g.tempo_s, 3), "cortada": g.cortada},
        )
        return g

    def pontuar(self, mensagens: list[dict], opcoes: dict[str, list[str]]) -> dict[str, float]:
        probs = self.real.pontuar(mensagens, opcoes)
        self.gravacao.guardar(chave("pontuar", mensagens=mensagens, opcoes=opcoes),
                              {"tipo": "pontuar", "pedido": _resumo_prompt(mensagens), "probabilidades": probs})
        return probs

    def memoria_mb(self) -> Optional[float]:
        return self.real.memoria_mb() if hasattr(self.real, "memoria_mb") else None


class BackendDemonstracao:
    """Reproduz as respostas gravadas do modelo real (SOLAR_LLM_MODO=demo, ou auto sem torch)."""

    dispositivo = "gravação"
    dtype = "n/a"

    def __init__(self, gravacao: Optional[Gravacao] = None):
        self.gravacao = gravacao if gravacao is not None else Gravacao()
        if not self.gravacao.caminho.exists() or len(self.gravacao) == 0:
            raise erros.FalhaAoCarregarModelo(
                f"Modo demonstração sem respostas gravadas: o arquivo {self.gravacao.caminho} não existe ou está vazio."
            )
        d = self.gravacao.dados
        self.nome = f"{d['modelo']} (respostas gravadas)"
        self.parametros = d.get("parametros") or 0

    def contar_tokens(self, texto: str) -> int:
        gravado = self.gravacao.dados["tokens"].get(chave("tokens", texto=texto))
        # sem a contagem gravada, estima ~3 caracteres por token (português, tokenizador do Qwen)
        return gravado if gravado is not None else max(1, round(len(texto) / 3))

    def _exigir(self, k: str, mensagens: list[dict]) -> dict:
        r = self.gravacao.buscar(k)
        if r is None:
            raise erros.RespostaNaoRegistrada(
                "Modo demonstração: esta pergunta não está entre as respostas gravadas com o modelo real "
                f"(\"{_resumo_prompt(mensagens)[:90]}\")."
            )
        return r

    def gerar(self, mensagens: list[dict], max_novos_tokens: int, prazo_s: float) -> Geracao:
        r = self._exigir(chave("gerar", mensagens=mensagens, max_novos_tokens=max_novos_tokens), mensagens)
        return Geracao(r["texto"], r["tokens_entrada"], r["tokens_saida"], r["tempo_s"], r.get("cortada", False))

    def pontuar(self, mensagens: list[dict], opcoes: dict[str, list[str]]) -> dict[str, float]:
        return dict(self._exigir(chave("pontuar", mensagens=mensagens, opcoes=opcoes), mensagens)["probabilidades"])

    def memoria_mb(self) -> Optional[float]:
        return None

    def info(self) -> dict:
        d = self.gravacao.dados
        return {"modelo_gravado": d["modelo"], "dispositivo_gravacao": d["dispositivo"], "gravado_em": d["gravado_em"],
                "respostas": len(self.gravacao), "cenarios": d.get("cenarios", [])}
