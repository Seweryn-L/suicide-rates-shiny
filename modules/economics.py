"""
Moduł Ekonomia — trajektorie PKB, kwadranty dobrobytu, HDI vs samobójstwa.
Odpowiada na Q7 (PKB wewnątrz kraju w czasie), Q8 (HDI), Q9 (paradoksy dobrobytu).

Uwaga metodologiczna: gdp_per_capita jest powtórzony w wierszach (per sex/age),
dlatego przed analizą deduplikujemy do jednego wiersza na kraj-rok.
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import format_rate
from utils.plotting import COLORS, apply_theme, CONTINENT_COLORS, CATEGORICAL_PALETTE


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def economics_ui():
    return ui.nav_panel(
        "Ekonomia",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Parametry analizy", class_="fw-bold mb-3"),
                ui.input_radio_buttons(
                    "view", "Typ widoku",
                    choices={
                        "trajectories": "Trajektoria PKB",
                        "quadrants": "Kwadranty dobrobytu",
                        "hdi": "HDI",
                    },
                    selected="trajectories",
                ),
                ui.hr(),
                ui.panel_conditional(
                    "input.view === 'trajectories' || input.view === 'quadrants'",
                    ui.input_slider(
                        "years", "Zakres lat",
                        min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                    ),
                ),
                ui.panel_conditional(
                    "input.view === 'trajectories'",
                    ui.input_selectize(
                        "countries", "Wyróżnione kraje (max 10)",
                        choices=[],
                        multiple=True,
                    ),
                ),
                ui.panel_conditional(
                    "input.view === 'hdi'",
                    ui.input_slider(
                        "year_single", "Rok",
                        min=1985, max=2015, value=2010, step=1, sep="",
                    ),
                ),
                ui.hr(),
                ui.input_select(
                    "continent", "Kontynent",
                    choices={"all": "Wszystkie"},
                    selected="all",
                ),
                width=320,
                bg="#1e293b",
            ),
            ui.card(
                ui.card_header(ui.output_text("chart_title")),
                output_widget("econ_chart"),
                full_screen=True,
            ),
        ),
        value="tab_economics",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def economics_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_choices():
        df = df_source()
        countries = sorted(df["country"].unique().tolist())
        defaults = [
            c for c in [
                "Japan", "Republic of Korea", "Lithuania",
                "United States", "Poland",
            ] if c in countries
        ]
        ui.update_selectize("countries", choices=countries, selected=defaults[:5])
        continents = sorted(df["continent"].unique().tolist())
        ui.update_select(
            "continent",
            choices={"all": "Wszystkie"} | {c: c for c in continents},
        )

    # --- Deduplikacja: 1 wiersz per kraj-rok ----------------------------
    @reactive.calc
    def deduplicated():
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]

        agg_dict = {
            "suicides_no": ("suicides_no", "sum"),
            "population": ("population", "sum"),
            "gdp_per_capita": ("gdp_per_capita", "first"),
        }
        if "hdi" in df.columns:
            agg_dict["hdi"] = ("hdi", "first")

        agg = df.groupby(
            ["country", "year", "continent", "iso_alpha"], as_index=False
        ).agg(**agg_dict)
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        return agg

    # --- Dla HDI: agregacja na poziomie kraju dla jednego roku -----------
    @reactive.calc
    def hdi_correlation_data():
        df = df_source()
        df = df[df["year"] == input.year_single()]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
            
        agg_cols = {
            "suicides_no": ("suicides_no", "sum"),
            "population": ("population", "sum"),
        }
        if "hdi" in df.columns:
            agg_cols["hdi"] = ("hdi", "first")
            
        agg = df.groupby(["country", "continent"], as_index=False).agg(**agg_cols)
        agg["suicides_100k"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        if "hdi" in agg.columns:
            agg = agg.dropna(subset=["hdi"])
        return agg

    @render.ui
    def corr_value():
        agg = hdi_correlation_data()
        if "hdi" not in agg.columns or agg.shape[0] < 3:
            return ui.HTML("<span class='text-muted'>Brak danych</span>")
        
        r_pearson = agg["hdi"].corr(agg["suicides_100k"], method="pearson")
        r_spearman = agg["hdi"].corr(agg["suicides_100k"], method="spearman")
        
        return ui.HTML(
            f"Pearson: <b>r = {r_pearson:.3f}</b><br>"
            f"Spearman: <b>ρ = {r_spearman:.3f}</b>"
        )

    @render.text
    def chart_title():
        titles = {
            "trajectories": "Trajektorie PKB per capita w czasie (rozmiar bąbelka = wsk. samobójstw)",
            "quadrants": "Kwadranty dobrobytu — paradoksy bogactwa i samobójstw",
        }
        if input.view() == "hdi":
            return f"HDI vs. Współczynnik samobójstw ({input.year_single()})"
        return titles.get(input.view(), "")

    # --- Główny renderer — deleguje do _view_* ---------------------------
    @render_widget
    def econ_chart():
        view = input.view()
        if view == "trajectories":
            agg = deduplicated()
            return _trajectories(agg)
        elif view == "quadrants":
            agg = deduplicated()
            return _quadrants(agg)
        else:
            return _hdi_scatter()

    # --- Q7: Trajektorie PKB ---------------------------------------------
    def _trajectories(agg):
        sel = input.countries()
        if not sel:
            fig = go.Figure()
            fig.add_annotation(
                text="Wybierz kraje do analizy w panelu po lewej",
                showarrow=False,
            )
            apply_theme(fig)
            return fig

        data = agg[agg["country"].isin(sel)].copy()
        data = data.dropna(subset=["gdp_per_capita"]).sort_values(["country", "year"])

        fig = go.Figure()
        colors = CATEGORICAL_PALETTE
        for i, country in enumerate(sorted(data["country"].unique())):
            cdf = data[data["country"] == country]
            color = colors[i % len(colors)]
            
            # Map rate to marker sizes: base size 6, then scaling rate linearly
            max_rate = data["rate"].max()
            if max_rate <= 0:
                max_rate = 1.0
            
            marker_sizes = [float(6 + (r / max_rate) * 24) for r in cdf["rate"]]

            fig.add_trace(go.Scatter(
                x=cdf["year"].tolist(), y=cdf["gdp_per_capita"].tolist(),
                mode="lines+markers",
                name=country,
                line=dict(color=color, width=2),
                marker=dict(
                    size=marker_sizes,
                    sizemode="diameter",
                    opacity=0.75,
                    line=dict(color="rgba(255,255,255,0.4)", width=1),
                ),
                text=cdf["rate"].round(1).astype(str).tolist(),
                hovertemplate=(
                    f"<b>{country}</b><br>"
                    "Rok: %{x}<br>"
                    "PKB per capita: $%{y:,.0f}<br>"
                    "Wsk. samobójstw: %{text}/100k<extra></extra>"
                ),
            ))

        fig.update_layout(
            height=540,
            xaxis_title="Rok",
            yaxis_title="PKB per capita ($)",
            hovermode="closest",
        )
        apply_theme(fig)
        return fig

    # --- Q9: Kwadranty dobrobytu -----------------------------------------
    def _quadrants(agg):
        # Średnia per kraj przez cały zakres lat
        ca = agg.groupby(["country", "continent"], as_index=False).agg(
            gdp_per_capita=("gdp_per_capita", "mean"),
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        ca["rate"] = np.where(
            ca["population"] > 0,
            ca["suicides_no"] / ca["population"] * 100_000,
            0,
        )
        ca = ca.dropna(subset=["gdp_per_capita"])
        if ca.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        med_gdp = ca["gdp_per_capita"].median()
        med_rate = ca["rate"].median()

        fig = px.scatter(
            ca, x="gdp_per_capita", y="rate",
            color="continent",
            color_discrete_map=CONTINENT_COLORS,
            hover_name="country",
            hover_data={
                "gdp_per_capita": ":,.0f",
                "rate": ":.1f",
                "continent": True,
            },
            labels={
                "gdp_per_capita": "PKB per capita ($)",
                "rate": "Wsk. /100k",
                "continent": "Kontynent",
            },
            size="population", size_max=35,
        )

        # Linie mediany
        fig.add_hline(
            y=med_rate, line_dash="dash", line_color=COLORS["text_muted"],
            annotation_text=f"Mediana wsk.: {med_rate:.1f}",
            annotation_font_color=COLORS["text"],
        )
        fig.add_vline(
            x=med_gdp, line_dash="dash", line_color=COLORS["text_muted"],
            annotation_text=f"Mediana PKB: ${med_gdp:,.0f}",
            annotation_font_color=COLORS["text"],
        )

        # Etykiety outlierów: bogaty + wysoki wsk.
        outliers = ca[
            (ca["gdp_per_capita"] > med_gdp)
            & (ca["rate"] > med_rate * 1.5)
        ]
        for _, row in outliers.iterrows():
            fig.add_annotation(
                x=row["gdp_per_capita"], y=row["rate"],
                text=row["country"],
                showarrow=True, arrowhead=2, arrowsize=0.8,
                font=dict(size=11, color=COLORS["warning"]),
                arrowcolor=COLORS["warning"],
            )

        # Etykiety kwadrantów
        for x_pos, y_pos, text, color in [
            (0.02, 0.98, "Biedny + wysoki wsk.", COLORS["text_muted"]),
            (0.98, 0.98, "Bogaty + wysoki wsk. (paradoks!)", COLORS["accent"]),
            (0.02, 0.02, "Biedny + niski wsk.", COLORS["text_muted"]),
            (0.98, 0.02, "Bogaty + niski wsk. (oczekiwane)", COLORS["success"]),
        ]:
            fig.add_annotation(
                x=x_pos, y=y_pos, xref="paper", yref="paper",
                text=text, showarrow=False,
                font=dict(size=10, color=color),
            )

        fig.update_layout(
            height=560,
            xaxis_title="PKB per capita ($)",
            yaxis_title="Współczynnik samobójstw /100k",
        )
        apply_theme(fig)
        return fig

    # --- Wykres korelacji HDI vs. samobójstwa (bez linii trendu) ------------
    def _hdi_scatter():
        agg = hdi_correlation_data()

        if agg.empty or "hdi" not in agg.columns:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych do wyświetlenia", showarrow=False)
            apply_theme(fig)
            return fig

        fig = px.scatter(
            data_frame=agg, x="hdi", y="suicides_100k",
            size="population", size_max=45,
            color="continent",
            color_discrete_map=CONTINENT_COLORS,
            hover_name="country",
            hover_data={
                "hdi": ":.2f",
                "suicides_100k": ":.2f",
                "population": ":,",
                "continent": True,
            },
            labels={
                "hdi": "HDI",
                "suicides_100k": "Wsk. /100k",
                "population": "Populacja",
                "continent": "Kontynent",
            },
        )

        fig.update_layout(
            height=540,
            xaxis_title="HDI (Human Development Index)",
            yaxis_title="Współczynnik samobójstw /100k",
        )
        apply_theme(fig)
        return fig
