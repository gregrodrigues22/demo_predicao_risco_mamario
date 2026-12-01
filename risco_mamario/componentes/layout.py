"""Componentes compartilhados no design system da P2P: barra de navegação,
rodapé com os canais da P2P e aviso fixo de demonstração."""
import reflex as rx

AVISO = "Demonstração. Não é ferramenta clínica nem substitui avaliação médica."
LARGURA_MAX = "1200px"
REPOSITORIO = "https://github.com/gregrodrigues22/demo_predicao_risco_mamario"

LINKS_P2P = [
    ("briefcase", "LinkedIn", "https://www.linkedin.com/in/gregorio-healthdata/"),
    ("play", "YouTube", "https://www.youtube.com/@Patients2Python"),
    ("camera", "Instagram", "https://www.instagram.com/patients2python/"),
    ("globe", "Site", "https://patients2python.com.br/"),
    ("code", "GitHub", "https://github.com/gregrodrigues22"),
    ("users", "Comunidade", "https://chat.whatsapp.com/CBn0GBRQie5B8aKppPigdd"),
    ("message_circle", "WhatsApp", "https://patients2python.sprinthub.site/r/whatsapp-olz"),
    ("graduation_cap", "Escola", "https://app.patients2python.com.br/browse"),
]


def container(*filhos, **props) -> rx.Component:
    return rx.box(*filhos, max_width=LARGURA_MAX, margin_x="auto", padding_x=["16px", "24px", "32px"],
                  width="100%", **props)


def rotulo_mono(texto, **props) -> rx.Component:
    return rx.text(texto, class_name="rotulo-mono", size="1", weight="medium", **props)


def _link_nav(texto: str, href: str, ativo: bool) -> rx.Component:
    return rx.link(texto, href=href, class_name="link-nav ativo" if ativo else "link-nav", size="2",
                   weight="medium")


def navbar(pagina: str) -> rx.Component:
    return rx.box(
        container(
            rx.hstack(
                rx.link(
                    rx.hstack(
                        rx.image(src="/p2p_logo_branco.png", height="22px", width="auto", alt="P2P"),
                        rx.box(width="1px", height="22px", background="#3A3A38", display=["none", "block"]),
                        rotulo_mono("Risco mamário · demo", color="#C4D84E", display=["none", "block"]),
                        spacing="3", align="center",
                    ),
                    href="/", underline="none",
                ),
                rx.spacer(),
                rx.hstack(
                    _link_nav("Simulador", "/", pagina == "predicao"),
                    _link_nav("O modelo", "/explicacao", pagina == "explicacao"),
                    rx.link(rx.icon("code", size=16), href=REPOSITORIO, is_external=True, color="#DBDBDB",
                            title="Código no GitHub", display=["none", "flex"]),
                    spacing="5", align="center",
                ),
                align="center", height="60px",
            ),
        ),
        background="rgba(15,15,15,0.92)",
        backdrop_filter="blur(8px)",
        border_bottom="1px solid #262624",
        position="sticky", top="0", z_index="50",
    )


def hero(rotulo: str, titulo: str, subtitulo: str, *extra: rx.Component) -> rx.Component:
    return rx.box(
        container(
            rx.vstack(
                rotulo_mono(rotulo, color="#C4D84E"),
                rx.heading(titulo, as_="h1", class_name="titulo-marca", size=rx.breakpoints(initial="7", md="8"),
                           color="white", weight="bold", max_width="820px"),
                rx.text(subtitulo, color="#BDBDBA", size=rx.breakpoints(initial="3", md="4"), max_width="720px"),
                *extra,
                spacing="3", align="start",
            ),
            padding_top=["36px", "52px"], padding_bottom=["40px", "56px"],
        ),
        class_name="fundo-pixels",
    )


def chip_escuro(icone: str, texto: str) -> rx.Component:
    return rx.hstack(
        rx.icon(icone, size=14, color="#C4D84E"),
        rx.text(texto, size="1", color="#DBDBDB", class_name="rotulo-mono"),
        spacing="2", align="center", padding="6px 10px", border="1px solid #33332F", border_radius="4px",
        background="rgba(255,255,255,0.03)",
    )


def rodape() -> rx.Component:
    return rx.box(
        container(
            rx.flex(
                rx.vstack(
                    rx.image(src="/p2p_wordmark_branco.png", width="220px", height="auto", alt="Patients2Python"),
                    rx.text("Dados e inteligência artificial aplicados à saúde.", size="2", color="#9A9A96"),
                    spacing="3", align="start",
                ),
                rx.flex(
                    *[rx.link(rx.hstack(rx.icon(i, size=14), rx.text(n, size="2"), spacing="2", align="center"),
                              href=u, is_external=True, color="#DBDBDB", underline="none")
                      for i, n, u in LINKS_P2P],
                    wrap="wrap", spacing="4", max_width="560px",
                ),
                direction=rx.breakpoints(initial="column", md="row"), justify="between", gap="24px",
            ),
            padding_top="40px", padding_bottom="96px",
        ),
        background="#0F0F0F", border_top="3px solid #C4D84E", margin_top="64px",
    )


def aviso_fixo() -> rx.Component:
    """Aviso obrigatório, sempre visível no rodapé da janela."""
    return rx.box(
        rx.hstack(
            rx.icon("triangle_alert", size=15, color="#0F0F0F", flex_shrink="0"),
            rx.text(AVISO, size="1", weight="medium", color="#0F0F0F"),
            spacing="2", align="center", justify="center",
        ),
        position="fixed", bottom="0", left="0", right="0", padding="8px 16px",
        background="#C4D84E", z_index="100",
    )


def pagina_base(pagina: str, *conteudo: rx.Component) -> rx.Component:
    return rx.box(
        navbar(pagina),
        *conteudo,
        rodape(),
        aviso_fixo(),
        min_height="100vh",
    )
