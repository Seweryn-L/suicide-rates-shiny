"""
Moduł analizy demograficznej — struktura wiekowa i pokoleniowa.
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import AGE_ORDER, AGE_LABELS, GENERATION_ORDER, SEX_LABELS
from utils.plotting import COLORS, apply_theme, CATEGORICAL_PALETTE, CONTINENT_COLORS


@module.ui
def demography_ui():
    return ui.nav_panel(
        "Demografia",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Filtry demograficzne", class_="fw-bold mb-3"),
                ui.input_select(
                    "country", "Kraj",
                    choices=[],
                    selected=None,
                ),
                ui.input_slider(
                    "years", "Zakres lat",
                    min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                ),
                ui.input_select(
                    "continent", "Kontynent",
                    choices={"all": "Wszystkie"},
                    selected="all",
                ),
                width=280,
                bg="#1e293b",
            ),
            ui.layout_column_wrap(
                ui.card(
                    ui.card_header("Współczynnik /100k wg grup wiekowych i płci"),
                    output_widget("age_chart"),
                    full_screen=True,
                ),
                ui.card(
                    ui.card_header("Rozkład wg pokoleń"),
                    output_widget("generation_chart"),
                    full_screen=True,
                ),
                width=1 / 2,
            ),
            ui.card(
                ui.card_header("Porównanie płci wg grup wiekowych"),
                output_widget("sex_age_chart"),
                full_screen=True,
            ),
            ui.card(
                ui.card_header("Macierz ryzyka: płeć × grupa wiekowa (kolor = wsk. /100k)"),
                output_widget("risk_heatmap"),
                full_screen=True,
            ),
        ),
        value="tab_demography",
    )


@module.server
def demography_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_choices():
        df = df_source()
        countries = sorted(df["country"].unique().tolist())
        ui.update_select("country", choices={"all": "Wszystkie kraje"} | {c: c for c in countries})
        continents = sorted(df["continent"].unique().tolist())
        ui.update_select("continent", choices={"all": "Wszystkie"} | {c: c for c in continents})

    @reactive.calc
    def filtered():
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
        if input.country() != "all":
            df = df[df["country"] == input.country()]
        return df

    @render_widget
    def age_chart():
        df = filtered()
        df["age"] = pd.Categorical(df["age"], categories=AGE_ORDER, ordered=True)
        agg = df.groupby(["age", "sex"], as_index=False, observed=True).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        agg["age_label"] = agg["age"].map(AGE_LABELS)
        agg["sex_label"] = agg["sex"].map(SEX_LABELS)

        fig = px.bar(
            agg, x="age_label", y="rate", color="sex_label",
            barmode="group",
            color_discrete_map={"Mężczyźni": COLORS["male"], "Kobiety": COLORS["female"]},
            labels={"age_label": "Grupa wiekowa", "rate": "Wsk. /100k", "sex_label": "Płeć"},
        )
        fig.update_layout(
            height=400,
            xaxis_title="Grupa wiekowa", yaxis_title="Współczynnik /100k",
            legend_title="Płeć",
        )
        apply_theme(fig)
        return fig

    @render_widget
    def generation_chart():
        df = filtered()
        df["generation"] = pd.Categorical(df["generation"], categories=GENERATION_ORDER, ordered=True)
        agg = df.groupby("generation", as_index=False, observed=True).agg(
            suicides_no=("suicides_no", "sum"),
        )

        fig = px.pie(
            agg, values="suicides_no", names="generation",
            color_discrete_sequence=CATEGORICAL_PALETTE,
            hole=0.45,
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        fig.update_layout(height=400, showlegend=True)
        apply_theme(fig)
        return fig

    @render_widget
    def sex_age_chart():
        df = filtered()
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
            labels={"age_label": "Grupa wiekowa", "suicides_no": "Liczba samobójstw", "sex_label": "Płeć"},
        )
        fig.update_layout(
            height=420,
            xaxis_title="Grupa wiekowa", yaxis_title="Liczba samobójstw",
            legend_title="Płeć",
        )
        apply_theme(fig)
        return fig

    @render_widget
    def risk_heatmap():
        df = filtered()
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        agg = df.groupby(["sex", "age"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        agg["age_label"] = agg["age"].map(AGE_LABELS)
        agg["sex_label"] = agg["sex"].map(SEX_LABELS)

        # Porządek osi
        age_cols = [AGE_LABELS[a] for a in AGE_ORDER if a in agg["age"].values]
        sex_rows = [SEX_LABELS[s] for s in ["male", "female"] if s in agg["sex"].values]

        pivot = agg.pivot_table(
            index="sex_label", columns="age_label", values="rate", aggfunc="first"
        )
        pivot = pivot.reindex(index=sex_rows, columns=age_cols)

        z_values = [[None if (pd.isna(v) or np.isinf(v)) else float(v) for v in row] for row in pivot.values]
        text_values = [[f"{v:.1f}" if (pd.notna(v) and not np.isinf(v)) else "—" for v in row] for row in pivot.values]

        fig = go.Figure(data=go.Heatmap(
            z=z_values,
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            colorscale="YlOrRd",
            colorbar=dict(title="Wsk. /100k"),
            hovertemplate=(
                "Płeć: %{y}<br>Wiek: %{x}<br>"
                "Wsk.: %{z:.1f}/100k<extra></extra>"
            ),
            text=text_values,
            texttemplate="%{text}",
            textfont=dict(color="white", size=14),
        ))
        fig.update_layout(
            height=300,
            xaxis_title="Grupa wiekowa",
            yaxis_title="Płeć",
        )
        apply_theme(fig)
        return fig

