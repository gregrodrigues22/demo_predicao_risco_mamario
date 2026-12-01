"""Tela do simulador: perfil, fatores de risco e ponto de corte à esquerda;
escore, faixa e explicação local à direita, recalculados a cada mudança."""
import reflex as rx

from risco_mamario.componentes.layout import chip_escuro, container, hero, pagina_base, rotulo_mono
from risco_mamario.estado import GRUPOS_FATORES, IDADE_MAX, IDADE_MIN, LIMIARES, ROTULOS, gradiente_cortes
from risco_mamario.estado import EstadoPredicao as E


def _cartao(*filhos, **props) -> rx.Component:
    return rx.box(*filhos, class_name="cartao", padding=["18px", "24px"], width="100%", **props)


def _titulo_cartao(numero: str, titulo: str, *direita: rx.Component) -> rx.Component:
    return rx.hstack(
        rx.hstack(
            rotulo_mono(numero, color="#4C5438", background="#EEF3CF", padding="2px 6px", border_radius="3px"),
            rx.heading(titulo, as_="h2", size="4", class_name="titulo-marca", weight="bold"),
            spacing="3", align="center",
        ),
        rx.spacer(),
        *direita,
        width="100%", align="center", margin_bottom="16px",
    )


def _perfil() -> rx.Component:
    return _cartao(
        _titulo_cartao("01", "Perfil"),
        rx.grid(
            rx.vstack(
                rotulo_mono("Idade", color="#60605F"),
                rx.hstack(
                    rx.text(E.idade, class_name="titulo-marca", size="8", weight="bold", line_height="1"),
                    rx.text("anos", size="2", color="#60605F"),
                    align="baseline", spacing="2",
                ),
                rx.slider(value=[E.idade], min=IDADE_MIN, max=IDADE_MAX, step=1, on_change=E.mover_idade,
                          on_value_commit=E.confirmar_idade, size="2", width="100%", aria_label="Idade em anos"),
                spacing="2", width="100%",
            ),
            rx.vstack(
                rotulo_mono("Sexo", color="#60605F"),
                rx.segmented_control.root(
                    rx.segmented_control.item("Feminino", value="Feminino"),
                    rx.segmented_control.item("Masculino", value="Masculino"),
                    value=E.sexo, on_change=E.definir_sexo, size="3", width="100%", aria_label="Sexo",
                ),
                spacing="2", width="100%",
            ),
            columns=rx.breakpoints(initial="1", sm="2"), spacing="6", width="100%",
        ),
    )


def _fatores() -> rx.Component:
    grupos = [
        rx.vstack(
            rotulo_mono(titulo, color="#60605F"),
            rx.checkbox_cards.root(
                *[rx.checkbox_cards.item(rx.text(ROTULOS[f], size="2"), value=f) for f in fatores],
                value=E.marcados, on_value_change=E.definir_marcados,
                columns=rx.breakpoints(initial="1", sm="2"), gap="2", size="1", width="100%",
            ),
            spacing="2", width="100%",
        )
        for titulo, fatores in GRUPOS_FATORES
    ]
    return _cartao(
        _titulo_cartao(
            "02", "Fatores de risco",
            rx.badge(E.n_marcados.to_string() + " de 18", variant="soft", color_scheme="gray", size="2"),
            rx.cond(E.n_marcados > 0,
                    rx.button(rx.icon("rotate_ccw", size=14), "Limpar", variant="ghost", color_scheme="gray",
                              size="1", on_click=E.limpar_fatores)),
        ),
        rx.text("Marque os fatores presentes. O resultado é atualizado na hora.", size="2", color="#60605F",
                margin_bottom="14px"),
        rx.vstack(*grupos, spacing="5", width="100%"),
    )


def _cortes() -> rx.Component:
    return _cartao(
        _titulo_cartao("03", "Ponto de corte"),
        rx.text("Define a partir de qual escore o caso é sinalizado como alto risco. Cortes mais baixos "
                "sinalizam mais pessoas (mais sensibilidade); mais altos, menos pessoas com mais precisão.",
                size="2", color="#60605F", margin_bottom="14px"),
        rx.radio_cards.root(
            *[rx.radio_cards.item(
                rx.vstack(
                    rx.text(p["top"], class_name="titulo-marca", weight="bold", size="3", white_space="nowrap"),
                    rx.text(p["valor"], size="1", class_name="rotulo-mono", color="#60605F"),
                    rx.text(p["descricao"], size="1", color="#2A2A28"),
                    spacing="1", width="100%", align="start",
                ),
                value=p["rotulo"],
            ) for p in LIMIARES],
            value=E.limiar_rotulo, on_value_change=E.definir_limiar,
            columns=rx.breakpoints(initial="2", lg="4"), gap="2", size="1", width="100%",
        ),
    )


