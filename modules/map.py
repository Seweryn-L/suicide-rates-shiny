"""
Moduł mapy świata — interaktywna mapa choropleth z suwakiem roku.
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import pandas as pd

from utils.helpers import format_number, format_rate, SEX_LABELS, AGE_LABELS, AGE_ORDER
from utils.plotting import COLORS, apply_theme


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def map_ui():
    return ui.nav_panel(
        "Mapa Świata",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Filtry mapy", class_="fw-bold mb-3"),
                ui.input_slider(
                    "year", "Rok",
                    min=1985, max=2015, value=2010, step=1,
                    sep="",
                ),
                ui.input_select(
                    "sex", "Płeć",
                    choices={"all": "Łącznie", "male": "Mężczyźni", "female": "Kobiety"},
                    selected="all",
                ),
                ui.input_selectize(
                    "age", "Grupa wiekowa",
                    choices={"all": "Wszystkie"} | {a: AGE_LABELS[a] for a in AGE_ORDER},
                    selected="all",
                ),
                ui.hr(),
                ui.input_switch("log_scale", "Skala logarytmiczna", value=False),
                ui.hr(),
                ui.input_action_button(
                    "apply", "Zastosuj filtry",
                    class_="btn-outline-light w-100",
                ),
                width=280,
                bg="#1e293b",
            ),
            # --- Główna treść ---
            ui.layout_column_wrap(
                ui.value_box(
                    "Łączna liczba",
                    ui.output_text("total_suicides"),
                    showcase=ui.HTML('<i class="bi bi-people-fill" style="font-size:2rem;color:#f43f5e"></i>'),
                    theme="dark",
                ),
                ui.value_box(
                    "Średni wsk. /100k",
                    ui.output_text("avg_rate"),
                    showcase=ui.HTML('<i class="bi bi-graph-up" style="font-size:2rem;color:#6366f1"></i>'),
                    theme="dark",
                ),
                ui.value_box(
                    "Kraj z najwyższym wsk.",
                    ui.output_text("top_country"),
                    showcase=ui.HTML('<i class="bi bi-geo-alt-fill" style="font-size:2rem;color:#f59e0b"></i>'),
                    theme="dark",
                ),
                width=1 / 3,
            ),
            ui.card(
                ui.card_header(
                    ui.h6("Współczynnik samobójstw na 100 tys. mieszkańców", class_="m-0"),
                ),
                output_widget("choropleth_map"),
                full_screen=True,
            ),
        ),
        value="tab_map",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def map_server(input, output, session, df_source: reactive.Calc):

    @reactive.calc
    @reactive.event(input.apply, ignore_none=False)
    def filtered_data():
        df = df_source()
        df = df[df["year"] == input.year()]
        if input.sex() != "all":
            df = df[df["sex"] == input.sex()]
        if input.age() != "all":
            df = df[df["age"] == input.age()]
        return df

    @reactive.calc
    def country_agg():
        df = filtered_data()
        agg = df.groupby(["country", "iso_alpha", "continent"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["suicides_100k"] = (agg["suicides_no"] / agg["population"] * 100_000).fillna(0)
        return agg

    @render.text
    def total_suicides():
        return format_number(int(country_agg()["suicides_no"].sum()))

    @render.text
    def avg_rate():
        agg = country_agg()
        total_s = agg["suicides_no"].sum()
        total_p = agg["population"].sum()
        rate = (total_s / total_p * 100_000) if total_p > 0 else 0
        return format_rate(rate)

    @render.text
    def top_country():
        agg = country_agg()
        if agg.empty:
            return "—"
        row = agg.loc[agg["suicides_100k"].idxmax()]
        return f"{row['country']} ({format_rate(row['suicides_100k'])})"

    @render_widget
    def choropleth_map():
        agg = country_agg()
        col = "suicides_100k"

        fig = px.choropleth(
            agg,
            locations="iso_alpha",
            color=col,
            hover_name="country",
            hover_data={"suicides_no": True, "suicides_100k": ":.2f", "iso_alpha": False},
            color_continuous_scale="YlOrRd",
            labels={"suicides_100k": "Wsk. /100k", "suicides_no": "Liczba"},
            title=f"Rok {input.year()}",
        )
        if input.log_scale():
            import numpy as np
            fig.update_coloraxes(colorbar_title="log(Wsk.)")

        fig.update_geos(
            showcoastlines=True, coastlinecolor=COLORS["grid"],
            showland=True, landcolor="#1e293b",
            showocean=True, oceancolor="#0f172a",
            showframe=False,
            projection_type="natural earth",
        )
        fig.update_layout(
            height=520,
            margin=dict(l=0, r=0, t=40, b=0),
            geo=dict(bgcolor="rgba(0,0,0,0)"),
        )
        apply_theme(fig)
        return fig
