"""
Moduł Kontynenty — porównanie rozkładów współczynnika samobójstw
między kontynentami (box/violin plot).
Odpowiada na Q11: porównanie kontynentów.
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import format_rate
from utils.plotting import COLORS, apply_theme, CONTINENT_COLORS


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def continents_ui():
    return ui.nav_panel(
        "Kontynenty",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Parametry", class_="fw-bold mb-3"),
                ui.input_slider(
                    "years", "Zakres lat",
                    min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                ),
                ui.input_select(
                    "sex", "Płeć",
                    choices={
                        "all": "Łącznie",
                        "male": "Mężczyźni",
                        "female": "Kobiety",
                    },
                    selected="all",
                ),
                ui.input_radio_buttons(
                    "chart_type", "Typ wykresu",
                    choices={"box": "Box plot", "violin": "Violin plot"},
                    selected="box",
                ),
                width=280,
                bg="#1e293b",
            ),
            # --- Value boxes ---
            ui.layout_column_wrap(
                ui.value_box(
                    "Najwyższy wsk. (kontynent)",
                    ui.output_text("top_continent"),
                    showcase=ui.HTML(
                        '<i class="bi bi-arrow-up-circle" style="font-size:2rem;color:#f43f5e"></i>'
                    ),
                    theme="dark",
                ),
                ui.value_box(
                    "Najniższy wsk. (kontynent)",
                    ui.output_text("bottom_continent"),
                    showcase=ui.HTML(
                        '<i class="bi bi-arrow-down-circle" style="font-size:2rem;color:#10b981"></i>'
                    ),
                    theme="dark",
                ),
                ui.value_box(
                    "Liczba krajów",
                    ui.output_text("n_countries"),
                    showcase=ui.HTML(
                        '<i class="bi bi-globe" style="font-size:2rem;color:#6366f1"></i>'
                    ),
                    theme="dark",
                ),
                width=1 / 3,
            ),
            ui.card(
                ui.card_header("Rozkład współczynnika samobójstw wg kontynentów"),
                output_widget("continent_chart"),
                full_screen=True,
            ),
        ),
        value="tab_continents",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def continents_server(input, output, session, df_source: reactive.Calc):

    @reactive.calc
    def country_rates():
        """Współczynnik ważony populacją per kraj."""
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        if input.sex() != "all":
            df = df[df["sex"] == input.sex()]

        agg = df.groupby(["country", "continent"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        return agg

    # --- Value boxes -----------------------------------------------------
    @render.text
    def top_continent():
        agg = country_rates()
        if agg.empty:
            return "—"
        ca = agg.groupby("continent", as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        ca["rate"] = np.where(ca["population"] > 0, ca["suicides_no"] / ca["population"] * 100_000, 0)
        row = ca.loc[ca["rate"].idxmax()]
        return f"{row['continent']} ({format_rate(row['rate'])})"

    @render.text
    def bottom_continent():
        agg = country_rates()
        if agg.empty:
            return "—"
        ca = agg.groupby("continent", as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        ca["rate"] = np.where(ca["population"] > 0, ca["suicides_no"] / ca["population"] * 100_000, 0)
        row = ca.loc[ca["rate"].idxmin()]
        return f"{row['continent']} ({format_rate(row['rate'])})"

    @render.text
    def n_countries():
        return str(country_rates()["country"].nunique())

    # --- Box / Violin plot -----------------------------------------------
    @render_widget
    def continent_chart():
        agg = country_rates()
        if agg.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        chart_type = input.chart_type()
        if chart_type == "violin":
            fig = px.violin(
                agg, x="continent", y="rate",
                color="continent",
                color_discrete_map=CONTINENT_COLORS,
                box=True,
                points="all",
                hover_data={"country": True, "rate": ":.1f"},
                labels={
                    "continent": "Kontynent",
                    "rate": "Wsk. /100k",
                    "country": "Kraj",
                },
            )
        else:
            fig = px.box(
                agg, x="continent", y="rate",
                color="continent",
                color_discrete_map=CONTINENT_COLORS,
                points="all",
                hover_data={"country": True, "rate": ":.1f"},
                labels={
                    "continent": "Kontynent",
                    "rate": "Wsk. /100k",
                    "country": "Kraj",
                },
            )

        fig.update_layout(
            height=520,
            xaxis_title="Kontynent",
            yaxis_title="Współczynnik samobójstw /100k (per kraj)",
            showlegend=False,
        )
        apply_theme(fig)
        return fig
