"""App Reflex: Predição de Lesão Mamária (demonstração), com o design system da P2P."""
import reflex as rx

from nucleo.predicao import carregar_sessao
from risco_mamario.estado import EstadoPredicao
from risco_mamario.paginas.explicacao import pagina_explicacao
from risco_mamario.paginas.predicao import pagina_predicao

FONTES = ("https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800"
          "&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap")

# Carrega o modelo ONNX (1.000 árvores, cerca de 0,5 s) quando o backend sobe, e não no
# primeiro clique: assim nenhum evento da tela espera pela carga. A sessão fica em cache.
carregar_sessao()

app = rx.App(
    stylesheets=[FONTES, "/p2p.css"],
    head_components=[rx.el.link(rel="icon", type="image/png", href="/p2p_icone.png")],
)
app.add_page(pagina_predicao, route="/", title="Simulador de risco mamário · Patients2Python",
             description="Demonstração de um modelo de predição de lesão mamária.",
             on_load=EstadoPredicao.calcular)
app.add_page(pagina_explicacao, route="/explicacao", title="Como o modelo funciona · Patients2Python",
             description="Dados, modelagem, desempenho e limitações do modelo de risco mamário.")
