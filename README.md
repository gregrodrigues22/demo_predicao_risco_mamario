# Predição de Lesão Mamária (demonstração)

App em [Reflex](https://reflex.dev) que estima a probabilidade de lesão mamária a partir de idade, sexo e 18 fatores de risco, com um modelo ONNX já treinado. Projeto de portfólio da Patients2Python.

> **Demonstração. Não é ferramenta clínica nem substitui avaliação médica.**

Esta versão substitui o app Streamlit [app_predicao_risco_mamario](https://github.com/gregrodrigues22/app_predicao_risco_mamario). O visual foi refeito com o design system da Patients2Python; o modelo, as variáveis, os cortes e o conteúdo técnico são os do app antigo, e os testes de paridade mostram que as mesmas entradas dão a mesma predição que o código dele. As diferenças estão em `docs/decisoes.md`.

## Como usar
1. Crie o ambiente: `python -m venv .venv`, ative e instale `pip install -r requirements.txt`.
2. Rode `reflex run` e abra http://localhost:3000.
3. Para testar: `pip install -r requirements-dev.txt` e `python -X utf8 -m pytest`.

## Telas
- **Simulador** (`/`): idade, sexo, 18 fatores agrupados e um de 4 pontos de corte. O resultado é recalculado a cada mudança e mostra o escore, a faixa em relação aos cortes (Top 25%, 10%, 5%, 1%), a classe no corte escolhido e as variáveis que mais pesaram (explicação local por perturbação).
- **O modelo** (`/explicacao`): contexto, dados, modelagem, figuras de desempenho, interpretação e limitações.

## Visual
Cores, logos e linguagem visual vêm do design system da Patients2Python (preto `#0F0F0F`, lima `#C4D84E`, oliva `#4C5438`, cinzas `#60605F` e `#DBDBDB`). As fontes da marca não são livres para web; o app usa Archivo expandida nos títulos, Inter no texto e JetBrains Mono nos rótulos. Ajustes do tema Radix ficam em `assets/p2p.css`.

## Estrutura
- `nucleo/`: lógica de predição em Python puro, sem interface.
- `risco_mamario/`: app Reflex (estado, componentes e páginas).
- `modelos/`: modelo ONNX (20 entradas: sexo, idade/97 e 18 fatores 0/1).
- `exemplo/`: 200 casos sintéticos usados nos testes.
- `tests/`: paridade com o app antigo e testes do núcleo.
- `scripts/`: geração dos casos sintéticos e da referência do app antigo.
- `docs/`: decisões e receita de deploy em VM.

## Como a paridade foi verificada
`scripts/gerar_referencia_legado.py` roda o próprio app Streamlit antigo com `streamlit.testing`. Para cada caso sintético e cada um dos 4 limiares, preenche os campos, clica em "Calcular probabilidade" e grava o que o app mostra em `tests/referencia_legado.csv` (800 linhas). `tests/test_paridade.py` exige que o núcleo novo reproduza a probabilidade (tolerância 1e-6), a classe, os textos de probabilidade, os "Dados enviados" e a explicação local. `tests/test_interface.py` confere as funções que a tela usa (fatores marcados, textos, faixa do escore e barras da explicação) contra a mesma referência.

A referência foi gerada com as versões atuais das bibliotecas (numpy 2, onnxruntime 1.32), não com as versões fixadas no app antigo (numpy 1.26.4, onnxruntime 1.18.0). O que está provado é a paridade do código; diferenças de arredondamento entre versões do onnxruntime, se houver, ficam abaixo do que a tela mostra.

## Dados
Não há dados reais neste repositório. O modelo foi treinado com dados de uma operadora de saúde que não são distribuídos aqui. Os casos em `exemplo/` são sintéticos.

## Contato
Gregório Victor Rodrigues · Patients2Python · contato@patients2python.com.br
