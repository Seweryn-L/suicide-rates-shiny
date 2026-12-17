"""
Moduł Pokolenia — heatmapa pokolenie × rok (efekt kohorty vs efekt wieku).
Odpowiada na Q5: Czy konkretna kohorta niesie podwyższone ryzyko
niezależnie od momentu życia?
"""
from shiny import module, reactive, render, ui
from shinywidgets import output_widget, render_widget
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.helpers import GENERATION_ORDER, SEX_LABELS
from utils.plotting import COLORS, apply_theme


# ═══════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════
@module.ui
def generations_ui():
    return ui.nav_panel(
        "Pokolenia",
        ui.layout_sidebar(
            ui.sidebar(
                ui.h5("Filtry", class_="fw-bold mb-3"),
                ui.input_select(
                    "sex", "Płeć",
                    choices={
                        "all": "Łącznie",
                        "male": "Mężczyźni",
                        "female": "Kobiety",
                    },
                    selected="all",
                ),
                ui.input_select(
                    "continent", "Kontynent",
                    choices={"all": "Wszystkie"},
                    selected="all",
                ),
                ui.input_slider(
                    "years", "Zakres lat",
                    min=1985, max=2015, value=(1985, 2015), step=1, sep="",
                ),
                ui.hr(),
                ui.p(
                    "Ukośne pasma na heatmapie zdradzają efekt kohorty — "
                    "konkretne pokolenie niesie podwyższone ryzyko niezależnie "
                    "od momentu życia.",
                    class_="text-muted small",
                ),
                width=300,
                bg="#1e293b",
            ),
            ui.card(
                ui.card_header(
                    "Heatmapa: pokolenie × rok (kolor = współczynnik /100k)"
                ),
                output_widget("gen_heatmap"),
                full_screen=True,
            ),
            ui.card(
                ui.card_header("Definicje pokoleń"),
                ui.HTML("""
                <div class="table-responsive">
                    <table class="table table-striped table-hover align-middle mb-0" style="color: #e2e8f0;">
                        <thead>
                            <tr style="border-bottom: 2px solid #6366f1;">
                                <th style="font-weight: 600; text-transform: uppercase; font-size: 0.8rem; color: #94a3b8; padding: 0.75rem;">Nazwa w bazie danych</th>
                                <th style="font-weight: 600; text-transform: uppercase; font-size: 0.8rem; color: #94a3b8; padding: 0.75rem;">Lata urodzenia</th>
                                <th style="font-weight: 600; text-transform: uppercase; font-size: 0.8rem; color: #94a3b8; padding: 0.75rem;">Charakterystyka</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr style="border-bottom: 1px solid #334155;">
                                <td style="font-weight: 600; color: #6366f1; padding: 0.75rem;">G.I. Generation</td>
                                <td style="padding: 0.75rem;color: #cbd5e1;">1901 – 1927</td>
                                <td style="padding: 0.75rem; color: #cbd5e1; font-size: 0.9rem;">Wychowani w okresie Wielkiego Kryzysu, walczący w II Wojnie Światowej. Często postrzegani jako zdyscyplinowani i zorientowani na cele społeczne.</td>
                            </tr>
                            <tr style="border-bottom: 1px solid #334155;">
                                <td style="font-weight: 600; color: #6366f1; padding: 0.75rem;">Silent</td>
                                <td style="padding: 0.75rem;color: #cbd5e1;">1928 – 1945</td>
                                <td style="padding: 0.75rem; color: #cbd5e1; font-size: 0.9rem;">Ciche pokolenie. Urodzeni przed i w trakcie wojny, dorastający w czasach powojennej odbudowy i zimnej wojny. Cenili stabilizację, lojalność i tradycyjne wartości.</td>
                            </tr>
                            <tr style="border-bottom: 1px solid #334155;">
                                <td style="font-weight: 600; color: #6366f1; padding: 0.75rem;">Boomers</td>
                                <td style="padding: 0.75rem;color: #cbd5e1;">1946 – 1964</td>
                                <td style="padding: 0.75rem; color: #cbd5e1; font-size: 0.9rem;">Pokolenie powojennego wyżu demograficznego (Baby Boomers). Charakteryzują się silnym etosem pracy zawodowej i przywiązaniem do stabilności zatrudnienia.</td>
                            </tr>
                            <tr style="border-bottom: 1px solid #334155;">
                                <td style="font-weight: 600; color: #6366f1; padding: 0.75rem;">Generation X</td>
                                <td style="padding: 0.75rem;color: #cbd5e1;">1965 – 1980</td>
                                <td style="padding: 0.75rem; color: #cbd5e1; font-size: 0.9rem;">Urodzeni w okresie przemian kulturowych i technologicznych (wprowadzenie komputerów osobistych). Samodzielni, pragmatyczni, szukający balansu między pracą a życiem.</td>
                            </tr>
                            <tr style="border-bottom: 1px solid #334155;">
                                <td style="font-weight: 600; color: #6366f1; padding: 0.75rem;">Millenials</td>
                                <td style="padding: 0.75rem;color: #cbd5e1;">1981 – 1996</td>
                                <td style="padding: 0.75rem; color: #cbd5e1; font-size: 0.9rem;">Milenialsi (pokolenie Y). Pierwsza generacja dorastająca w epoce internetu, smartfonów i globalizacji. Często dążący do samorealizacji i elastyczności.</td>
                            </tr>
                            <tr style="border-bottom: none;">
                                <td style="font-weight: 600; color: #6366f1; padding: 0.75rem;">Generation Z</td>
                                <td style="padding: 0.75rem;color: #cbd5e1;">1997 – 2012</td>
                                <td style="padding: 0.75rem; color: #cbd5e1; font-size: 0.9rem;">Cyfrowi tubylcy. Od urodzenia obeznani z mediami społecznościowymi i siecią. Cenią inkluzywność, płynną komunikację online i elastyczność.</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
                """),
            ),
        ),
        value="tab_generations",
    )


