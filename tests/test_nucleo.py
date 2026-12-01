"""Testes de unidade do núcleo (independem do legado)."""
import numpy as np
import pytest

from nucleo.predicao import (FATORES, ORDERED_FEATURES, classificar, explicacao_local,
                             montar_vetor, normalize_age, probabilidades)


def test_ordem_e_tamanho_do_vetor():
    x = montar_vetor(50, "Masculino", {FATORES[-1]: 1})
    assert x.shape == (1, 20) and x.dtype == np.float32
    assert x[0, 0] == 1.0 and x[0, -1] == 1.0 and x[0, 2:-1].sum() == 0
    assert len(ORDERED_FEATURES) == 20


@pytest.mark.parametrize("idade,esperado", [(0, 0.0), (97, 1.0), (100, 1.0), (-5, 0.0)])
def test_normalize_age_limites(idade, esperado):
    assert normalize_age(idade) == esperado


def test_probabilidades_somam_um():
    neg, pos = probabilidades(montar_vetor(50, "Feminino", {}))
    assert 0 <= pos <= 1 and neg + pos == pytest.approx(1, abs=1e-6)


def test_limiar_inclusivo():
    assert classificar(0.4814, 0.4814) == "Alto risco de lesão"
    assert classificar(0.48139, 0.4814) == "Baixo risco de lesão"


def test_vetor_quantidade_errada():
    with pytest.raises(ValueError):
        probabilidades(np.zeros((1, 19), dtype=np.float32))


def test_explicacao_zero_no_baseline():
    x = montar_vetor(int(0.5 * 97), "Feminino", {})
    deltas = dict(explicacao_local(x))
    assert all(v == 0.0 for k, v in deltas.items() if k != "years_age")


class _SessaoFalsa:
    """Simula saídas ONNX de outros formatos para exercitar os ramos de reserva."""

    def __init__(self, saidas, nomes):
        self._saidas, self._nomes = saidas, nomes

    def get_inputs(self):
        return [type("I", (), {"name": "input", "shape": [None, 20]})()]

    def get_outputs(self):
        return [type("O", (), {"name": n})() for n in self._nomes]

    def run(self, nomes, entrada):
        return self._saidas


X = np.zeros((1, 20), dtype=np.float32)


def test_reserva_matriz_uma_coluna():
    s = _SessaoFalsa([np.array([1]), np.array([[0.3]], dtype=np.float32)], ["label", "probabilities"])
    assert probabilidades(X, s) == pytest.approx((0.7, 0.3))


def test_reserva_zipmap():
    s = _SessaoFalsa([np.array([1]), [{0: 0.25, 1: 0.75}]], ["label", "probabilities"])
    assert probabilidades(X, s) == pytest.approx((0.25, 0.75))


def test_reserva_so_rotulo():
    s = _SessaoFalsa([np.array([1])], ["label"])
    assert probabilidades(X, s) == (0.0, 1.0)
