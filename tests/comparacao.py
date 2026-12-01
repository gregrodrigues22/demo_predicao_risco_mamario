"""Comparação da explicação local tolerante a empates de |Δp|.

O RandomForest tem 1.000 árvores, então Δp anda em múltiplos de 0,001 e empates
exatos são comuns (ex.: caso 108, três variáveis com Δp = 0,003). Entre
plataformas (Windows x Linux) o onnxruntime pode diferir no último bit do
float32, e isso muda a ordem das variáveis empatadas na ordenação por |Δp|,
tanto no app novo quanto no legado. Por isso a comparação exige:
- os mesmos |Δp| na mesma posição (tolerância `tol`);
- o mesmo Δp, com sinal, para cada variável presente nas duas listas;
- as mesmas variáveis em cada grupo de empate que cabe inteiro no top 8.
Só a ordem dentro de um grupo empatado fica livre, e no último grupo (que pode
continuar além do corte do top 8) também quais variáveis entraram.
"""
import pytest


def assert_explicacao_equivalente(obtida, esperada, tol):
    assert len(obtida) == len(esperada)
    for (_, v), (_, ve) in zip(obtida, esperada):
        assert abs(v) == pytest.approx(abs(ve), abs=tol)

    valores_esperados = dict(esperada)
    for nome, v in obtida:
        if nome in valores_esperados:
            assert v == pytest.approx(valores_esperados[nome], abs=tol), nome

    # grupos de posições consecutivas com o mesmo |Δp| esperado
    grupos, inicio = [], 0
    for i in range(1, len(esperada) + 1):
        if i == len(esperada) or abs(abs(esperada[i][1]) - abs(esperada[inicio][1])) > tol:
            grupos.append((inicio, i))
            inicio = i
    for ini, fim in grupos[:-1]:
        assert {n for n, _ in obtida[ini:fim]} == {n for n, _ in esperada[ini:fim]}