def _medidor() -> rx.Component:
    """Anel com o escore, na cor da faixa."""
    return rx.box(
        rx.vstack(
            rx.text(E.texto_prob_lesao, class_name="titulo-marca", weight="bold", size="8", color="white",
                    line_height="1"),
            rotulo_mono("escore", color="#9A9A96"),
            spacing="1", align="center", justify="center", width="100%", height="100%",
        ),
        width="168px", height="168px", border_radius="50%", flex_shrink="0",
        role="img", aria_label="Escore do modelo: " + E.texto_prob_lesao,
        background=f"radial-gradient(closest-side, #161615 79%, transparent 80% 100%), "
                   f"conic-gradient({E.faixa['cor']} {E.prob_pct}, #2C2C2A 0)",
    )


def _regua() -> rx.Component:
    """Escala 0–100% com os 4 cortes, o corte escolhido em destaque e o escore."""
    # 10% e 5% ficam próximos (0,48 e 0,54): rótulos ancorados para fora para não se sobrepor.
    ancora = {"Top 25%": "-100%", "Top 10%": "-100%", "Top 5%": "0%", "Top 1%": "-50%"}
    marcadores = [
        rx.box(
            rx.box(width="1px", height="14px", background="#6B6B67"),
            rx.text(p["top"].replace("Top ", ""), size="1", class_name="rotulo-mono", color="#8A8A86",
                    position="absolute",
                    top="16px", transform=f"translateX({ancora[p['top']]})", white_space="nowrap", padding_x="3px"),
            position="absolute", left=f"{float(p['valor'].replace(',', '.')) * 100:.2f}%", top="-3px",
        )
        for p in LIMIARES
    ]
    return rx.box(
        rx.box(
            rx.box(position="absolute", inset="0", border_radius="999px",
                   background=gradiente_cortes(),
                   opacity="0.9"),
            *marcadores,
            rx.box(position="absolute", left=E.limiar_pct, top="-6px", width="2px", height="20px",
                   background="white", transform="translateX(-1px)"),
            rx.box(position="absolute", left=E.prob_pct, top="50%", width="16px", height="16px",
                   border_radius="50%", background="white", border="3px solid #0F0F0F",
                   box_shadow="0 0 0 2px white", transform="translate(-50%, -50%)",
                   transition="left 300ms ease"),
            position="relative", height="8px", width="100%",
            role="img", aria_label="Escore " + E.texto_prob_lesao + " na escala de 0 a 100%, com os 4 cortes",
        ),
        rx.hstack(rotulo_mono("0%", color="#6B6B67"), rx.spacer(), rotulo_mono("100%", color="#6B6B67"),
                  margin_top="22px"),
        width="100%", padding_top="6px",
    )


def _painel_resultado() -> rx.Component:
    return rx.box(
        rx.hstack(
            rotulo_mono("Resultado", color="#C4D84E"),
            rx.spacer(),
            rx.text(E.limiar_texto, size="1", class_name="rotulo-mono", color="#9A9A96"),
            width="100%", align="center",
        ),
        rx.flex(
            _medidor(),
            rx.vstack(
                # Texto da classe adaptado à leitura de triagem; a classe do núcleo
                # ("Alto/Baixo risco de lesão") não muda e segue nos testes de paridade.
                rx.badge(
                    rx.cond(E.alto_risco, rx.icon("flag", size=14), rx.icon("circle_minus", size=14)),
                    rx.cond(E.alto_risco, "Sinalizado para investigação", "Não sinalizado"),
                    size="3", variant="solid", radius="small",
                    color_scheme=rx.cond(E.alto_risco, "amber", "gray"),
                    high_contrast=~E.alto_risco,
                ),
                rx.text(E.faixa["rotulo"], class_name="titulo-marca", weight="bold", size="5",
                        color=E.faixa["cor"]),
                rx.text(E.faixa["descricao"], size="2", color="#BDBDBA"),
                rx.text("Escore do modelo para qualquer lesão mamária (benigna ou maligna). Não é uma chance "
                        "calibrada: compare-o com os cortes.", size="2", color="#BDBDBA"),
                spacing="2", align="start",
            ),
            direction=rx.breakpoints(initial="column", sm="row"), gap="20px", align="center",
            margin_y="18px",
        ),
        _regua(),
        background="#161615", border="1px solid #2A2A28", border_radius="6px", padding=["18px", "24px"],
        width="100%", id="resultado", scroll_margin_top="80px",
    )


