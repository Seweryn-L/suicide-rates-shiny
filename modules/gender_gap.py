"""
Moduł Luka Płci — analiza różnic współczynnika samobójstw między płciami.
Odpowiada na Q1: Jak duża jest luka między płciami i czy jest stała w czasie/geografii?
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import format_rate, format_number
from utils.plotting import COLORS, apply_theme, CONTINENT_COLORS


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def gender_gap_ui():
    return ui.nav_panel(
        "Płeć",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Filtry", class_="fw-bold mb-3"),
                ui.input_slider(
                    "years", "Zakres lat",
                    min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                ),
                ui.input_select(
                    "continent", "Kontynent",
                    choices={"all": "Wszystkie"},
                    selected="all",
                ),
                ui.hr(),
                ui.h6("Mapa ilorazu M / F", class_="fw-bold"),
                ui.input_slider(
                    "map_year", "Rok (mapa)",
                    min=1985, max=2015, value=2010, step=1, sep="",
                ),
                width=300,
                bg="#1e293b",
            ),
            # --- Value boxes ---
            ui.layout_column_wrap(
                ui.value_box(
                    "Śr. wsk. mężczyźni",
                    ui.output_text("male_rate"),
                    showcase=ui.HTML(
                        '<i class="bi bi-gender-male" style="font-size:2rem;color:#3b82f6"></i>'
                    ),
                    theme="dark",
                ),
                ui.value_box(
                    "Śr. wsk. kobiety",
                    ui.output_text("female_rate"),
                    showcase=ui.HTML(
                        '<i class="bi bi-gender-female" style="font-size:2rem;color:#ec4899"></i>'
                    ),
                    theme="dark",
                ),
                ui.value_box(
                    "Iloraz M / F",
                    ui.output_text("mf_ratio"),
                    showcase=ui.HTML(
                        '<i class="bi bi-arrows-expand" style="font-size:2rem;color:#f59e0b"></i>'
                    ),
                    theme="dark",
                ),
                width=1 / 3,
            ),
            # --- Wykres liniowy ---
            ui.card(
                ui.card_header("Współczynnik samobójstw /100k wg płci w czasie"),
                output_widget("gender_trend"),
                full_screen=True,
            ),
            # --- Mapa ilorazu ---
            ui.card(
                ui.card_header(ui.output_text("map_title")),
                output_widget("gender_map"),
                full_screen=True,
            ),
        ),
        value="tab_gender_gap",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def gender_gap_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_choices():
        df = df_source()
        continents = sorted(df["continent"].unique().tolist())
        ui.update_select(
            "continent",
            choices={"all": "Wszystkie"} | {c: c for c in continents},
        )

    # --- Filtrowane dane -------------------------------------------------
    @reactive.calc
    def filtered_trend():
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
        return df

    @reactive.calc
    def filtered_map():
        df = df_source()
        df = df[df["year"] == input.map_year()]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
        return df

    # --- Value boxes -----------------------------------------------------
    @render.text
    def male_rate():
        df = filtered_trend()
        m = df[df["sex"] == "male"]
        total_s, total_p = m["suicides_no"].sum(), m["population"].sum()
        rate = (total_s / total_p * 100_000) if total_p > 0 else 0
        return format_rate(rate)

    @render.text
    def female_rate():
        df = filtered_trend()
        f = df[df["sex"] == "female"]
        total_s, total_p = f["suicides_no"].sum(), f["population"].sum()
        rate = (total_s / total_p * 100_000) if total_p > 0 else 0
        return format_rate(rate)

    @render.text
    def mf_ratio():
        df = filtered_trend()
        m = df[df["sex"] == "male"]
        f = df[df["sex"] == "female"]
        m_rate = (m["suicides_no"].sum() / m["population"].sum() * 100_000) if m["population"].sum() > 0 else 0
        f_rate = (f["suicides_no"].sum() / f["population"].sum() * 100_000) if f["population"].sum() > 0 else 0
        ratio = m_rate / f_rate if f_rate > 0 else 0
        return f"{ratio:.1f}×"

    @render.text
    def map_title():
        return f"Iloraz współczynnika mężczyźni ÷ kobiety — {input.map_year()}"

    # --- Wykres liniowy: trend M vs F ------------------------------------
    @render_widget
    def gender_trend():
        df = filtered_trend()
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        # Agregacja ważona populacją
        agg = df.groupby(["year", "sex"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        agg["sex_label"] = agg["sex"].map({"male": "Mężczyźni", "female": "Kobiety"})

        fig = px.line(
            agg, x="year", y="rate", color="sex_label",
            markers=True,
            color_discrete_map={
                "Mężczyźni": COLORS["male"],
                "Kobiety": COLORS["female"],
            },
            labels={"year": "Rok", "rate": "Wsk. /100k", "sex_label": "Płeć"},
        )
        fig.update_traces(line=dict(width=2.5))
        fig.update_layout(
            height=420,
            hovermode="x unified",
            xaxis_title="Rok",
            yaxis_title="Współczynnik samobójstw /100k",
        )
        apply_theme(fig)
        return fig

    # --- Mapa ilorazu M/F -----------------------------------------------
    @render_widget
    def gender_map():
        df = filtered_map()
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        # Osobne agregacje per płeć, potem merge
        male_agg = (
            df[df["sex"] == "male"]
            .groupby(["country", "iso_alpha"], as_index=False)
            .agg(m_suicides=("suicides_no", "sum"), m_pop=("population", "sum"))
        )
        female_agg = (
            df[df["sex"] == "female"]
            .groupby(["country", "iso_alpha"], as_index=False)
            .agg(f_suicides=("suicides_no", "sum"), f_pop=("population", "sum"))
        )
        merged = male_agg.merge(female_agg, on=["country", "iso_alpha"], how="inner")
        merged["m_rate"] = np.where(
            merged["m_pop"] > 0, merged["m_suicides"] / merged["m_pop"] * 100_000, 0
        )
        merged["f_rate"] = np.where(
            merged["f_pop"] > 0, merged["f_suicides"] / merged["f_pop"] * 100_000, 0
        )
        merged["ratio"] = np.where(merged["f_rate"] > 0, merged["m_rate"] / merged["f_rate"], np.nan)
        merged = merged.dropna(subset=["ratio"])

        fig = px.choropleth(
            merged,
            locations="iso_alpha",
            color="ratio",
            hover_name="country",
            hover_data={"ratio": ":.1f", "iso_alpha": False},
            color_continuous_scale="YlOrRd",
            range_color=[1, 10],
            labels={"ratio": "Iloraz M/F"},
        )
        fig.update_geos(
            showcoastlines=True, coastlinecolor=COLORS["grid"],
            showland=True, landcolor="#1e293b",
            showocean=True, oceancolor="#0f172a",
            showframe=False,
            projection_type="natural earth",
        )
        fig.update_layout(
            height=480,
            margin=dict(l=0, r=0, t=10, b=0),
            geo=dict(bgcolor="rgba(0,0,0,0)"),
        )
        apply_theme(fig)
        return fig