# ═══════════════════════════════════════════════════════════════════════════
# SERVER
# ═══════════════════════════════════════════════════════════════════════════
@module.server
def generations_server(input, output, session, df_source: reactive.Calc):

    @reactive.effect
    def _update_choices():
        df = df_source()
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
        if input.sex() != "all":
            df = df[df["sex"] == input.sex()]
        if input.continent() != "all":
            df = df[df["continent"] == input.continent()]
        return df

    @render_widget
    def gen_heatmap():
        df = filtered()
        if df.empty:
            fig = go.Figure()
            fig.add_annotation(text="Brak danych", showarrow=False)
            apply_theme(fig)
            return fig

        # Agregacja ważona populacją: pokolenie × rok
        agg = df.groupby(["generation", "year"], as_index=False).agg(
            suicides_no=("suicides_no", "sum"),
            population=("population", "sum"),
        )
        agg["rate"] = np.where(
            agg["population"] > 0,
            agg["suicides_no"] / agg["population"] * 100_000,
            0,
        )

        # Pivot — tylko znane pokolenia, w ustalonej kolejności
        known = [g for g in GENERATION_ORDER if g in agg["generation"].unique()]
        agg = agg[agg["generation"].isin(known)]
        pivot = agg.pivot_table(
            index="generation", columns="year", values="rate", aggfunc="first"
        )
        pivot = pivot.reindex([g for g in GENERATION_ORDER if g in pivot.index])

        fig = go.Figure(data=go.Heatmap(
            z=[[None if (pd.isna(v) or np.isinf(v)) else float(v) for v in row] for row in pivot.values],
            x=[str(y) for y in pivot.columns],
            y=pivot.index.tolist(),
            colorscale="YlOrRd",
            colorbar=dict(title="Wsk. /100k"),
            hovertemplate=(
                "Pokolenie: %{y}<br>Rok: %{x}<br>"
                "Wsk.: %{z:.1f}/100k<extra></extra>"
            ),
        ))
        fig.update_layout(
            height=450,
            xaxis_title="Rok",
            yaxis_title="Pokolenie",
            yaxis=dict(autorange="reversed"),
        )
        apply_theme(fig)
        return fig
