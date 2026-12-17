"""
Moduł Trend Globalny — zagregowany trend światowy (ważony populacją)
oraz porównanie liczby bezwzględnej vs współczynnika dla wybranego kraju.
Odpowiada na Q3 (trend globalny) i Q6 (liczba vs współczynnik).
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

from utils.helpers import format_rate, format_number
from utils.plotting import COLORS, apply_theme


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def global_trend_ui():
    return ui.nav_panel(
        "Trend Globalny",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Parametry", class_="fw-bold mb-3"),
                ui.input_slider(
                    "years", "Zakres lat",
                    min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                ),
                ui.input_switch("show_band", "Pokaż pasmo min–max", value=True),
                ui.input_select(
                    "continent", "Kontynent",
                    choices={"all": "Wszystkie"},
                    selected="all",
                ),
                ui.hr(),
                ui.input_radio_buttons(
                    "detail_mode", "Tryb analizy szczegółowej",
                    choices={
                        "profile": "Profil jednego kraju",
                        "compare": "Porównanie krajów",
                    },
                    selected="profile",
                ),
                ui.hr(),
                ui.panel_conditional(
                    "input.detail_mode === 'profile'",
                    ui.input_selectize("country", "Kraj", choices=[]),
                ),
                ui.panel_conditional(
                    "input.detail_mode === 'compare'",
                    ui.input_selectize(
                        "countries", "Kraje (max 8)",
                        choices=[],
                        multiple=True,
                    ),
                    ui.input_checkbox_group(
                        "sex", "Płeć",
                        choices={"male": "Mężczyźni", "female": "Kobiety"},
                        selected=["male", "female"],
                        inline=True,
                    ),
                    ui.input_radio_buttons(
                        "metric", "Metryka",
                        choices={
                            "suicides_100k": "Wsk. /100k",
                            "suicides_no": "Liczba bezwzględna",
                        },
                        selected="suicides_100k",
                    ),
                ),
                width=300,
                bg="#1e293b",
            ),
            # --- Value boxes ---
            ui.layout_column_wrap(
                ui.value_box(
                    "Globalny wsk. (start)",
                    ui.output_text("rate_start"),
                    showcase=ui.HTML(
                        '<i class="bi bi-play-circle" style="font-size:2rem;color:#6366f1"></i>'
                    ),
                    theme="dark",
                ),
                ui.value_box(
                    "Globalny wsk. (koniec)",
                    ui.output_text("rate_end"),
                    showcase=ui.HTML(
                        '<i class="bi bi-stop-circle" style="font-size:2rem;color:#f43f5e"></i>'
                    ),
                    theme="dark",
                ),
                ui.value_box(
                    "Zmiana",
                    ui.output_text("rate_change"),
                    showcase=ui.HTML(
                        '<i class="bi bi-arrow-left-right" style="font-size:2rem;color:#10b981"></i>'
                    ),
                    theme="dark",
                ),
                width=1 / 3,
            ),
            # --- Trend globalny ---
            ui.card(
                ui.card_header("Światowy trend współczynnika samobójstw (ważony populacją)"),
                output_widget("global_chart"),
                full_screen=True,
            ),
            # --- Wykres szczegółowy ---
            ui.card(
                ui.card_header(ui.output_text("detail_title")),
                ui.panel_conditional(
                    "input.detail_mode === 'profile'",
                    output_widget("dual_chart"),
                ),
                ui.panel_conditional(
                    "input.detail_mode === 'compare'",
                    output_widget("compare_chart"),
                ),
                full_screen=True,
            ),
        ),
        value="tab_global_trend",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def global_trend_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_choices():
        df = df_source()
        countries = sorted(df["country"].unique().tolist())
        
        # Profil pojedynczego kraju
        default_single = "Poland" if "Poland" in countries else (countries[0] if countries else None)
        ui.update_selectize("country", choices=countries, selected=default_single)
        
        # Porównanie krajów
        default_multi = [c for c in ["Poland", "United States", "Japan"] if c in countries]
        ui.update_selectize("countries", choices=countries, selected=default_multi[:3])
        
        # Kontynenty
        continents = sorted(df["continent"].unique().tolist())
        ui.update_select(
            "continent",
            choices={"all": "Wszystkie"} | {c: c for c in continents},
        )

    @reactive.calc
    def year_filtered():
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
        return df

    @reactive.calc
    def global_agg():
        """Globalny współczynnik ważony populacją per rok."""
        df = year_filtered()
        agg = df.groupby("year", as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        return agg

    @reactive.calc
    def band_data():
        """Pasmo min–max współczynnika per kraj per rok."""
        df = year_filtered()
        country_yr = df.groupby(["year", "country"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        country_yr["rate"] = np.where(
            country_yr["population"] > 0,
            country_yr["suicides_no"] / country_yr["population"] * 100_000,
            0,
        )
        return country_yr.groupby("year", as_index=False).agg(
            rate_min=("rate", "min"),
            rate_max=("rate", "max"),
        )

    # --- Value boxes -----------------------------------------------------
    @render.text
    def rate_start():
        agg = global_agg()
        if agg.empty:
            return "—"
        return format_rate(agg.iloc[0]["rate"])

    @render.text
    def rate_end():
        agg = global_agg()
        if agg.empty:
            return "—"
        return format_rate(agg.iloc[-1]["rate"])

    @render.text
    def rate_change():
        agg = global_agg()
        if len(agg) < 2:
            return "—"
        start, end = agg.iloc[0]["rate"], agg.iloc[-1]["rate"]
        if start > 0:
            return f"{((end - start) / start) * 100:+.1f}%"
        return "—"

    @render.text
    def detail_title():
        if input.detail_mode() == "profile":
            c = input.country()
            return f"Liczba bezwzględna vs współczynnik — {c}" if c else "Wybierz kraj"
        else:
            return "Porównanie trendów czasowych między krajami"

    # --- Wykres globalnego trendu ----------------------------------------
    @render_widget
    def global_chart():
        agg = global_agg()
        if agg.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        fig = go.Figure()

        # Pasmo min–max
        if input.show_band():
            band = band_data()
            if not band.empty:
                m = agg.merge(band, on="year", how="left")
                y_vals = m["rate_max"].tolist() + m["rate_min"].tolist()[::-1]
                y_vals_clean = [None if (pd.isna(v) or np.isinf(v)) else float(v) for v in y_vals]
                fig.add_trace(go.Scatter(
                    x=m["year"].tolist() + m["year"].tolist()[::-1],
                    y=y_vals_clean,
                    fill="toself",
                    fillcolor="rgba(99, 102, 241, 0.15)",
                    line=dict(color="rgba(0,0,0,0)"),
                    hoverinfo="skip",
                    name="Pasmo min–max (kraje)",
                    showlegend=True,
                ))

        # Główna linia trendu
        fig.add_trace(go.Scatter(
            x=agg["year"], y=agg["rate"],
            mode="lines+markers",
            name="Trend globalny (ważony)",
            line=dict(color=COLORS["primary"], width=3),
            marker=dict(size=7),
        ))

        fig.update_layout(
            height=440,
            hovermode="x unified",
            xaxis_title="Rok",
            yaxis_title="Współczynnik samobójstw /100k",
            legend=dict(yanchor="top", y=0.99, xanchor="right", x=0.99),
        )
        apply_theme(fig)
        return fig

    # --- Dual chart: liczba vs wsk. --------------------------------------
    @render_widget
    def dual_chart():
        country = input.country()
        if not country:
            fig = go.Figure()
            fig.add_annotation(text="Wybierz kraj", showarrow=False)
            apply_theme(fig)
            return fig

        df = year_filtered()
        df = df[df["country"] == country]
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych dla tego kraju", showarrow=False)
            apply_theme(fig)
            return fig

        agg = df.groupby("year", as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )

        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.12,
            subplot_titles=(
                "Liczba bezwzględna samobójstw",
                "Współczynnik /100k (ważony populacją)",
            ),
        )
        fig.add_trace(go.Scatter(
            x=agg["year"], y=agg["suicides_no"],
            mode="lines+markers",
            name="Liczba bezwzgl.",
            line=dict(color=COLORS["accent"], width=2.5),
            marker=dict(size=6),
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=agg["year"], y=agg["rate"],
            mode="lines+markers",
            name="Wsk. /100k",
            line=dict(color=COLORS["primary"], width=2.5),
            marker=dict(size=6),
        ), row=2, col=1)

        fig.update_layout(height=520, hovermode="x unified", showlegend=False)
        fig.update_yaxes(title_text="Liczba", row=1, col=1)
        fig.update_yaxes(title_text="Wsk. /100k", row=2, col=1)
        fig.update_xaxes(title_text="Rok", row=2, col=1)
        # Styl tytułów subplotów na ciemny motyw
        fig.update_annotations(font=dict(color=COLORS["text"], size=13))
        apply_theme(fig)
        return fig

    # --- Compare chart (z dawnej zakładki Trendy) ------------------------
    @reactive.calc
    def filtered_compare():
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        
        # Filtrujemy kontynent
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
            
        sel_countries = input.countries()
        if sel_countries:
            df = df[df["country"].isin(sel_countries)]
            
        sel_sex = input.sex()
        if sel_sex:
            df = df[df["sex"].isin(sel_sex)]
            
        return df

    @reactive.calc
    def trend_agg():
        df = filtered_compare()
        metric = input.metric()
        
        if df.empty:
            return pd.DataFrame(columns=["year", "country", "value"])
            
        # Zależnie od metryki, grupujemy po roku i kraju
        if metric == "suicides_no":
            agg = df.groupby(["year", "country"], as_index=False).agg(
                value=("suicides_no", "sum")
            )
        else:
            agg = df.groupby(["year", "country"], as_index=False).agg(
                suicides_no=("suicides_no", "sum"),
                population=("population", "sum"),
            )
            agg["value"] = np.where(
                agg["population"] > 0,
                agg["suicides_no"] / agg["population"] * 100_000,
                0,
            )
        return agg

    @render_widget
    def compare_chart():
        agg = trend_agg()
        if agg.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych lub nie wybrano krajów", showarrow=False)
            apply_theme(fig)
            return fig
            
        metric = input.metric()
        y_title = "Wsk. /100k" if metric == "suicides_100k" else "Liczba samobójstw"

        fig = px.line(
            agg, x="year", y="value", color="country",
            markers=True,
            labels={"year": "Rok", "value": y_title, "country": "Kraj"},
        )
        fig.update_traces(line=dict(width=2.5))
        fig.update_layout(
            height=520,
            hovermode="x unified",
            xaxis_title="Rok",
            yaxis_title=y_title,
        )
        apply_theme(fig)
        return fig

