"""Gera tests/referencia_legado.csv rodando o PRÓPRIO app Streamlit legado.

Não reimplementa nada: usa streamlit.testing (AppTest) para abrir `_legado/app.py`,
preencher os campos com cada caso de `exemplo/casos_sinteticos.csv`, clicar em
"Calcular probabilidade" e ler o que o app mostra (classe, probabilidades dos
gráficos Plotly, explicação local e "Dados enviados"). Cada caso roda com os 4
limiares.

Requer o legado clonado em `_legado/` e `pip install -r requirements-dev.txt`.
Uso: python -X utf8 scripts/gerar_referencia_legado.py [caminho_do_legado]
"""
from __future__ import annotations

import csv
import json
import logging
import os
import sys
import warnings
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CASOS = RAIZ / "exemplo" / "casos_sinteticos.csv"
SAIDA = RAIZ / "tests" / "referencia_legado.csv"


def main(legado: Path) -> None:
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    from streamlit.testing.v1 import AppTest

    os.chdir(legado)  # o legado procura assets/ relativo ao diretório atual
    sys.path.insert(0, str(RAIZ))
    from nucleo.predicao import FATORES, PERGUNTAS, PRETTY, THRESHOLDS

    nome_por_pretty = {v: k for k, v in PRETTY.items()}
    at = AppTest.from_file(str(legado / "app.py"), default_timeout=120).run()
    radios = {r.label: r for r in at.radio}

    linhas = []
    with CASOS.open(encoding="utf-8") as fh:
        casos = list(csv.DictReader(fh))
    for i, c in enumerate(casos, 1):
        for rotulo_limiar in THRESHOLDS:
            at.slider[0].set_value(int(c["idade"]))
            radios["Sexo"].set_value(c["sexo"])
            for f in FATORES:
                radios[PERGUNTAS[f]].set_value("Sim" if c[f] == "1" else "Não")
            radios["Escolha o limiar de decisão"].set_value(rotulo_limiar)
            at.button[0].click().run()
            if at.exception:
                raise RuntimeError(at.exception)
            radios = {r.label: r for r in at.radio}

            graficos = at.get("plotly_chart")
            barras = json.loads(graficos[0].proto.spec)["data"][0]
            expl = json.loads(graficos[1].proto.spec)["data"][0]
            # o legado inverte a lista para o gráfico; desfaz para ficar maior |Δp| primeiro
            explicacao = [[nome_por_pretty[n], v] for n, v in zip(expl["y"][::-1], expl["x"][::-1])]
            textos = [m.value for m in at.markdown if m.value.startswith("**Prob.")]
            linhas.append({
                "caso_id": c["caso_id"],
                "limiar": rotulo_limiar,
                "prob_nao_lesao": repr(float(barras["y"][0])),
                "prob_lesao": repr(float(barras["y"][1])),
                "classe": at.metric[0].value,
                "texto_prob_lesao": textos[0],
                "texto_prob_nao_lesao": textos[1],
                "explicacao_top8": json.dumps(explicacao),
                "dados_enviados": json.dumps(at.json[0].value if isinstance(at.json[0].value, dict)
                                             else json.loads(at.json[0].value), ensure_ascii=False),
            })
        if i % 25 == 0:
            print(f"{i}/{len(casos)} casos", flush=True)

    with SAIDA.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} linhas de referência em {SAIDA}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "_legado").resolve())
