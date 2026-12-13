"""User Guide — a training course for the Ray-Dalio-approved tools (route /guide).

A sequential course for someone who knows Dalio's concepts from the books but
has never operated a live diagnostic tool. Teaches only the tools that came
out of the 2026-07 Ray review cycle, with live data woven into every lesson
(his "clear metrics" point: anchor abstract concepts to today's readings).

Pedagogy per Ray's review of the outline (2026-07-06, logged in
ray_dalio_review_log.md): front-load the three newcomer traps (Z-scores are
relative not grades; magnitude is not direction; never trust the two dials
alone), hook the long-term debt cycle right after the big picture BEFORE the
dial mechanics, and make the L0 diagram carry data-source labels, the credit
feedback loop, and an adaptive "normal" band that previews dynamic thresholds.

Formulas stay in the Methodology page — every lesson links to its section.
"""
from __future__ import annotations

import math
from typing import Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from dash import Input, Output, callback, dcc, html, no_update

from dashboard.charting_data import (
    load_composite_history,
    load_debt_cycle_stage_history,
    load_debt_stress_history,
    load_latest_signals,
)
from dashboard.command_center import STAGE_COLORS, chip_direction_agreement
from dashboard.themes import DEFAULT_THEME, figure_layout

_COUNTRY_NAMES = {"US": "United States", "EZ": "Euro Area", "GB": "United Kingdom",
                  "JP": "Japan", "KR": "South Korea", "CN": "China",
                  "IN": "India", "DE": "Germany", "LU": "Luxembourg",
                  "BR": "Brazil", "CA": "Canada", "AU": "Australia",
                  "MX": "Mexico", "ID": "Indonesia"}

_G_COLOR, _I_COLOR, _AMBER = "#4C9BE8", "#E8734C", "#E8A317"

# ── Shared building blocks ────────────────────────────────────────────────────

_H2 = {"fontSize": "1.0rem", "fontWeight": "700", "color": "var(--font-color)",
       "margin": "6px 0 10px"}
_P = {"fontSize": "0.85rem", "color": "var(--font-color)", "lineHeight": "1.65",
      "maxWidth": "900px", "marginBottom": "10px"}
_MUTED = {"fontSize": "0.78rem", "color": "var(--muted-color)", "lineHeight": "1.6",
          "maxWidth": "900px"}


def _p(*txt) -> html.P:
    return html.P(list(txt), style=_P)


def _mlink(section: str, label: Optional[str] = None) -> dcc.Link:
    return dcc.Link(label or f"Methodology §{section}", href="/methodology",
                    style={"color": _AMBER, "textDecoration": "none",
                           "fontSize": "0.78rem"})


def _trap(title: str, body: str) -> html.Div:
    """Ray's 'common trap' callout — the three misconceptions he front-loaded."""
    return html.Div([
        html.Div(f"⚠ Common trap — {title}",
                 style={"color": _AMBER, "fontWeight": "700", "fontSize": "0.8rem",
                        "marginBottom": "4px"}),
        html.Div(body, style={"fontSize": "0.8rem", "color": "var(--font-color)",
                              "lineHeight": "1.6"}),
    ], style={"border": f"1px solid {_AMBER}", "borderLeft": f"4px solid {_AMBER}",
              "borderRadius": "6px", "padding": "10px 14px", "margin": "12px 0",
              "maxWidth": "900px", "background": "rgba(232,163,23,0.06)"})


def _chip_rule_table(tol_pp: float) -> html.Table:
    """The two chips side by side, because they do not share a framework.

    This table has been rebuilt twice as the rules moved, and the shape of the
    rebuild is the lesson. It was once a single 2x2 covering both chips. Then
    the growth chip went level-only (2026-10-06) and the inflation chip kept a
    momentum gate, so it became a shared grid with one divergent row. Since the
    inflation chip was re-anchored to the central bank's target (2026-10-08)
    the two chips no longer measure the same KIND of quantity, so a shared set
    of column headings would be a lie about the engine. Each chip now gets its
    own block.
    """
    def _h(txt, span=1):
        return html.Th(txt, colSpan=span,
                       style={"fontSize": "0.72rem", "textAlign": "left",
                              "color": "var(--muted-color)", "padding": "5px 12px",
                              "fontWeight": "600"})

    def _pill(label, color):
        return html.Span(label, style={
            "background": f"{color}22", "border": f"1px solid {color}", "color": color,
            "borderRadius": "5px", "padding": "2px 9px", "fontSize": "0.74rem",
            "fontWeight": "700", "whiteSpace": "nowrap"})

    def _cell(*kids):
        return html.Td(list(kids), style={"fontSize": "0.78rem", "padding": "7px 12px",
                                          "borderTop": "1px solid var(--border-color)",
                                          "verticalAlign": "top"})

    def _band(txt):
        return html.Td(html.Span(txt, style={"fontFamily": "monospace",
                                             "fontSize": "0.74rem"}),
                       style={"padding": "7px 12px", "whiteSpace": "nowrap",
                              "borderTop": "1px solid var(--border-color)"})

    grey, blue, orange = "#888888", "#4C9BE8", "#E8734C"
    t = f"{tol_pp:.1f}pp"
    return html.Table([
        html.Thead(html.Tr([_h("What the chip reads"), _h("The test it has to pass"),
                            _h("Plain words")])),
        html.Tbody([
            html.Tr([html.Td(html.B("GROWTH — measured against its own history"),
                             colSpan=3,
                             style={"fontSize": "0.76rem", "padding": "9px 12px 3px",
                                    "color": _G_COLOR})]),
            html.Tr([_cell(_pill("Growth", blue)), _band("Z  >  +gz for 2 months"),
                     _cell("clearly stronger than normal for this country")]),
            html.Tr([_cell(_pill("Transition", grey)), _band("|Z|  ≤  gz"),
                     _cell("neither clearly strong nor clearly weak")]),
            html.Tr([_cell(_pill("Retraction", blue)), _band("Z  <  −gz for 2 months"),
                     _cell("clearly weaker than normal for this country")]),
            html.Tr([html.Td(html.B(f"INFLATION — measured against the central bank's target"),
                             colSpan=3,
                             style={"fontSize": "0.76rem", "padding": "12px 12px 3px",
                                    "color": _I_COLOR})]),
            html.Tr([_cell(_pill("Inflation", orange)),
                     _band(f"gap  >  +{t} for 2 months"),
                     _cell("running above target by more than the tolerance")]),
            html.Tr([_cell(_pill("Transition", grey)), _band(f"|gap|  ≤  {t}"),
                     _cell("at target, within tolerance")]),
            html.Tr([_cell(_pill("Disinflation", orange)),
                     _band(f"gap  <  −{t} for 2 months"),
                     _cell("running below target by more than the tolerance")]),
        ]),
    ], style={"borderCollapse": "collapse", "margin": "8px 0 14px"})


def _live_box(children) -> html.Div:
    """'On your dashboard right now' callout — the live-data anchor per lesson."""
    return html.Div([
        html.Div("📡 On your dashboard right now",
                 style={"color": "#5CBA8A", "fontWeight": "700",
                        "fontSize": "0.78rem", "marginBottom": "5px"}),
        html.Div(children, style={"fontSize": "0.82rem", "color": "var(--font-color)",
                                  "lineHeight": "1.65"}),
    ], style={"border": "1px solid #5CBA8A", "borderRadius": "6px",
              "padding": "10px 14px", "margin": "12px 0", "maxWidth": "900px",
              "background": "rgba(92,186,138,0.06)"})


def _flow_box(label: str, color: str = _G_COLOR) -> html.Div:
    return html.Div(label, style={
        "border": f"1.5px solid {color}", "color": color, "borderRadius": "6px",
        "padding": "6px 12px", "fontSize": "0.78rem", "fontWeight": "600",
        "whiteSpace": "nowrap"})


def _flow_arrow(label: str = "") -> html.Div:
    return html.Div(["→", html.Div(label, style={"fontSize": "0.62rem",
                                                 "color": "var(--muted-color)"})],
                    style={"color": "var(--muted-color)", "fontSize": "1.1rem",
                           "textAlign": "center", "padding": "0 2px"})


def _fmt(v, spec="+.2f") -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    return format(float(v), spec)


# ── Diagrams (plotly = theme-adaptive) ────────────────────────────────────────

