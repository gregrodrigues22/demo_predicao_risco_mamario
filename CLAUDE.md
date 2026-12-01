# Demo - Predição de Risco Mamário

Este arquivo é lido sozinho em toda conversa aberta nesta pasta. As regras gerais (segredos, terminal, nomes, qualidade) vêm de `C:\Projetos\codigo\CLAUDE.md`, que também é carregado sozinho: não repita aqui, só complemente.

## O que é
Reescrita em Reflex do app Streamlit `app_predicao_risco_mamario`, que estima a probabilidade de lesão mamária (benigna ou maligna) a partir de idade, sexo e 18 fatores de risco, com um modelo ONNX já treinado. É uma demonstração de portfólio da Patients2Python, não uma ferramenta clínica. Visual refeito com o design system da P2P (pedido do Greg em 2026-12-01); a predição precisa continuar igual à do legado (testes de paridade).

## Classificação
- Grupo: demo
- Cliente ou tema: predição de risco mamário (portfólio P2P)
- Repositório: `demo_predicao_risco_mamario` (público), GitHub
- Pasta privada: não usa (sem segredos nem dados reais)
- Responsável pelas decisões: Greg

## Estrutura
```
nucleo/predicao.py        lógica de predição em Python puro (features, idade/97, ONNX, limiares, explicação local)
risco_mamario/            app Reflex: estado.py, componentes/layout.py, paginas/predicao.py e explicacao.py
modelos/                  modelo_final_proba4.onnx, copiado sem alteração do legado
assets/                   logos P2P, p2p.css (tema da marca) e figuras de desempenho do legado
exemplo/                  casos_sinteticos.csv (200 casos sintéticos)
tests/                    test_paridade.py (contra referencia_legado.csv) e test_nucleo.py
scripts/                  gerar_exemplo.py e gerar_referencia_legado.py
docs/                     decisoes.md e deploy_vm.md
_legado/                  clone do app antigo, só consulta (fora do git)
```

## Como rodar
- Ambiente: `.venv` nesta pasta, dependências em `requirements.txt` (app) e `requirements-dev.txt` (testes e referência).
- Modo exemplo (o Claude pode rodar): `reflex run` e abrir http://localhost:3000
- Testes: `python -X utf8 -m pytest` (paridade do núcleo, paridade da tela e unidade)
- Regerar os casos sintéticos: `python -X utf8 scripts/gerar_exemplo.py`
- Regerar a referência do legado (precisa de `_legado/` e streamlit): `python -X utf8 scripts/gerar_referencia_legado.py`

## Dados
| Fonte | Onde fica | Sensível? | Como o Claude acessa |
|---|---|---|---|
| Casos de teste | `exemplo/casos_sinteticos.csv` | não (sintético) | leitura direta |
| Modelo treinado | `modelos/modelo_final_proba4.onnx` | não contém linhas da base de treino | leitura direta |
| Base de treino original | não está neste projeto | sim | não acessa |

## Deploy
VM compartilhada `vm-apps-sp`, em Docker publicado só em `127.0.0.1:3021`, atrás do Caddy do sistema (padrão dos outros apps da VM). Imagem em `Dockerfile` (frontend compilado no build, Granian serve tudo numa porta), compose e bloco do Caddy em `deploy/`, roteiro em `docs/deploy_vm.md`. Ao atualizar o Reflex, conferir as variáveis internas `__REFLEX_*` do `Dockerfile`. Deploy é sempre do Greg ou com o ok dele.

## Regras deste projeto
- Nunca fazer commit ou push no repositório antigo (`_legado/`).
- Visual no design system da P2P: cores, logos e tipografia em `assets/p2p.css` e `risco_mamario/componentes/layout.py`. Referências da marca em `referencias/` (local, fora do git; contém fotos e documentos internos).
- Conteúdo técnico (textos do modelo, variáveis, cortes) igual ao legado, salvo as correções em `docs/decisoes.md`. Mudanças de conteúdo só com pedido explícito.
- Toda mudança em `nucleo/predicao.py` precisa manter `tests/test_paridade.py` passando.
- O aviso "Demonstração. Não é ferramenta clínica nem substitui avaliação médica." fica fixo em todas as telas.

## Revisão
Antes de entregar algo grande (análise, versão do app, relatório), chame o agente `revisor` (`.claude/agents/revisor.md`) passando só o resultado e o objetivo, e aplique ou registre o que ele apontar.

## Decisões
Decisões e premissas ficam em `docs/decisoes.md`, uma por linha com data. Leia antes de propor mudar algo que já foi decidido.
