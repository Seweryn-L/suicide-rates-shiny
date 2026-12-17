"""
Suicide Rates Overview 1985–2015
Aplikacja Shiny for Python — Analiza i Wizualizacja Danych

Główny punkt wejściowy aplikacji.
Uruchomienie: shiny run --reload app.py
"""
from shiny import App, reactive, ui

from data_loader import load_data
from modules.map import map_ui, map_server
from modules.global_trend import global_trend_ui, global_trend_server
from modules.gender_gap import gender_gap_ui, gender_gap_server
from modules.demography import demography_ui, demography_server
from modules.risk_matrix import risk_matrix_ui, risk_matrix_server
from modules.generations import generations_ui, generations_server
from modules.economics import economics_ui, economics_server
from modules.continents import continents_ui, continents_server
from modules.ranking import ranking_ui, ranking_server
from modules.profile import profile_ui, profile_server

# ═══════════════════════════════════════════════════════════════════════════
# Wczytanie danych (jednorazowe, przy starcie aplikacji)
# ═══════════════════════════════════════════════════════════════════════════
DF = load_data()

# ═══════════════════════════════════════════════════════════════════════════
# CSS — niestandardowy motyw ciemny
# ═══════════════════════════════════════════════════════════════════════════
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root {
    --bs-body-font-family: 'Inter', system-ui, -apple-system, sans-serif;
    --bs-body-bg: #0f172a;
    --bs-body-color: #e2e8f0;
    --bs-card-bg: #1e293b;
    --bs-border-color: #334155;
}

body {
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: linear-gradient(135deg, #0f172a 0%, #1a1a2e 50%, #0f172a 100%);
    color: #e2e8f0;
    min-height: 100vh;
}

/* --- Navbar --- */
.navbar, .bslib-page-navbar > nav {
    background: rgba(15, 23, 42, 0.95) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid #334155;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}
.navbar-brand {
    font-weight: 700;
    font-size: 1.15rem;
    color: #e2e8f0 !important;
}
.nav-link {
    color: #94a3b8 !important;
    font-weight: 500;
    transition: color 0.2s, border-bottom 0.2s;
    padding: 0.6rem 1rem !important;
}
.nav-link:hover, .nav-link.active {
    color: #e2e8f0 !important;
    border-bottom: 2px solid #6366f1;
}

/* --- Sidebar --- */
.bslib-sidebar-layout > .sidebar {
    background: #1e293b !important;
    border-right: 1px solid #334155;
}
.sidebar .form-label, .sidebar label {
    color: #94a3b8;
    font-size: 0.82rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

/* --- Cards --- */
.card, .bslib-card {
    background: #1e293b !important;
    border: 1px solid #334155;
    border-radius: 12px;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
    transition: box-shadow 0.3s ease;
}
.card:hover {
    box-shadow: 0 8px 30px rgba(99, 102, 241, 0.15);
}
.card-header {
    background: transparent !important;
    border-bottom: 1px solid #334155;
    color: #e2e8f0;
    font-weight: 600;
}

/* --- Value Boxes --- */
.bslib-value-box {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%) !important;
    border: 1px solid #334155;
    border-radius: 12px;
    transition: transform 0.2s, box-shadow 0.2s;
}
.bslib-value-box:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(99, 102, 241, 0.2);
}

/* --- Inputs --- */
.form-control, .form-select, .selectize-input {
    background: #0f172a !important;
    border: 1px solid #334155 !important;
    color: #e2e8f0 !important;
    border-radius: 8px;
}
.form-control:focus, .form-select:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.25) !important;
}

/* selectize dropdown */
.selectize-dropdown {
    background: #1e293b !important;
    border: 1px solid #334155 !important;
    color: #e2e8f0 !important;
}
.selectize-dropdown .option {
    color: #e2e8f0 !important;
}
.selectize-dropdown .option.active {
    background: #6366f1 !important;
}
.selectize-input .item {
    background: #6366f1 !important;
    color: white !important;
    border-radius: 4px;
}

/* --- Slider --- */
.irs--shiny .irs-bar, .irs--shiny .irs-from, .irs--shiny .irs-to, .irs--shiny .irs-single {
    background: #6366f1 !important;
    border-color: #6366f1 !important;
}
.irs--shiny .irs-handle {
    border-color: #6366f1 !important;
}

/* --- Radio / Checkbox --- */
.form-check-input:checked {
    background-color: #6366f1;
    border-color: #6366f1;
}

/* --- Buttons --- */
.btn-outline-light {
    border-color: #6366f1;
    color: #6366f1;
    border-radius: 8px;
    font-weight: 500;
    transition: all 0.2s;
}
.btn-outline-light:hover {
    background: #6366f1;
    color: white;
    box-shadow: 0 4px 15px rgba(99, 102, 241, 0.35);
}

/* --- Switch --- */
.form-switch .form-check-input:checked {
    background-color: #6366f1;
    border-color: #6366f1;
}

/* --- Data Grid --- */
.shiny-data-grid {
    background: #1e293b !important;
    color: #e2e8f0 !important;
}
.shiny-data-grid table thead th {
    background: #0f172a !important;
    color: #94a3b8 !important;
    border-bottom: 2px solid #6366f1 !important;
    font-weight: 600;
    text-transform: uppercase;
    font-size: 0.78rem;
    letter-spacing: 0.04em;
}
.shiny-data-grid table tbody td {
    border-color: #334155 !important;
    color: #e2e8f0;
}
.shiny-data-grid table tbody tr:hover td {
    background: rgba(99, 102, 241, 0.1) !important;
}

/* --- Scrollbar --- */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}
::-webkit-scrollbar-track {
    background: #0f172a;
}
::-webkit-scrollbar-thumb {
    background: #334155;
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #475569;
}

/* --- Notifications --- */
.shiny-notification {
    background: #1e293b !important;
    border: 1px solid #6366f1 !important;
    color: #e2e8f0 !important;
    border-radius: 12px;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
}

/* --- Białe teksty na ciemnym tle --- */
.bslib-value-box .value-box-title,
.bslib-value-box .value-box-value,
.bslib-value-box p {
    color: #ffffff !important;
}
.card-body, .card-body p, .card-body li, .card-body strong {
    color: #ffffff;
}
.text-muted {
    color: #94a3b8 !important;
}

/* --- Footer text --- */
.footer-text {
    text-align: center;
    color: #475569;
    font-size: 0.8rem;
    padding: 1rem;
    margin-top: 2rem;
}
"""

# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
app_ui = ui.page_navbar(
    # Niestandardowy CSS
    ui.head_content(
        ui.tags.style(CUSTOM_CSS),
        ui.tags.link(
            rel="stylesheet",
            href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css",
        ),
        ui.tags.meta(name="description", content="Dashboard analizy współczynników samobójstw na świecie 1985-2015"),
    ),
    # --- Zakładki (moduły) ---
    map_ui("map"),
    global_trend_ui("global_trend"),
    gender_gap_ui("gender_gap"),
    demography_ui("demography"),
    risk_matrix_ui("risk_matrix"),
    generations_ui("generations"),
    economics_ui("economics"),
    continents_ui("continents"),
    ranking_ui("ranking"),
    profile_ui("profile"),
    # --- Konfiguracja ---
    title=ui.span(
        ui.HTML('<i class="bi bi-bar-chart-line-fill me-2"></i>'),
        "Suicide Rates Overview 1985–2015",
    ),
    id="main_navbar",
    navbar_options=ui.navbar_options(bg="#0f172a", inverse=True),
    fluid=True,
)


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
def server(input, output, session):
    # Wspólny reaktyw — globalne źródło danych
    @reactive.calc
    def df_source():
        return DF

    # Powiadomienie powitalne
    @reactive.effect
    def _welcome():
        rows = len(DF)
        countries = DF["country"].nunique()
        ui.notification_show(
            f"Wczytano bazę danych: {rows:,} rekordów, {countries} krajów. Miłej analizy!".replace(",", " "),
            type="message",
            duration=5,
        )

    # Inicjalizacja serwerów modułów
    map_server("map", df_source=df_source)
    global_trend_server("global_trend", df_source=df_source)
    gender_gap_server("gender_gap", df_source=df_source)
    demography_server("demography", df_source=df_source)
    risk_matrix_server("risk_matrix", df_source=df_source)
    generations_server("generations", df_source=df_source)
    economics_server("economics", df_source=df_source)
    continents_server("continents", df_source=df_source)
    ranking_server("ranking", df_source=df_source)
    profile_server("profile", df_source=df_source)


# ═══════════════════════════════════════════════════════════════════════════
# Aplikacja
# ═══════════════════════════════════════════════════════════════════════════
app = App(app_ui, server)
