"""Núcleo de predição de lesão mamária.

Reproduz, sem interface, a lógica do app Streamlit legado
(`app_predicao_risco_mamario/app.py`): ordem das features, normalização da
idade, inferência ONNX, classe por limiar e explicação local por perturbação.
Qualquer mudança aqui precisa manter os testes de paridade
(`tests/test_paridade.py`) passando.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Mapping

import numpy as np
import onnxruntime as ort

CAMINHO_MODELO = Path(__file__).resolve().parents[1] / "modelos" / "modelo_final_proba4.onnx"

# A ordem precisa ser exatamente a do treinamento.
ORDERED_FEATURES: list[str] = [
    "gender", "years_age",
    "fator_ca_ovario_final", "fator_hf_mama_final", "fator_genital_final",
    "fator_obesidade_final", "fator_sobrepeso_final", "fator_etilismo_final",
    "fator_tabagismo_final", "fator_alimentacao_final", "fator_sedentarismo_final",
    "fator_radiacao_final", "fator_anticoncepcao_final", "fator_dislipidemia_final",
    "fator_diabetes_final", "fator_hipertensao_final", "fator_gestacao_final",
    "fator_mental_final", "fator_neoplasias_final", "fator_menarca_final",
]
FATORES: list[str] = ORDERED_FEATURES[2:]

# Perguntas mostradas na tela, na mesma ordem e coluna do app legado.
PERGUNTAS: dict[str, str] = {
    "fator_ca_ovario_final": "História de CA de ovário na família/pessoal?",
    "fator_hf_mama_final": "História familiar de CA de mama?",
    "fator_genital_final": "Fator genital?",
    "fator_obesidade_final": "Obesidade?",
    "fator_sobrepeso_final": "Sobrepeso?",
    "fator_etilismo_final": "Etilismo?",
    "fator_tabagismo_final": "Tabagismo?",
    "fator_alimentacao_final": "Alimentação inadequada?",
    "fator_sedentarismo_final": "Sedentarismo?",
    "fator_radiacao_final": "Exposição à radiação?",
    "fator_anticoncepcao_final": "Uso de anticoncepção?",
    "fator_dislipidemia_final": "Dislipidemia?",
    "fator_diabetes_final": "Diabetes?",
    "fator_hipertensao_final": "Hipertensão?",
    "fator_gestacao_final": "Gestação?",
    "fator_mental_final": "Transtorno mental?",
    "fator_neoplasias_final": "Outras neoplasias?",
    "fator_menarca_final": "Menarca precoce?",
}

# Nomes curtos usados no gráfico de explicação.
PRETTY: dict[str, str] = {
    "gender": "Sexo (1=Masculino)",
    "years_age": "Idade (normalizada)",
    "fator_ca_ovario_final": "Hist. CA ovário (fam/pessoal)",
    "fator_hf_mama_final": "Hist. fam. CA mama",
    "fator_genital_final": "Fator genital",
    "fator_obesidade_final": "Obesidade",
    "fator_sobrepeso_final": "Sobrepeso",
    "fator_etilismo_final": "Etilismo",
    "fator_tabagismo_final": "Tabagismo",
    "fator_alimentacao_final": "Alimentação inadequada",
    "fator_sedentarismo_final": "Sedentarismo",
    "fator_radiacao_final": "Exposição à radiação",
    "fator_anticoncepcao_final": "Uso de anticoncepção",
    "fator_dislipidemia_final": "Dislipidemia",
    "fator_diabetes_final": "Diabetes",
    "fator_hipertensao_final": "Hipertensão",
    "fator_gestacao_final": "Gestação",
    "fator_mental_final": "Transtorno mental",
    "fator_neoplasias_final": "Outras neoplasias",
    "fator_menarca_final": "Menarca precoce",
}

# Limiares pré-definidos; o padrão é o segundo (0.4814), como no legado.
THRESHOLDS: dict[str, float] = {
    "0.3555 (Top 25%) – triagem ampla": 0.3555,
    "0.4814 (Top 10%) – equilíbrio prático": 0.4814,
    "0.5400 (Top 5%) – mais precisão": 0.5400,
    "0.6582 (Top 1%) – casos extremos": 0.6582,
}
LIMIAR_PADRAO = "0.4814 (Top 10%) – equilíbrio prático"

# Baselines da explicação local: idade 0.50, demais 0.0.
BASELINES: dict[str, float] = {"gender": 0.0, "years_age": 0.50}
TOP_EXPLICACAO = 8


def normalize_age(age_years: float) -> float:
    """Normaliza a idade em 0–1 dividindo por 97 (escala do treino)."""
    return max(0.0, min(1.0, age_years / 97.0))


def sexo_para_codigo(sexo: str) -> int:
    """'Feminino' -> 0, qualquer outro valor ('Masculino') -> 1."""
    return 0 if sexo == "Feminino" else 1


def montar_vetor(idade: int, sexo: str, fatores: Mapping[str, int]) -> np.ndarray:
    """Monta o vetor (1, 20) float32 na ordem exata do treino.

    `fatores` mapeia o nome de cada fator para 0 ou 1; fatores ausentes valem 0.
    """
    valores = [float(sexo_para_codigo(sexo)), float(normalize_age(idade))]
    valores += [float(int(fatores.get(f, 0))) for f in FATORES]
    return np.array([valores], dtype=np.float32)


@lru_cache(maxsize=1)
def carregar_sessao(caminho: str = str(CAMINHO_MODELO)) -> ort.InferenceSession:
    """Carrega a sessão ONNX uma vez por processo."""
    return ort.InferenceSession(caminho, providers=["CPUExecutionProvider"])


def probabilidades(x: np.ndarray, sessao: ort.InferenceSession | None = None) -> tuple[float, float]:
    """Retorna (prob_nao_lesao, prob_lesao) para um vetor (1, 20).

    Segue a mesma ordem de tentativas do legado: matriz (1, 2), matriz (1, 1),
    lista de dicionários (ZipMap) e, por fim, só o rótulo.
    """
    sessao = sessao or carregar_sessao()
    nome_entrada = sessao.get_inputs()[0].name
    nomes_saida = [o.name for o in sessao.get_outputs()]
    esperado = sessao.get_inputs()[0].shape[-1]
    if x.shape[1] != esperado:
        raise ValueError(f"Ordem/quantidade de features divergente ({x.shape[1]} != {esperado}).")

    saidas = sessao.run(nomes_saida, {nome_entrada: x})
    prob_pos = prob_neg = None

    if "probabilities" in nomes_saida:
        p = saidas[nomes_saida.index("probabilities")]
        try:
            parr = np.array(p)
            if parr.ndim == 2 and parr.shape[1] == 2:
                prob_neg, prob_pos = float(parr[0, 0]), float(parr[0, 1])
            elif parr.ndim == 2 and parr.shape[1] == 1:
                prob_pos = float(parr[0, 0])
                prob_neg = 1.0 - prob_pos
        except Exception:
            pass
        if prob_pos is None and isinstance(p, list) and p and isinstance(p[0], dict):
            d = p[0]
            prob_pos = float(d.get(1, d.get("1", 0.0)))
            prob_neg = float(d.get(0, d.get("0", 1.0)))

    if prob_pos is None:
        rotulo = saidas[nomes_saida.index("label")] if "label" in nomes_saida else saidas[0]
        prob_pos = 1.0 if int(np.array(rotulo).ravel()[0]) == 1 else 0.0
        prob_neg = 1.0 - prob_pos

    return float(prob_neg), float(prob_pos)


def classificar(prob_lesao: float, limiar: float) -> str:
    """Classe exibida: alto risco se a probabilidade atinge o limiar."""
    return "Alto risco de lesão" if prob_lesao >= limiar else "Baixo risco de lesão"


def explicacao_local(x: np.ndarray, sessao: ort.InferenceSession | None = None) -> list[tuple[str, float]]:
    """Efeito marginal local de cada variável, na ordem de ORDERED_FEATURES.

    Δp = p(original) − p(variável levada ao baseline), mantendo as demais fixas.
    Positivo: a variável aumentou o risco. Variável já no baseline: Δp = 0.
    """
    sessao = sessao or carregar_sessao()
    p_ref = probabilidades(x, sessao)[1]
    trabalho = x.copy()
    deltas: list[tuple[str, float]] = []
    for j, nome in enumerate(ORDERED_FEATURES):
        antigo = float(trabalho[0, j])
        base = BASELINES.get(nome, 0.0)
        if antigo == base:
            deltas.append((nome, 0.0))
            continue
        trabalho[0, j] = base
        deltas.append((nome, float(p_ref - probabilidades(trabalho, sessao)[1])))
        trabalho[0, j] = antigo
    return deltas


def top_explicacao(deltas: list[tuple[str, float]], n: int = TOP_EXPLICACAO) -> list[tuple[str, float]]:
    """As n variáveis de maior |Δp|, em ordem decrescente (ordenação estável, como no legado)."""
    return sorted(deltas, key=lambda t: abs(t[1]), reverse=True)[:n]


@dataclass(frozen=True)
class Resultado:
    prob_lesao: float
    prob_nao_lesao: float
    limiar: float
    classe: str
    dados_enviados: dict
    explicacao: list[tuple[str, float]]  # top 8, maior |Δp| primeiro


def prever(idade: int, sexo: str, fatores: Mapping[str, int], limiar: float) -> Resultado:
    """Fluxo completo do botão 'Calcular probabilidade'."""
    x = montar_vetor(idade, sexo, fatores)
    prob_neg, prob_pos = probabilidades(x)
    dados = {
        "gender": sexo_para_codigo(sexo),
        "years_age (norm 0–1)": round(normalize_age(idade), 3),
        **{f: int(v) for f, v in zip(FATORES, x[0, 2:].astype(int).tolist())},
    }
    return Resultado(
        prob_lesao=prob_pos,
        prob_nao_lesao=prob_neg,
        limiar=limiar,
        classe=classificar(prob_pos, limiar),
        dados_enviados=dados,
        explicacao=top_explicacao(explicacao_local(x)),
    )