def _resumo_movel() -> rx.Component:
    """No celular o painel fica abaixo do formulário; esta barra mostra o escore o tempo todo."""
    return rx.link(
        rx.hstack(
            rx.box(width="10px", height="10px", border_radius="50%", background=E.faixa["cor"], flex_shrink="0"),
            rx.text(E.texto_prob_lesao, class_name="titulo-marca", weight="bold", size="4", color="white"),
            rx.text(E.faixa["rotulo"], size="2", color="#BDBDBA", white_space="nowrap", overflow="hidden",
                    text_overflow="ellipsis"),
            rx.spacer(),
            rx.text("Ver resultado", size="2", color="#C4D84E", white_space="nowrap"),
            rx.icon("arrow_down", size=14, color="#C4D84E"),
            align="center", spacing="2", width="100%",
        ),
        href="#resultado", underline="none",
        position="fixed", left="12px", right="12px", bottom="64px", z_index="90",
        padding="10px 14px", background="#0F0F0F", border="1px solid #33332F", border_radius="6px",
        box_shadow="0 8px 24px rgba(0,0,0,0.25)", display=["flex", "flex", "flex", "none"],
    )


def _linha_barra(b) -> rx.Component:
    return rx.grid(
        rx.text(b["rotulo"], size="2", color="#2A2A28", white_space="nowrap", overflow="hidden",
                text_overflow="ellipsis", title=b["rotulo"]),
        rx.box(
            rx.box(position="absolute", left="50%", top="-4px", bottom="-4px", width="1px", background="#CFCFC8"),
            rx.box(position="absolute", left=b["esquerda"], width=b["largura"], top="0", bottom="0",
                   background=b["cor"], border_radius="2px"),
            position="relative", height="12px", width="100%",
        ),
        rx.text(b["texto"], size="1", font_family="var(--fonte-mono)", color="#60605F", text_align="right",
                white_space="nowrap"),
        columns="minmax(120px, 1.5fr) 2fr 76px", gap="12px", align_items="center", width="100%",
        title=b["valor"],
    )


def _explicacao() -> rx.Component:
    return _cartao(
        rx.hstack(
            rx.heading("O que mais pesou", as_="h2", size="4", class_name="titulo-marca", weight="bold"),
            rx.spacer(),
            rx.hstack(
                rx.hstack(rx.box(width="10px", height="10px", background="#E0484D", border_radius="2px"),
                          rx.text("aumenta", size="1", color="#60605F"), spacing="1", align="center"),
                rx.hstack(rx.box(width="10px", height="10px", background="#4C5438", border_radius="2px"),
                          rx.text("reduz", size="1", color="#60605F"), spacing="1", align="center"),
                spacing="3",
            ),
            width="100%", align="center", margin_bottom="14px",
        ),
        rx.cond(
            E.barras.length() > 0,
            rx.vstack(rx.foreach(E.barras, _linha_barra), spacing="3", width="100%"),
            rx.text("Nenhuma variável difere do valor de referência.", size="2", color="#60605F"),
        ),
        rx.text(
            "Efeito marginal local: para cada variável, quanto o escore muda quando ela volta ao valor de "
            "referência (fatores → ausente; idade → 0,50 na escala normalizada, 48,5 anos; sexo → feminino), "
            "com as demais fixas. Explica este caso, não o modelo em geral. Valores em pontos percentuais (p.p.).",
            size="1", color="#60605F", margin_top="16px",
        ),
        rx.accordion.root(
            rx.accordion.item(
                header=rx.text("Dados enviados ao modelo", size="2"),
                content=rx.code_block(E.dados_enviados, language="json", width="100%", font_size="12px"),
                value="dados",
            ),
            type="single", collapsible=True, variant="ghost", margin_top="12px",
        ),
    )


def pagina_predicao() -> rx.Component:
    return pagina_base(
        "predicao",
        hero(
            "Patients2Python · prova de conceito",
            "Estratificação de risco para lesão mamária",
            "Simule um caso e veja como o modelo, treinado com dados de uma operadora de saúde, prioriza "
            "pessoas para investigação na atenção primária.",
            rx.flex(
                chip_escuro("sliders_horizontal", "20 variáveis"),
                chip_escuro("trees", "RandomForest · 1.000 árvores"),
                chip_escuro("scale", "explicação local"),
                wrap="wrap", gap="8px", margin_top="8px",
            ),
        ),
        container(
            rx.grid(
                rx.vstack(_perfil(), _fatores(), _cortes(), spacing="4", width="100%", min_width="0"),
                rx.box(
                    rx.vstack(_painel_resultado(), _explicacao(), spacing="4", width="100%"),
                    position=["static", "static", "static", "sticky"], top="84px", min_width="0",
                ),
                columns=rx.breakpoints(initial="1", lg="minmax(0, 1.15fr) minmax(0, 1fr)"),
                gap="20px", align_items="start", width="100%",
            ),
            margin_top="-24px",
        ),
        _resumo_movel(),
    )
