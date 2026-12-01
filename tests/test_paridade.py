"""Paridade com o app legado.

`tests/referencia_legado.csv` foi gerado rodando o próprio app Streamlit antigo
(scripts/gerar_referencia_legado.py). Aqui os mesmos casos passam pelo núcleo
novo, que precisa reproduzir probabilidade, classe, textos, explicação local e
"Dados enviados".
"""
import csv
import json
from pathlib import Path

import pytest

from nucleo.predicao import FATORES, THRESHOLDS, prever
from tests.comparacao import assert_explicacao_equivalente

RAIZ = Path(__file__).resolve().parents[1]
TOL = 1e-6

with (RAIZ / "exemplo" / "casos_sinteticos.csv").open(encoding="utf-8") as fh:
    CASOS = {c["caso_id"]: c for c in csv.DictReader(fh)}
with (RAIZ / "tests" / "referencia_legado.csv").open(encoding="utf-8") as fh:
    REFERENCIA = list(csv.DictReader(fh))


def test_referencia_cobre_todos_os_casos_e_limiares():
    assert len(REFERENCIA) == len(CASOS) * len(THRESHOLDS)


@pytest.mark.parametrize("ref", REFERENCIA, ids=lambda r: f"caso{r['caso_id']}-{r['limiar'][:6]}")
def test_paridade(ref):
    c = CASOS[ref["caso_id"]]
    r = prever(int(c["idade"]), c["sexo"], {f: int(c[f]) for f in FATORES}, THRESHOLDS[ref["limiar"]])

    assert r.prob_lesao == pytest.approx(float(ref["prob_lesao"]), abs=TOL)
    assert r.prob_nao_lesao == pytest.approx(float(ref["prob_nao_lesao"]), abs=TOL)
    assert r.classe == ref["classe"]
    assert f"**Prob. Lesão (classe 1):** {r.prob_lesao:.1%}" == ref["texto_prob_lesao"]
    assert f"**Prob. Não-Lesão (classe 0):** {r.prob_nao_lesao:.1%}" == ref["texto_prob_nao_lesao"]
    assert r.dados_enviados == json.loads(ref["dados_enviados"])

    # ordem livre só entre variáveis com |Δp| empatado (ver tests/comparacao.py)
    assert_explicacao_equivalente(r.explicacao, json.loads(ref["explicacao_top8"]), TOL)