def _fig_machine(theme: str) -> go.Figure:
    """L0 — the three lines of the machine + the adaptive 'normal' band.

    Ray's additions: the shaded band around trend expands/contracts (previews
    dynamic thresholds); the order cycle is background shading, not a line.
    """
    x = np.linspace(0, 100, 600)
    trend = 0.9 * x
    long_wave = 16 * np.sin(2 * np.pi * (x - 12) / 75)
    short = 4.5 * np.sin(2 * np.pi * x / 7)
    total = trend + long_wave + short
    band = 6 + 4 * np.abs(np.sin(2 * np.pi * x / 33))     # calm ↔ chaotic

    fig = go.Figure()
    # Order cycle as background shading (internal/external order backdrop)
    fig.add_vrect(x0=55, x1=85, fillcolor="rgba(176,127,212,0.07)", line_width=0,
                  annotation_text="order stress era", annotation_position="top left",
                  annotation_font=dict(size=9, color="#B07FD4"))
    fig.add_trace(go.Scatter(x=x, y=trend + band, mode="lines",
                             line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x, y=trend - band, mode="lines", line=dict(width=0),
                             fill="tonexty", fillcolor="rgba(232,163,23,0.10)",
                             name="adaptive 'normal' band", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=x, y=trend, mode="lines",
                             line=dict(color="#3FBFB0", width=2, dash="dash"),
                             name="productivity trend (the floor)"))
    fig.add_trace(go.Scatter(x=x, y=trend + long_wave, mode="lines",
                             line=dict(color=_I_COLOR, width=2),
                             name="long-term debt cycle (50–75y)"))
    fig.add_trace(go.Scatter(x=x, y=total, mode="lines",
                             line=dict(color=_G_COLOR, width=1.2),
                             name="short-term debt cycle (5–8y)"))
    layout = figure_layout(theme, "The economic machine — three lines, one band")
    layout.update(height=340, margin=dict(l=30, r=20, t=45, b=25),
                  legend=dict(orientation="h", y=-0.08, font=dict(size=10)),
                  xaxis=dict(title="years", showticklabels=False, showgrid=False),
                  yaxis=dict(title="output", showticklabels=False, showgrid=False))
    fig.update_layout(**layout)
    return fig


def _fig_debt_arc(theme: str, current_stage: Optional[str]) -> go.Figure:
    """L0.5 / L4 — the long-term debt-cycle arc, colored by stage, with a
    marker on the country's current stage."""
    seg = {
        "leveraging":   (np.linspace(0.00, 0.45, 100), "leveraging"),
        "squeeze":      (np.linspace(0.45, 0.58, 40),  "squeeze (the top)"),
        "deleveraging": (np.linspace(0.58, 0.80, 60),  "deleveraging"),
        "reflation":    (np.linspace(0.80, 1.00, 60),  "reflation"),
    }
    def arc(t):
        return np.sin(np.pi * np.clip(t, 0, 1)) ** 1.3

    fig = go.Figure()
    for stage, (t, label) in seg.items():
        fig.add_trace(go.Scatter(
            x=t, y=arc(t), mode="lines", name=label,
            line=dict(color=STAGE_COLORS[stage], width=4),
            hovertemplate=label + "<extra></extra>"))
    mids = {"leveraging": 0.22, "squeeze": 0.51, "deleveraging": 0.69, "reflation": 0.90}
    if current_stage in mids:
        tm = mids[current_stage]
        fig.add_trace(go.Scatter(
            x=[tm], y=[arc(np.array([tm]))[0]], mode="markers+text",
            marker=dict(size=16, color=STAGE_COLORS[current_stage],
                        line=dict(width=2.5, color="#ffffff")),
            text=["you are here"], textposition="top center",
            textfont=dict(size=10, color="var(--font-color)"),
            showlegend=False, hoverinfo="skip"))
    layout = figure_layout(theme, "The ~50–75 year debt cycle — four stages")
    layout.update(height=280, margin=dict(l=25, r=20, t=45, b=20),
                  legend=dict(orientation="h", y=-0.10, font=dict(size=10)),
                  xaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
                  yaxis=dict(title="debt / income", showticklabels=False,
                             showgrid=False, zeroline=False))
    fig.update_layout(**layout)
    return fig


def _fig_seasons(theme: str, gz: float, tol_pp: float,
                 g: Optional[float], gap: Optional[float]) -> go.Figure:
    """L4 — the Regime Map's geography in miniature, on the SAME axes it uses.

    The y-axis is distance from the inflation target in percentage points, not
    an inflation Z-score. That is what the live Regime Map plots
    (`charting.py`: "Inflation — distance from target (pp)"), and a teaching
    diagram on different axes from the page it teaches is worse than no
    diagram. The axis ranges are therefore different quantities: ±3 sigma
    east-west, ±3 percentage points north-south.
    """
    y_lim = max(3.0, abs(gap or 0) * 1.25)
    fig = go.Figure()
    corners = [
        (gz, 3, tol_pp, y_lim, "#F4C842"), (gz, 3, -y_lim, -tol_pp, "#5CBA8A"),
        (-3, -gz, tol_pp, y_lim, "#E8734C"), (-3, -gz, -y_lim, -tol_pp, "#4C9BE8"),
    ]
    for x0, x1, y0, y1, color in corners:
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1,
                      fillcolor=color, opacity=0.12, line=dict(width=0), layer="below")
    for v, axis in [(gz, "x"), (-gz, "x"), (tol_pp, "y"), (-tol_pp, "y")]:
        kw = (dict(x0=v, x1=v, y0=-y_lim, y1=y_lim) if axis == "x"
              else dict(x0=-3, x1=3, y0=v, y1=v))
        fig.add_shape(type="line", line=dict(color="rgba(255,255,255,0.25)",
                                             width=1, dash="dash"), **kw)
    yt = y_lim * 0.9
    for txt, x, y, c in [("Inflationary Boom", 2.2, yt, "#F4C842"),
                         ("Expansion", 2.5, -yt, "#5CBA8A"),
                         ("Stagflation", -2.4, yt, "#E8734C"),
                         ("Disinflationary Slowdown", -1.9, -yt, "#4C9BE8"),
                         ("Transition band", 0, tol_pp * 0.3, "#888888")]:
        fig.add_annotation(x=x, y=y, text=txt, showarrow=False,
                           font=dict(size=9, color=c, family="monospace"))
    if g is not None and gap is not None:
        fig.add_trace(go.Scatter(x=[g], y=[gap], mode="markers",
                                 marker=dict(size=14, color=_AMBER,
                                             line=dict(width=2, color="#fff")),
                                 hovertemplate="today<extra></extra>",
                                 showlegend=False))
    layout = figure_layout(theme, "")
    layout.update(height=330, margin=dict(l=45, r=15, t=15, b=35),
                  xaxis=dict(title="Growth — Z vs its own history",
                             range=[-3, 3], zeroline=False),
                  yaxis=dict(title="Inflation — distance from target (pp)",
                             range=[-y_lim, y_lim], zeroline=False),
                  showlegend=False)
    fig.update_layout(**layout)
    return fig


# ── Layout + callback ─────────────────────────────────────────────────────────

def get_layout() -> html.Div:
    return html.Div(
        html.Div(id="guide-content"),
        className="pe-2 pt-2",
        style={"maxWidth": "1000px", "margin": "0 auto"},
    )


