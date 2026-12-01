"""Camada de interface (estado Reflex): o que a tela mostra a partir do núcleo.

Usa as mesmas funções que a tela usa (conversão dos fatores marcados, textos,
faixa do escore e barras da explicação) e compara com o que o app antigo
mostrou para os mesmos casos (referencia_legado.csv).
"""
import csv
import json
import re
from pathlib import Path

import pytest

from nucleo.predicao import FATORES, THRESHOLDS, prever
from risco_mamario.estado import (GRUPOS_FATORES, IDADE_MAX, IDADE_MIN, LIMIARES, barras_explicacao, faixa_risco,
                                  limitar_idade, marcados_para_fatores, texto_prob)
from tests.comparacao import assert_explicacao_equivalente

RAIZ = Path(__file__).resolve().parents[1]
with (RAIZ / "exemplo" / "casos_sinteticos.csv").open(encoding="utf-8") as fh:
    CASOS = {c["caso_id"]: c for c in csv.DictReader(fh)}
with (RAIZ / "tests" / "referencia_legado.csv").open(encoding="utf-8") as fh:
    REFERENCIA = list(csv.DictReader(fh))
TOL = 1e-6


def test_marcados_para_fatores():
    fatores = marcados_para_fatores([FATORES[0], FATORES[5]])
    assert fatores[FATORES[0]] == 1 and fatores[FATORES[5]] == 1
    assert sum(fatores.values()) == 2 and set(fatores) == set(FATORES)


def test_idade_limitada_a_18_97():
    assert (IDADE_MIN, IDADE_MAX) == (18, 97)
    assert [limitar_idade(v) for v in (0, 17, 18, 50.0, 97, 100)] == [18, 18, 18, 50, 97, 97]


def test_grupos_cobrem_os_18_fatores_uma_vez():
    nos_grupos = [f for _, fs in GRUPOS_FATORES for f in fs]
    assert sorted(nos_grupos) == sorted(FATORES)


def test_limiares_da_tela():
    assert [p["rotulo"] for p in LIMIARES] == list(THRESHOLDS)
    assert [p["top"] for p in LIMIARES] == ["Top 25%", "Top 10%", "Top 5%", "Top 1%"]


@pytest.mark.parametrize("p, esperado", [
    (0.0, "Abaixo de todos os cortes"), (0.3554, "Abaixo de todos os cortes"), (0.3555, "Acima do corte 0,3555"),
    (0.4813, "Acima do corte 0,3555"), (0.4814, "Acima do corte 0,4814"), (0.54, "Acima do corte 0,5400"),
    (0.6581, "Acima do corte 0,5400"), (0.6582, "Acima do corte 0,6582"), (1.0, "Acima do corte 0,6582"),
])
def test_faixa_risco(p, esperado):
    assert faixa_risco(p)["rotulo"] == esperado


def test_barras_explicacao():
    barras = barras_explicacao([("gender", -0.4), ("fator_hf_mama_final", 0.1), ("years_age", 0.0)])
    assert [b["nome"] for b in barras] == ["gender", "fator_hf_mama_final"]  # Δp = 0 fica de fora
    assert barras[0]["rotulo"] == "Sexo" and barras[0]["texto"] == "−40,0 p.p."
    assert barras[0]["esquerda"] == "0.00%" and barras[0]["largura"] == "50.00%"  # maior |Δp| ocupa meia escala
    assert barras[1]["esquerda"] == "50.00%" and barras[1]["largura"] == "12.50%"
    assert barras_explicacao([("gender", 0.0)]) == []


def test_textos_iguais_ao_legado_nas_800_linhas():
    """Mesmo número que o legado mostrava, com vírgula decimal, em toda a referência."""
    for ref in REFERENCIA:
        c = CASOS[ref["caso_id"]]
        r = prever(int(c["idade"]), c["sexo"], {f: int(c[f]) for f in FATORES}, THRESHOLDS[ref["limiar"]])
        for ours, theirs in ((r.prob_lesao, ref["texto_prob_lesao"]), (r.prob_nao_lesao, ref["texto_prob_nao_lesao"])):
            legado = re.search(r"([\d.]+%)$", theirs).group(1)
            assert texto_prob(ours) == legado.replace(".", ","), ref["caso_id"]


def _textos(no) -> set[str]:
    """Textos literais de uma árvore renderizada pelo Reflex (guardados como strings JSON)."""
    if isinstance(no, dict):
        return set().union(*(_textos(v) for v in no.values()))
    if isinstance(no, list):
        return set().union(*(_textos(v) for v in no)) if no else set()
    if isinstance(no, str) and no.startswith('"') and no.endswith('"'):
        try:
            return {json.loads(no)}
        except ValueError:
            return set()
    return set()


def test_aviso_fixo_nas_duas_paginas():
    from risco_mamario.componentes.layout import AVISO
    from risco_mamario.paginas.explicacao import pagina_explicacao
    from risco_mamario.paginas.predicao import pagina_predicao
    assert AVISO == "Demonstração. Não é ferramenta clínica nem substitui avaliação médica."
    for pagina in (pagina_predicao, pagina_explicacao):
        assert AVISO in _textos(pagina().render())


@pytest.mark.parametrize("ref", REFERENCIA[::7], ids=lambda r: f"caso{r['caso_id']}-{r['limiar'][:6]}")
def test_tela_igual_ao_legado(ref):
    c = CASOS[ref["caso_id"]]
    marcados = [f for f in FATORES if c[f] == "1"]
    limiar = THRESHOLDS[ref["limiar"]]
    r = prever(int(c["idade"]), c["sexo"], marcados_para_fatores(marcados), limiar)

    # mesmo número que o legado mostrava, agora com vírgula decimal
    legado = re.search(r"([\d.]+)%$", ref["texto_prob_lesao"]).group(1)
    assert texto_prob(r.prob_lesao) == legado.replace(".", ",") + "%"
    assert r.classe == ref["classe"]
    assert_explicacao_equivalente(r.explicacao, json.loads(ref["explicacao_top8"]), TOL)

    barras = barras_explicacao(r.explicacao)
    assert [b["nome"] for b in barras] == [n for n, v in r.explicacao if v != 0]
    assert [float(b["valor"]) for b in barras] == pytest.approx([v for _, v in r.explicacao if v != 0], abs=1e-4)


def test_explicacao_descreve_o_modelo_publicado():
    from risco_mamario.paginas import explicacao as ex
    assert "21 features" not in ex.DADOS
    assert "**20 entradas**" in ex.DADOS and "**18 fatores de risco**" in ex.DADOS
    assert "RandomForest" in ex.MODELAGEM and "1.000 árvores" in ex.MODELAGEM
    assert "regressão logística" in ex.AVISO_METRICAS and "RandomForest" in ex.AVISO_METRICAS


def test_modelo_publicado_tem_20_entradas():
    import onnxruntime as ort
    sess = ort.InferenceSession(str(RAIZ / "modelos" / "modelo_final_proba4.onnx"))
    assert sess.get_inputs()[0].shape[1] == 20 == len(FATORES) + 2


def test_paginas_compilam():
    from risco_mamario.paginas.explicacao import pagina_explicacao
    from risco_mamario.paginas.predicao import pagina_predicao
    from risco_mamario.risco_mamario import app
    assert app is not None
    pagina_predicao().render()
    pagina_explicacao().render()
