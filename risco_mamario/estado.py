"""Estado da tela de predição. Toda a lógica numérica fica em nucleo.predicao.

As funções puras deste módulo (faixa, textos, barras da explicação) são as que
a tela usa e são testadas em tests/test_interface.py.
"""
from __future__ import annotations

import json
import re

import reflex as rx

from nucleo.predicao import FATORES, LIMIAR_PADRAO, PERGUNTAS, THRESHOLDS, prever

# Fatores agrupados para a tela (todos os 18, cada um uma vez).
GRUPOS_FATORES: list[tuple[str, list[str]]] = [
    ("Histórico oncológico e reprodutivo", [
        "fator_hf_mama_final", "fator_ca_ovario_final", "fator_neoplasias_final", "fator_genital_final",
        "fator_menarca_final", "fator_gestacao_final", "fator_anticoncepcao_final", "fator_radiacao_final",
    ]),
    ("Estilo de vida", [
        "fator_obesidade_final", "fator_sobrepeso_final", "fator_tabagismo_final",
        "fator_etilismo_final", "fator_alimentacao_final", "fator_sedentarismo_final",
    ]),
    ("Condições clínicas", [
        "fator_hipertensao_final", "fator_diabetes_final", "fator_dislipidemia_final", "fator_mental_final",
    ]),
]
ROTULOS: dict[str, str] = {f: PERGUNTAS[f].rstrip("?") for f in FATORES}
# Rótulos do gráfico de contribuições: os da tela, mais sexo e idade.
ROTULOS_EXPLICACAO: dict[str, str] = {"gender": "Sexo", "years_age": "Idade", **ROTULOS}

# Cores das faixas de escore (da menor para a maior). Lima da marca para a faixa
# abaixo de todos os cortes; tons quentes conforme o escore sobe.
COR_ABAIXO = "#C4D84E"
CORES_FAIXA = ["#F2B33D", "#EE7D33", "#E0484D", "#B3243F"]


def _partes_limiar(rotulo: str) -> dict[str, str]:
    """'0.4814 (Top 10%) – equilíbrio prático' -> valor, top e descrição."""
    m = re.match(r"([\d.]+) \((Top \d+%)\) – (.+)", rotulo)
    if not m:
        raise ValueError(f"Rótulo de limiar fora do padrão: {rotulo!r}")
    return {"rotulo": rotulo, "valor": m.group(1).replace(".", ","), "top": m.group(2),
            "descricao": m.group(3).capitalize()}


LIMIARES: list[dict[str, str]] = [_partes_limiar(r) for r in THRESHOLDS]
# Cortes em ordem crescente, com a cor da faixa que começa em cada um.
_CORTES = sorted(zip(THRESHOLDS.values(), (p["top"] for p in LIMIARES)))


# Faixa de idade da tela: adultos, até o teto da normalização do modelo (idade/97, cortada em 1).
IDADE_MIN, IDADE_MAX = 18, 97


def limitar_idade(valor: float) -> int:
    return max(IDADE_MIN, min(IDADE_MAX, int(valor)))


def numero_br(x: float, casas: int = 1) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def texto_prob(p: float) -> str:
    """Escore em %, uma casa decimal, vírgula decimal (ex.: '48,7%').

    Usa o mesmo formato do legado ({:.1%}) e só troca o separador, para arredondar igual.
    """
    return f"{p:.1%}".replace(".", ",")


def faixa_risco(p: float) -> dict[str, str]:
    """Posição do escore em relação aos 4 cortes da tela.

    Os rótulos "Top 25%/10%/5%/1%" vêm do app legado e não foi possível verificar se
    valem como percentis para o modelo publicado; por isso o título usa o valor do
    corte, e o rótulo do legado aparece só como referência.
    """
    faixa = {"rotulo": "Abaixo de todos os cortes",
             "descricao": f"Escore menor que o corte mais baixo ({numero_br(_CORTES[0][0], 4)}).",
             "cor": COR_ABAIXO}
    for (corte, top), cor in zip(_CORTES, CORES_FAIXA):
        if p >= corte:
            faixa = {"rotulo": f"Acima do corte {numero_br(corte, 4)}",
                     "descricao": f"No app original, este corte é rotulado como {top}.", "cor": cor}
    return faixa


