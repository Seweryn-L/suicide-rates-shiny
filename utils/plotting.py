"""
Moduł definiujący spójny styl wizualny wykresów Plotly.
"""
import plotly.graph_objects as go
import plotly.io as pio

# ---------------------------------------------------------------------------
# Paleta kolorów
# ---------------------------------------------------------------------------
COLORS = {
    "primary": "#6366f1",       # indigo-500
    "secondary": "#8b5cf6",     # violet-500
    "accent": "#f43f5e",        # rose-500
    "success": "#10b981",       # emerald-500
    "warning": "#f59e0b",       # amber-500
    "info": "#06b6d4",          # cyan-500
    "bg_dark": "#0f172a",       # slate-900
    "bg_card": "#1e293b",       # slate-800
    "text": "#e2e8f0",          # slate-200
    "text_muted": "#94a3b8",    # slate-400
    "grid": "#334155",          # slate-700
    "male": "#3b82f6",          # blue-500
    "female": "#ec4899",        # pink-500
}

# Skala kategoryczna dla wykresów wieloseryjnych
CATEGORICAL_PALETTE = [
    "#6366f1", "#f43f5e", "#10b981", "#f59e0b",
    "#06b6d4", "#8b5cf6", "#ec4899", "#14b8a6",
    "#f97316", "#a78bfa", "#22d3ee", "#fb7185",
]

CONTINENT_COLORS = {
    "Europa": "#6366f1",
    "Azja": "#f43f5e",
    "Ameryka Północna": "#10b981",
    "Ameryka Południowa": "#f59e0b",
    "Afryka": "#8b5cf6",
    "Oceania": "#06b6d4",
}

# ---------------------------------------------------------------------------
# Szablon Plotly
# ---------------------------------------------------------------------------
_template = go.layout.Template()
_template.layout = go.Layout(
    font=dict(family="Inter, system-ui, sans-serif", color=COLORS["text"], size=13),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=CATEGORICAL_PALETTE,
    xaxis=dict(
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["grid"],
        showgrid=True,
        gridwidth=1,
        title_standoff=25,
    ),
    yaxis=dict(
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["grid"],
        showgrid=True,
        gridwidth=1,
        title_standoff=25,
    ),
    margin=dict(l=85, r=30, t=50, b=75),
    hoverlabel=dict(
        bgcolor=COLORS["bg_card"],
        font_size=13,
        font_family="Inter, system-ui, sans-serif",
    ),
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        borderwidth=0,
        font=dict(size=12),
    ),
)

pio.templates["suicide_dashboard"] = _template
pio.templates.default = "suicide_dashboard"


def apply_theme(fig: go.Figure) -> go.Figure:
    """Stosuje motyw dashboardu do figury Plotly."""
    fig.update_layout(template="suicide_dashboard")
    
    # Check if the figure contains any geographical traces
    is_map = any(t.type in ["choropleth", "scattergeo"] for t in fig.data)
    
    if not is_map:
        fig.update_layout(margin=dict(l=100, r=40, t=50, b=85))
        fig.update_xaxes(title=dict(standoff=30), automargin=True)
        fig.update_yaxes(title=dict(standoff=30), automargin=True)
    else:
        fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig
