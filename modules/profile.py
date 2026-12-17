"""
Moduł Profil Kraju — dynamicznie generowany UI (@render.ui) z łańcuchem reaktywnym.
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import (
    format_number, format_rate, SEX_LABELS, AGE_ORDER, AGE_LABELS, GENERATION_ORDER,
)
from utils.plotting import COLORS, apply_theme, CATEGORICAL_PALETTE


def format_gdp(val):
    if val is None:
        return "—"
    if val >= 1_000_000_000_000:
        return f"${val / 1_000_000_000_000:.2f}T"
    elif val >= 1_000_000_000:
        return f"${val / 1_000_000_000:.2f}B"
    elif val >= 1_000_000:
        return f"${val / 1_000_000:.2f}M"
    else:
        return f"${val:,.0f}"


@module.ui
def profile_ui():
    return ui.nav_panel(
        "Profil Kraju",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Wybierz kraj", class_="fw-bold mb-3"),
                ui.input_selectize(
                    "country", "Kraj",
                    choices=[],
                    selected=None,
                ),
                ui.hr(),
                ui.p(
                    "Po wyborze kraju zostanie wygenerowany dynamiczny profil "
                    "zawierający kluczowe statystyki, wykresy i analizę trendów.",
                    class_="text-muted small",
                ),
                width=300,
                bg="#1e293b",
            ),
            # Dynamicznie generowana zawartość
            ui.output_ui("profile_content"),
        ),
        value="tab_profile",
    )


@module.server
def profile_server(input, output, session, df_source: reactive.Calc):

    # --- Dynamiczna aktualizacja listy krajów --------------------------
    @reactive.effect
    def _update_countries():
        df = df_source()
        countries = sorted(df["country"].unique().tolist())
        ui.update_selectize("country", choices=countries, selected=countries[0] if countries else None)

    # --- ŁAŃCUCH REAKTYWNY: Reaktyw 1 → Reaktyw 2 → render.ui ---------

    # Reaktyw 1: filtruje dane wyłącznie dla wybranego kraju
    @reactive.calc
    def country_data():
        df = df_source()
        country = input.country()
        if not country:
            return pd.DataFrame()
        return df[df["country"] == country].copy()

    # Reaktyw 2: zależy od Reaktywu 1 — oblicza statystyki podsumowujące
    @reactive.calc
    def country_stats():
        df = country_data()
        if df.empty:
            return {}

        total_suicides = int(df["suicides_no"].sum())
        total_population = int(df["population"].sum())
        avg_rate = (total_suicides / total_population * 100_000) if total_population > 0 else 0

        # Rok z rekordową liczbą samobójstw
        yearly = df.groupby("year")["suicides_no"].sum()
        peak_year = int(yearly.idxmax()) if not yearly.empty else "—"
        peak_count = int(yearly.max()) if not yearly.empty else 0

        # Najbardziej dotknięta płeć
        sex_agg = df.groupby("sex")["suicides_no"].sum()
        top_sex = sex_agg.idxmax() if not sex_agg.empty else "—"
        top_sex_label = SEX_LABELS.get(top_sex, top_sex)

        # Najbardziej dotknięta grupa wiekowa
        age_agg = df.groupby("age")["suicides_no"].sum()
        top_age = age_agg.idxmax() if not age_agg.empty else "—"
        top_age_label = AGE_LABELS.get(top_age, top_age)

        # Trend w ostatnich 5 latach danych
        years_sorted = sorted(df["year"].unique())
        last5 = years_sorted[-5:] if len(years_sorted) >= 5 else years_sorted
        first_half = df[df["year"].isin(last5[:len(last5)//2])]["suicides_no"].sum()
        second_half = df[df["year"].isin(last5[len(last5)//2:])]["suicides_no"].sum()
        if first_half > 0:
            trend_pct = ((second_half - first_half) / first_half) * 100
        else:
            trend_pct = 0.0

        trend_dir = "wzrostowa" if trend_pct > 5 else ("spadkowa" if trend_pct < -5 else "stabilna")

        # Deduplikacja per rok dla PKB/HDI (gdyż są powtórzone w wierszach płci i wieku)
        yearly_dedup = df.groupby("year", as_index=False).agg(
            gdp_for_year=("gdp_for_year", "first"),
            gdp_per_capita=("gdp_per_capita", "first"),
            hdi=("hdi", "first")
        )

        # HDI (może być NaN — cicho obsługujemy)
        hdi_vals = yearly_dedup["hdi"].dropna()
        has_hdi = len(hdi_vals) > 0
        avg_hdi = float(hdi_vals.mean()) if has_hdi else None

        # PKB per capita
        gdp_vals = yearly_dedup["gdp_per_capita"].dropna()
        avg_gdp = float(gdp_vals.mean()) if len(gdp_vals) > 0 else None

        # Średnie PKB ogółem
        gdp_total_vals = yearly_dedup["gdp_for_year"].dropna()
        avg_gdp_total = float(gdp_total_vals.mean()) if len(gdp_total_vals) > 0 else None

        return {
            "total_suicides": total_suicides,
            "avg_rate": avg_rate,
            "peak_year": peak_year,
            "peak_count": peak_count,
            "top_sex": top_sex_label,
            "top_age": top_age_label,
            "trend_pct": trend_pct,
            "trend_dir": trend_dir,
            "has_hdi": has_hdi,
            "avg_hdi": avg_hdi,
            "avg_gdp": avg_gdp,
            "avg_gdp_total": avg_gdp_total,
            "years_range": f"{years_sorted[0]}–{years_sorted[-1]}" if years_sorted else "—",
        }

    # --- DYNAMICZNE UI (@render.ui) -----------------------------------
    @render.ui
    def profile_content():
        stats = country_stats()
        if not stats:
            return ui.div(
                ui.h4("Wybierz kraj z listy po lewej stronie", class_="text-muted text-center mt-5"),
                class_="d-flex justify-content-center align-items-center",
                style="min-height: 400px;",
            )

        country = input.country()

        # --- Budowa dynamicznego interfejsu ---
        elements = []

        # Wiersz 1: value_box metryki
        trend_color = "#f43f5e" if stats["trend_pct"] > 5 else ("#10b981" if stats["trend_pct"] < -5 else "#f59e0b")
        trend_icon_cls = "bi-arrow-up-right" if stats["trend_pct"] > 5 else ("bi-arrow-down-right" if stats["trend_pct"] < -5 else "bi-arrow-right")

        vbox_row = ui.layout_column_wrap(
            ui.value_box(
                "Łączna liczba samobójstw",
                format_number(stats["total_suicides"]),
                f"Okres: {stats['years_range']}",
                showcase=ui.HTML(f'<i class="bi bi-people-fill" style="font-size:2rem;color:{COLORS["accent"]}"></i>'),
                theme="dark",
            ),
            ui.value_box(
                "Średni wsk. /100k",
                format_rate(stats["avg_rate"]),
                f"Najbardziej dotknięta płeć: {stats['top_sex']}",
                showcase=ui.HTML(f'<i class="bi bi-graph-up" style="font-size:2rem;color:{COLORS["primary"]}"></i>'),
                theme="dark",
            ),
            ui.value_box(
                "Rok rekordowy",
                str(stats["peak_year"]),
                f"{format_number(stats['peak_count'])} samobójstw",
                showcase=ui.HTML(f'<i class="bi bi-calendar-event" style="font-size:2rem;color:{COLORS["warning"]}"></i>'),
                theme="dark",
            ),
            ui.value_box(
                "Tendencja",
                stats["trend_dir"].capitalize(),
                f"{stats['trend_pct']:+.1f}% (ostatnie lata)",
                showcase=ui.HTML(f'<i class="bi {trend_icon_cls}" style="font-size:2rem;color:{trend_color}"></i>'),
                theme="dark",
            ),
            width=1 / 4,
        )
        elements.append(vbox_row)

        # Wiersz 2: wykresy (trend + trend bezwzględny + struktura wiekowa) - layout 3 kolumnowy
        charts_row = ui.layout_column_wrap(
            ui.card(
                ui.card_header(f"Trend samobójstw w czasie (Wskaźnik /100k) — {country}"),
                output_widget("profile_trend"),
                full_screen=True,
            ),
            ui.card(
                ui.card_header(f"Trend samobójstw w czasie (Liczba bezwzględna) — {country}"),
                output_widget("profile_absolute_trend"),
                full_screen=True,
            ),
            ui.card(
                ui.card_header(f"Struktura wg płci i wieku (Liczba) — {country}"),
                output_widget("profile_age_sex"),
                full_screen=True,
            ),
            width=1 / 3,
        )
        elements.append(charts_row)

        # Wiersz 3: dane ekonomiczne (jeśli są dostępne)
        econ_cards = []
        if stats["avg_gdp"] is not None:
            econ_cards.append(
                ui.value_box(
                    "Średnie PKB per capita",
                    f"${stats['avg_gdp']:,.0f}",
                    showcase=ui.HTML(f'<i class="bi bi-currency-dollar" style="font-size:2rem;color:{COLORS["success"]}"></i>'),
                    theme="dark",
                ),
            )
        if stats["avg_gdp_total"] is not None:
            econ_cards.append(
                ui.value_box(
                    "Średnie PKB kraju w tym okresie",
                    format_gdp(stats["avg_gdp_total"]),
                    showcase=ui.HTML(f'<i class="bi bi-bank" style="font-size:2rem;color:{COLORS["warning"]}"></i>'),
                    theme="dark",
                ),
            )
        if stats["has_hdi"]:
            hdi_val = stats["avg_hdi"]
            # HDI status text
            if hdi_val >= 0.800:
                hdi_status = "bardzo wysoki poziom rozwoju"
            elif hdi_val >= 0.700:
                hdi_status = "wysoki poziom rozwoju"
            elif hdi_val >= 0.550:
                hdi_status = "średni poziom rozwoju"
            else:
                hdi_status = "niski poziom rozwoju"

            tooltip_content = (
                f"Wskaźnik Rozwoju Społecznego (HDI) jest miarą oceniającą kraje pod względem zdrowia, edukacji "
                f"oraz standardu życia. Mieści się w przedziale [0, 1]. Wartość {hdi_val:.3f} "
                f"klasyfikuje ten kraj jako mający {hdi_status}."
            )

            hdi_box = ui.value_box(
                "Średni HDI",
                f"{hdi_val:.3f}",
                showcase=ui.HTML(f'<i class="bi bi-bar-chart-fill" style="font-size:2rem;color:{COLORS["info"]}"></i>'),
                theme="dark",
            )
            
            # Dodanie tooltipa przy najechaniu na card
            econ_cards.append(
                ui.tooltip(
                    hdi_box,
                    tooltip_content,
                    placement="top",
                )
            )

        if econ_cards:
            econ_cards.append(
                ui.value_box(
                    "Najbar. dotknięta grupa wiekowa",
                    stats["top_age"],
                    showcase=ui.HTML(f'<i class="bi bi-person-exclamation" style="font-size:2rem;color:{COLORS["secondary"]}"></i>'),
                    theme="dark",
                ),
            )
            elements.append(ui.layout_column_wrap(*econ_cards, width=1 / len(econ_cards)))

        # Opis tekstowy
        desc = (
            f"Dla kraju **{country}**, współczynnik samobójstw wykazuje tendencję "
            f"**{stats['trend_dir']}** w ostatnich latach analizy. "
            f"Najbardziej narażoną grupą są **{stats['top_sex']}** w grupie wiekowej "
            f"**{stats['top_age']}**. Rekordowy rok to **{stats['peak_year']}** "
            f"z liczbą **{format_number(stats['peak_count'])}** zarejestrowanych przypadków."
        )
        elements.append(
            ui.card(
                ui.card_header("Podsumowanie"),
                ui.markdown(desc),
            )
        )

        return ui.div(*elements)

    # --- Wykresy osadzone w dynamicznym UI ---

    @render_widget
    def profile_trend():
        df = country_data()
        if df.empty:
            return go.Figure()

        agg = df.groupby(["year", "sex"], as_index=False).agg(
            suicides_100k=("suicides_100k", "mean"),
        )
        agg = agg[agg["suicides_100k"] > 0]
        agg["sex_label"] = agg["sex"].map(SEX_LABELS)

        fig = px.line(
            agg, x="year", y="suicides_100k", color="sex_label",
            markers=True,
            color_discrete_map={"Mężczyźni": COLORS["male"], "Kobiety": COLORS["female"]},
            labels={"year": "Rok", "suicides_100k": "Wsk. /100k", "sex_label": "Płeć"},
        )
        fig.update_layout(height=380, hovermode="x unified")
        apply_theme(fig)
        return fig

    @render_widget
    def profile_absolute_trend():
        df = country_data()
        if df.empty:
            return go.Figure()

        # Agregujemy bezwzględne liczby samobójstw
        agg = df.groupby(["year", "sex"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
        )
        
        # Filtrujemy 0 samobójstw w roku w celu łączenia punktów nad brakującymi latami
        agg = agg[agg["suicides_no"] > 0]
        agg["sex_label"] = agg["sex"].map(SEX_LABELS)

        fig = px.line(
            agg, x="year", y="suicides_no", color="sex_label",
            markers=True,
            color_discrete_map={"Mężczyźni": COLORS["male"], "Kobiety": COLORS["female"]},
            labels={"year": "Rok", "suicides_no": "Liczba samobójstw", "sex_label": "Płeć"},
        )
        fig.update_layout(height=380, hovermode="x unified")
        apply_theme(fig)
        return fig

    @render_widget
    def profile_age_sex():
        df = country_data()
        if df.empty:
            return go.Figure()

        df["age"] = pd.Categorical(df["age"], categories=AGE_ORDER, ordered=True)
        agg = df.groupby(["age", "sex"], as_index=False, observed=True).agg(
            suicides_no=("suicides_no", "sum"),
        )
        agg["age_label"] = agg["age"].map(AGE_LABELS)
        agg["sex_label"] = agg["sex"].map(SEX_LABELS)

        fig = px.bar(
            agg, x="age_label", y="suicides_no", color="sex_label",
            barmode="group",
            color_discrete_map={"Mężczyźni": COLORS["male"], "Kobiety": COLORS["female"]},
            labels={"age_label": "Grupa wiekowa", "suicides_no": "Liczba", "sex_label": "Płeć"},
        )
        fig.update_layout(height=380)
        apply_theme(fig)
        return fig
