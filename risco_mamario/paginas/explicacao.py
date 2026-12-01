"""Tela 'Como o modelo funciona' (conteúdo de pages/explain.py do legado, novo visual P2P).

Conteúdo mantido do legado, exceto (ver docs/decisoes.md):
- o resíduo de cópia ':contentReference[...]';
- o número de entradas do modelo (o legado dizia "21 features booleanas");
- o aviso de que as métricas e figuras são da regressão logística, enquanto o
  modelo publicado no app é um RandomForest.
"""
import reflex as rx

from risco_mamario.componentes.layout import chip_escuro, container, hero, pagina_base, rotulo_mono
from risco_mamario.estado import LIMIARES

CONTEXTO = """
O câncer de mama é a principal causa de mortalidade entre mulheres no Brasil. 
Com dados clínicos/administrativos e questionários, foi desenvolvido um **algoritmo de predição e estratificação de risco** para **problemas mamários** (benignos ou malignos) visando apoiar **APS** em prevenção, encaminhamento e diagnóstico precoce.
"""

DADOS = """
**Bases utilizadas**: prontuário eletrônico (CID/CIAP/mensurações/atendimentos), contas médicas (CID/TUSS), 
questionários autoaplicáveis e logs de academias.  
O modelo publicado neste app recebe **20 entradas**: **18 fatores de risco** booleanos (0/1), **sexo** (0/1) e **idade** normalizada (0–1).  
O **target** utilizado na modelagem foi “qualquer problema de mama” (benigno **ou** maligno) devido à baixa
ocorrência de malignidade isolada.
"""

EXEMPLOS = """
- História familiar/pessoal de CA de mama; neoplasia de ovário; patologia genital  
- Obesidade, sobrepeso, tabagismo, etilismo, sedentarismo, alimentação inadequada  
- Exposição à radiação, uso de anticoncepcional  
- Dislipidemia, diabetes, hipertensão, saúde mental  
- Outras neoplasias; menarca precoce  
"""

MODELAGEM = """
Modelos comparados: **Logistic Regression**, **RandomForest**, **SVM**, **GaussianNB**, **KNN** e **Rede Neural (Sequential)**,
com **validação cruzada** e **otimização de hiperparâmetros**.  
Para comparação entre estudos e por cobrir toda a faixa de operação, a métrica primária reportada foi **AUC-ROC**.  
O melhor desempenho médio foi da **Regressão Logística** (``class_weight='balanced', max_iter=1000, penalty='l2'``),
com **AUC média = 0,8165** (IC95%: **0,8056 a 0,8229**).

**O modelo publicado neste app não é essa regressão logística.** O arquivo do modelo usado nas predições é um
**RandomForest** (ensemble de **1.000 árvores de decisão**, scikit-learn exportado em ONNX).
"""

AVISO_METRICAS = (
    "As métricas acima e as figuras abaixo são da regressão logística, avaliada por validação cruzada "
    "nos dados da operadora. O modelo publicado é um RandomForest, e as métricas dele não podem ser "
    "recalculadas aqui porque a base de treino não é distribuída com este projeto."
)

INTERPRETACAO = """
- **Probabilidade**: saída usada no app principal; os **limiares** sugeridos (25%, 10%, 5%, 1%) permitem
equilibrar **sensibilidade x precisão** conforme a **capacidade assistencial**.  
- **Triagem**: valores acima do limiar indicam priorização para **investigação/encaminhamento** na APS.  
- **Cuidado**: sempre associar o resultado a avaliação clínica, preferências do paciente/família e diretrizes.  
"""

LIMITACOES = """
- **Rótulo**: para aumentar casos positivos, foi usada a junção **benigno + maligno** (reduz especificidade).  
- **Centro/dados**: dados operadora-específicos; recomenda-se **validação externa** e **recalibração** periódica.  
- **Custo-efetividade**: há proposta de **métrica customizada** que pondera custos de VP/VN/FP/FN para escolher o
**ponto de operação ideal** ao contexto (vide documento).
"""


SECOES = [
    ("01", "Contexto clínico e objetivo", "stethoscope"),
    ("02", "Fontes de dados e atributos", "database"),
    ("03", "Modelagem e métrica", "flask_conical"),
    ("04", "Desempenho", "chart_bar"),
    ("05", "Como interpretar e aplicar", "target"),
    ("06", "Limitações e próximos passos", "list_checks"),
]


def _md(texto: str) -> rx.Component:
    return rx.box(rx.markdown(texto), class_name="markdown-p2p", width="100%")


def _secao(indice: int, *conteudo: rx.Component) -> rx.Component:
    numero, titulo, icone = SECOES[indice]
    return rx.box(
        rx.hstack(
            rx.center(rx.icon(icone, size=18, color="#0F0F0F"), width="36px", height="36px",
                      background="#C4D84E", border_radius="4px", flex_shrink="0"),
            rx.vstack(rotulo_mono(numero, color="#60605F"),
                      rx.heading(titulo, as_="h2", size="5", class_name="titulo-marca", weight="bold"),
                      spacing="0", align="start"),
            spacing="3", align="center", margin_bottom="12px",
        ),
        *conteudo,
        id=f"secao-{numero}", class_name="cartao", padding=["18px", "28px"], width="100%",
        scroll_margin_top="80px",
    )


