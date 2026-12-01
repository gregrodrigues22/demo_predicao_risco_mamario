import reflex as rx

config = rx.Config(
    app_name="risco_mamario",
    telemetry_enabled=False,
    # Tema claro com destaque lima; as cores exatas da marca P2P vêm de assets/p2p.css.
    plugins=[rx.plugins.RadixThemesPlugin(theme=rx.theme(
        appearance="light", accent_color="lime", gray_color="olive", radius="small"))],
    disable_plugins=[rx.plugins.sitemap.SitemapPlugin],
)
