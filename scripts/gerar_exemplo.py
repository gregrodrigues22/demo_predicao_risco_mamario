"""Gera exemplo/casos_sinteticos.csv: casos 100% sintéticos para testes de paridade.

Nenhum dado real. Semente fixa para reprodutibilidade.
Uso: python -X utf8 scripts/gerar_exemplo.py
"""
from pathlib import Path
import csv
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo.predicao import FATORES, THRESHOLDS  # noqa: E402

SEMENTE = 20261201
SAIDA = Path(__file__).resolve().parents[1] / "exemplo" / "casos_sinteticos.csv"
LIMIARES = list(THRESHOLDS)


def caso(idade, sexo, ativos=(), limiar_idx=1):
    return {"idade": idade, "sexo": sexo, **{f: int(f in ativos) for f in FATORES},
            "limiar": LIMIARES[limiar_idx]}


def gerar():
    rng = random.Random(SEMENTE)
    casos = []
    # extremos e idades de borda
    for idade in (0, 1, 49, 50, 97, 100):
        for sexo in ("Feminino", "Masculino"):
            casos.append(caso(idade, sexo))
            casos.append(caso(idade, sexo, FATORES))
    # um fator por vez
    for f in FATORES:
        casos.append(caso(50, "Feminino", [f]))
    # combinações aleatórias
    while len(casos) < 200:
        k = rng.randint(0, len(FATORES))
        casos.append(caso(rng.randint(0, 100), rng.choice(["Feminino", "Feminino", "Feminino", "Masculino"]),
                          rng.sample(FATORES, k)))
    # distribui os 4 limiares entre os casos
    for i, c in enumerate(casos):
        c["limiar"] = LIMIARES[i % 4]
        c["caso_id"] = i + 1
    return casos


if __name__ == "__main__":
    casos = gerar()
    campos = ["caso_id", "idade", "sexo", *FATORES, "limiar"]
    with SAIDA.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(casos)
    print(f"{len(casos)} casos sintéticos em {SAIDA}")