def _numero(valor: str, rotulo: str, detalhe: str) -> rx.Component:
    return rx.vstack(
        rx.text(valor, class_name="titulo-marca", weight="bold", size="7", color="#0F0F0F", line_height="1"),
        rx.text(rotulo, size="2", weight="medium", color="#2A2A28"),
        rx.text(detalhe, size="1", color="#60605F"),
        spacing="1", align="start", class_name="cartao", padding="18px", width="100%",
        border_top="3px solid #C4D84E",
    )


def _figura(src: str, legenda: str) -> rx.Component:
    return rx.vstack(
        rx.image(src=src, width="100%", alt=legenda, border_radius="4px", border="1px solid #E3E3DD",
                 background="white"),
        rx.text(legenda, size="1", color="#60605F"),
        spacing="2", width="100%",
    )


def _indice() -> rx.Component:
    return rx.vstack(
        rotulo_mono("Nesta página", color="#60605F", margin_bottom="4px"),
        *[rx.link(rx.hstack(rotulo_mono(n, color="#4C5438"), rx.text(t, size="2"), spacing="2", align="center"),
                  href=f"#secao-{n}", color="#2A2A28", underline="none") for n, t, _ in SECOES],
        rx.link(rx.button(rx.icon("arrow_left", size=14), "Voltar ao simulador", size="2", variant="solid",
                          width="100%", margin_top="12px"), href="/", width="100%"),
        spacing="2", align="start", position="sticky", top="84px", display=["none", "none", "none", "flex"],
    )


def _cortes() -> rx.Component:
    return rx.grid(
        *[rx.vstack(
            rx.text(p["top"], class_name="titulo-marca", weight="bold", size="4"),
            rx.text(p["valor"], size="1", class_name="rotulo-mono", color="#60605F"),
            rx.text(p["descricao"], size="2", color="#2A2A28"),
            spacing="1", padding="14px", border="1px solid #E3E3DD", border_radius="4px", width="100%",
        ) for p in LIMIARES],
        columns=rx.breakpoints(initial="2", md="4"), gap="10px", width="100%", margin_bottom="12px",
    )


def pagina_explicacao() -> rx.Component:
    return pagina_base(
        "explicacao",
        hero(
            "Como o modelo funciona",
            "Do dado administrativo ao escore de risco",
            "Como o modelo foi construído, como performa e como interpretar suas saídas.",
            rx.flex(chip_escuro("database", "dados de operadora"), chip_escuro("trees", "RandomForest publicado"),
                    chip_escuro("triangle_alert", "uso demonstrativo"), wrap="wrap", gap="8px", margin_top="8px"),
        ),
        container(
            rx.grid(
                _numero("0,8165", "AUC média", "Regressão logística, validação cruzada (IC95% 0,8056 a 0,8229)"),
                _numero("6", "algoritmos comparados", "Com otimização de hiperparâmetros"),
                _numero("20", "entradas no modelo", "18 fatores, sexo e idade normalizada"),
                _numero("1.000", "árvores", "No RandomForest publicado neste app"),
                columns=rx.breakpoints(initial="2", md="4"), gap="12px", width="100%",
            ),
            rx.grid(
                _indice(),
                rx.vstack(
                    _secao(0, _md(CONTEXTO)),
                    _secao(1, _md(DADOS),
                           rx.accordion.root(
                               rx.accordion.item(header="Exemplos de fatores de risco considerados",
                                                 content=_md(EXEMPLOS), value="exemplos"),
                               type="single", collapsible=True, variant="ghost")),
                    _secao(2, _md(MODELAGEM)),
                    _secao(
                        3,
                        rx.callout.root(
                            rx.callout.icon(rx.icon("triangle_alert")),
                            rx.callout.text(AVISO_METRICAS),
                            color_scheme="amber", variant="surface", margin_bottom="16px",
                        ),
                        rx.grid(
                            _figura("/roc_curve.png", "Curva ROC da regressão logística (AUC ~ 0,82)"),
                            _figura("/pr_curve.png", "Curva Precision-Recall da regressão logística"),
                            _figura("/confusion_matrix.png",
                                    "Matriz de confusão da regressão logística (exemplo do melhor treino)"),
                            columns=rx.breakpoints(initial="1", md="2"), gap="16px", width="100%",
                        ),
                    ),
                    _secao(4, _cortes(), _md(INTERPRETACAO),
                           rx.callout.root(
                               rx.callout.icon(rx.icon("info")),
                               rx.callout.text("Ferramenta de ", rx.text.strong("apoio"),
                                               " à decisão: não substitui o julgamento clínico individual."),
                               color_scheme="gray", variant="surface", margin_top="8px")),
                    _secao(5, _md(LIMITACOES)),
                    rx.text("Baseado no relatório técnico do algoritmo de mamografia/lesão mamária do projeto "
                            "(resumo e imagens).", size="1", color="#60605F"),
                    spacing="4", width="100%", min_width="0",
                ),
                columns=rx.breakpoints(initial="1", lg="220px minmax(0, 1fr)"), gap="28px",
                align_items="start", width="100%", margin_top="28px",
            ),
            margin_top="-24px",
        ),
    )