def gradiente_cortes() -> str:
    """Gradiente da régua 0–100%, com as cores das faixas mudando em cada corte."""
    paradas, inicio = [], 0.0
    for (corte, _), cor_antes in zip(_CORTES, [COR_ABAIXO, *CORES_FAIXA]):
        paradas.append(f"{cor_antes} {inicio * 100:.2f}% {corte * 100:.2f}%")
        inicio = corte
    paradas.append(f"{CORES_FAIXA[-1]} {inicio * 100:.2f}% 100%")
    return "linear-gradient(90deg, " + ", ".join(paradas) + ")"


def barras_explicacao(top: list[tuple[str, float]]) -> list[dict[str, str]]:
    """Linhas do gráfico de contribuições, na ordem recebida (maior |Δp| primeiro).

    Barras divergentes a partir do centro: à direita (quente) aumentam o escore,
    à esquerda (oliva) reduzem. Variáveis com Δp = 0 ficam de fora.
    """
    maior = max((abs(v) for _, v in top), default=0.0)
    linhas = []
    for nome, v in top:
        if v == 0 or maior == 0:
            continue
        meia = abs(v) / maior * 50
        linhas.append({
            "nome": nome,
            "rotulo": ROTULOS_EXPLICACAO.get(nome, nome),
            "valor": f"{v:+.4f}",
            "texto": f"{'+' if v > 0 else '−'}{numero_br(abs(v) * 100)} p.p.",
            "esquerda": f"{50 if v > 0 else 50 - meia:.2f}%",
            "largura": f"{meia:.2f}%",
            "cor": "#E0484D" if v > 0 else "#4C5438",
        })
    return linhas


def marcados_para_fatores(marcados: list[str]) -> dict[str, int]:
    """Converte os fatores marcados na tela nos 18 fatores 0/1 do modelo."""
    return {f: int(f in marcados) for f in FATORES}


class EstadoPredicao(rx.State):
    idade: int = 50
    sexo: str = "Feminino"
    marcados: list[str] = []
    limiar_rotulo: str = LIMIAR_PADRAO

    prob_lesao: float = 0.0
    texto_prob_lesao: str = ""
    texto_prob_nao_lesao: str = ""
    alto_risco: bool = False
    classe: str = ""
    faixa: dict[str, str] = {"rotulo": "", "descricao": "", "cor": COR_ABAIXO}
    barras: list[dict[str, str]] = []
    dados_enviados: str = ""

    @rx.var
    def n_marcados(self) -> int:
        return len(self.marcados)

    @rx.var
    def limiar_valor(self) -> float:
        return THRESHOLDS[self.limiar_rotulo]

    @rx.var
    def limiar_texto(self) -> str:
        p = _partes_limiar(self.limiar_rotulo)
        return f"Corte {p['valor']} · {p['top']}"

    @rx.var
    def prob_pct(self) -> str:
        return f"{self.prob_lesao * 100:.2f}%"

    @rx.var
    def limiar_pct(self) -> str:
        return f"{self.limiar_valor * 100:.2f}%"

    # O resultado é recalculado a cada mudança (o legado pedia um clique).
    @rx.event
    def mover_idade(self, valor: list[int | float]):
        self.idade = limitar_idade(valor[0])

    @rx.event
    def confirmar_idade(self, valor: list[int | float]):
        self.idade = limitar_idade(valor[0])
        self.calcular()

    @rx.event
    def definir_sexo(self, valor: str | list[str]):
        if valor:
            self.sexo = valor if isinstance(valor, str) else valor[0]
            self.calcular()

    @rx.event
    def definir_marcados(self, valor: list[str]):
        self.marcados = valor
        self.calcular()

    @rx.event
    def limpar_fatores(self):
        self.marcados = []
        self.calcular()

    @rx.event
    def definir_limiar(self, valor: str):
        self.limiar_rotulo = valor
        self.calcular()

    @rx.event
    def calcular(self):
        r = prever(self.idade, self.sexo, marcados_para_fatores(self.marcados), THRESHOLDS[self.limiar_rotulo])
        self.prob_lesao = r.prob_lesao
        self.texto_prob_lesao = texto_prob(r.prob_lesao)
        self.texto_prob_nao_lesao = texto_prob(r.prob_nao_lesao)
        self.alto_risco = r.classe == "Alto risco de lesão"
        self.classe = r.classe
        self.faixa = faixa_risco(r.prob_lesao)
        self.barras = barras_explicacao(r.explicacao)
        self.dados_enviados = json.dumps(r.dados_enviados, ensure_ascii=False, indent=2)
