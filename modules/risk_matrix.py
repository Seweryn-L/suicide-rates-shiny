"""
Moduł Macierz Ryzyka — heatmapa płeć × wiek oraz wykres słupkowy wsk. /100k.
Odpowiada na Q10 (segment najwyższego ryzyka) i Q2 (ryzyko a wiek).
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import AGE_ORDER, AGE_LABELS, SEX_LABELS
from utils.plotting import COLORS, apply_theme


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def risk_matrix_ui():
    return ui.nav_panel(
        "Macierz Ryzyka",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Filtry", class_="fw-bold mb-3"),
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
            # --- Heatmapa (Q10) ---
            ui.card(
                ui.card_header(
                    "Macierz ryzyka: płeć × grupa wiekowa (kolor = wsk. /100k)"
                ),
                output_widget("risk_heatmap"),
                full_screen=True,
            ),
            # --- Grouped bar chart (Q2) ---
            ui.card(
                ui.card_header("Współczynnik /100k wg grup wiekowych i płci"),
                output_widget("age_sex_rates"),
                full_screen=True,
            ),
        ),
        value="tab_risk_matrix",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def risk_matrix_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_choices():
        df = df_source()
        countries = sorted(df["country"].unique().tolist())
        ui.update_select(
            "country",
            choices={"all": "Wszystkie kraje"} | {c: c for c in countries},
        )
        continents = sorted(df["continent"].unique().tolist())
        ui.update_select(
            "continent",
            choices={"all": "Wszystkie"} | {c: c for c in continents},
        )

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

    # --- Heatmapa płeć × wiek (Q10) -------------------------------------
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

        # Clean NaNs and infs for JSON compliance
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

    # --- Grouped bar: wsk. /100k wg wieku i płci (Q2) -------------------
    @render_widget
    def age_sex_rates():
        df = filtered()
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        agg = df.groupby(["age", "sex"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )
        agg["age"] = pd.Categorical(agg["age"], categories=AGE_ORDER, ordered=True)
        agg = agg.sort_values("age")
        agg["age_label"] = agg["age"].map(AGE_LABELS)
        agg["sex_label"] = agg["sex"].map(SEX_LABELS)

        fig = px.bar(
            agg, x="age_label", y="rate", color="sex_label",
            barmode="group",
            color_discrete_map={
                "Mężczyźni": COLORS["male"],
                "Kobiety": COLORS["female"],
            },
            labels={
                "age_label": "Grupa wiekowa",
                "rate": "Wsk. /100k",
                "sex_label": "Płeć",
            },
        )
        fig.update_layout(
            height=420,
            xaxis_title="Grupa wiekowa",
            yaxis_title="Współczynnik samobójstw /100k",
            legend_title="Płeć",
        )
        apply_theme(fig)
        return fig