@callback(
    Output("guide-content", "children"),
    [Input("country-store", "data"),
     Input("theme-store", "data"),
     Input("page-trigger", "data"),
     Input("regime-threshold-store", "data"),
     Input("zscore-window-store", "data"),
     Input("inflation-window-store", "data")],
    prevent_initial_call=False,
)
def render_guide(country_data, theme_name, page_trigger, thresholds,
                 zscore_window=48, inflation_window=90):
    page = (page_trigger or {}).get("page", "")
    if page and page != "/guide":
        return no_update
    import dash_bootstrap_components as dbc
    from dashboard.charting import (
        _FORCE_WINDOW_COL, _GROWTH_CHIP, _INFLAT_CHIP,
        _INFLATION_WINDOW_COL, _classify_regime, _dyn_threshold_input, gap_at as _gap_at,
        _growth_breadth_state, _inflation_tolerance_pp,
        _season_label, compute_dynamic_thresholds,
        resolve_thresholds,
    )
    from indicators.inflation_anchor import (
        basket_split_composition as _basket_split,
        gap_series as _gap_series,
    )

    theme = theme_name or DEFAULT_THEME
    country = str(country_data or "US").upper()
    cname = _COUNTRY_NAMES.get(country, country)

    # ── Live state (same construction as the Command Center) ─────────────────
    hist = load_composite_history(country=country)
    latest_sig = load_latest_signals(country)
    g_sfx = _FORCE_WINDOW_COL.get(int(zscore_window or 0))
    i_sfx = _INFLATION_WINDOW_COL.get(int(inflation_window or 0))

    def _usable(col):
        return col in hist.columns and hist[col].notna().any()

    g_col = f"growth_score_{g_sfx}" if g_sfx and _usable(f"growth_score_{g_sfx}") else "growth_score"
    i_col = f"inflation_score_{i_sfx}" if i_sfx and _usable(f"inflation_score_{i_sfx}") else "inflation_score"

    def _last(col):
        if hist.empty or col not in hist.columns:
            return None
        s = hist[col].dropna()
        return float(s.iloc[-1]) if not s.empty else None

    def _dlt(col):
        if hist.empty or col not in hist.columns:
            return None
        s = hist[col].dropna()
        return float(s.iloc[-1] - s.iloc[-2]) if len(s) >= 2 else None

    g, i = _last(g_col), _last(i_col)
    g_d, i_d = _dlt(g_col), _dlt(i_col)
    t = resolve_thresholds(thresholds)
    dyn_on = bool(t["dynamic"])
    dyn_df = (compute_dynamic_thresholds(_dyn_threshold_input(hist, g_col, i_col),
                                         base_gz=float(t["gz"]),
                                         base_iz=float(t["iz"]))
              if not hist.empty else pd.DataFrame())
    eff_gz = float(dyn_df["dyn_gz"].iloc[-1]) if dyn_on and not dyn_df.empty else float(t["gz"])
    eff_iz = float(dyn_df["dyn_iz"].iloc[-1]) if dyn_on and not dyn_df.empty else float(t["iz"])
    chip_t = {**t, "gz": eff_gz, "iz": eff_iz}
    _gaps = _gap_series(country)
    _gap, _gap_hist = _gap_at(_gaps, hist["as_of"].iloc[-1])
    g_chip, i_chip = _classify_regime(g, i, g_d, i_d, chip_t,
                                      g_history=hist[g_col], i_history=hist[i_col],
                                      i_gap=_gap, i_gap_history=_gap_hist)
    g_mom_state = _growth_breadth_state(g_chip, g, g_d, chip_t)
    season_now = _season_label(g_chip, i_chip)
    g_agree = chip_direction_agreement(hist, "growth")
    i_agree = chip_direction_agreement(hist, "inflation")
    tol_pp = _inflation_tolerance_pp()
    # Does this country's inflation basket carry a sticky (core/wages) leg at
    # all? Ten of fourteen do not — their composite is a flexible-price impulse
    # index, which LEADS the trend rather than measuring it, and a reader of
    # that chip has to be told so (Ray 2026-10-03 Ruling 2).
    try:
        _split = _basket_split(country)
    except Exception:
        _split = {}
    has_sticky = bool(_split.get("has_both"))
    sticky_share = _split.get("persistence_share")

    try:
        stage_hist = load_debt_cycle_stage_history(country=country)
        labeled = stage_hist[stage_hist["stage"].notna()] if not stage_hist.empty else pd.DataFrame()
        stage_row = labeled.iloc[-1] if not labeled.empty else None
    except Exception:
        stage_row = None
    stage_now = str(stage_row["stage"]) if stage_row is not None else None

    def _sig_val(tail):
        if latest_sig.empty:
            return None
        hit = latest_sig[latest_sig["id"].str.endswith(tail)]
        return float(hit.iloc[0]["value"]) if not hit.empty and hit.iloc[0]["value"] is not None else None

    dsr = _sig_val("credit.debt_service_ratio")
    gini = _sig_val("order.gini")
    rcs = _sig_val("order.reserve_currency_share")
    prod = _last("productivity_score")

    win_txt = (f"{zscore_window}m" if g_col != "growth_score" else "full history",
               f"{inflation_window}m" if i_col != "inflation_score" else "full history")

    chip_style = lambda label, color: html.Span(label, style={
        "background": f"{color}26", "border": f"1px solid {color}", "color": color,
        "borderRadius": "4px", "padding": "1px 8px", "fontWeight": "600",
        "fontSize": "0.8rem", "margin": "0 3px"})

    # ══ L0 — The machine in one picture ═══════════════════════════════════════
    l0 = [
        _p("Everything on this dashboard measures one machine. Its output is the sum of "
           "three curves: a slowly rising ", html.B("productivity trend"),
           " (knowledge and efficiency compound — it is the floor everything reverts to), "
           "a ", html.B("short-term debt cycle"), " of roughly 5–8 years (the familiar "
           "business cycle: credit expands, spending and incomes rise, inflation appears, "
           "policy tightens, credit contracts), and a ", html.B("long-term debt cycle"),
           " of roughly 50–75 years, made of dozens of short cycles that each leave a "
           "little more debt behind than they retire. Around all of it runs the slowest "
           "clock — the cycle of ", html.B("internal and external order"),
           " (wealth gaps, political cohesion, reserve-currency status)."),
        dcc.Graph(figure=_fig_machine(theme), config={"displayModeBar": False}),
        _p("The amber band around the trend is a preview of an idea you will meet again in "
           "Lesson 3: what counts as \"normal\" is not a fixed corridor. In calm eras the "
           "band is narrow — small moves are meaningful. In chaotic eras it widens — the "
           "machine demands more evidence before declaring anything."),
        html.Div("The engine of the short cycle — why credit is the machine's fuel:",
                 style={**_MUTED, "marginBottom": "6px", "fontWeight": "700"}),
        html.Div([
            _flow_box("Credit", _G_COLOR), _flow_arrow("creates"),
            _flow_box("Spending", _G_COLOR), _flow_arrow("is someone's"),
            _flow_box("Income", _G_COLOR), _flow_arrow("supports more"),
            _flow_box("Borrowing", _G_COLOR), _flow_arrow("↺ and services"),
            _flow_box("Debt", _I_COLOR),
        ], style={"display": "flex", "alignItems": "center", "flexWrap": "wrap",
                  "gap": "4px", "marginBottom": "10px"}),
        _p("One person's spending is another person's income — that loop is why credit "
           "expansions feel self-reinforcing on the way up and self-defeating on the way "
           "down. The productivity trend is the only part that isn't a loop: it is earned, "
           "not borrowed."),
        html.Div("What we actually measure (every force is observable data, not opinion):",
                 style={**_MUTED, "marginBottom": "6px", "fontWeight": "700"}),
        html.Table([
            html.Thead(html.Tr([html.Th(h, style={"fontSize": "0.72rem", "textAlign": "left",
                                                  "color": "var(--muted-color)", "padding": "3px 10px"})
                                for h in ["Force", "Example inputs", "Which clock it reads"]])),
            html.Tbody([
                html.Tr([html.Td(c, style={"fontSize": "0.78rem", "padding": "3px 10px",
                                           "borderTop": "1px solid var(--border-color)"})
                         for c in row])
                for row in [
                    ["Growth", "payrolls, industrial production, retail sales, PMI", "short-term cycle"],
                    ["Inflation", "core CPI/PCE, wages, breakevens, oil", "short-term cycle"],
                    ["Credit", "lending standards, loan demand, debt ratios", "short AND long cycle"],
                    ["Rate", "policy rate, real yields, 2y−funds expectations", "the policy lever"],
                    ["Volatility", "realized equity vol, VIX", "how trustworthy signals are"],
                    ["Productivity", "output/hour, TFP, R&D intensity", "the trend (the floor)"],
                    ["Order", "Gini, reserve-currency share, foreign-held Treasury "
                              "share, offshore USD issuance share", "the big cycle"],
                ]
            ]),
        ], style={"borderCollapse": "collapse", "marginBottom": "10px"}),
        _live_box([f"You are looking at {cname}. Its growth force reads {_fmt(g)} and "
                   f"inflation {_fmt(i)} right now (in Z-scores — Lesson 2 explains "
                   f"exactly what that means)."]),
        html.Div([_mlink("1", "Methodology §1–2 (signal contract & processing)")]),
    ]

    # ══ L1 — The long-term debt cycle hook (Ray: introduce BEFORE the dials) ══
    l1 = [
        _p("Before the dials, the backdrop. Ray's teaching order: understand the big wave "
           "first, because it sets the amplitude of everything the short-term tools "
           "measure. The long-term debt cycle has four stages:"),
        dcc.Graph(figure=_fig_debt_arc(theme, stage_now), config={"displayModeBar": False}),
        html.Ul([
            html.Li([html.B("Leveraging — "), "debt grows, but productively: incomes grow "
                     "faster than the interest bill. Feels great; nobody worries."],
                    style=_P),
            html.Li([html.B("Squeeze (the top) — "), "debt service starts eating income. "
                     "The earliest warning is the ", html.B("debt-service ratio"),
                     " — not the debt stock. A country can carry enormous debt cheaply; "
                     "what breaks things is the monthly payment."], style=_P),
            html.Li([html.B("Deleveraging — "), "the painful unwind: defaults, austerity, "
                     "falling asset prices."], style=_P),
            html.Li([html.B("Reflation (\"beautiful deleveraging\") — "), "policy engineers "
                     "nominal growth above bond yields and real rates below real growth, "
                     "so burdens erode gently instead of collapsing."], style=_P),
        ]),
        _p("Two numbers decide which stage you're in more than any others: ",
           html.B("r vs g"), " (is the real interest rate above or below real growth — "
           "is debt outgrowing income?) and ", html.B("nominal growth minus the 10-year "
           "yield"), " (do burdens erode or compound?). Lesson 5 shows the full "
           "classifier."),
        _live_box([f"{cname} is currently classified in the ",
                   chip_style(stage_now or "—", STAGE_COLORS.get(stage_now or "", "#888")),
                   f" stage. Its debt-service ratio is "
                   f"{_fmt(dsr, '.1f') if dsr is not None else '—'}"
                   + ("% of income." if dsr is not None else " (no free data for this country).")]),
        html.Div([_mlink("9", "Methodology §9 (Debt Stress + stage classifier)")]),
    ]

    # ══ L2 — The two dials ════════════════════════════════════════════════════
    l2 = [
        _p("The regime engine reduces dozens of signals to two dials: a Growth score and "
           "an Inflation score. Each is a ", html.B("Z-score"),
           ": how unusual is today compared with this country's own recent normal, "
           "measured in standard deviations. Z = +1 means \"one standard deviation "
           "hotter than typical for this country over the lookback window\". Z = 0 means "
           "\"perfectly ordinary\". Z = −2 means \"very unusually weak\"."),
        _trap("a Z-score is not a grade",
              "Z is relative, not absolute. Japan at growth Z = +1 may still be growing "
              "less in absolute terms than Korea at Z = 0 — the +1 says Japan is unusual "
              "FOR JAPAN. The dials measure surprise vs a country's own history, never "
              "\"is this economy healthy\". Cross-country levels are NOT comparable; "
              "cross-country cycles are (Lesson 7)."),
        _p("How many signals become one dial: each force has a basket (US growth uses "
           "payrolls, industrial production, retail sales and six more). Each signal "
           "gets a weight from its importance (how load-bearing it is), its quality, and "
           "its age — a signal that stops updating fades out on a half-life rather than "
           "lying about its freshness. The dial is the weighted average of the basket's "
           "Z-scores."),
        _p("Each dial also has a ", html.B("momentum"), " read — the month-over-month "
           "change in the dial itself. Level says where you are; momentum says which "
           "way you're heading. Neither chip is decided by momentum (that changed in "
           "October 2026 — Lesson 3 has the current rule); it is shown because the "
           "direction of travel is information even when it does not change the label."),
        _p("One more word to pin down, because the dashboard uses it and it is easy to "
           "misread: ", html.B("breadth"), " is the share of a force's signals moving in "
           "that force's positive direction — 8 of 12 growth signals rising is breadth "
           "0.67. It is a headcount, not a speed. It used to be labelled \"momentum\", "
           "which put two different ideas under one word; it was renamed in October "
           "2026. Where you see \"Momentum Z (12mo)\" or \"Δ MoM\", that genuinely is "
           "speed."),
        _live_box([f"{cname} growth dial: {_fmt(g)} (Δ {_fmt(g_d, '+.3f')} this month) · "
                   f"inflation dial: {_fmt(i)} (Δ {_fmt(i_d, '+.3f')}). Reading: growth is "
                   + ("unusually strong" if (g or 0) > 0.5 else
                      "unusually weak" if (g or 0) < -0.5 else "close to its own normal")
                   + " for this country vs its "
                   + f"{win_txt[0]} baseline, and heading "
                   + ("up" if (g_d or 0) > 0 else "down" if (g_d or 0) < 0 else "sideways")
                   + "."]),
        html.Div([_mlink("7", "Methodology §7 (force baskets & weights)")]),
    ]

    # ══ L3 — Chips, thresholds, windows ═══════════════════════════════════════
    l3 = [
        _p("A dial value alone is not a regime — the reading has to be far enough from "
           "where it ought to be, and it has to stay there for two months running. "
           "Inside the band the chip reads ", html.B("Transition"),
           " — which is honesty, not indecision: the machine is telling you the evidence "
           "is mixed. Transition is the most common reading on both chips, and that is a "
           "fact about economies, not a defect in the instrument."),
        _p("Here is the part most newcomers get wrong, so it is worth slowing down: ",
           html.B("the two chips do not measure the same kind of thing"),
           ". Growth has no naturally correct level — nobody can say what the \"right\" "
           "rate of industrial production is — so growth is scored against ",
           html.I("its own history"), ": a Z-score, with a threshold in standard "
           "deviations (±gz). Inflation ", html.I("does"), " have a correct level: the "
           "central bank publishes it. So inflation is scored against ",
           html.I("that target"), " — the chip fires when the gap between actual "
           f"inflation and the target exceeds ±{tol_pp:.1f} percentage points. Not a "
           "Z-score. Percentage points of distance from target."),
        _p("Why that matters in practice: a country can have inflation that is low ",
           html.I("by its own recent standards"), " and still be far above target, "
           "because its recent standards include an inflation crisis. Scoring inflation "
           "against its own history said \"below normal\" in a month when the central "
           "bank was still raising rates. Scoring it against the target says \"above "
           "target\", which is what the central bank, the bond market and everybody "
           "else is actually looking at. The dashboard changed to the target on "
           "2026-10-08; the relative Z-score is still shown, as a secondary read."),
        _p("The growth chip is set by ", html.B("the level alone"), ". Once growth is "
           "clearly above its own normal it is a Growth regime whether or not it is "
           "still climbing. That is evidence, not symmetry: checked against NBER "
           "recession dating — which is produced by economists who have never heard of "
           "this dashboard — every one of the 209 months where growth sat above its "
           "level threshold fell outside a recession, whether it was accelerating, flat "
           "or fading. Demanding acceleration as well pushed those perfectly healthy "
           "months into the same bucket as genuinely weak ones."),
        _p("Momentum did not vanish from the growth read, it moved one level down. A "
           "Growth chip carries a small note — ", html.B("accelerating"), ", ",
           html.B("flat"), " or ", html.B("fading"), " — telling you what is happening "
           "inside the regime. Treat it as texture, not as the call: rebuilt on the "
           "Chicago Fed's independently-weighted activity index the same three-way split "
           "only half reproduces, so it informs rather than labels. There is no "
           "equivalent note on a Retraction chip, because the same split on that side "
           "separates nothing at all."),
        _chip_rule_table(tol_pp),
        _trap("don't read the two chips off the same ruler",
              "The growth chip's number is in standard deviations; the inflation chip's "
              "is in percentage points. \"Growth +0.5\" and \"inflation +0.5\" are not "
              "comparable quantities and never were. Growth +0.5 means half a standard "
              "deviation stronger than this country's own normal. Inflation +0.5pp means "
              "half a percentage point above the central bank's target. The second one "
              "you could read off a newspaper; the first one you could not."),
        _trap("magnitude is not direction",
              "Neither chip tells you which way things are moving — both are about how "
              "far from normal you are, not where you are heading. A Growth chip can be "
              "fading; that is why it carries the accelerating / flat / fading note. An "
              f"inflation gap of +2pp tells you how far above target inflation is, not "
              "whether the gap is closing. If you want direction, read the Δ MoM figure "
              "and the chart, not the chip. And note this cuts the other way too: if you "
              "learned this dashboard before October 2026 you learned that a chip needed "
              "the level AND the month-over-month change to agree. That rule is gone from "
              "both chips — from growth on 2026-10-06, from inflation on 2026-10-08. "
              f"High-but-falling inflation still more than {tol_pp:.1f}pp above target "
              "now reads Inflation, not Transition. Removing it roughly quadrupled how "
              "often the inflation chip says anything at all: 18% of months to 67%, with "
              "the typical episode lasting 9.8 months instead of 1.3."),
        (_p(html.B("A caveat specific to this country's inflation chip. "),
            f"{cname}'s inflation basket has no \"sticky\" component — no core CPI or "
            "core PCE, no wage measure — only headline or annual CPI, which is a "
            "flexible price. Ten of the fourteen countries are in this position, for "
            "the plain reason that free data for the others does not exist. A "
            "flexible-price-only index turns earlier than a core-weighted one, so treat "
            f"{cname}'s inflation read as a ", html.B("leading indicator of the trend"),
            " rather than a measure of where the trend is now. The four countries with "
            "a genuine sticky leg are the US, the Euro Area, the UK and South Korea.")
         if not has_sticky else
         _p(html.B("This country's inflation chip has a sticky leg. "),
            f"{cname} is one of only four countries (with the US, Euro Area, UK and "
            "South Korea) whose inflation basket carries a core or wage measure — "
            f"{(sticky_share or 0):.0%} of the basket's weight is \"persistence\" "
            "rather than flexible prices. The other ten countries run on headline or "
            "annual CPI alone, which leads the trend instead of measuring it. Ray's "
            "framing: inflation is a two-part machine, an impulse in flexible prices "
            "and a persistence in sticky ones.")),
        _p(html.B("Windows — what counts as normal. "),
           "Every Z-score needs a baseline. The canonical defaults (Ray's ruling): growth "
           "vs its last 48 months, inflation vs its last 90 (inflation regimes run "
           "longer — a short window would forget the last inflation era too fast; Ray "
           "called for 96 and 90 is the nearest option on the slider). The "
           "sidebar sliders change these; the Command Center header always shows which "
           "window you're reading."),
        _p(html.B("Windows apply to growth only now. "),
           "The inflation chip's gate is a distance in percentage points, so no lookback "
           "window enters it — which is also why that chip no longer changes when you "
           "move the inflation window slider. The slider still governs the inflation "
           "Z-score shown as the secondary read, and the Z-score panels and bands on the "
           "Signals pages."),
        _p(html.B("Dynamic thresholds — how far from normal counts as a regime. "),
           "Ray's algorithm replaces the fixed ±0.5 growth threshold with a living "
           "boundary: in calm eras the band tightens (small moves mean something), in "
           "chaotic eras it widens (demand more evidence). It has been ",
           html.B("on by default since 2026-07-09"), " — a backtest found it never did "
           "worse than the fixed version — and the checkbox in the Regime Thresholds "
           "modal turns it off if you want the flat ±0.5. Two consequences worth knowing. "
           "First, the slider value is a ", html.I("base"), " that gets scaled every "
           "month, so the number actually classifying a given month is usually not the "
           "slider value; headers show the effective value with the base in parentheses. "
           "Second, it scales the growth gate only — the inflation gate is an absolute "
           "distance from a published target, and scaling that by recent volatility "
           "would defeat the point of anchoring it. On the Regime Map you can step back "
           "in time and watch the growth band breathe."),
        _p(html.B("Chip Direction Agreement"), " tells you which side to trust: the % of "
           "each force's signals moving with its chip's heading. G 85% / I 55% means "
           "the growth call is solid and the inflation call is contested. Two details "
           "make it trustworthy, both fixed in October 2026 after they drifted: it "
           "counts only the signals that actually build the composite (not every signal "
           "tagged with that force), and it flips inverted signals, so a falling "
           "unemployment rate counts as agreeing with a rising growth chip rather than "
           "opposing it. The ", html.B("DIVERGENCE"), " badge is a separate cycle-shift "
           "alarm: growth and inflation moving oppositely for 3+ months historically "
           "precedes policy-rate or credit-cycle turns."),
        _trap("never trust the two dials alone",
              "The dials are the summary, not the evidence. Before acting on a chip, "
              "check: the agreement bars (is one side contested?), the divergence badge "
              "(is the relationship itself shifting?), and the signal table (is the move "
              "broad or one noisy input?). One lens is never enough — that discipline is "
              "the whole point of a multi-signal machine."),
        _live_box([f"{cname} right now: ",
                   chip_style(f"Growth · {g_chip}", _GROWTH_CHIP.get(g_chip, "#888")),
                   *([html.Span(f"({g_mom_state}) ",
                                style={"fontSize": "0.76rem", "color": "var(--muted-color)",
                                       "marginRight": "4px"})] if g_mom_state else []),
                   chip_style(f"Inflation · {i_chip}", _INFLAT_CHIP.get(i_chip, "#888")),
                   f" — growth gate ±{eff_gz:.2f}σ "
                   f"({'dynamic' if dyn_on else 'static'}, base ±{float(t['gz']):.2f}) "
                   f"on a {win_txt[0]} window; inflation gate ±{tol_pp:.2f}pp from "
                   "target, with today's gap "
                   + (f"{_gap:+.2f}pp" if _gap is not None else "unavailable")
                   + ". Chip agreement "
                   f"G {f'{g_agree:.0%}' if g_agree is not None else '—'} · "
                   f"I {f'{i_agree:.0%}' if i_agree is not None else '—'}."]),
        html.Div([_mlink("8", "Methodology §8 (classification & dynamic thresholds)")]),
    ]

    # ══ L4 — The Regime Map ═══════════════════════════════════════════════════
    l4 = [
        _p("The Regime Map plots the two readings as one dot: growth east–west, "
           "inflation north–south. Mind the units — they differ, as Lesson 3 explained. "
           "East–west is growth's Z-score against its own history. North–south is ",
           html.B("inflation's distance from the central bank's target, in percentage "
                  "points"), " — not an inflation Z-score. The map moved onto that axis "
           "on 2026-10-08, so that it cannot name a season the Inflation chip does not "
           "support."),
        _p("The four corners are Dalio's four seasons — but they are ",
           html.B("map geography, not the decision rule"), ". The season a month is "
           "actually labelled with is derived from the two chips, nothing else: "
           "Growth + Inflation is an Inflationary Boom, Growth + Disinflation an "
           "Expansion, and so on. Any month where either chip reads Transition has no "
           "season, and says so. The cross-shaped band in the middle is that Transition "
           "zone. The grey cloud is this country's whole history; the colored trail is "
           "the last 12 months."),
        dcc.Graph(figure=_fig_seasons(theme, eff_gz, tol_pp, g, _gap),
                  config={"displayModeBar": False}),
        _p("How to use it: the trail's SHAPE is the story. A trail marching east = "
           "growth recovering. A trail curling from the top-right corner toward the "
           "band = an inflationary boom cooling. Use the ← Prev / Next → controls to "
           "replay history month by month — with dynamic thresholds on, the band "
           "itself expands and contracts as you step, showing you what the classifier "
           "demanded in each era."),
        _live_box([f"{cname}'s dot sits at growth {_fmt(g)}σ, inflation "
                   + (f"{_gap:+.2f}pp from target" if _gap is not None
                      else "no target read available")
                   + f" — season: {season_now}."]),
        html.Div([_mlink("8", "Methodology §8 (what feeds the regime label)")]),
    ]

    # ══ L5 — Debt Stress vs Stage ═════════════════════════════════════════════
    ds_val = None
    try:
        ds_hist = load_debt_stress_history(country=country)
        if not ds_hist.empty and "stress_score" in ds_hist.columns:
            s = ds_hist["stress_score"].dropna()
            ds_val = float(s.iloc[-1]) if not s.empty else None
    except Exception:
        pass
    feats = []
    if stage_row is not None:
        for col, lbl, fmt in [("feat_debt_pct", "debt/GDP percentile", "{:.0%} of own history"),
                              ("feat_debt_traj", "debt/GDP trajectory", "{:+.1f} pp/yr"),
                              ("feat_dsr_trend", "debt-service trend", "{:+.2f} pp / 2y"),
                              ("feat_r_minus_g", "real rate − growth", "{:+.2f} pp"),
                              ("feat_ngdp_minus_yield", "nominal growth − yield", "{:+.2f} pp"),
                              ("feat_gov_interest_z", "gov interest Z", "{:+.2f}"),
                              ("feat_refi_gap", "refinancing gap", "{:+.2f} pp")]:
            v = stage_row.get(col)
            if v is not None and not pd.isna(v):
                feats.append(f"{lbl}: {fmt.format(float(v))}")
    priv_now = str(stage_row.get("stage_private")) if stage_row is not None and stage_row.get("stage_private") else None
    sov_now = str(stage_row.get("stage_sovereign")) if stage_row is not None and stage_row.get("stage_sovereign") else None
    l5 = [
        _p("Two different questions about the long cycle: ", html.B("Debt Stress"),
           " asks \"how much pressure?\" (a weighted composite of debt stocks and "
           "flows — a level). The ", html.B("Stage classifier"),
           " asks \"where in the 50–75 year arc?\" (Lesson 1's four stages — a position). "
           "A country can be low-stress but late-stage, or high-stress early — the "
           "pair matters more than either alone."),
        _p("The stage is a transparent vote across five observable features — no fitted "
           "model, every threshold in a config file: the debt/GDP percentile (vs the "
           "country's own history), its 3-year trajectory, the 2-year debt-service "
           "trend, r − g, and nominal-growth-minus-yield. Missing features renormalize "
           "honestly (some countries lack a free debt-service series, so they run on "
           "4 of 5). The label needs 2-of-3 quarters to flip — no flapping."),
        _p("Reading the pair: the earliest trouble signal is the ", html.B("debt-service "
           "ratio rising"), " while r − g crosses positive — that combination is the "
           "squeeze forming, and it appears BEFORE the stress composite peaks."),
        _p("The stage is actually two independent votes — ", html.B("private"),
           " (household + corporate debt) and ", html.B("sovereign"),
           " (government debt only) — with the headline being whichever reads worse. "
           "This matters because a deleveraged private sector can mask a stressed "
           "government: a separate ", html.B("SOVEREIGN SQUEEZE"),
           " flag fires independently of the headline whenever refinancing pressure "
           "or the government's own interest bill crosses its threshold — so you can "
           "see \"the current mechanism\" and \"the sovereign warning\" at the same time, "
           "even when they disagree."),
        _live_box([f"{cname}: stage ",
                   chip_style(stage_now or "—", STAGE_COLORS.get(stage_now or "", "#888")),
                   (f" · Debt Stress {_fmt(ds_val)}" if ds_val is not None
                    else " · no Debt Stress composite for this country (the Euro Area "
                         "aggregate is the one gap — it is not in the BIS "
                         "debt-service dataset and has no free primary-balance series)"),
                   (f" · private: {priv_now} · sovereign: {sov_now}"
                    if priv_now and sov_now and priv_now != sov_now else ""),
                   (". Driving features — " + " · ".join(feats)) if feats else "",
                   (" · ⚠ SOVEREIGN SQUEEZE flag is active" if
                    (stage_row is not None and bool(stage_row.get("sovereign_squeeze")))
                    else "")]),
        html.Div([_mlink("9", "Methodology §9 (formulas + stage conditions)")]),
    ]

    # ══ L6 — Productivity & order ═════════════════════════════════════════════
    l6 = [
        _p("Two slow gauges frame everything the fast tools say."),
        _p(html.B("Productivity trend vs cycle. "), "The Productivity dial is the trend "
           "force — output per hour, TFP, R&D intensity. Compare it against the Growth "
           "dial: \"cyclically strong but trend-decelerating\" is the classic late-era "
           "read (borrowed strength), while \"cyclically weak but trend-rising\" is the "
           "setup buyers of the next decade want. The productivity page overlays both "
           "lines for exactly this comparison."),
        _p(html.B("Order — the big-cycle position. "), "Internal order: the Gini index — "
           "widening wealth gaps precede populism and policy lurches (annual data with "
           "long lags; read it in decades, not quarters). External order: the country's "
           "share of global FX reserves — Dalio's \"last privilege an empire loses\". "
           "The USD share has drifted from 71% (1999) to ~57% today: slow, steady, and "
           "the single most important background fact for a dollar-based investor."),
        _live_box([f"{cname}: productivity trend Z {_fmt(prod)}"
                   + (f" · Gini {gini:.1f}" if gini is not None else "")
                   + (f" · reserve-currency share {rcs:.1f}%" if rcs is not None else "")
                   + ". (Order signals are structural — they feed no fast composite by design.)"]),
        html.Div([_mlink("7", "Methodology §7 · big-cycle order in the revision log")]),
    ]

    # ══ L7 — Diversification ══════════════════════════════════════════════════
    l7 = [
        _p("Dalio's core portfolio idea is uncorrelated return streams — and the "
           "prerequisite is uncorrelated ", html.I("cycles"), ". The Relative Cycles "
           "page — which is also the page the site now opens on — answers this in two "
           "parts: all fourteen countries' three clocks side by side, and correlation "
           "matrices of their growth and inflation cycles (every country normalized on "
           "the same canonical window, so the matrix measures co-movement, not baseline "
           "differences)."),
        _p("Reading the matrix: orange (+1) means two economies are the same cycle in "
           "disguise — owning both is one bet twice. Blue (negative) is real "
           "diversification. Watch the last-10-years matrix more than the full "
           "history — correlations drift, and the recent window is the "
           "forward-looking read."),
        _p("Today's honest answer, in shape rather than in numbers (the numbers move, "
           "and the page shows them live): the developed-market growth cycles are "
           "strongly positively correlated with each other, inflation cycles are even "
           "more so — the 2021–23 wave hit almost everywhere at once — and the single "
           "standout exception across the mapped set is ", html.B("Japan's inflation "
           "cycle"), ", which has run close to uncorrelated with the US for a decade. "
           "That is one diversifier out of fourteen economies, which is itself the "
           "lesson."),
        _trap("read the matrix, don't quote this page",
              "Correlations are recomputed from live data on every page load and they "
              "drift. An earlier version of this lesson hardcoded the figures, and they "
              "went stale. Treat the numbers on the Relative Cycles page as the answer "
              "and this lesson as instructions for reading it."),
        _live_box(["Open Relative Cycles and find the bluest cell in the last-10y "
                   "matrices — that pair is your best cycle-diversification candidate "
                   "among the mapped countries right now."]),
    ]

    # ══ L8 — The reading routine ══════════════════════════════════════════════
    l8 = [
        _p("The tools only compound if you read them on a rhythm. A suggested practice:"),
        html.Ul([
            html.Li([html.B("Daily, 30 seconds — Command Center only. "),
                     "Chips changed? DIVERGENCE badge lit? Stage changed? Skim the "
                     "what-changed feed for any |ΔZ| > 0.5. If nothing moved, you're done."],
                    style=_P),
            html.Li([html.B("Weekly, 10 minutes. "), "Regime Map: is the trail bending? "
                     "Check chip agreement — a decaying agreement number often precedes "
                     "the chip itself flipping. Glance at Relative Cycles for correlation "
                     "drift."], style=_P),
            html.Li([html.B("Monthly, 30 minutes. "), "Debt Stress components (which "
                     "component moved?), the productivity-vs-cycle overlay, and the "
                     "order gauges. These move slowly — monthly is enough."], style=_P),
        ]),
        _p(html.B("When a chip flips: "), "don't act on day one. Check (1) agreement — is "
           "the move broad-based?, (2) the signal table — which inputs drove it, and are "
           "they revision-prone?, (3) the map — did the dot cross decisively or is it "
           "hugging the line? The backtest's lesson: with honest point-in-time data the "
           "chips almost never point the wrong DIRECTION. Both chips are steadier than "
           "they were — growth since it went to the level alone (2026-10-06), inflation "
           "since it was anchored to target (2026-10-08, which took its typical episode "
           "from 1.3 months to 9.8). A flip on either chip now means a level moved, "
           "which is a bigger event than it used to be. Transition is a posture (reduce "
           "conviction), not a signal."),
        _p(html.B("The boundary: "), "this is a diagnostic machine. It tells you what "
           "season it is and where the long cycle stands — it deliberately contains no "
           "position sizing, no asset selection, no risk parity. Keep the diagnosis and "
           "the allocation as separate disciplines, the way the machine keeps its "
           "layers separate. Lesson 11 is about where that boundary actually falls, and "
           "it is the lesson to read before you lean on any of this."),
        html.Div([_mlink("15", "Methodology §15 (revision log — how this machine evolves)")]),
    ]

    # ══ L9 — Trusting the data ════════════════════════════════════════════════
    l9 = [
        _p("A diagnosis is only as good as the data under it, and the data is not evenly "
           "good across 14 countries. The US and Eurozone run on rich, fresh, native "
           "feeds; a few countries lean on a single annual proxy bridged in from the IMF. "
           "The machine is honest about this: every country carries an A–D "
           "\"Data Confidence\" grade so you know how hard to lean on each read."),
        _p(*[html.B("Where you see it: "),
            "a small letter chip after each country on the Global Overview, a header chip "
            "on the Command Center, and a per-force caveat on each dial "
            "(e.g. \"C · 5 signals · 4 stale, 2 proxy\"). It blends three things you can "
            "already see on the signal table — ",
            html.B("freshness"), " (is the data current or stale, and how stale?), ",
            html.B("directness"), " (native data vs a proxy or a constructed stand-in), and ",
            html.B("depth"), " (how many signals feed the read — one signal is never "
            "high-confidence, so thin baskets are capped at C or B)."]),
        _trap("Grade ≠ regime",
              "A low grade does NOT mean the reading is wrong or the economy is weak — it "
              "means trust it less and confirm before acting. It is purely diagnostic: it "
              "never feeds a composite, the chips, the stage, or the Country Health Index. "
              "A country can be a confident A with an ugly regime, or a shaky D with a "
              "pretty one."),
        _p(*[html.B("Why it changes: "),
            "grades rise when a stale proxy is replaced by a live national feed — that is "
            "exactly what the recent UK / Japan / Brazil / Indonesia data upgrades did. "
            "If a country's grade looks low, the fix is better data, not a different "
            "formula."]),
        _live_box([f"Look at the Data chip for {cname} on the Global Overview, then open "
                   "its Command Center and read the per-force caveats — that tells you "
                   "which of its dials to trust and which to treat as provisional."]),
        html.Div([_mlink("16", "Methodology §16 (Data Confidence Score — the exact formula)")]),
    ]

    # ══ L10 — The Fed Monitor ═════════════════════════════════════════════════
    l10 = [
        _p("The short-term chips tell you what season it is; the Fed Monitor (US-only, the "
           "🏛 nav item) tells you what the central bank is doing about it — and, at the "
           "far end, whether it is quietly financing the government. It came out of a "
           "Digital Ray consult on what to watch across the whole rate-and-printing arc."),
        _p("Seven stacked sections, each chart annotated with Ray's named threshold. "
           "Sections ① and ⑦ arrived on 2026-10-06, when the standalone Yield Curve and "
           "Central Bank Monitor pages were folded in here — if you have a bookmark to "
           "either, it still works and lands on this page:"),
        html.Ul([
            html.Li([html.B("Yield curve. "), "The whole term structure as it stands "
                     "today, plus the 10y−2y slice through time."], style=_P),
            html.Li([html.B("Short-term cycle. "), "Fed funds against the 2-year "
                     "Treasury, the real policy rate (above 0 = tight, below 0 = easy), "
                     "and the levers that steer the 5–8 year business cycle."], style=_P),
            html.Li([html.B("Rates vs inflation. "), "Is policy ahead of or behind "
                     "inflation? The 5y5y forward expectation against the 2% line is the "
                     "clean read."], style=_P),
            html.Li([html.B("Balance sheet & liquidity. "), "Fed assets YoY (QE vs QT), "
                     "bank reserves, and the ON RRP draining toward zero as QT bites."],
                    style=_P),
            html.Li([html.B("Turning points. "), "The curve un-inverting, the real rate "
                     "crossing zero, reserves nearing the ~7%-of-GDP scarcity zone, the "
                     "term premium."], style=_P),
            html.Li([html.B("Late-cycle monetization. "), "The \"How Countries Go Broke\" "
                     "panel — the Fed's share of the debt and of net new issuance, its "
                     "remittances going negative (the Fed running losses), and federal "
                     "interest as a share of revenue crossing into the danger zone."],
                    style=_P),
            html.Li([html.B("Central bank balance sheets. "), "The one section on this "
                     "page that follows the country selector — US, Euro Area and Japan, "
                     "the three central banks with a live free data source. The Bank of "
                     "England has none: every FRED series for its balance sheet is "
                     "discontinued or years stale, which is a real gap, not an "
                     "oversight."], style=_P),
        ]),
        _p(*[html.B("The big idea — MP1 → MP2 → MP3. "),
            "Ray's progression: normal interest-rate policy (MP1), then QE/printing when "
            "rates hit zero (MP2), then outright monetization of government deficits "
            "(MP3). The dangerous tell is not QE itself but QE aimed at funding the "
            "Treasury and capping yields. Section ⑥ is where you'd see that turn "
            "coming."]),
        _trap("An approximation, verified by hand",
              "The Fed Monitor's design came from digitalray.ai, an AI approximation of "
              "Dalio's framework — not from Ray Dalio. Per our house rule we verified every "
              "FRED series ID against the source before wiring it in, which caught four "
              "wrong IDs in the AI's output. Treat the thresholds as informed heuristics, "
              "not laws."),
        _live_box(["Open the Fed Monitor and read the four header chips top-to-bottom: "
                   "money tight/easy, Fed behind/ahead of inflation, the Fed's debt share, "
                   "and the MP phase. That is the one-glance state of US monetary policy."]),
        html.Div([_mlink("17", "Methodology §17 (Fed Monitor — signals and thresholds)")]),
    ]

    # ══ L11 — The limits ══════════════════════════════════════════════════════
    # The most important lesson on the page, and the one that was missing
    # entirely until 2026-12-10. Everything above teaches a reader to read the
    # chips; nothing told them what the chips have NOT been shown to do. On a
    # public site that omission is the one that can actually cost somebody
    # money. Sources: indicators/panel.py (the pooling arithmetic),
    # docs/Guidance/regime_state_vs_environment_2026-10-08.md (state vs
    # environment), docs/consumer_contract.md (composites vs composites_pit).
    l11 = [
        _p("This is the lesson to read before you lean on anything above it. The "
           "machine's own honest account of its limits — not a disclaimer, a finding."),
        _p(html.B("1 · It diagnoses. It has not been shown to predict asset returns. "),
           "The obvious next question about a regime chip is \"so what do bonds do when "
           "it flips?\". That was tested properly in October 2026, and the answer is "
           "that ", html.B("no relationship between the regime chips and subsequent "
           "bond returns can be demonstrated at conventional statistical significance "
           "on this data"), ". Not \"it is weak\" — it cannot be demonstrated. The "
           "effect sizes come out correctly signed and stable, which is encouraging; the "
           "evidence to call them real is not there."),
        _p("Three attempts, because the first two looked better than they were. "
           "Testing one country on overlapping forward windows produced a significant "
           "result, and it was an artifact of the overlap — the same months counted "
           "many times over. Sampling independent episodes killed it: the US inflation "
           "chip has fired in essentially one macro episode in 43 years, and one "
           "episode is one observation. Pooling eleven countries looked significant "
           "again (t-statistics of −2.8 and −4.1, comfortably past the usual bar of 2) "
           "until the co-movement was accounted for: national bond markets move "
           "together at an average pairwise correlation of +0.42, so ",
           html.B("eleven countries are worth about 2.1 independent ones"),
           " and 4,191 country-months are worth roughly 800. Corrected, the "
           "t-statistics fall to −1.24 and −1.80. Neither clears the bar."),
        _trap("a big sample of correlated things is a small sample",
              "This is the single most useful statistical idea on the page. Macro data "
              "tempts you into thinking you have thousands of observations because you "
              "have thousands of rows. You do not: if eleven economies rise and fall "
              "together, you have roughly two economies measured eleven times. Anyone "
              "quoting a t-statistic off five thousand country-months is overstating "
              "their evidence by about the square root of five. We did it ourselves and "
              "had to take it back."),
        _p("So what is the chip for? What Ray said it was for: ", html.B("diagnosis"),
           " — knowing where in the machine you are. That is a genuinely useful thing "
           "to know, and it is a different claim from \"this predicts next quarter's "
           "bond return\". The dashboard makes the first claim and declines the second."),
        _p(html.B("2 · A state is not an environment. "), "Two words that look like "
           "synonyms and are not, and one of them is on this site twice. This "
           "dashboard's chip reports a ", html.B("state"), ": a level — where is the "
           "economy now, compared with where it should be. A level legitimately has a "
           "middle, which is why Transition exists and is the most common reading. "
           "The All-Weather four-box framework — which you will meet on the ",
           dcc.Link("Assets by Environment", href="/asset-environments",
                    style={"color": _AMBER, "textDecoration": "none"}),
           " page — reports an ", html.B("environment"), ": a deviation, whether growth "
           "and inflation came in above or below what markets had already priced. A "
           "deviation structurally cannot have a middle: the sign of a continuous "
           "number is positive or negative, so the four boxes cover 100% of months and "
           "no Transition can ever appear."),
        _trap("never use one of those two for the other's job",
              "The corner names overlap — \"Stagflation\" is both a Regime Map corner "
              "and an All-Weather box — and that overlap cost a full working session "
              "once. The rule: the chip tells you where the economy is; the box tells "
              "you what tends to do well when something surprises. Do not read the box "
              "as \"what regime are we in\", and do not feed the chip into anything "
              "that wants a surprise. Prices already embed the expected level — a bond "
              "does not care that inflation is 3%, it cares that inflation came in "
              "above the 3% that was already discounted."),
        _p(html.B("3 · Two of the fourteen inflation reads are a leading indicator, not "
           "a measurement. "), "Covered in Lesson 3: only the US, Euro Area, UK and "
           "South Korea have a sticky (core or wage) component in their inflation "
           "basket. The other ten run on headline or annual CPI, which is a flexible "
           "price and turns earlier. Their composite leads the trend rather than "
           "measuring it, and the Command Center says so on the chip itself."),
        _p(html.B("4 · History gets rewritten, on purpose — and there is a second "
           "series for when that is a problem. "), "When a threshold or a formula "
           "changes, the whole history is recomputed under the new rule, so that every "
           "month on a chart is comparable with every other month. That is correct for "
           "reading the machine and it is deliberate. It is wrong for fitting a model "
           "across time, because a past month's value is not stable, and because a "
           "full-history Z-score scores 2010 against data from 2026 — which 2010 did "
           "not have. For that there is a second, point-in-time series in which each "
           "month is scored only against what was known before it. Methodology §19 says "
           "which to use when."),
        _p(html.B("5 · Nothing here is vintage-corrected except the US backtest. "),
           "Point-in-time ", html.I("revisions"), " — what the number looked like before "
           "the statistical agency revised it — are only available for FRED series, "
           "which in practice means the US. Every other country is read on "
           "latest-revised data. A backtest on revised data flatters itself."),
        html.Div([_mlink("19", "Methodology §19 (limits of this methodology)")]),
    ]

    # ══ L12 — The rest of the site ════════════════════════════════════════════
    l12 = [
        _p("The lessons above cover the regime engine and the long-cycle tools. These "
           "are the other pages, in the order you are likely to want them."),
        html.Ul([
            html.Li([html.B("Relative Cycles "), "(", html.Code("/relative"),
                     ") — the page the site opens on, and Lesson 7's subject: all "
                     "fourteen countries' three clocks side by side."], style=_P),
            html.Li([html.B("Debt Cycle Monitor "), "(", html.Code("/case-study"),
                     ") — the long-term debt cycle read against the historical episodes "
                     "Dalio documents, including a \"pushing on a string\" flag that "
                     "fires when the central bank is easing and private credit is not "
                     "following. It was called the Case Study Monitor until "
                     "2026-10-06."], style=_P),
            html.Li([html.B("Regime Validator "), "(", html.Code("/validator-audit"),
                     ") — the outside check. It compares our Growth and Inflation chips "
                     "against benchmarks we deliberately do NOT use as inputs (the "
                     "Chicago Fed's activity index, trimmed-mean CPI and PCE) plus the "
                     "Philadelphia Fed's survey of professional forecasters. Keeping "
                     "those out of the baskets is what makes the comparison worth "
                     "anything. Called Validator Audit until 2026-10-06."], style=_P),
            html.Li([html.B("Valuations & Bubbles "), "(", html.Code("/bubble-gauge"),
                     ") — three of Dalio's six late-stage-bubble dimensions, each as its "
                     "own independent Z-score: valuation (the Buffett indicator), "
                     "leverage (margin debt as a share of GDP) and positioning "
                     "(leveraged funds' net S&P futures). Deliberately ",
                     html.B("not"), " combined into one bubble score — the other three "
                     "dimensions have no free data source, and a composite missing half "
                     "its inputs would look more authoritative than it is. Read "
                     "positioning as a two-tailed gauge: crowded short is as notable as "
                     "crowded long."], style=_P),
            html.Li([html.B("AI Capex Cycle "), "(", html.Code("/ai-capex-cycle"),
                     ") — ", html.B("Phase 1 of a planned 4"), ". What exists today is "
                     "the trigger layer: a set of Tier-1 conditions that would mark the "
                     "AI investment cycle turning, plus a concentration adjustment. "
                     "There is no stage classifier and no cycle position — if you are "
                     "looking for \"what stage is the AI capex cycle in\", that has not "
                     "been built, and the page does not pretend otherwise."], style=_P),
            html.Li([html.B("Market Expectations "), "(",
                     html.Code("/market-expectations"), ") — what the market has already "
                     "priced, which is the right baseline for judging whether a reading "
                     "is news. See Lesson 11 §2 for why that distinction matters."],
                    style=_P),
            html.Li([html.B("Workbench "), "(", html.Code("/workbench"),
                     ") — search any of the plottable series, overlay them, transform "
                     "them, save the view. This is where you go when a lesson makes you "
                     "want to look at one number properly."], style=_P),
            html.Li([html.B("Signals "), "(", html.Code("/signals"),
                     ") — the evidence under the dials: every basket, every weight, "
                     "every input's own chart. Lesson 3's trap says never trust the "
                     "dials alone; this is where you go instead."], style=_P),
        ]),
        _live_box(["If you only bookmark two: Command Center for the daily read, "
                   "Regime Validator when you want to know whether to believe it."]),
    ]

    lessons = [
        ("0 · The machine in one picture", l0),
        ("1 · The big wave — the long-term debt cycle in 60 seconds", l1),
        ("2 · The two dials — Z-scores and momentum", l2),
        ("3 · Chips, thresholds, and windows — the decision rule", l3),
        ("4 · The Regime Map — reading the seasons", l4),
        ("5 · Debt Stress vs Stage — pressure and position", l5),
        ("6 · Productivity and Order — the slow gauges", l6),
        ("7 · Diversification — the Relative Cycles page", l7),
        ("8 · The reading routine — putting it into practice", l8),
        ("9 · Trusting the data — the Data Confidence badge", l9),
        ("10 · The Fed Monitor — watching the central bank", l10),
        ("11 · What this machine does not tell you — read this one", l11),
        ("12 · The rest of the site — a map of the other pages", l12),
    ]
    return html.Div([
        html.Div([
            html.Span("User Guide — operating the Dalio machine",
                      style={"fontSize": "1.15rem", "fontWeight": "700",
                             "color": "var(--font-color)"}),
            html.Div([
                f"A training course on the Ray-reviewed tools. Live values are for "
                f"{cname} and update with the country selector and sidebar windows. "
                f"Work the lessons in order the first time; afterwards it's a reference. "
                "Lesson 11 is the one to read before acting on any of it.",
            ], style={**_MUTED, "marginTop": "4px"}),
            html.Div([
                html.B("If you learned this dashboard before October 2026, two rules "
                       "changed. "),
                "The Growth chip is now set by the level alone — momentum no longer "
                "gates it (2026-10-06). The Inflation chip is now gated on distance "
                "from the central bank's target, not on a Z-score against its own "
                "history, and its momentum gate was retired too (2026-10-08). "
                "Lesson 3 has the current rules; ",
                dcc.Link("Methodology §15", href="/methodology",
                         style={"color": _AMBER, "textDecoration": "none"}),
                " has the dated record of every such change.",
            ], style={"fontSize": "0.78rem", "color": "var(--font-color)",
                      "lineHeight": "1.6", "marginTop": "8px", "maxWidth": "900px",
                      "border": f"1px solid {_AMBER}", "borderLeft": f"4px solid {_AMBER}",
                      "borderRadius": "6px", "padding": "8px 12px",
                      "background": "rgba(232,163,23,0.06)"}),
        ], style={"borderBottom": "1px solid var(--border-color)",
                  "paddingBottom": "10px", "marginBottom": "8px"}),
        dbc.Accordion(
            [dbc.AccordionItem(body, title=title) for title, body in lessons],
            start_collapsed=False, always_open=True, active_item="item-0",
        ),
    ])
