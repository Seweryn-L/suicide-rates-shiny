"""
Moduł rankingu krajów — tabela interaktywna z filtrowaniem, eksportem CSV
oraz poziomym wykresem słupkowym Top/Bottom.
Odpowiada na Q4: Ranking krajów — gdzie jest najgorzej, a gdzie najlepiej?
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.express as px
import pandas as pd
import numpy as np
import io

from utils.helpers import format_number, format_rate
from utils.plotting import COLORS, apply_theme


@module.ui
def ranking_ui():
    return ui.nav_panel(
        "Ranking",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Parametry rankingu", class_="fw-bold mb-3"),
                ui.input_slider(
                    "years", "Zakres lat",
                    min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                ),
                ui.input_select(
                    "sex", "Płeć",
                    choices={"all": "Łącznie", "male": "Mężczyźni", "female": "Kobiety"},
                    selected="all",
                ),
                ui.input_numeric(
                    "top_n", "Liczba krajów (Top N)",
                    value=20, min=5, max=101, step=5,
                ),
                ui.input_select(
                    "sort_by", "Sortuj wg",
                    choices={
                        "suicides_100k": "Wsk. /100k (malejąco)",
                        "suicides_no": "Liczba bezwzgl. (malejąco)",
                        "population": "Populacja (malejąco)",
                    },
                    selected="suicides_100k",
                ),
                ui.input_select(
                    "continent", "Kontynent",
                    choices={"all": "Wszystkie"},
                    selected="all",
                ),
                ui.hr(),
                ui.h6("Wykres słupkowy", class_="fw-bold"),
                ui.input_select(
                    "bar_view", "Widok wykresu",
                    choices={
                        "top": "Najwyższe",
                        "bottom": "Najniższe",
                        "both": "Top + Bottom",
                    },
                    selected="both",
                ),
                width=300,
                bg="#1e293b",
            ),
            # --- Wykres słupkowy (Q4) ---
            ui.card(
                ui.card_header("Top / Bottom krajów — wykres słupkowy"),
                output_widget("ranking_bar"),
                full_screen=True,
            ),
            # --- Tabela ---
            ui.card(
                ui.card_header("Ranking krajów wg współczynnika samobójstw"),
                ui.output_data_frame("ranking_table"),
                full_screen=True,
            ),
        ),
        value="tab_ranking",
    )


@module.server
def ranking_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_continents():
        df = df_source()
        continents = sorted(df["continent"].unique().tolist())
        ui.update_select(
            "continent",
            choices={"all": "Wszystkie"} | {c: c for c in continents},
        )

    # --- Dane bazowe (bez renamingu) dla wykresu -------------------------
    @reactive.calc
    def _base_agg():
        df = df_source()
        yr = input.years()
        df = df[(df["year"] >= yr[0]) & (df["year"] <= yr[1])]
        if input.sex() != "all":
            df = df[df["sex"] == input.sex()]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]

        agg = df.groupby(["country", "continent"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["suicides_100k"] = np.where(
            agg["population"] > 0,
            (agg["suicides_no"] / agg["population"] * 100_000).round(2),
            0,
        )
        agg["population"] = agg["population"].astype(int)
        return agg

    # --- Dane tabeli (z polskimi nazwami) --------------------------------
    @reactive.calc
    def ranking_data():
        agg = _base_agg().copy()
        sort_col = input.sort_by()
        agg = agg.sort_values(sort_col, ascending=False).head(input.top_n())
        agg.insert(0, "Poz.", range(1, len(agg) + 1))
        agg = agg.rename(columns={
            "country": "Kraj",
            "continent": "Kontynent",
            "suicides_no": "Liczba samobójstw",
            "population": "Populacja",
            "suicides_100k": "Wsk. /100k",
        })
        return agg

    @render.data_frame
    def ranking_table():
        return render.DataGrid(
            ranking_data(),
            filters=True,
            height="600px",
        )

    # --- Wykres słupkowy Top/Bottom (Q4) ---------------------------------
    @render_widget
    def ranking_bar():
        agg = _base_agg().copy()
        if agg.empty:
            fig = px.bar()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        sort_col = input.sort_by()
        agg = agg.sort_values(sort_col, ascending=False)
        n = min(input.top_n(), len(agg))
        view = input.bar_view()

        if view == "top":
            subset = agg.head(n).copy()
        elif view == "bottom":
            subset = agg.tail(n).copy()
        else:
            top_n = min(15, n)
            top = agg.head(top_n).copy()
            bottom = agg.tail(top_n).copy()
            # Usuwamy duplikaty (gdy mało krajów)
            bottom = bottom[~bottom["country"].isin(top["country"])]
            subset = pd.concat([top, bottom])

        # Sortowanie rosnące (najwyższe u góry dla orientacji h)
        subset = subset.sort_values(sort_col, ascending=True)

        # dynamiczna etykieta osi X i tytuł osi
        labels_dict = {
            "country": "Kraj",
            "suicides_100k": "Wsk. /100k",
            "suicides_no": "Liczba samobójstw",
            "population": "Populacja",
            "continent": "Kontynent",
        }
        
        axis_title = "Współczynnik samobójstw /100k"
        if sort_col == "suicides_no":
            axis_title = "Liczba samobójstw (bezwzględna)"
        elif sort_col == "population":
            axis_title = "Populacja"

        fig = px.bar(
            subset,
            y="country", x=sort_col,
            orientation="h",
            color=sort_col,
            color_continuous_scale=["#10b981", "#f59e0b", "#f43f5e"],
            hover_data={
                "country": True,
                sort_col: True if sort_col in ["population", "suicides_no"] else ":.2f",
                "continent": True,
            },
            labels=labels_dict,
        )
        fig.update_layout(
            height=max(400, len(subset) * 28),
            yaxis_title="",
            xaxis_title=axis_title,
            showlegend=False,
            coloraxis_showscale=False,
        )
        apply_theme(fig)
        return fig
