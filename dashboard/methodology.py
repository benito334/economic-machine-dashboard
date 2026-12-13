"""Methodology page for the Dash dashboard.

Prose-level explanation of every calculation step. Each accordion section
embeds the relevant formula cards and exposes a copy button so the user can
grab the full section — prose + LaTeX — in one click.
"""
from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import dcc, html

from indicators.composites import build_formula_catalog
from indicators.longterm_stress import build_debt_stress_formula_catalog
from dashboard.global_overview import CYCLE_HEALTH_DEFAULT_CONFIG, _cycle_config_clipboard_text


# ── Visual helpers ─────────────────────────────────────────────────────────────

def _p(text: str, **style) -> html.P:
    return html.P(text, style={"fontSize": "0.85rem", "lineHeight": "1.6",
                                "color": "var(--font-color)", **style})


def _sub(title: str, *children) -> html.Div:
    return html.Div([
        html.H4(title, style={
            "fontSize": "0.92rem", "fontWeight": "700",
            "color": "var(--muted-color)", "marginTop": "14px", "marginBottom": "6px",
        }),
        *children,
    ])


def _note(text: str) -> html.Div:
    return html.Div(text, style={
        "fontSize": "0.78rem", "color": "var(--muted-color)",
        "borderLeft": "3px solid var(--border-color)",
        "paddingLeft": "10px", "marginBottom": "8px",
    })


def _table(headers: list[str], rows: list[list[str]]) -> html.Table:
    th_sty = {
        "textAlign": "left", "padding": "5px 12px",
        "fontSize": "0.72rem", "textTransform": "uppercase",
        "letterSpacing": "0.06em", "color": "var(--muted-color)",
        "borderBottom": "1px solid var(--border-color)",
        "whiteSpace": "nowrap",
    }
    td_sty = {
        "padding": "5px 12px", "fontSize": "0.82rem",
        "borderBottom": "1px solid var(--border-color)",
        "color": "var(--font-color)", "verticalAlign": "top",
    }
    return html.Table([
        html.Thead(html.Tr([html.Th(h, style=th_sty) for h in headers])),
        html.Tbody([
            html.Tr([html.Td(c, style=td_sty) for c in row])
            for row in rows
        ]),
    ], style={
        "width": "100%", "borderCollapse": "collapse",
        "backgroundColor": "var(--card-bg)",
        "border": "1px solid var(--border-color)",
        "borderRadius": "4px", "marginBottom": "12px",
    })


def _inline_formula(spec: dict) -> html.Div:
    """Compact formula block embedded inside a methodology section."""
    params = spec.get("parameters", [])
    return html.Div([
        html.Div([
            html.Span(str(spec["group"]).upper(), style={
                "fontSize": "0.60rem", "letterSpacing": "0.1em",
                "fontWeight": "700", "color": "var(--muted-color)",
            }),
            html.Span(f"  {spec['title']}", style={
                "fontSize": "0.82rem", "fontWeight": "600",
                "color": "var(--font-color)",
            }),
        ], style={"marginBottom": "2px"}),
        dcc.Markdown(
            f"$${spec['equation']}$$", mathjax=True,
            style={"fontSize": "0.98rem", "overflowX": "auto", "padding": "4px 0 2px 0"},
        ),
        html.P(str(spec["description"]), style={
            "fontSize": "0.78rem", "color": "var(--muted-color)",
            "marginBottom": "4px", "lineHeight": "1.5",
        }),
        html.Ul(
            [html.Li(str(p), style={"fontSize": "0.74rem"}) for p in params],
            style={"color": "var(--muted-color)", "paddingLeft": "18px",
                   "marginBottom": "4px"},
        ) if params else None,
        html.Code(str(spec["source"]), style={
            "fontSize": "0.62rem", "color": "var(--muted-color)",
            "overflowWrap": "anywhere",
        }),
    ], style={
        "borderLeft": "2px solid var(--border-color)",
        "paddingLeft": "12px", "marginTop": "10px", "marginBottom": "10px",
    })


def _copy_btn(text: str) -> html.Div:
    """Clipboard button pinned to the top-right of a section body."""
    return html.Div(
        dcc.Clipboard(
            content=text,
            title="Copy section",
            style={
                "cursor": "pointer", "color": "var(--muted-color)",
                "fontSize": "0.72rem", "opacity": "0.5",
                "transition": "opacity 0.15s",
                "background": "none", "border": "none", "padding": "0",
            },
            className="formula-copy-btn",
        ),
        style={"display": "flex", "justifyContent": "flex-end",
               "marginBottom": "4px"},
    )


# ── Clipboard text builders ────────────────────────────────────────────────────

def _fmt_formula(spec: dict) -> str:
    lines = [
        f"  [{spec['group'].upper()}] {spec['title']}",
        f"  $${spec['equation']}$$",
        f"  {spec['description']}",
    ]
    for p in spec.get("parameters", []):
        lines.append(f"    • {p}")
    lines.append(f"  Source: {spec['source']}")
    return "\n".join(lines)


def _fmt_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["  " + " | ".join(headers)]
    lines.append("  " + "-+-".join("-" * len(h) for h in headers))
    for row in rows:
        lines.append("  " + " | ".join(str(c) for c in row))
    return "\n".join(lines)


def _section_text(title: str, paras: list[str],
                  tables: list[tuple[list[str], list[list[str]]]] | None = None,
                  formulas: list[dict] | None = None,
                  notes: list[str] | None = None) -> str:
    parts = [f"{'═' * 60}", f"  {title}", f"{'═' * 60}", ""]
    for p in paras:
        parts.append(p)
        parts.append("")
    if tables:
        for hdrs, rows in tables:
            parts.append(_fmt_table(hdrs, rows))
            parts.append("")
    if notes:
        for n in notes:
            parts.append(f"  ⚠ {n}")
            parts.append("")
    if formulas:
        parts.append("FORMULAS")
        parts.append("─" * 40)
        for spec in formulas:
            parts.append(_fmt_formula(spec))
            parts.append("")
    return "\n".join(parts).rstrip()


# ── Regime input-flow diagram (theme-adaptive, built from styled boxes) ───────

_FLOW_BLUE = "#4C9BE8"
_FLOW_AMBER = "#E8A317"


def _flow_box(label: str, sublabel: str | None = None, accent: str | None = None,
              dashed: bool = False, strong: bool = False):
    border_style = "dashed" if dashed else "solid"
    border_col = accent or "var(--muted-color)"
    style = {
        "border": f"{'2px' if strong else '1px'} {border_style} {border_col}",
        "borderRadius": "8px",
        "padding": "8px 12px",
        "background": (f"{accent}26" if (accent and not dashed) else "transparent"),
        "color": "var(--font-color)",
        "fontSize": "0.8rem",
        "textAlign": "center",
        "minWidth": "118px",
        "lineHeight": "1.35",
    }
    children = [html.Div(label, style={"fontWeight": "600" if strong else "500"})]
    if sublabel:
        children.append(html.Div(sublabel, style={
            "fontSize": "0.68rem", "color": "var(--muted-color)", "marginTop": "1px"}))
    return html.Div(children, style=style)


def _flow_arrow(label: str | None = None, dashed: bool = False):
    arrow = html.Span("→", style={
        "fontSize": "1.2rem", "color": "var(--muted-color)",
        "opacity": "0.6" if dashed else "1"})
    if not label:
        return html.Div(arrow, style={"padding": "0 6px", "alignSelf": "center"})
    return html.Div([
        arrow,
        html.Div(label, style={"fontSize": "0.62rem", "color": "var(--muted-color)"}),
    ], style={"padding": "0 6px", "textAlign": "center", "alignSelf": "center"})


def _regime_input_flow() -> html.Div:
    _row = {"display": "flex", "flexWrap": "wrap", "alignItems": "center", "gap": "6px"}
    return html.Div([
        html.Div([
            html.Div([
                _flow_box("Growth score", "+ momentum", _FLOW_BLUE),
                _flow_box("Inflation score", "+ momentum", _FLOW_BLUE),
            ], style={"display": "flex", "flexDirection": "column", "gap": "6px"}),
            _flow_arrow("classified"),
            _flow_box("Regime category", "growth + inflation chips", _FLOW_BLUE, strong=True),
        ], style=_row),
        html.Div([
            _flow_box(
                "Dynamic mode only  —  bends the ± thresholds",
                "credit tightness · composite noise · country volatility",
                _FLOW_AMBER),
            _flow_arrow("adjusts the cutoffs", dashed=True),
            html.Span("(never enters the score)", style={
                "fontSize": "0.68rem", "color": "var(--muted-color)",
                "fontStyle": "italic", "alignSelf": "center"}),
        ], style={**_row, "marginTop": "12px"}),
        html.Div("Computed and shown, but not part of the regime label:", style={
            "fontSize": "0.72rem", "color": "var(--muted-color)", "margin": "14px 0 6px"}),
        html.Div([
            _flow_box("Rate score", dashed=True),
            _flow_box("Market volatility", dashed=True),
            _flow_box("Debt stress", dashed=True),
            _flow_box("Cycle Health Index", dashed=True),
        ], style=_row),
        html.Div([
            html.Span("■ ", style={"color": _FLOW_BLUE}),
            html.Span("feeds the label   ", style={"fontSize": "0.68rem", "color": "var(--muted-color)"}),
            html.Span("■ ", style={"color": _FLOW_AMBER}),
            html.Span("bends thresholds (dynamic only)   ", style={"fontSize": "0.68rem", "color": "var(--muted-color)"}),
            html.Span("▢ ", style={"color": "var(--muted-color)"}),
            html.Span("shown, not in label", style={"fontSize": "0.68rem", "color": "var(--muted-color)"}),
        ], style={"marginTop": "12px"}),
    ], style={
        "border": "1px solid var(--border-color)", "borderRadius": "10px",
        "padding": "16px", "margin": "8px 0 4px", "background": "var(--card-bg)",
    })


# ── Page layout ───────────────────────────────────────────────────────────────

def get_layout() -> html.Div:
    all_specs = {s["title"]: s for s in
                 build_formula_catalog() + build_debt_stress_formula_catalog()}

    def F(title: str) -> dict:
        return all_specs[title]

    return html.Div([

        html.Div([
            html.H2("Methodology", style={"fontSize": "1.4rem", "marginBottom": "4px"}),
            html.P(
                "How every number on this dashboard is produced — from raw API response "
                "to the two regime chips.  Each section includes the relevant equations "
                "with live parameter values and a copy button to grab everything at once.  "
                "Section 8 is the classification rule and Section 15 dates every change to "
                "it; Section 19 is what this methodology has NOT been shown to do, and is "
                "the section to read before acting on any of the rest.",
                style={"color": "var(--muted-color)", "fontSize": "0.83rem"},
            ),
        ], className="pt-3 pb-1"),

        dbc.Accordion([

            # 1 ── Overview ────────────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "1 · Overview & Concepts",
                    [
                        "This tool is a diagnostic, cross-country macro-regime dashboard in the "
                        "Ray Dalio 'Economic Machine' tradition. It ingests macroeconomic data "
                        "from free/open APIs, normalises each series into a standardised signal, "
                        "classifies each economy on two independent chips (Growth and Inflation), and presents a "
                        "multi-panel diagnostic terminal.",
                        "THE FOUR MACRO SEASONS (Expansion, Inflationary Boom, Stagflation, "
                        "Disinflationary Slowdown) are map geography, not the decision rule. They "
                        "have not classified anything since 2026-07-06: a month's season is now "
                        "derived from the two chips, and a month where either chip reads "
                        "Transition has no season (§8).",

                        "It is a diagnostic tool, not an allocator. No portfolio construction, "
                        "risk-parity weights, or trade recommendations are produced here. Those "
                        "belong to the separate Allocation Layer project.",

                        "WHAT IT HAS NOT BEEN SHOWN TO DO: no relationship between the regime "
                        "chips and subsequent asset returns can be demonstrated at conventional "
                        "significance on this data, even pooled across 11 countries. The chips "
                        "are a diagnosis. See Section 19 for the measurements behind that "
                        "statement, and for the state-vs-environment distinction it rests on.",
                    ],
                    tables=[(
                        ["Concept", "Definition"],
                        [
                            ["Force",          "A family of signals read as one composite. Six are computed: Growth, Inflation, Interest Rate, Credit, Volatility, Productivity Trend. A seventh family, Order (big-cycle structural measures), is published per signal and feeds no composite by design"],
                            ["Signal",         "A single normalised, time-stamped indicator observation for a given country and force"],
                            ["Composite",      "Weighted mean Z-score across the signals that belong to Growth or Inflation"],
                            ["Growth Regime",  "Growth / Transition / Retraction — classified by the composite Z level against a configurable threshold (see §8); momentum annotates a Growth reading rather than gating it"],
                            ["Inflation Regime","Inflation / Transition / Disinflation — classified on the DISTANCE FROM THE CENTRAL BANK'S TARGET in percentage points (not a Z-score); momentum gates nothing (§8)"],
                            ["Vintage",        "A point-in-time API snapshot (available for FRED series only)"],
                        ]
                    )],
                )),
                _p(
                    "This tool is a diagnostic, cross-country macro-regime dashboard in the "
                    "Ray Dalio 'Economic Machine' tradition.  It ingests macroeconomic data "
                    "from free/open APIs, normalises each series into a standardised signal, "
                    "classifies each economy into two independent regime dimensions (Growth and "
                    "Inflation), and presents a multi-panel diagnostic terminal."
                ),
                _p(
                    "The four macro seasons (Expansion, Inflationary Boom, Stagflation, "
                    "Disinflationary Slowdown) are map geography, not the decision rule.  They "
                    "have not classified anything since 2026-07-06: a month's season is derived "
                    "from the two chips, and a month where either chip reads Transition has no "
                    "season at all.  See Section 8."
                ),
                _p(
                    "It is a diagnostic tool, not an allocator.  No portfolio construction, "
                    "risk-parity weights, or trade recommendations are produced here.  Those "
                    "belong to the separate Allocation Layer project."
                ),
                _note("What it has NOT been shown to do: no relationship between the regime "
                      "chips and subsequent asset returns can be demonstrated at conventional "
                      "statistical significance on this data \u2014 not even pooled across 11 "
                      "countries.  The chips are a diagnosis, which is what Ray said they were "
                      "for.  Section 19 carries the measurements, and the state-vs-environment "
                      "distinction that goes with them."),
                _table(
                    ["Concept", "Definition"],
                    [
                        ["Force",           "A family of signals read as one composite. Six are computed: Growth, Inflation, Interest Rate, Credit, Volatility, Productivity Trend. A seventh family, Order (big-cycle structural measures), is published per signal and feeds no composite by design"],
                        ["Signal",          "A single normalised, time-stamped indicator observation for a given country and force"],
                        ["Composite",       "Weighted mean Z-score across the signals that belong to Growth or Inflation"],
                        ["Growth Regime",   "Growth / Transition / Retraction — classified by the composite Z level against a configurable threshold (see §8); momentum annotates a Growth reading rather than gating it"],
                        ["Inflation Regime","Inflation / Transition / Disinflation — classified on the DISTANCE FROM THE CENTRAL BANK'S TARGET in percentage points (not a Z-score); momentum gates nothing (§8)"],
                        ["Vintage",         "A point-in-time API snapshot (available for FRED series only)"],
                    ]
                ),
            ], title="1 · Overview & Concepts"),

            # 2 ── Data Sources ─────────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "2 · Data Sources & Ingestion",
                    [
                        "Data is fetched from open/free APIs on first use and cached locally. "
                        "Subsequent runs read from the cache; live network calls only occur when "
                        "the pipeline is re-run with --latest.",
                        "Idempotency: every ingestion pass upserts on (id, as_of). Re-running "
                        "the pipeline never duplicates rows.",
                        "Raw cache: API responses are cached to Parquet files under raw_cache/ "
                        "on first successful pull. Development always runs against the cache.",
                        "Vintage availability: point-in-time vintages are available for FRED "
                        "series only. All other providers return the latest-revised value "
                        "(vintage_available=false). Back-testing on non-FRED series uses revised "
                        "data and may overstate predictive accuracy.",
                    ],
                    tables=[(
                        ["Provider", "Scope", "Auth"],
                        [
                            ["FRED (St. Louis Fed)",  "US macro — GDP, PCE, payrolls, rates, spreads, TIPS breakevens", "FRED_API_KEY env var"],
                            ["World Bank API v2",     "Cross-country annual — trade, FDI, debt, demographics, R&D", "None"],
                            ["IMF DataMapper",        "Cross-country annual — fiscal balances, structural indicators", "None"],
                            ["Eurostat JSON stats API", "Euro area — industrial production, retail sales, unemployment, capacity, fiscal (monthly/quarterly)", "None"],
                            ["ECB SDW (SDMX-JSON 1.0)", "Euro area — Maastricht long-term interest rates (IRS flow)", "None"],
                            ["OECD SDMX REST",        "Cross-country — harmonised CPI, unemployment; some endpoints 404 in this env", "None"],
                        ]
                    )],
                )),
                _p("Data is fetched from open/free APIs on first use and cached locally. "
                   "Subsequent runs read from the cache; live network calls only occur when "
                   "the pipeline is re-run with --latest."),
                _table(
                    ["Provider", "Scope", "Auth"],
                    [
                        ["FRED (St. Louis Fed)",    "US macro — GDP, PCE, payrolls, rates, spreads, TIPS breakevens", "FRED_API_KEY env var"],
                        ["World Bank API v2",       "Cross-country annual — trade, FDI, debt, demographics, R&D", "None"],
                        ["IMF DataMapper",          "Cross-country annual — fiscal balances, structural indicators", "None"],
                        ["Eurostat JSON stats API", "Euro area — industrial production, retail sales, unemployment, "
                                                    "capacity utilisation, fiscal Q flows.  "
                                                    "Correct geo codes: EA21 (unemployment), EA20 (all others).",
                         "None"],
                        ["ECB SDW (SDMX-JSON 1.0)", "Euro area — Maastricht long-term interest rates.  "
                                                     "series_id format: FLOW/KEY (e.g. IRS/M.DE.L.L40.CI.0000.EUR.N.Z).  "
                                                     "BOP/current-account flows return HTTP 400 and are unresolvable from free APIs.",
                         "None"],
                        ["OECD SDMX REST",          "Partially available; some country/dataset endpoints return 404 in this env.", "None"],
                    ]
                ),
                _sub("Idempotency"),
                _p("Every ingestion pass upserts on (id, as_of).  Re-running the pipeline "
                   "never duplicates rows — it overwrites with the latest revised value."),
                _sub("Raw cache"),
                _p("API responses are cached to Parquet files under raw_cache/ on first "
                   "successful pull.  Development always runs against the cache.  This keeps "
                   "iteration fast and protects rate-limited endpoints."),
                _sub("Vintage availability"),
                _p("Point-in-time vintages (the value a series had on a specific past date, "
                   "before subsequent revisions) are available for FRED series only.  All other "
                   "providers return the latest-revised value, and vintage_available is set to "
                   "false.  Back-testing on non-FRED series therefore uses revised data and "
                   "may overstate predictive accuracy."),
            ], title="2 · Data Sources & Ingestion"),

            # 3 ── Signal Transformation ────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "3 · Signal Transformation",
                    [
                        "Raw API values are transformed before normalisation. The transformation "
                        "type is declared per signal in the binding config.",
                        "Pre-smoothing: crude oil (daily prices, highly volatile) receives a "
                        "7-day SMA before the monthly YoY transformation, configured via "
                        "pre_smooth_window in us_bindings.yaml.",
                        "Frequency: each signal retains its native frequency (D/W/M/Q/A). The "
                        "pipeline does not resample to a common frequency. Forward-fill within a "
                        "per-frequency carry cap bridges gaps in the composite engine.",
                    ],
                    tables=[(
                        ["Transformation", "Formula", "When used"],
                        [
                            ["yoy_pct",  "(x_t − x_{t−N}) / |x_{t−N}|  N = 1 year of native periods",
                             "Level series with trend (GDP, PCE, payrolls)."],
                            ["level",    "Pass-through (no change)",
                             "Already stationary: interest rates, spreads, PMI, capacity utilisation."],
                            ["spread",   "Pass-through (no change)",
                             "Already a difference: 10Y-2Y yield spread, TIPS breakeven."],
                            ["derived",  "Computed in pipeline from other signals",
                             "Ratios not available directly from a provider (e.g. debt/GDP)."],
                        ]
                    )],
                )),
                _p("Raw API values are transformed before normalisation.  The transformation "
                   "type is declared per signal in the binding config."),
                _table(
                    ["Transformation", "Formula", "When used"],
                    [
                        ["yoy_pct",  "( x_t − x_{t−N} ) / |x_{t−N}|  where N = 1 year of native periods",
                         "Level series with trend (GDP, PCE, payrolls).  YoY removes seasonal and level effects, making readings comparable across decades."],
                        ["level",    "Pass-through (no change)",
                         "Series already stationary: interest rates, spreads, diffusion indices (PMI), capacity utilisation."],
                        ["spread",   "Pass-through (no change)",
                         "Series already a difference: 10Y-2Y yield spread, TIPS breakeven (= nominal − real yield)."],
                        ["derived",  "Computed in pipeline from other signals",
                         "Ratios or combinations not available directly from a provider (e.g. debt/GDP ratios)."],
                    ]
                ),
                _sub("Pre-smoothing"),
                _p("Crude oil (daily prices, highly volatile) receives a 7-day SMA before "
                   "the monthly YoY transformation.  This is configured via pre_smooth_window "
                   "in us_bindings.yaml and applied in pipeline Pass 1."),
                _sub("Frequency"),
                _p("Each signal retains its native frequency (D/W/M/Q/A).  The pipeline does "
                   "not resample to a common frequency.  Forward-fill within a per-frequency "
                   "carry cap bridges gaps in the composite engine."),
            ], title="3 · Signal Transformation"),

            # 4 ── Force Z-Score ────────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "4 · Force Z-Score",
                    [
                        "The Force Z-score answers: 'how far is this indicator from its "
                        "historical norm?' A score of +2 means the indicator is two standard "
                        "deviations above its average — unusually high.",
                        "Full-history mode (default): Z = clip((x − μ) / σ, −4, 4) where μ and "
                        "σ are computed over the entire available history of each signal. This "
                        "provides the most stable baseline. The trade-off is that history from "
                        "the 1970s stagflation or the Great Moderation anchors what 'normal' "
                        "looks like.",
                        "Independent rolling windows — Growth and Inflation have separate sliders: "
                        "Growth: Full / 36m / 48m / 60m. "
                        "Inflation: Full / 60m / 90m / 120m. "
                        "Inflation uses longer windows because price levels are slower-moving "
                        "structural processes; a 60m growth window and a 90m inflation window "
                        "may be appropriate simultaneously. "
                        "Both sliders are persisted in localStorage and work on any page.",
                        "Rolling Z-scores are pre-computed at pipeline time for all window variants "
                        "and stored as zscore_36m...zscore_120m on the signals table. "
                        "The Force Component Inputs table (Regime History) and Signals page "
                        "per-signal Z-bars both reflect the active slider selection.",
                        "Outlier cap: Z-scores are clipped to ±4σ. COVID-era extremes in payrolls "
                        "and GDP would otherwise reach ±20+.",
                        "Low-history flag: signals with fewer than 15 observations are flagged "
                        "low_history=True and excluded from composites.",
                    ],
                    tables=[(
                        ["Force", "Available windows", "Pre-computed DB columns", "Rationale"],
                        [
                            ["Growth",    "Full / 36m / 48m / 60m",   "zscore_36m, zscore_48m, zscore_60m",          "3–5 year window captures a full business cycle"],
                            ["Inflation", "Full / 60m / 90m / 120m",  "zscore_60m, zscore_90m, zscore_120m",         "Longer lookback suits slower structural price trends"],
                        ]
                    )],
                    formulas=[F("Component Z-score")],
                )),
                _p("The Force Z-score answers: 'how far is this indicator from its historical "
                   "norm?'  A score of +2 means the indicator is two standard deviations above "
                   "its average — unusually high."),
                _sub("Full-history mode (default)"),
                _p("Z = clip( (x − μ) / σ , −4, 4 )  where μ and σ are computed over the "
                   "entire available history of each signal.  This provides the most stable "
                   "baseline and is the mode used by the stored composite snapshots.  "
                   "The trade-off is that history from the 1970s stagflation or the Great "
                   "Moderation anchors what 'normal' looks like, which can make the post-2021 "
                   "inflation regime appear less extreme than it was relative to recent decades."),
                _sub("Independent rolling windows"),
                _p("Growth and Inflation have separate lookback controls so they can be "
                   "calibrated independently.  The Growth slider (Full / 36m / 48m / 60m) "
                   "controls the X-axis of the scatter plot, the Growth Force Z chart, and the "
                   "Growth rows in the component table.  The Inflation slider (Full / 60m / 90m / "
                   "120m) controls the Y-axis and Inflation rows.  Both persist in localStorage "
                   "across page navigation."),
                _table(
                    ["Force", "Available windows", "Pre-computed DB columns", "Rationale"],
                    [
                        ["Growth",    "Full / 36m / 48m / 60m",
                         "zscore_36m, zscore_48m, zscore_60m (signals table); "
                         "growth_score_36m/48m/60m (composites table)",
                         "3–5 year window captures a full business cycle; "
                         "shorter = more regime-sensitive, longer = more stable"],
                        ["Inflation", "Full / 60m / 90m / 120m",
                         "zscore_60m, zscore_90m, zscore_120m (signals table); "
                         "inflation_score_60m/90m/120m (composites table)",
                         "Price levels are slower-moving structural processes; "
                         "longer windows prevent misreading cyclical dips as regime changes"],
                    ]
                ),
                _note("Per-signal Z-bars in the Force Component Inputs table (Regime History) "
                      "and the Signals page update live when the sliders change.  "
                      "Composite-level scores (scatter plot axes, force score strip) also update.  "
                      "Regime quadrant re-derives from the active rolling scores when either window is set."),
                _sub("Rolling Z formula"),
                _p("Z_rolling = clip( (x − μ_N) / σ_N , −4, 4 )  where μ_N and σ_N are the "
                   "mean and standard deviation over the most recent N months (with "
                   "min_periods = N/2 so values appear before the window fully fills).  "
                   "Pre-computed at pipeline time for all variants; no live recomputation on render."),
                _note("Guidance: 36–60m for Growth (monthly data); 60–120m for Inflation."),
                _sub("Outlier cap"),
                _p("Z-scores are clipped to ±4σ.  COVID-era extremes in payrolls and GDP "
                   "would otherwise reach ±20+, which would overwhelm the composite.  "
                   "Clipping at ±4 preserves the extreme direction signal without distorting "
                   "the scale.  This applies in both full-history and rolling modes."),
                _sub("Low-history flag"),
                _p("Signals with fewer than 15 observations are flagged low_history=True "
                   "and their Z-scores should be interpreted cautiously.  They are excluded "
                   "from composites at runtime."),
                _inline_formula(F("Component Z-score")),
            ], title="4 · Force Z-Score"),

            # 5 ── Momentum ─────────────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "5 · Momentum & Breadth",
                    [
                        "TWO DIFFERENT IDEAS, and they used to share a word. MOMENTUM is a rate "
                        "of change — how fast the force score is moving. BREADTH is a headcount "
                        "— what share of the force's signals are moving in its positive "
                        "direction. The breadth metrics were called `*_momentum` until "
                        "2026-10-07, which put the two under one name in the same UI; they are "
                        "now `*_breadth` in the model, the database and the labels. The "
                        "per-signal ‘Momentum’ column and the ‘Momentum Z (12mo)’ / ‘Δ MoM’ "
                        "readouts were deliberately left alone, because those genuinely are "
                        "momentum.",
                        "Δ MoM: month-on-month change in force composite score. Positive = force "
                        "is intensifying; negative = force is easing.",
                        "Momentum Z (12 mo): Z-score of the current MoM delta against the "
                        "distribution of MoM deltas over the preceding 12 months. Answers: 'is "
                        "today's rate of change unusually fast or slow compared with recent "
                        "history?' A high positive value means the force is accelerating at a "
                        "historically unusual pace.",
                        "Force breadth (`*_breadth`): fraction of contributing signals moving in the "
                        "force-positive direction. Growth counts rising signals (falling for "
                        "inverted unemployment); Inflation counts rising signals.",
                        "Direction flag: each signal is tagged rising/falling/flat based on its "
                        "3-month absolute change. The change must exceed 10% of the signal's own "
                        "historical standard deviation to be called directional.",
                        "Momentum percentile (D1): the 3-month change for each signal is "
                        "percentile-ranked against its own full history of 3-month changes.",
                    ],
                    formulas=[F("Force/momentum weight tilt"), F("Force breadth")],
                )),
                _p("Two different ideas live in this section, and they used to share a "
                   "word.  MOMENTUM is a rate of change — how fast a force score is moving.  "
                   "BREADTH is a headcount — what share of a force's signals are moving in its "
                   "positive direction.  The breadth metrics were named `*_momentum` until "
                   "2026-10-07, which put both ideas under one label in the same UI; they are "
                   "now `*_breadth` in the model, the database columns and the on-screen "
                   "labels.  The per-signal ‘Momentum’ direction column and the "
                   "‘Momentum Z (12mo)’ / ‘Δ MoM’ readouts keep the word on purpose, because "
                   "those genuinely are rates of change."),
                _sub("Δ MoM — month-on-month change in force score"),
                _p("The raw difference between the current composite force score and the "
                   "previous period's score.  Positive = force is intensifying; "
                   "negative = force is easing."),
                _sub("Momentum Z (12 mo) — Z-score of recent force-score changes"),
                _p("Z-score of the current MoM delta against the distribution of MoM deltas "
                   "over the preceding 12 months.  Answers: 'is today's rate of change "
                   "unusually fast or slow compared with recent history?'  "
                   "A high positive Momentum Z means the force is accelerating at a "
                   "historically unusual pace; a large negative value means it is decelerating "
                   "sharply."),
                _note("Guidance: momentum Z-scores should use a 6–12 month rolling window "
                      "for monthly data; the current implementation uses 12 months."),
                _sub("Force breadth (the column named *_breadth)"),
                _p("Fraction of contributing signals moving in the force-positive "
                   "direction.  Growth counts rising signals (falling, for inverted "
                   "unemployment); Inflation counts rising signals.  Direction is based on each "
                   "signal's 3-month change.  This is a share of a basket, never a speed: 8 of "
                   "12 growth signals rising is breadth 0.67 whether they are creeping or "
                   "surging."),
                _sub("Direction flag"),
                _p("Each signal is tagged rising / falling / flat based on its 3-month "
                   "absolute change.  The change must exceed 10% of the signal's own "
                   "historical standard deviation before it is called directional — "
                   "this prevents near-zero drift on low-volatility structural ratios "
                   "from appearing as a signal."),
                _sub("Momentum percentile (D1)"),
                _p("The 3-month change for each signal is also percentile-ranked against "
                   "its own full history of 3-month changes.  A percentile of 0.90 means "
                   "the current rate of change is faster than 90% of all historical readings.  "
                   "This normalises momentum across series with very different volatility."),
                _inline_formula(F("Force/momentum weight tilt")),
                _inline_formula(F("Force breadth")),
            ], title="5 · Momentum & Breadth"),

            # 6 ── Dynamic Force Weighting ──────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "6 · Dynamic Force Weighting",
                    [
                        "Each composite component carries a configured nominal weight plus two "
                        "dynamic adjustments applied at runtime. Global methodology parameters "
                        "are in config/composites_policy.yaml. Per-country signal lists and "
                        "importance values are in config/countries/{cc}_composites.yaml.",
                        "Nominal weight: w_cfg = base_share × importance × quality_factor, "
                        "then normalised to sum to 1.0 within each force basket. base_share is "
                        "a per-signal anchor multiplier: 1.0 = anchor (2× pre-normalisation "
                        "weight); 0.5 = supporting signal. Current US anchors — Growth: "
                        "capacity_util (1.0); all others (0.5). Inflation: pce_core and "
                        "cpi_core (1.0); all others (0.5). importance is the primary judgement "
                        "dial (0–1). quality_factor reflects data quality concerns.",
                        "Importance tiers: PRIMARY (0.85–1.00) — non-redundant anchors that "
                        "drive the composite; STRONG (0.60–0.84) — reliable supplementary "
                        "signals; CONTEXT (0.30–0.59) — marginal info, volatile or lagging; "
                        "VOLATILE (0.10–0.29) — high noise or annual-only, present but not "
                        "drivers. These are informed priors; Phase 3B calibrate.py will "
                        "optimize them against historical regime labels.",
                        "Momentum agreement tilt: w_momentum = clip(1 + α × sign(Z_adj) × "
                        "direction_sign, m_min, m_max). When the force Z-score and 3-month "
                        "direction agree, the weight is boosted up to 1.5×. When they conflict, "
                        "weight is reduced to as little as 0.1×. Default α = 0.5.",
                        "Observation-age decay: w_decay = 0.5^(age_months / half_life). A "
                        "signal not updated in 6 months with a 3-month half-life contributes "
                        "at 25% of its nominal weight. Carry caps (M: 3 months, Q: 9, A: 15) "
                        "zero out signals beyond their expected release window.",
                        "Effective weight: w_eff = w_cfg × w_momentum × w_decay, renormalised "
                        "over the active signal set.",
                    ],
                    tables=[(
                        ["Tier", "importance range", "Role"],
                        [
                            ["PRIMARY",  "0.85 – 1.00", "Non-redundant anchor; drives the composite"],
                            ["STRONG",   "0.60 – 0.84", "Reliable supplementary; some correlation to primary"],
                            ["CONTEXT",  "0.30 – 0.59", "Marginal info; volatile, lagging, or redundant"],
                            ["VOLATILE", "0.10 – 0.29", "High noise or annual-only; present but not a driver"],
                        ]
                    )],
                    formulas=[F("Configured component weight"), F("Observation-age decay")],
                )),
                _p("Each composite component carries a configured nominal weight plus two "
                   "dynamic adjustments applied at runtime.  Global methodology parameters "
                   "(decay, momentum, confidence, disequilibrium) are in "
                   "config/composites_policy.yaml.  Per-country signal lists and importance "
                   "values are in config/countries/{cc}_composites.yaml."),
                _sub("Nominal weight"),
                _p("w_cfg = base_share × importance × quality_factor, then normalised to "
                   "sum to 1.0 within each force basket.  "
                   "base_share is a per-signal anchor multiplier: signals with base_share = 1.0 "
                   "receive 2× the pre-normalisation weight of signals with base_share = 0.5.  "
                   "Current US anchors — Growth: capacity_util (1.0); all others (0.5).  "
                   "Inflation: pce_core and cpi_core (1.0); all others (0.5).  "
                   "importance is the primary judgement dial (0–1); tune it here when you "
                   "believe a signal should carry more or less weight.  "
                   "quality_factor reflects data quality concerns — lower for proxy or "
                   "indirect measures."),
                _inline_formula(F("Configured component weight")),
                _sub("Importance tiers"),
                _p("importance values are grouped into four named tiers to make calibration "
                   "decisions explicit and consistent across countries:"),
                _table(
                    ["Tier", "importance range", "Role"],
                    [
                        ["PRIMARY",  "0.85 – 1.00",
                         "Non-redundant anchors; drive the composite.  "
                         "E.g. pce_core (inflation), payrolls (growth)."],
                        ["STRONG",   "0.60 – 0.84",
                         "Reliable supplementary signals; some correlation to primary.  "
                         "E.g. cpi_core (correlated with pce_core, r≈0.92 → demoted from PRIMARY)."],
                        ["CONTEXT",  "0.30 – 0.59",
                         "Adds marginal information; volatile, lagging, or partly redundant.  "
                         "E.g. wages_eci, breakeven_5y."],
                        ["VOLATILE", "0.10 – 0.29",
                         "High noise or annual-only; included for breadth but not a driver.  "
                         "E.g. breakeven_10y (r≈0.90 vs breakeven_5y → capped at VOLATILE), "
                         "ppi_broad."],
                    ]
                ),
                _note("These are informed priors — judgement calls based on economic theory and "
                      "observed correlations. Phase 3B (indicators/calibrate.py) will optimize "
                      "them against historical regime labels."),
                _sub("Momentum agreement tilt"),
                _p("w_momentum = clip( 1 + α × sign(Z_adj) × direction_sign , m_min, m_max ).  "
                   "When the force Z-score and 3-month direction agree (both positive or both "
                   "negative), the weight is boosted up to 1.5×.  When they conflict, weight "
                   "is reduced to as little as 0.1×.  Default α = 0.5.  This rewards signals "
                   "where the level and momentum are telling the same story."),
                _sub("Observation-age decay"),
                _p("w_decay = 0.5 ^ (age_months / half_life).  The half-life is set "
                   "per-signal in the composites config (half_life_months field) and defaults "
                   "to the global 3-month value when not specified.  The appropriate half-life "
                   "depends on how fast the underlying economic process moves, not just the "
                   "release frequency:"),
                _table(
                    ["Half-life", "Signal type", "Rationale"],
                    [
                        ["3 months",
                         "Monthly flow signals (Bank Loans, payrolls, CPI, etc.)",
                         "Global default.  Data refreshes every month; a 3-month-old reading "
                         "already tells a different story."],
                        ["4 months",
                         "Quarterly flow or fast-moving leading indicators "
                         "(Lending Standards, Corporate Debt Growth)",
                         "Released quarterly but track the short-term cycle; two missed "
                         "releases drops the signal to 25% weight, which is appropriate."],
                        ["6 months",
                         "Quarterly stock-ish measures (Debt Service Ratio)",
                         "Slow to change; retains 50% weight after two full quarters — "
                         "still relevant if one release is delayed."],
                        ["9 months",
                         "Quarterly structural stock measures "
                         "(Household Debt / GDP, Corporate Debt / GDP)",
                         "Very slow-moving balance-sheet ratios; a 9-month-old reading is "
                         "still informative.  Carry cap (9 months) zeroes the signal if data "
                         "is missing for three consecutive quarters."],
                        ["12 months",
                         "Annual signals (Gov Debt / GDP, WB/IMF annual series)",
                         "Retains 50% weight after one full release cycle.  Carry cap (15 months) "
                         "provides a 3-month grace period before zeroing."],
                    ]
                ),
                _note("Carry caps (M: 3 months, Q: 9, A: 15) are hard limits — once exceeded "
                      "the signal is zeroed regardless of half-life and appears as a BLANK row "
                      "in the component table.  The half-life and carry cap together define the "
                      "full staleness policy: the half-life governs gradual decay; the carry cap "
                      "governs hard exclusion."),
                _inline_formula(F("Observation-age decay")),
                _sub("Effective weight"),
                _p("w_eff = w_cfg × w_momentum × w_decay, renormalised over the active "
                   "signal set.  The component table in Regime History shows the colour-coded "
                   "effective weight: orange = reduced by decay/carry expiry, "
                   "green = boosted by momentum agreement, yellow = reduced by conflict."),
            ], title="6 · Dynamic Force Weighting"),

            # 7 ── Composite Construction ───────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "7 · Composite Construction",
                    [
                        "The Growth Score and Inflation Score are the weighted means of their "
                        "respective component Z-scores, after dynamic weight adjustments.",
                    ],
                    tables=[(
                        ["Metric", "Formula", "Notes"],
                        [
                            ["Growth Score",
                             "Σ(w_eff_i × Z_adj_i) / Σ(w_eff_i)  for growth signals",
                             "US basket, verified 2026-12-10: unemployment is inverted; 12 configured signals "
                             "(9 cyclical + 3 long-run productivity-trend, added 2026-07-05)"],
                            ["Inflation Score",
                             "Σ(w_eff_i × Z_adj_i) / Σ(w_eff_i)  for inflation signals",
                             "US basket, verified 2026-12-10: 7 configured; breakeven_avg (blended 5Y/10Y) at base_share=0.5; "
                             "pce_core/cpi_core at 1.0"],
                            ["Volatility Score",
                             "Σ(w_eff_i × Z_adj_i) / Σ(w_eff_i)  for volatility signals",
                             "US: realized vol + VIX; EZ/KR: realized vol only (single-signal, "
                             "low-coverage). Added 2026-07-05 — does not feed the regime label "
                             "directly; see Section 8"],
                            ["Confidence (Chip Direction Agreement)",
                             "mean over forces of (signals agreeing with the chip's heading / contributing signals)",
                             "Redefined 2026-10-07. Share of the signals that BUILD each composite "
                             "whose direction agrees with that composite's MoM heading, inverted "
                             "signals flipped; averaged across the two forces. Computed in the "
                             "pipeline. NOT agreement with the four-season quadrant, which is what "
                             "it used to measure"],
                            ["Disequilibrium",
                             "Mean |Z(distance from equilibrium)| across 5 force groups",
                             "Signals how stretched the economy is across all dimensions"],
                        ]
                    )],
                    notes=["Signals flagged is_stale=True or low_history=True are excluded at "
                           "runtime. n_growth_signals / n_inflation_signals in the header shows "
                           "how many active components contributed."],
                    formulas=[
                        F("Effective weight and force score"),
                        F("Chip direction agreement"),
                        F("Structural disequilibrium"),
                    ],
                )),
                _p("The Growth Score and Inflation Score are the weighted means of their "
                   "respective component Z-scores, after dynamic weight adjustments."),
                _table(
                    ["Metric", "Formula", "Notes"],
                    [
                        ["Growth Score",
                         "Σ(w_eff_i × Z_adj_i) / Σ(w_eff_i)  for growth signals",
                         "unemployment is inverted (lower = better growth); "
                         "US basket, verified 2026-12-10 — 12 configured signals (stale or low-history signals excluded at "
                         "runtime) — 9 cyclical signals reweighted 2026-07-05 via GDP-regression "
                         "calibration, plus 3 long-run productivity-trend signals (productivity, "
                         "TFP, R&D intensity) added the same day; see the basket table below"],
                        ["Inflation Score",
                         "Σ(w_eff_i × Z_adj_i) / Σ(w_eff_i)  for inflation signals",
                         "US basket, verified 2026-12-10 — 7 configured signals; breakeven_avg (blended mean of 5Y and 10Y "
                         "TIPS breakevens, merged 2026-07-05 to avoid double-counting market-implied "
                         "expectations) carries base_share = 0.5; "
                         "pce_core and cpi_core are anchors at base_share = 1.0"],
                        ["Volatility Score",
                         "Σ(w_eff_i × Z_adj_i) / Σ(w_eff_i)  for volatility signals",
                         "Added 2026-07-05. US: realized equity volatility (21-day rolling std of "
                         "S&P 500 log returns, annualized ×√252) plus VIX at bonus weight. EZ/KR: "
                         "realized volatility only, computed from a monthly share-price index "
                         "(12-month window, ×√12) since no free daily equity feed exists for "
                         "either — single-signal, low-coverage, directional-only. Does not feed "
                         "the Growth/Inflation regime label directly; see Section 8"],
                        ["Confidence (Chip Direction Agreement)",
                         "mean over forces of (signals agreeing with the chip's heading / "
                         "contributing signals)",
                         "Redefined 2026-10-07 — see Section 8.  Share of the signals that "
                         "actually build each composite whose own direction agrees with that "
                         "composite's month-on-month heading, with inverted signals flipped "
                         "(falling unemployment agrees with rising growth); averaged across the "
                         "two forces.  Computed in the pipeline, not live in the dashboard.  It "
                         "is NOT agreement with the four-season quadrant, which is what the "
                         "column held before that date"],
                        ["Disequilibrium",
                         "Mean absolute Z-score distance from declared equilibrium "
                         "across 5 force groups",
                         "Signals how stretched the economy is across all dimensions, "
                         "not just growth and inflation"],
                    ]
                ),
                _note("Signals flagged is_stale=True or low_history=True are excluded at "
                      "runtime.  n_growth_signals / n_inflation_signals in the header shows "
                      "how many active components contributed."),
                _inline_formula(F("Effective weight and force score")),
                _inline_formula(F("Chip direction agreement")),
                _inline_formula(F("Structural disequilibrium")),

                _sub("Interest Rate basket — US default importances"),
                _p("The Interest Rate composite (financial accommodation score) is built from "
                   "six policy-rate signals spanning the short and long ends of the nominal and "
                   "real yield curve.  All six use invert=true so that rising rates reduce the "
                   "accommodation score (positive score = easy money, negative = tight money).  "
                   "These are the default importance values; adjust via the Importance Editor "
                   "(Weight Audit page) without changing this file."),
                _table(
                    ["Signal", "Why it matters", "Default tier", "Importance", "Half-life"],
                    [
                        ["Fed Funds Target",
                         "Directly reflects the Fed's policy stance; any change immediately shifts "
                         "the short-term discount rate that feeds into all other rates. "
                         "It is the primary anchor for the policy basket.",
                         "PRIMARY", "0.95", "3 m"],
                        ["Fed Funds (effective)",
                         "Market-based short-term rate that incorporates expectations about the "
                         "policy stance and risk premia. It is the first observable price of the "
                         "policy lever.",
                         "PRIMARY", "0.88", "3 m"],
                        ["Real Fed Funds",
                         "Removes inflation expectations from the short-term rate, isolating the "
                         "pure discount-rate component that drives the present value of cash flows. "
                         "It adds a second perspective on the same underlying force, but with a "
                         "different emphasis.",
                         "STRONG", "0.75", "3 m"],
                        ["Yield 2Y (nominal)",
                         "Short-term market pricing of the policy rate over a horizon where "
                         "inflation expectations are still modest. It is useful for detecting "
                         "forward-looking tightening or easing, especially when the Fed's "
                         "balance-sheet actions are large.",
                         "STRONG", "0.70", "4 m"],
                        ["Rate Expectations (2Y − fed funds)",
                         "Front-end slope = the market-implied EXPECTED CHANGE in policy over ~2 "
                         "years (positive = pricing hikes, negative = pricing cuts), vs. the rate "
                         "LEVELS elsewhere in the basket. Added on Ray Dalio's advice (review A1) as "
                         "the forward-looking dimension, since free Fed-funds-futures aren't available "
                         "and the FOMC dot-plot has no Z-scoreable history. Kept CONTEXT-tier pending "
                         "Phase G backtest validation of its incremental value over the 2Y level.",
                         "CONTEXT", "0.45", "4 m"],
                        ["Real Yield 10Y",
                         "Long-term real rate that captures the market's view of the long-run "
                         "discount rate after stripping out inflation expectations. It is a key "
                         "driver of the valuation of long-duration assets and therefore a strong "
                         "anchor for the long end of the curve. Less volatile than the short end.",
                         "PRIMARY", "0.90", "6 m"],
                        ["Yield 10Y (nominal)",
                         "The raw long-term nominal rate embeds both the expected real rate and "
                         "inflation expectations. It is highly correlated with Real Yield 10Y, "
                         "so its incremental information is limited, but it provides a useful "
                         "cross-check on the real yield signal. Less volatile than the short end.",
                         "CONTEXT", "0.45", "6 m"],
                    ]
                ),
                _note("Yield-curve slope signals (10Y–2Y, 10Y–3M) and credit spreads (IG, HY) "
                      "carry distinct information about risk appetite and are not included in this "
                      "basket to avoid mixing rate-level and spread signals. They may be assigned "
                      "to the Credit basket in a future calibration."),

                _sub("Credit basket — US default importances"),
                _p("The Credit composite (credit health score) measures the availability and "
                   "sustainability of credit in the economy.  Positive score = healthy/expanding "
                   "credit; negative = stressed/contracting.  Debt-burden and leverage signals use "
                   "invert=true so that rising stress reduces the score.  Bank Loans is the flow "
                   "anchor; Lending Standards (supply) and Loan Demand (demand) are the paired "
                   "leading indicators — a healthy credit cycle needs both willing lenders and "
                   "willing borrowers; the stock measures add context on sustainability.  Corporate "
                   "Debt Outstanding Growth captures non-bank borrowers and complements bank loans.  "
                   "Corporate Debt / GDP (BIS quarterly) adds the stock-of-leverage lens.  These are "
                   "defaults, adjustable via the Importance Editor."),
                _table(
                    ["Signal", "Why it matters", "Default tier", "Importance", "Half-life"],
                    [
                        ["Bank Loans",
                         "Core measure of total private-sector credit supplied by banks — the most "
                         "direct gauge of credit growth or contraction. It drives the short-term "
                         "debt-cycle dynamics.",
                         "PRIMARY", "0.90", "3 m"],
                        ["Lending Standards (supply side)",
                         "Reflects the stringency of bank underwriting. Tightening standards usually "
                         "precede a slowdown in loan growth; loosening signals an expansion. It "
                         "provides early-warning information about the next phase of the credit cycle.",
                         "STRONG", "0.75", "4 m"],
                        ["Loan Demand (demand side)",
                         "SLOOS net % of banks reporting stronger demand for C&I loans — the borrower-"
                         "appetite counterpart to lending standards (Ray Dalio review 2026-07-05 #9). "
                         "A healthy credit cycle needs both willing lenders and willing borrowers; "
                         "demand contracting is early-cycle weakness. Not inverted (stronger demand = "
                         "healthier).",
                         "STRONG", "0.65", "4 m"],
                        ["Corporate Debt Outstanding Growth",
                         "Direct flow of new corporate issuance (or net change in nonfinancial "
                         "corporate debt, YoY%).  When issuance is strong the short-term debt cycle "
                         "is expanding; when it stalls or reverses, tightening is underway.  "
                         "Complements bank loans by capturing demand from non-bank borrowers.",
                         "STRONG", "0.65", "4 m"],
                        ["Debt Service Ratio",
                         "Shows the burden of servicing existing debt on corporate earnings or "
                         "household income. A rising ratio signals stress that can lead to slower "
                         "credit growth or higher defaults, adding context to current supply conditions.",
                         "CONTEXT", "0.45", "6 m"],
                        ["Household Debt / GDP",
                         "Measures the overall household debt load relative to the economy's output. "
                         "High levels can limit future borrowing capacity and affect the long-run "
                         "credit environment. It is more static but important for assessing sustainability.",
                         "CONTEXT", "0.40", "9 m"],
                        ["Corporate Debt / GDP",
                         "Captures the size of the non-bank corporate debt pile relative to the "
                         "economy (BIS quarterly series).  High levels signal elevated refinancing "
                         "risk and credit-cycle vulnerability.  Stock measure so slow-moving.",
                         "CONTEXT", "0.40", "9 m"],
                        ["Gov Debt / GDP",
                         "Indicates the government's debt burden, which influences fiscal space and "
                         "the ability to support credit through policy tools. It is less volatile "
                         "than private-sector measures, so it serves as a background signal.",
                         "VOLATILE", "0.20", "12 m"],
                    ]
                ),

                _sub("Growth basket — long-run productivity trend (added 2026-07-05)"),
                _p("A 2026-07-05 review against Ray Dalio's framework flagged that the cyclical "
                   "growth basket above had no explicit long-run productivity-trend component — "
                   "his model treats productivity growth as one of the economy's three big forces, "
                   "distinct from the short-term debt cycle the cyclical signals mostly capture. "
                   "Three structural signals already existed in the signal universe but were "
                   "excluded from the composite; they were added back with modest weights since "
                   "they are slow-moving annual/quarterly series, not cyclical drivers."),
                _table(
                    ["Signal", "Why it matters", "Tier", "Importance", "Base share"],
                    [
                        ["Productivity (nonfarm labor productivity, quarterly)",
                         "Most timely of the three trend signals; secular productivity gains "
                         "support real wages and non-inflationary growth.",
                         "CONTEXT", "0.35", "0.4"],
                        ["TFP (Total Factor Productivity, annual)",
                         "Slower-moving secular trend; a genuine productivity-growth read, "
                         "distinct from cyclical labor/output measures.",
                         "VOLATILE", "0.20", "0.3"],
                        ["R&D Intensity (R&D spend / GDP, annual)",
                         "Structural driver of future productivity gains rather than current growth.",
                         "VOLATILE", "0.15", "0.3"],
                    ],
                ),
                _note("The 9 original cyclical signals were also reweighted 2026-07-05 via a "
                      "GDP-regression calibration (indicators/calibrate.py) — biggest changes: "
                      "Job Openings 0.85→0.25 (weak GDP fit), Real PCE 0.65→0.95 (strongest fit). "
                      "The 3 productivity-trend signals above were deliberately NOT calibrated "
                      "against short-run GDP fit, since they represent a structural/long-run "
                      "concept that a short-run regression would undervalue."),

                _sub("Volatility basket — US default importances (added 2026-07-05)"),
                _p("The Volatility composite tracks how noisy/risky the current environment is — "
                   "a genuinely different concept from Growth/Inflation/Rate/Credit, which describe "
                   "the underlying economic machine itself. It follows the same basket architecture "
                   "as every other force, but by design does not feed the Growth/Inflation regime "
                   "label directly (see Section 8)."),
                _table(
                    ["Signal", "Why it matters", "Tier", "Importance", "Countries"],
                    [
                        ["Realized volatility (rolling std of equity-index log returns)",
                         "Universal, country-agnostic signal — works anywhere daily or monthly "
                         "price data exists, unlike an implied-vol index which needs an options market.",
                         "STRONG", "0.70", "US (daily), EZ/KR (monthly proxy)"],
                        ["VIX (CBOE implied volatility)",
                         "Forward-looking (market-implied) volatility expectation; carries bonus "
                         "weight where available.",
                         "PRIMARY", "0.90", "US only"],
                    ],
                ),
                _note("EZ and KR have no free daily equity-index feed (FRED only carries a "
                      "monthly OECD share-price index for both) — their realized-vol signal is a "
                      "lower-resolution monthly-return proxy (quality_factor reduced to 0.70, "
                      "flagged is_proxy=true), and the composite is single-signal / low-coverage "
                      "for those two countries. See docs/Guidance/data_source_wishlist.md for the "
                      "ongoing search for a better daily source."),

                _sub("Productivity Trend basket — US default importances (added 2026-07-05)"),
                _p("Ray Dalio's framework treats productivity growth as one of the economy's "
                   "three big forces — the long-run line the two debt cycles oscillate around.  "
                   "This composite gives that trend a first-class read, separate from the "
                   "cyclical Growth basket (which also carries these signals at small weights "
                   "for level effects).  Slow-moving by nature: read its direction over quarters "
                   "and years, not months.  It does not feed the regime label.  The productivity "
                   "force-detail page overlays the cyclical Growth composite so 'cyclically "
                   "strong but trend-decelerating' is visible at a glance."),
                _table(
                    ["Signal", "Why it matters", "Tier", "Importance", "Half-life"],
                    [
                        ["Labor productivity (nonfarm, quarterly)",
                         "Most timely trend read; secular gains support real wages and "
                         "non-inflationary growth.",
                         "PRIMARY", "0.80", "6 m"],
                        ["TFP (Penn World Tables, annual)",
                         "The purest productivity-growth concept; slow-moving secular trend.",
                         "CONTEXT", "0.45", "12 m"],
                        ["R&D intensity (R&D/GDP, annual)",
                         "Structural driver of FUTURE productivity rather than current growth.",
                         "CONTEXT", "0.30", "12 m"],
                    ],
                ),
                _note("EZ and KR carry only annual R&D intensity free — their productivity "
                      "composite is single-signal, low-coverage, directional-only (quality_factor "
                      "0.70), and honestly ages out when the annual source lags. See "
                      "docs/Guidance/data_source_wishlist.md."),
            ], title="7 · Composite Construction"),

            # 8 ── Regime Classification ────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "8 · Regime Classification",
                    [
                        "THE HEADLINE. The two chips do not share a framework, and that is the "
                        "single most important thing to understand about this section. Growth is "
                        "scored RELATIVE to its own history, because growth has no naturally "
                        "correct level. Inflation is scored ABSOLUTELY, against the central "
                        "bank's published target, because it has one. Ray Dalio's ruling on the "
                        "question (2026-10-03): growth and inflation “are different animals and "
                        "must not share a framework”; for inflation, “the market, the central "
                        "bank, and everyone else is always looking at inflation in terms of how "
                        "far are we from the target. That's the anchor.”",

                        "GROWTH CHIP — relative, level-only. Growth when the composite growth "
                        "Z-score exceeds +gz, Retraction below −gz, Transition otherwise. The "
                        "condition must hold for `sustained_months` consecutive months (default "
                        "2). The month-over-month change does NOT gate it (changed 2026-10-06).",

                        "INFLATION CHIP — absolute, anchored to target. Inflation when the gap "
                        "between measured inflation and the central bank's target exceeds "
                        "+`bands.tolerance_pp` (default 0.5 percentage points), Disinflation "
                        "below −tolerance, Transition otherwise, with the same sustained-months "
                        "condition. The gap comes from `indicators.inflation_anchor.gap_series`, "
                        "which picks each country's gap series in configured order (US leads with "
                        "core PCE, the Fed's operational guide). This is a distance in percentage "
                        "points — NOT a Z-score, and NOT volatility-scaled. Changed 2026-10-08; "
                        "the relative-Z gate and the `im` momentum gate were both retired, and "
                        "the `im` slider removed.",

                        "A caller that supplies no gap gets Transition, never a silent fallback "
                        "to the retired Z rule. A missing anchor is therefore visible on screen "
                        "(everything reads Transition) rather than quietly wrong.",

                        "WHY THE ASYMMETRY IS CORRECT. Scoring inflation against its own recent "
                        "history said “below normal” in a month when headline CPI was 3.4% and "
                        "the Fed was hiking to 3.75–4.00% — because every post-2019 window is "
                        "dominated by the 2021–23 shock. The same month's distance from target "
                        "said “above target”, which is the fact the central bank and the bond "
                        "market were acting on. Measured effect of the change: the inflation chip "
                        "goes from 18% to 67% of months decisive, median episode 1.3 → 9.8 "
                        "months, flip rate 1.9 → 1.4/yr. Brazil and Mexico fired for the first "
                        "time in a decade.",

                        "WHY GROWTH LOST ITS MOMENTUM GATE (the earlier half of the same "
                        "question, 2026-10-06). Validated against NBER recession dating, which is "
                        "independent of every series this dashboard ingests: of the 209 months "
                        "whose growth Z sits above the level gate, ZERO fall inside an NBER "
                        "recession — whether the score is accelerating, flat, or fading, and a "
                        "high-but-flat month sits a median 77 months from the next recession "
                        "onset. The old rule pushed those months into Transition, a bucket that "
                        "is 23%-within-a-year of a recession, so the label was actively "
                        "misleading. The momentum gate had measurably helped the INFLATION chip "
                        "at the time (flips 33% of months with it vs 9% without) and did nothing "
                        "for growth (37.0% → 37.0% in the 2026-10-03 calibration, which only "
                        "ever compared gm 0.0/0.05/0.1 and never tested removing it). Ray's "
                        "ruling: “if the level is below the threshold, the regime is not Growth, "
                        "regardless of momentum.”",

                        "GROWTH MOMENTUM SUB-STATE. Momentum was not discarded for growth, it "
                        "moved. A Growth reading is annotated accelerating (ΔMoM > gm), flat "
                        "(|ΔMoM| <= gm) or fading (ΔMoM < -gm). This is a secondary annotation, "
                        "NOT part of the chip vocabulary: rebuilding the same three-way split on "
                        "the Chicago Fed's independently-weighted CFNAI-MA3 reproduces it only "
                        "weakly (54% sub-state agreement; the accelerating-vs-flat separation on "
                        "forward realized GDP falls from +0.39pp to +0.21pp), so it informs "
                        "rather than labels. It is deliberately growth-only — the equivalent "
                        "split on the Retraction side does not separate at all "
                        "(+1.42 / +1.01 / +1.43pp).",

                        "THRESHOLDS AND WHAT EACH ONE DOES. Defaults: gz = 0.5 (growth level "
                        "gate, in sigma), gm = 0.04 (the accelerating/flat band of the growth "
                        "sub-state — it gates NOTHING), iz = 0.5 (the inflation RELATIVE-Z "
                        "display band only, used on the Regime History inflation panel and the "
                        "Signals pages — it no longer touches the chip), dynamic = True, "
                        "conc_adj = False. There is no `im`. The inflation chip's gate lives in "
                        "config/inflation_anchor.yaml::bands.tolerance_pp, not on a slider, "
                        "because it is a property of the central bank's mandate rather than a "
                        "viewer preference. Adjust the rest via the ‘Regime Thresholds’ button "
                        "on the Regime History page; settings persist in browser localStorage "
                        "under a version stamp, so a store written against older defaults "
                        "migrates to the current ones instead of silently running a retired "
                        "rule.",

                        "DYNAMIC THRESHOLDS (added 2026-07-05, ON BY DEFAULT since 2026-07-09 "
                        "— backtest G2 found dynamic never worse than fixed). gz stops being a "
                        "flat constant and is recomputed every period: (1) a country-specific "
                        "baseline = 0.6 × the 24-month rolling standard deviation of that "
                        "force's own Z-score history (look-ahead safe, shift(1)), floored at "
                        "0.15 sigma; (2) a volatility multiplier — the 12-month rolling standard "
                        "deviation of the composite's own Z-score history ('vol of the vol', "
                        "i.e. how erratic the composite itself has been, distinct from the "
                        "market-based Volatility force); (3) these combine multiplicatively. The "
                        "algorithm also computes a credit-tightness multiplier on iz, which "
                        "continues to scale the relative-Z DISPLAY band but no longer reaches "
                        "the chip — the inflation gate is an absolute distance from a published "
                        "target, and scaling that by recent volatility would defeat the point of "
                        "anchoring it. Consequence for reading the dashboard: the slider value "
                        "is a BASE, so the threshold actually classifying a given month is "
                        "usually not the slider value. Headers show the effective value with the "
                        "base in parentheses (US 2026-10: base 0.50, effective 0.226). The "
                        "checkbox turns it off and an explicitly stored 'off' is respected. Full "
                        "spec: docs/Guidance/ray_dalio_review_log.md, punch item #23.",

                        "CAPEX-CONCENTRATION ADJUSTMENT (`conc_adj`, US only, default off). When "
                        "IT investment supplies more than a quarter of all real GDP growth, a "
                        "growth composite built from broad-economy signals is partly reading one "
                        "sector's capex schedule — a lower-confidence read, so the GROWTH "
                        "threshold widens. It never touches the score itself and never the "
                        "inflation chip. See docs/ai_bubble_monitor_plan.md §6.",

                        "DIVERGENCE FLAG. A correlation-divergence flag — not fed back into the "
                        "thresholds — marks when Growth and Inflation have moved in opposite "
                        "directions for 3 consecutive months, which Ray's framework associates "
                        "with a policy-rate or credit-cycle shift. It is surfaced as the amber "
                        "DIVERGENCE badge on the Command Center and the regime strip "
                        "(since 2026-07-09).",

                        "WHAT FEEDS THE LABEL: the regime category is classified from Growth and "
                        "Inflation only. Rate, the market Volatility force, Debt Stress, and the "
                        "Cycle Health Index are computed and displayed but do NOT enter the "
                        "classification. The indirect exceptions all bend the GROWTH threshold "
                        "rather than entering any score: the composite's own recent noisiness, "
                        "the country's rolling volatility, and (US only, opt-in) capex "
                        "concentration.",

                        "THE FOUR SEASONS are map geography derived from the two chips, not a "
                        "classifier: Growth+Inflation = Inflationary Boom, Growth+Disinflation = "
                        "Expansion, Retraction+Inflation = Stagflation, "
                        "Retraction+Disinflation = Disinflationary Slowdown. Any month where "
                        "either chip reads Transition has NO season and is labelled "
                        "‘Transition — no clear season’. Deriving the season from the chips "
                        "(`_season_label`) rather than recomputing it from levels is what makes "
                        "it impossible for the map to name a season the chips do not support — "
                        "a level-only version misses the sustained-months condition and did "
                        "exactly that on the UK in October 2026. A separate positional helper "
                        "(`_season_from_levels`) is used ONLY for background terrain and for the "
                        "weight Monte Carlo, where a perturbed weight vector has no history to "
                        "sustain.",

                        "STORED QUADRANT (database column `quadrant`) is a different, older and "
                        "much simpler rule, kept for the Global Overview table and historical "
                        "replay: the signs of the two composite scores pick one of four names, "
                        "with no threshold, no sustained condition and no target anchoring. It "
                        "will therefore disagree with the chips often, and the chips are the "
                        "current rule.",

                        "CONFIDENCE is Chip Direction Agreement (redefined 2026-10-07): for each "
                        "force, the share of the signals that actually BUILD that composite "
                        "whose own direction agrees with the composite's month-over-month "
                        "heading, with inverted signals flipped so that falling unemployment "
                        "counts as agreeing with rising growth. `confidence` is the mean of the "
                        "two per-force values. It measures nothing about the four-season "
                        "quadrant, which is what it used to measure. High disequilibrium — a "
                        "separate metric — means structural forces are far from equilibrium "
                        "across multiple dimensions.",
                    ],
                    tables=[(
                        ["Layer", "Label", "Condition", "Note"],
                        [
                            ["Growth chip",     "Growth",      "Z > +gz, sustained N months",  "Relative to its own history; no momentum gate (2026-10-06)"],
                            ["Growth chip",     "Transition",  "|Z| <= gz",                    "The modal reading, and an honest one"],
                            ["Growth chip",     "Retraction",  "Z < -gz, sustained N months",  ""],
                            ["— sub-state",     "accelerating","Growth  AND  ΔMoM > gm",       "Annotation on a Growth chip, not a label"],
                            ["— sub-state",     "flat",        "Growth  AND  |ΔMoM| <= gm",    ""],
                            ["— sub-state",     "fading",      "Growth  AND  ΔMoM < -gm",      "No equivalent on Retraction — unsupported by the evidence"],
                            ["Inflation chip",  "Inflation",   "gap > +tolerance_pp, sustained N", "gap = inflation − central-bank target, in PERCENTAGE POINTS (2026-10-08)"],
                            ["Inflation chip",  "Transition",  "|gap| <= tolerance_pp",        "Also the reading when no gap can be computed"],
                            ["Inflation chip",  "Disinflation","gap < -tolerance_pp, sustained N", ""],
                            ["Season (map)",    "Inflationary Boom", "Growth chip  AND  Inflation chip", "Derived from the chips; geography, not a classifier"],
                            ["Season (map)",    "Expansion",   "Growth chip  AND  Disinflation chip", ""],
                            ["Season (map)",    "Stagflation", "Retraction chip  AND  Inflation chip", ""],
                            ["Season (map)",    "Disinflationary Slowdown", "Retraction chip  AND  Disinflation chip", ""],
                            ["Season (map)",    "Transition — no clear season", "either chip reads Transition", "~68% of months"],
                            ["Stored quadrant", "Inflationary Boom", "growth_score >= 0  AND  inflation_score >= 0", "DB column only; sign-only, no thresholds, no anchor — superseded by the chips"],
                            ["Stored quadrant", "Expansion",   "growth_score >= 0  AND  inflation_score < 0",  ""],
                            ["Stored quadrant", "Stagflation", "growth_score < 0  AND  inflation_score >= 0",  ""],
                            ["Stored quadrant", "Disinflationary Slowdown","growth_score < 0 AND  inflation_score < 0", ""],
                        ]
                    )],
                    notes=[
                        "Growth is relative and inflation is absolute. If you take one thing "
                        "from this section, take that: the two chips' numbers are in different "
                        "units (sigma vs percentage points) and are not comparable quantities.",
                        "gm does not gate the growth chip; it sets the accelerating/flat band of "
                        "the sub-state annotation. There is no `im` at all.",
                        "Historical note: 2022 US shows Growth + Inflation (not Retraction) "
                        "because employment Z-scores were strongly positive. Retraction correctly "
                        "appears from March 2023 when growth Z-scores turned negative.",
                    ],
                )),
                _p("The two chips do not share a framework, and that is the single most "
                   "important thing to understand here.  "
                   "GROWTH is scored RELATIVE to its own history, because growth has no "
                   "naturally correct level — nobody can say what the right rate of industrial "
                   "production is.  "
                   "INFLATION is scored ABSOLUTELY, against the central bank's published target, "
                   "because it has one.  Ray Dalio's ruling on the question (2026-10-03): the "
                   "two forces “are different animals and must not share a framework”."),
                _table(
                    ["Chip", "What it is measured against", "Units", "Gate", "Sustained?"],
                    [
                        ["Growth", "its own history (rolling Z-score)", "standard deviations",
                         "|Z| > gz", "yes — 2 months"],
                        ["Inflation", "the central bank's target", "percentage points",
                         "|inflation − target| > tolerance_pp", "yes — 2 months"],
                    ]
                ),
                _note("The consequence for reading the dashboard: “growth +0.5” and "
                      "“inflation +0.5” are not comparable numbers and never were.  The first "
                      "is half a standard deviation above this country's own normal; the second "
                      "is half a percentage point above the central bank's target."),
                _sub("Growth chip — relative, level-only (changed 2026-10-06)"),
                _p("Growth when the composite growth Z exceeds +gz, Retraction below −gz, "
                   "Transition otherwise, with the condition held for sustained_months "
                   "consecutive months (default 2).  The month-over-month change does not gate "
                   "it.  Validated against NBER recession dating, which is independent of every "
                   "series ingested here: of the 209 months whose growth Z sat above the level "
                   "gate, zero fall inside an NBER recession — accelerating, flat or fading "
                   "alike — and a high-but-flat month sits a median 77 months from the next "
                   "recession onset.  The old rule pushed those months into Transition, a bucket "
                   "that is 23%-within-a-year of a recession.  Ray's ruling: “if the level is "
                   "below the threshold, the regime is not Growth, regardless of momentum”."),
                _p("Momentum did not disappear, it moved down a level.  A Growth reading carries "
                   "a sub-state annotation — accelerating (ΔMoM > gm), flat (|ΔMoM| ≤ gm) or "
                   "fading (ΔMoM < −gm).  It annotates rather than labels because rebuilding "
                   "the same split on the Chicago Fed's independently-weighted CFNAI-MA3 "
                   "reproduces it only weakly (54% sub-state agreement; the accelerating-vs-flat "
                   "separation on forward realized GDP falls from +0.39pp to +0.21pp).  It is "
                   "deliberately growth-only: the equivalent split on the Retraction side "
                   "separates nothing at all (+1.42 / +1.01 / +1.43pp)."),
                _sub("Inflation chip — absolute, anchored to target (changed 2026-10-08)"),
                _p("Inflation when the gap between measured inflation and the central bank's "
                   "target exceeds +bands.tolerance_pp (default 0.5 percentage points), "
                   "Disinflation below −tolerance, Transition otherwise, same sustained-months "
                   "condition.  The gap comes from indicators.inflation_anchor.gap_series, which "
                   "takes each country's gap series in configured order — the US leads with core "
                   "PCE because that is the Fed's operational guide.  The tolerance is uniform "
                   "across countries on purpose: official bands run from ±0.5pp to ±2pp, and "
                   "using each country's own would make “Above Target” mean something "
                   "different in every column of a cross-country dashboard.  Each country's own "
                   "official band is recorded in the config for reference only."),
                _p("Why the change.  Scoring inflation against its own recent history said "
                   "“below normal” in a month when headline CPI was 3.4% and the Fed was hiking "
                   "to 3.75–4.00%, because every post-2019 window is dominated by the 2021–23 "
                   "shock.  The same month's distance from target said “above target”, which is "
                   "the fact the central bank and the bond market were acting on.  The retired "
                   "momentum gate (im) had only ever stood in for a level gate that did not "
                   "work: dyn_iz was pinned at its 0.15σ floor for 10 of 14 countries while "
                   "typical |inflation Z| ran 2.3–4.6× that, so the level cleared in 85% of "
                   "months and momentum did 64 of the 82 percentage points of gating.  Measured "
                   "effect of the fix: 18% → 67% of months decisive, median episode 1.3 → 9.8 "
                   "months, flip rate 1.9 → 1.4/yr."),
                _note("A caller that supplies no gap gets Transition, never a silent fallback to "
                      "the retired Z rule.  A missing anchor is therefore visible on screen "
                      "(everything reads Transition) rather than quietly wrong.  Five countries "
                      "run on an annual IMF inflation bridge and sit ~9 months stale for most of "
                      "the year; the chip still fires but is labelled stale, because muting them "
                      "would be worse than saying so."),
                _sub("Thresholds — and what each one actually does"),
                _table(
                    ["Key", "Default", "What it gates", "Where it lives"],
                    [
                        ["gz", "0.5 σ", "the Growth chip (scaled per month in dynamic mode)",
                         "Regime Thresholds modal"],
                        ["gm", "0.04", "nothing — sets the accelerating/flat band of the growth "
                                       "sub-state", "Regime Thresholds modal"],
                        ["iz", "0.5 σ", "nothing on the chip — it draws the inflation "
                                       "RELATIVE-Z reference band on Regime History and "
                                       "/signals/inflation, where it is labelled as such",
                         "Regime Thresholds modal"],
                        ["tolerance_pp", "0.5 pp", "the Inflation chip",
                         "config/inflation_anchor.yaml — deliberately not a slider"],
                        ["dynamic", "True (ON)", "whether gz is recomputed per month",
                         "Regime Thresholds modal"],
                        ["conc_adj", "False", "US only — widens gz when capex is concentrated",
                         "Regime Thresholds modal"],
                        ["im", "— retired —", "nothing; removed 2026-10-08 along with its slider",
                         "—"],
                    ]
                ),
                _note("Settings persist in browser localStorage under a version stamp.  A store "
                      "written against older defaults migrates to the current ones, while a "
                      "choice made under today's rules is honoured exactly — added 2026-10-07 "
                      "after returning browsers were found running retired classifier rules.  "
                      "The inflation chip's gate is not on a slider because it is a property of "
                      "the central bank's mandate, not a viewer preference."),
                _sub("Dynamic thresholds (added 2026-07-05, ON by default since 2026-07-09)"),
                _p("With dynamic thresholds on, gz is recomputed every period rather than held "
                   "flat: (1) a country-specific baseline — 0.6 × the 24-month rolling standard "
                   "deviation of that force's own Z-score history (look-ahead safe, shift(1)), "
                   "floored at 0.15σ so the classifier does not become hypersensitive in "
                   "unusually calm periods; (2) a volatility multiplier — the 12-month rolling "
                   "standard deviation of the composite's own Z-score history (‘vol of the vol’, "
                   "i.e. how erratic the composite itself has been recently, distinct from the "
                   "market-based Volatility force in Section 7); (3) combined multiplicatively.  "
                   "The algorithm also computes a credit-tightness multiplier on iz, which still "
                   "scales the relative-Z display band but no longer reaches the chip — the "
                   "inflation gate is an absolute distance from a published target, and scaling "
                   "that by recent volatility would defeat the point of anchoring it."),
                _note("Dynamic is ON by default (backtest G2 found dynamic never worse than "
                      "fixed).  The checkbox in the Regime Thresholds modal turns it off, and an "
                      "explicitly stored ‘off’ is respected.  Note the consequence for reading "
                      "the dashboard: the gz slider is a BASE that gets scaled per month, so the "
                      "threshold actually classifying a given month is usually not the slider "
                      "value — the Regime History header shows the effective value with the base "
                      "in parentheses (US 2026-10: base 0.50, effective 0.226).  "
                      "Full algorithm spec: docs/Guidance/ray_dalio_review_log.md, punch "
                      "item #23."),
                _note("Capex-concentration adjustment (conc_adj, US only, default off): when IT "
                      "investment supplies more than a quarter of all real GDP growth, a growth "
                      "composite built from broad-economy signals is partly reading one sector's "
                      "capex schedule, so the GROWTH threshold widens.  It never touches the "
                      "score itself and never the inflation chip.  "
                      "See docs/ai_bubble_monitor_plan.md §6."),
                _sub("Divergence flag"),
                _p("A correlation-divergence flag — deliberately NOT fed back into the "
                   "thresholds — marks when Growth and Inflation have moved in opposite "
                   "directions for 3 consecutive months, which Ray's framework associates with "
                   "a policy-rate or credit-cycle shift breaking the usual co-movement "
                   "pattern.  It is computed in compute_dynamic_thresholds() and surfaced as "
                   "the amber DIVERGENCE badge on the Command Center and the regime strip "
                   "(shipped 2026-07-09)."),
                _sub("What actually feeds the regime label"),
                _p("A common question: with six forces now computed, how many of them drive the "
                   "regime label?  The answer is deliberately narrow, following the Ray Dalio "
                   "review — the label is classified from Growth and Inflation only.  Rate, the "
                   "market Volatility force, Debt Stress and the Cycle Health Index are each "
                   "computed and displayed, but none of them enter the classification.  The "
                   "indirect exceptions all bend the GROWTH threshold rather than entering any "
                   "score: the composite's own recent noisiness, the country's rolling "
                   "volatility, and (US only, opt-in) capex concentration.  This was Ray's "
                   "explicit design: keep the classifier clean, let the supporting forces adjust "
                   "the bar instead of muddying the inputs."),
                _regime_input_flow(),
                _table(
                    ["Force / input", "Role in the regime label", "How it enters"],
                    [
                        ["Growth score", "Sets the Growth chip", "Direct input — classified"],
                        ["Inflation gap vs target", "Sets the Inflation chip",
                         "Direct input — classified"],
                        ["Inflation score (relative Z)", "None — shown as the secondary read",
                         "Not in the label since 2026-10-08"],
                        ["Growth ΔMoM", "Annotates a Growth chip accelerating/flat/fading",
                         "Sub-state only — gates nothing"],
                        ["Composite noisiness", "Widens the growth threshold when growth has "
                                                "been erratic",
                         "Indirect — bends the threshold (dynamic mode only)"],
                        ["Country rolling volatility", "Scales the baseline growth threshold "
                                                       "per country",
                         "Indirect — sets the baseline (dynamic mode only)"],
                        ["Capex concentration (US)", "Widens the growth threshold",
                         "Indirect — opt-in, off by default"],
                        ["Credit tightness", "Scales the inflation relative-Z DISPLAY band",
                         "Not in the label — display only since 2026-10-08"],
                        ["Rate score", "None — displayed alongside", "Not in the label"],
                        ["Market Volatility force (VIX / realized vol)",
                         "None — displayed alongside", "Not in the label"],
                        ["Debt Stress", "None — separate long-cycle diagnostic",
                         "Not in the label"],
                        ["Cycle Health Index", "None — separate Global Overview metric",
                         "Not in the label"],
                    ]
                ),
                _note("The ‘composite noisiness’ that bends the threshold is the statistical "
                      "jumpiness of the Growth score itself (12-month rolling std of its own "
                      "Z-score) — it is NOT the market-based Volatility force (VIX / realized "
                      "vol), which shares the word but does not feed the label."),
                _sub("The four seasons — geography, not a classifier"),
                _p("A month's season is a pure function of its two chips: Growth + Inflation is "
                   "an Inflationary Boom, Growth + Disinflation an Expansion, Retraction + "
                   "Inflation a Stagflation, Retraction + Disinflation a Disinflationary "
                   "Slowdown.  Any month where either chip reads Transition has no season and is "
                   "labelled ‘Transition — no clear season’, which is roughly two months in "
                   "three.  Deriving the season from the chips rather than recomputing it from "
                   "levels is what makes it impossible for the Regime Map to name a season the "
                   "chips do not support: a level-only version cannot see the sustained-months "
                   "condition, and it named the UK an ‘Inflationary Boom’ in October 2026 "
                   "against chips that read Transition / Inflation.  A separate positional "
                   "helper is used only for background terrain and for the weight Monte Carlo, "
                   "where a perturbed weight vector has no history to sustain."),
                _note("The Regime Map's axes are therefore different quantities: east–west is "
                      "the growth Z-score against its own history; north–south is inflation's "
                      "distance from target in percentage points.  The map moved onto that axis "
                      "on 2026-10-08 so that it could not contradict the chip."),
                _sub("Stored quadrant — the older column, kept for continuity"),
                _p("The database column `quadrant` is a different and much simpler rule, kept "
                   "for the Global Overview table and historical replay: the signs of the two "
                   "composite scores pick one of the four names, with no threshold, no sustained "
                   "condition and no target anchoring.  It will therefore disagree with the chips "
                   "often.  Where they disagree, the chips are the current rule."),
                _sub("Confidence — Chip Direction Agreement (redefined 2026-10-07)"),
                _p("For each force: the share of the signals that actually BUILD that composite "
                   "whose own direction agrees with the composite's month-over-month heading, "
                   "with inverted signals flipped so that a falling unemployment rate counts as "
                   "agreeing with a rising growth chip.  The `confidence` column is the mean of "
                   "the two per-force values.  It is computed in the pipeline, not live in the "
                   "dashboard — which is where it used to live, and where it had drifted twice: "
                   "it measured every signal tagged force=='growth' (19 for the US) rather than "
                   "the 12 that build the composite, and it never flipped inverted signals.  "
                   "Before 2026-10-07 the number measured agreement with the four-season "
                   "QUADRANT, off a raw score >= 0 sign split that ignored the thresholds "
                   "entirely; that is not what it means now."),
                _note("Historical note: 2022 US shows Growth + Inflation rather than Retraction "
                      "because employment Z-scores were strongly positive.  Retraction correctly "
                      "appears from March 2023 when growth Z-scores turned negative."),
            ], title="8 · Regime Classification"),

            # 9 ── Long-Term Debt Stress ────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "9 · Long-Term Debt Stress",
                    [
                        "The Debt Stress indicator aggregates seven measures of long-run debt "
                        "sustainability into a single quarterly composite. It is separate from "
                        "the regime composite and does not feed into the quadrant classification.",
                        "Z-scores use a 40-quarter rolling window for quarterly components and a "
                        "10-year rolling window for annual components. shift(1) look-back is "
                        "applied before computing rolling statistics to prevent look-ahead bias.",
                        "Gap 1 — Exponential weight decay: a component not updated within its "
                        "expected publication lag (Q: 1 qtr, A: 4 qtrs) loses weight as "
                        "0.5^(k_excess / half_life) where half_life = 4 quarters. A component "
                        "whose effective weight falls below 20% of its nominal weight is dropped.",
                        "Gap 2 — Carry cap: a component carried beyond max_carry_quarters (4) "
                        "is zeroed. The composite is null if retained weight < 60% of basket.",
                        "Gap 3 — Extrapolation gate: model-based extrapolation available but "
                        "disabled by default. Enable in config/longterm_stress.yaml.",
                        "Dynamic stock/flow weighting (added 2026-07-05): the weights below are "
                        "grouped into a 'stock' set (debt/GDP, corporate debt/GDP, federal interest "
                        "outlays — 0.55 combined) and a 'flow' set (debt-service ratio, primary "
                        "balance, structural balance, govt revenue — 0.45 combined). Each quarter, "
                        "effective_flow_weight = base_flow_weight × (1 + 0.2 × (debt_service_ratio "
                        "/ its own historical median)), effective_stock_weight = 1 − "
                        "effective_flow_weight, then each group's component weights are rescaled "
                        "proportionally. The model leans into flow measures — which move earlier "
                        "than stock measures — specifically when the debt-service ratio is elevated "
                        "above its own historical norm.",
                        "Missing-annual-observation interpolation (added 2026-07-05): a single "
                        "missing annual observation (a provider skipping one year) is linearly "
                        "interpolated from the surrounding known values before Z-scoring, rather "
                        "than left as a gap for the carry-forward logic to paper over from the "
                        "prior year alone. Trailing (most-recent) gaps are NOT interpolated — "
                        "those are genuine staleness and still go through Gap 1/2 above.",
                    ],
                    tables=[(
                        ["Component", "Weight", "Freq", "Source", "Stress direction"],
                        [
                            ["Govt + Household debt / GDP (combined)", "0.25", "Q",
                             "FRED: GFDEGDQ188S + HDTGPDUSQ163N", "positive"],
                            ["Corporate debt / GDP",                   "0.15", "Q",
                             "FRED: BCNSDODNS ÷ GDP (derived)",        "positive"],
                            ["Household debt-service ratio",           "0.20", "Q",
                             "FRED: TDSP",                             "positive"],
                            ["Federal interest outlays / GDP",         "0.15", "A→Q",
                             "FRED: FYOINT ÷ GDP (derived)",           "positive"],
                            ["Primary fiscal balance / GDP",           "0.10", "A→Q",
                             "IMF DataMapper: pb",                     "negative"],
                            ["Structural balance / potential GDP",      "0.05", "A→Q",
                             "IMF DataMapper: GGCB_G01_PGDP_PT",       "negative"],
                            ["Government revenue / GDP",               "0.10", "A→Q",
                             "World Bank: GC.REV.XGRT.GD.ZS",         "negative"],
                        ]
                    )],
                    notes=["Bands are exploratory display thresholds only — NOT validated risk "
                           "thresholds. Calibrate against known episodes before operational use."],
                    formulas=[
                        F("Rolling Z-score (quarterly components)"),
                        F("Rolling Z-score (annual components → quarterly)"),
                        F("Staleness weight decay"),
                        F("Aggregate stress score"),
                        F("Stress band labels"),
                    ],
                )),
                _p("The Debt Stress indicator aggregates seven measures of long-run debt "
                   "sustainability into a single quarterly composite.  It is separate from "
                   "the regime composite and does not feed into the quadrant classification."),
                _table(
                    ["Component", "Weight", "Freq", "Source", "Stress direction"],
                    [
                        ["Govt + Household debt / GDP (combined)", "0.25", "Q",
                         "FRED: GFDEGDQ188S + HDTGPDUSQ163N (derived sum)",
                         "positive — higher = more stress"],
                        ["Corporate debt / GDP",                   "0.15", "Q",
                         "FRED: BCNSDODNS ÷ GDP (raw, derived)",
                         "positive"],
                        ["Household debt-service ratio",           "0.20", "Q",
                         "FRED: TDSP (required payments % disposable income)",
                         "positive"],
                        ["Federal interest outlays / GDP",         "0.15", "A→Q",
                         "FRED: FYOINT ÷ GDP (annual, forward-filled quarterly)",
                         "positive"],
                        ["Primary fiscal balance / GDP",           "0.10", "A→Q",
                         "IMF DataMapper: pb (annual, forward-filled quarterly)",
                         "negative — surplus reduces stress"],
                        ["Structural balance / potential GDP",      "0.05", "A→Q",
                         "IMF DataMapper: GGCB_G01_PGDP_PT (annual, forward-filled quarterly)",
                         "negative"],
                        ["Government revenue / GDP",               "0.10", "A→Q",
                         "World Bank: GC.REV.XGRT.GD.ZS (annual, forward-filled quarterly)",
                         "negative — higher revenue capacity reduces stress"],
                    ]
                ),
                _note("Z-scores use a 40-quarter rolling window for quarterly components "
                      "and a 10-year rolling window for annual components.  "
                      "shift(1) look-back is applied before computing rolling statistics "
                      "to prevent look-ahead bias."),
                _sub("Staleness handling (three gaps)"),
                _p("Gap 1 — Exponential weight decay: a component that has not updated for "
                   "k quarters beyond its expected release window (Q: 1 quarter lag, "
                   "A: 4 quarters lag) loses weight as 0.5^(k_excess / half_life) "
                   "where half_life = 4 quarters.  A component whose effective weight falls "
                   "below 20% of its nominal weight is dropped entirely."),
                _p("Gap 2 — Carry cap: a component carried beyond max_carry_quarters (4) "
                   "is zeroed and displayed as a BLANK row with the last known value and "
                   "the carry expiry date.  The overall composite is null if retained "
                   "weight falls below 60% of the basket."),
                _p("Gap 3 — Extrapolation gate: a model-based extrapolation (rolling mean or "
                   "linear trend) is available but disabled by default.  Enable in "
                   "config/longterm_stress.yaml."),
                _note("The staleness mechanisms in Debt Stress are independent from and more "
                      "conservative than the regime composite staleness decay."),
                _sub("Dynamic stock/flow weighting (added 2026-07-05)"),
                _p("The 7 weights above are split into a 'stock' group (Govt+Household debt/GDP, "
                   "Corporate debt/GDP, Federal interest outlays/GDP — 0.55 combined, balance-sheet "
                   "measures of how far the debt burden has built up) and a 'flow' group "
                   "(Household debt-service ratio, Primary fiscal balance, Structural balance, "
                   "Government revenue — 0.45 combined, cash-flow measures of which direction "
                   "things are currently moving).  Each quarter: "
                   "effective_flow_weight = base_flow_weight × (1 + k × (debt_service_ratio / "
                   "its own historical median)), k = 0.2, effective_stock_weight = 1 − "
                   "effective_flow_weight — then each group's individual component weights are "
                   "rescaled proportionally to hit the new group total.  The composite leans into "
                   "flow measures specifically when the debt-service ratio (the earliest stress "
                   "signal) is elevated above its own historical norm, and reverts toward the "
                   "55/45 baseline otherwise."),
                _sub("Missing-data interpolation (added 2026-07-05)"),
                _p("A single missing annual observation is linearly interpolated from the "
                   "surrounding known values before Z-scoring, rather than left as a gap. This "
                   "only fills internal gaps — a missing value with no later observation after it "
                   "(i.e. the series has simply gone stale) is NOT interpolated, and still flows "
                   "through the staleness-decay/carry-cap logic in Gaps 1–2 above."),
                _note("For countries with sparser free data than the US (e.g. a future Japan "
                      "rollout), config/longterm_stress.yaml documents a minimum-viable 3-component "
                      "subset — Govt+Household debt/GDP, debt-service ratio, primary fiscal balance "
                      "— chosen because together they capture the size, cash-flow pressure, and "
                      "direction of the debt trajectory. The other 4 components add incremental, "
                      "not fundamental, insight."),
                _inline_formula(F("Rolling Z-score (quarterly components)")),
                _inline_formula(F("Rolling Z-score (annual components → quarterly)")),
                _inline_formula(F("Staleness weight decay")),
                _inline_formula(F("Aggregate stress score")),
                _inline_formula(F("Stress band labels")),
                _sub("Long-term debt-cycle STAGE classifier (added 2026-07-05, roadmap Phase C)"),
                _p("Debt Stress gives a LEVEL; the stage classifier "
                   "(indicators/debt_cycle_stage.py, config/debt_cycle_stage.yaml) gives a "
                   "STAGE — where in the ~50–75yr long-term debt cycle the country sits: "
                   "leveraging (debt growing productively: debt/GDP rising, debt service "
                   "manageable, growth above the real rate, nominal growth above yields), "
                   "squeeze (the top: debt stock high, debt service rising, real rate at/above "
                   "real growth, nominal growth below yields), deleveraging (debt/GDP falling, "
                   "debt service unwinding, growth weak), reflation ('beautiful deleveraging': "
                   "policy engineered so nominal growth runs well above yields and the real "
                   "rate sits well below real growth while the debt stock stabilizes), or "
                   "neutral when no stage clears the minimum score."),
                _p("Five feature families feed a transparent weighted-condition vote per stage "
                   "(argmax — NOT a fitted model; every threshold and weight is in the YAML): "
                   "(1) debt/GDP percentile — an expanding rank of the current value against "
                   "PRIOR history only (shift 1, no look-ahead), averaged across the available "
                   "government/household/corporate ratios; (2) debt/GDP trajectory — 3-year "
                   "annualized change in pp of GDP per year; (3) debt-service-ratio trend — "
                   "2-year change in pp; (4) real policy rate minus real growth — Ray's 'is "
                   "debt growing faster than income' test; (5) nominal growth minus the 10-year "
                   "yield — whether burdens erode or compound. Missing features renormalize "
                   "rather than zero out (EZ/KR run on 4 of 5 — no free debt-service series); "
                   "a stage whose evidence is mostly missing scores NaN, and fewer than 3 "
                   "families present means no label at all. The raw label is smoothed with a "
                   "3-quarter rolling mode (a new stage must persist to take over; smoothing "
                   "never carries a label across a data gap). Confidence = top score minus "
                   "runner-up."),
                _p("Where it surfaces: the Cycle Stage card on the Command Center, and the "
                   "colored stage timeline + per-stage score chart on this Debt Stress page. "
                   "US timeline sanity anchors: 1989–91 squeeze (S&L), 1992–95 reflation, "
                   "2007 pre-GFC squeeze, 2012–2020 reflation (the ZIRP 'beautiful "
                   "deleveraging'), 2020–23 COVID leveraging surge. Threshold calibration "
                   "against the point-in-time backtest is an explicit Phase G3 task."),
                _sub("Sovereign-aware sector model (added 2026-07-06, Ray Dalio ruling)"),
                _p("A user challenge exposed a real gap: the stage classifier read the US as "
                   "'reflation' while a record sovereign debt stock (122.8% of GDP) and a "
                   "Z-capped federal interest bill were being diluted by a private sector "
                   "that had genuinely deleveraged since 2008. The fix, per Ray's ruling, is "
                   "TWO independent stage votes — a PRIVATE vote (household + corporate debt) "
                   "and a SOVEREIGN vote (government debt only) — with the headline being the "
                   "WORSE of the two by severity (squeeze > deleveraging > reflation > "
                   "leveraging). The debt-stock feature is a size-weighted mean of sector "
                   "percentiles, each sector CAPPED at the 90th percentile — 'a worst-of "
                   "signal without total dilution': a single ultra-high-debt sector can't be "
                   "drowned out by a healthier one, but also can't blow the composite past "
                   "what its own history supports."),
                _p("The debt-service gauge blends household DSR (70%) with government "
                   "interest/GDP (30%) — household DSR is the direct private-side cash-flow "
                   "burden; government interest is the fastest-rising series in the system "
                   "and signals fiscal dominance. A REFINANCING-GAP feature (marginal rate — "
                   "the mean of the 2y/10y yields — minus the effective rate actually paid on "
                   "the government debt stock) acts as a pre-interest-bill squeeze trigger: "
                   "when the gap exceeded +0.75pp last quarter, the sovereign vote treats debt "
                   "service as tightening ONE QUARTER EARLY — the squeeze arriving on a "
                   "refinancing schedule before it fully lands in the headline interest bill."),
                _p("A separate 'SOVEREIGN SQUEEZE' warning flag — independent of the vote "
                   "scoring — fires when ANY of the refinancing gap (>0.75pp), the government-"
                   "interest Z-score (>1.5), or the government debt-service ratio (interest ÷ "
                   "revenue) Z-score (>1.0) crosses its threshold. Ray's ruling was explicit "
                   "that the headline should stay 'the mechanism currently operating' — for "
                   "the US that is still reflation-shaped (real rate well below real growth, "
                   "nominal growth above yields) — while the flag independently carries the "
                   "early warning. As of 2026-Q2 the US flag has been continuously True since "
                   "2022-Q2 (refinancing gap +1.81pp, government-interest Z +1.43) even while "
                   "the headline mechanism read has stayed reflation — exactly the dual-layer "
                   "read the ruling intended. The flag and the private/sovereign sub-votes are "
                   "shown on the Command Center, this page, and the Relative Cycles country "
                   "cards (⚠ suffix on the stage chip)."),
            ], title="9 · Long-Term Debt Stress"),

            # 10 ── Data Quality Flags ──────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "10 · Data Quality Flags",
                    [
                        "Every signal carries quality flags checked at pipeline time and shown "
                        "as badges in the drill-down tables.",
                        "is_stale: latest observation is older than the expected release window "
                        "(M: 90 days, Q: 200 days, A: 600 days). obs_date is the period start "
                        "so thresholds include provider lag. Effect: excluded from composite.",
                        "is_proxy: signal approximates a concept but is not the ideal direct "
                        "measure. Shown as PROXY badge; included unless also stale.",
                        "is_constructed: derived by the pipeline from two or more raw series. "
                        "Shown as CNST badge; no impact on composite inclusion.",
                        "low_history: fewer than 15 observations available. Excluded from composite.",
                        "vintage_available: point-in-time vintages exist (FRED only). Enables "
                        "look-ahead-free back-testing in Phase 3.",
                        "The Data Quality Log panel on the Regime Map page lists every signal "
                        "with at least one active flag.",
                    ],
                    tables=[(
                        ["Flag", "Set when", "Effect"],
                        [
                            ["is_stale",          "Latest obs older than expected release window (M:90d, Q:200d, A:600d)",
                             "Excluded from composite; staleness decay continues"],
                            ["is_proxy",          "Signal approximates but is not the ideal direct measure",
                             "PROXY badge; included unless also stale"],
                            ["is_constructed",    "Derived by pipeline from two or more raw series",
                             "CNST badge; no impact on inclusion"],
                            ["low_history",       "Fewer than 15 observations available",
                             "Excluded from composite; Z-score unreliable"],
                            ["vintage_available", "Point-in-time vintages exist (FRED only)",
                             "Enables look-ahead-free back-testing in Phase 3"],
                        ]
                    )],
                )),
                _p("Every signal carries quality flags.  These are checked at pipeline "
                   "time and shown as badges in the drill-down tables."),
                _table(
                    ["Flag", "Set when", "Effect"],
                    [
                        ["is_stale",         "Latest observation is older than the expected release window "
                                             "(M: 90 days, Q: 200 days, A: 600 days).  "
                                             "Note: obs_date is the period start, not the publication date, "
                                             "so thresholds include provider lag.",
                         "Excluded from composite; staleness decay continues to reduce weight in "
                         "forward-fill scenarios"],
                        ["is_proxy",         "Signal approximates a concept but is not the ideal direct measure",
                         "Shown as PROXY badge; included in composite unless also stale"],
                        ["is_constructed",   "Derived by the pipeline from two or more raw series",
                         "Shown as CNST badge; no impact on composite inclusion"],
                        ["low_history",      "Fewer than 15 observations available",
                         "Excluded from composite; Z-score unreliable over short histories"],
                        ["vintage_available","Point-in-time vintages exist (FRED only)",
                         "Enables look-ahead-free back-testing in Phase 3"],
                    ]
                ),
                _sub("Data Quality Log"),
                _p("The Data Quality Log panel (collapsed by default on the Regime Map page) "
                   "lists every signal with at least one active flag so you can assess the "
                   "reliability of the current reading at a glance."),
            ], title="10 · Data Quality Flags"),

            # 11 ── Country Coverage ────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "11 · Country Coverage & Rollout",
                    [
                        "Current coverage: 14 economies, all live — US, Euro Area, UK, Japan, "
                        "South Korea, China, India, Germany, Luxembourg, Brazil, Canada, "
                        "Australia, Mexico, Indonesia. 556 distinct bound signals as of "
                        "2026-12-10 (that count includes the page-only `fed.*`, `order.*` and "
                        "bubble-gauge families, which feed no composite by design). The next "
                        "tier under consideration, from Ray's own ranking, is Vietnam, Turkey, "
                        "South Africa, Saudi Arabia and Singapore; Russia is blocked by the "
                        "no-Rosstat constraint.",
                        "Country files: config/countries/{cc}_bindings.yaml (signal bindings) "
                        "+ config/countries/{cc}_composites.yaml (composite indicator lists). "
                        "The pipeline auto-discovers all *_bindings.yaml in this directory.",
                        "Each country requires: binding instantiation → series ID verification "
                        "against the provider's metadata endpoint → spot-check vs. a public "
                        "reference → vintage_available set honestly → human sign-off. "
                        "No country is considered active until all checks pass.",
                        "Known data gaps (EZ): current account balance is unavailable from any "
                        "free API (ECB BOP flows return HTTP 400/404; Eurostat bop_c6_q returns "
                        "413; FRED/IMF have no EA aggregate). Documented; dash shown in Global Overview.",
                        "NBS China and Rosstat/CBR Russia automated pulls are deferred; "
                        "World Bank / IMF harmonised data will be used with explicit gap flags.",
                    ],
                    tables=[(
                        ["Country", "Code", "Signals", "Status", "Key data sources"],
                        [
                            ["United States", "US", "107", "✅ Live", "FRED, World Bank, IMF, OECD, BIS, FINRA, CFTC"],
                            ["Eurozone",      "EZ", "39", "✅ Live (current account gap; no Debt Stress model)", "Eurostat JSON, ECB SDW, World Bank, IMF"],
                            ["United Kingdom","GB", "31", "✅ Live (sticky inflation leg)", "ONS, FRED OECD series, World Bank, IMF"],
                            ["Japan",         "JP", "31", "✅ Live (flexible-price inflation only)", "e-Stat, FRED, World Bank, IMF"],
                            ["South Korea",   "KR", "30", "✅ Live (sticky inflation leg)", "FRED OECD series, World Bank, IMF"],
                            ["China",         "CN", "37", "✅ Live (WB/IMF harmonized; trade = live monthly read)", "FRED (BIS credit, trade, rates), World Bank, IMF, COFER"],
                            ["India",         "IN", "36", "✅ Live (live IP + 10y yield)", "FRED (BIS credit, IP, trade, 10y), World Bank, IMF"],
                            ["Germany",       "DE", "33", "✅ Live (all-live monthly feeds)", "FRED, Eurostat (IP geo=DE), World Bank, IMF"],
                            ["Luxembourg",    "LU", "30", "✅ Live (financial-center caveats)", "FRED, World Bank, IMF"],
                            ["Brazil",        "BR", "39", "✅ Live (Ray commodity pick; Selic rate)", "BCB, FRED (BIS credit, IP, trade), World Bank, IMF"],
                            ["Canada",        "CA", "35", "✅ Live (live IP + 10y/3m)", "FRED (BIS credit, IP, rates, unemp), World Bank, IMF"],
                            ["Australia",     "AU", "34", "✅ Live (China-demand proxy; quarterly CPI)", "FRED (BIS credit, rates, unemp, trade), World Bank, IMF"],
                            ["Mexico",        "MX", "37", "✅ Live (nearshoring; trade-only growth)", "FRED (BIS credit, rates, trade), World Bank, IMF"],
                            ["Indonesia",     "ID", "37", "✅ Live (BPS inflation; call-money rate)", "BPS, FRED (BIS credit, trade, reserves), World Bank, IMF"],
                        ]
                    )],
                )),
                _p("Current coverage: 14 economies, all live.  United States (107 bound "
                   "signals), Euro Area (39), United Kingdom (31), Japan (31), South Korea "
                   "(30), China (37), India (36), Germany (33), Luxembourg (30), and the "
                   "Ray-recommended commodity/trade axis added 2026-07-07: Brazil (39), "
                   "Canada (35), Australia (34), Mexico (37), Indonesia (37) — 556 distinct "
                   "signals in total, counted on 2026-12-10.  That count includes the "
                   "page-only `fed.*`, `order.*` and bubble-gauge families, which feed no "
                   "composite by design, so it is larger than the number of composite inputs.  "
                   "Ray flagged that the original set was heavy on debt-cycle pillars and light "
                   "on commodity exporters; Canada, Australia, Mexico and Indonesia close that "
                   "gap."),
                _note("Two coverage facts that change how a country's reads should be used.  "
                      "(1) Only the US, Euro Area, UK and South Korea have a sticky "
                      "(core or wage) component in their inflation basket; the other ten run on "
                      "headline or annual CPI alone, which is a flexible price, so their "
                      "inflation composite leads the trend rather than measuring it — see "
                      "Section 19.  (2) The Debt Stress composite covers 13 countries; the Euro "
                      "Area aggregate is the one gap, because it is not in the BIS "
                      "debt-service dataset and has no free primary-balance series."),
                _table(
                    ["Country", "Code", "Signals", "Status", "Key data sources"],
                    [
                        ["United States", "US", "73", "✅ Live", "FRED, World Bank, IMF, OECD"],
                        ["Eurozone",      "EZ", "37", "✅ Live (current account gap)",
                         "Eurostat JSON stats API (industrial prod, retail, unemployment, "
                         "fiscal); ECB SDW SDMX (long-term interest rates); World Bank; IMF"],
                        ["United Kingdom","GB", "27", "✅ Live (CPI bridge)",
                         "FRED OECD series; World Bank; IMF DataMapper; monthly CPI bridged "
                         "via IMF annual PCPIPCH (OECD feed ended Mar 2025; ONS API is the "
                         "live-replacement candidate)"],
                        ["Japan",         "JP", "25", "✅ Live (annual CPI bridge)",
                         "FRED (incl. daily Nikkei for TRUE realized vol); World Bank; IMF; "
                         "all OECD JP CPI feeds dead since 2021 → IMF annual bridge only"],
                        ["South Korea",   "KR", "26", "✅ Live (annual CPI proxy)",
                         "FRED OECD series; World Bank; IMF DataMapper; "
                         "monthly CPI bridged via IMF annual PCPIPCH (OECD direct feed ended Apr 2025)"],
                        ["China",         "CN", "32", "✅ Live (added 2026-07-07)",
                         "FRED (BIS 3-sector credit, monthly trade, 3m interbank, REER, FX "
                         "reserves); World Bank (incl. external debt — first country where "
                         "DT.DOD.DECT.CD fills); IMF DataMapper; COFER RMB share. No NBS "
                         "pull (out of scope): no live monthly IP/retail/PPI — monthly "
                         "exports/imports are the live cyclical reads; no free bond yield "
                         "at any maturity (3m interbank proxies); CPI = IMF annual bridge"],
                        ["India",         "IN", "31", "✅ Live (added 2026-07-07)",
                         "FRED (BIS 3-sector credit, LIVE monthly IP, monthly trade, LIVE "
                         "10y yield — richer than China); World Bank (external debt fills); "
                         "IMF DataMapper; CPI = IMF annual bridge (OECD feed dead 2025-03); "
                         "INR not in COFER (Other currencies)"],
                        ["Brazil/Canada/Australia/Mexico/Indonesia", "BR/CA/AU/MX/ID", "154",
                         "✅ Live (Ray's commodity/trade picks, added 2026-07-07)",
                         "FRED (BIS 3-sector credit all 5; live IP for BR/CA; live 10y+3m rates "
                         "for CA/AU/MX; Selic for BR, call-money for ID; trade + reserves); "
                         "World Bank (external debt fills for BR/MX/ID); IMF. All 5 run the "
                         "private/sovereign two-vote stage split. Quirks: AU CPI is quarterly; "
                         "MX/ID/AU have no monthly IP; CPI on IMF bridge except AU"],
                        ["Germany",       "DE", "29", "✅ Live (added 2026-07-07)",
                         "Richest non-US dataset: live monthly HICP (no bridge needed), "
                         "live IP via Eurostat geo=DE (OECD FRED feeds died 2023/24), live "
                         "retail/unemployment/10y Bund/3m interbank; BIS 3-sector credit "
                         "from 1970. Standalone read of the EZ core economy"],
                        ["Luxembourg",    "LU", "26", "✅ Live (added 2026-07-07)",
                         "Live HICP/unemployment/IP/10y yield; BIS credit 420% GDP "
                         "(financial-center intra-group vehicles — flow gauge, not "
                         "domestic leverage; documented in lu_bindings.yaml header)"],
                    ]
                ),
                _p("Each country requires: binding instantiation → series ID verification "
                   "against the provider's metadata endpoint → spot-check vs. a public "
                   "reference → vintage_available set honestly → human sign-off.  "
                   "No country is considered active until all checks pass."),
                _sub("Country file architecture"),
                _p("config/composites_policy.yaml holds the global methodology (decay, momentum "
                   "tilt, confidence, disequilibrium force groups).  Per-country files "
                   "config/countries/{cc}_bindings.yaml and config/countries/{cc}_composites.yaml "
                   "hold signal bindings and composite indicator lists.  The pipeline auto-discovers "
                   "all *_bindings.yaml in that directory.  Adding a new country: create both files, "
                   "then run the pipeline."),
                _sub("Known data gaps"),
                _note("EZ current account: unavailable from any free API. "
                      "ECB BOP/BP6/BPS flows return HTTP 400/404; Eurostat bop_c6_q returns 413 "
                      "regardless of parameters; FRED and IMF have no EA aggregate.  "
                      "Documented in docs/Guidance/EU_singals_guidance.md; dash shown in Global Overview."),
                _note("NBS China and Rosstat/CBR Russia automated pulls are deferred; "
                      "World Bank / IMF harmonised data will be used with explicit gap flags."),
            ], title="11 · Country Coverage & Rollout"),

            # 12 ── Weight Calibration & Audit ─────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "12 · Weight Calibration & Audit",
                    [
                        "Three audit calculations check that configured importance values are "
                        "internally consistent. They are accessible on the Weight Audit page "
                        "(/weight-audit) and can be re-triggered at any time with the Re-run button.",
                        "Force Balance — checks that the total pre-normalisation weight mass of "
                        "the Growth basket and Inflation basket are roughly equal. "
                        "Mass = Σ(base_share × importance × quality_factor) for each basket. "
                        "Target ratio G/I: 0.75 – 1.33. "
                        "Triggered automatically on every pipeline Pass 5 (composites run) "
                        "and logged as [BALANCE] INFO or [BALANCE] WARN per country.",
                        "Correlation Audit — computes pairwise Pearson r of monthly Z-score "
                        "histories for all signals in each basket. Pairs with |r| > 0.80 in the "
                        "same basket violate the anti-redundancy rule: the secondary signal's "
                        "importance must be reduced to ≤40% of the primary's to avoid "
                        "double-counting correlated information. "
                        "Triggered automatically on pipeline Pass 5 after each country upsert "
                        "and logged as [CORR AUDIT] INFO or [CORR AUDIT] WARN.",
                        "Monte Carlo Sensitivity — holds the latest Z-scores fixed and perturbs "
                        "each signal's importance by N(0, 15%) multiplicatively across 500 trials, "
                        "recomputing growth and inflation scores each time. The scatter cloud and "
                        "donut chart show the resulting regime label distribution. "
                        "On-demand only — not run in the pipeline. "
                        "How to interpret: if ≥80% of trials confirm the base reading, the "
                        "regime label is robust to weight uncertainty. If the cloud straddles a "
                        "boundary or the donut splits across two regimes, the reading is fragile "
                        "and should be qualified (e.g. note low confidence or near-zero scores). "
                        "Current output is informational — the action is to manually review and "
                        "adjust importance values in {cc}_composites.yaml for signals that are "
                        "pulling the scatter toward the wrong quadrant. Phase 3B (calibrate.py) "
                        "will automate importance optimization against historical regime labels.",
                    ],
                    tables=[(
                        ["Audit", "Trigger", "Output", "Action threshold"],
                        [
                            ["Force Balance",
                             "Pipeline Pass 5 (auto) + Weight Audit page (on-demand)",
                             "[BALANCE] log line; Weight Audit bar chart",
                             "G/I ratio outside 0.75–1.33 → adjust base_share or importance"],
                            ["Correlation Audit",
                             "Pipeline Pass 5 after each country upsert (auto) + Weight Audit page",
                             "[CORR AUDIT] log line; heatmap + flagged-pairs table",
                             "|r| > 0.80 same basket → secondary importance ≤ 40% of primary"],
                            ["Monte Carlo",
                             "Weight Audit page only (on-demand)",
                             "Scatter + donut (500 trials, ±15% importance)",
                             "< 80% same-quadrant confirmation → review importance values"],
                        ]
                    )],
                )),
                _p("Three audit calculations verify that configured importance values are "
                   "internally consistent.  All three are accessible on the Weight Audit "
                   "page (/weight-audit) and can be re-triggered at any time with the "
                   "↺ Re-run button."),
                _sub("1 — Force Balance"),
                _p("Checks that the total pre-normalisation weight mass of the Growth basket "
                   "and Inflation basket are roughly equal.  "
                   "Mass = Σ(base_share × importance × quality_factor) for each basket.  "
                   "Target ratio G/I: 0.75 – 1.33.  A ratio outside this range means one "
                   "force has been over-configured relative to the other before normalisation."),
                _note("Trigger: runs automatically on every pipeline Pass 5 (composites run), "
                      "logged as [BALANCE] INFO (OK) or [BALANCE] WARN (out of range) per country.  "
                      "Also computed on-demand when the Weight Audit page loads or Re-run is clicked."),
                _p("Action: if the ratio is out of range, adjust base_share or importance on "
                   "the lighter basket's signals, or add signals to it."),
                _sub("2 — Correlation Audit"),
                _p("Computes pairwise Pearson r of monthly Z-score histories for all signals "
                   "in each basket.  The anti-redundancy rule requires that for any same-basket "
                   "pair with |r| > 0.80, the secondary signal's importance must be ≤ 40% of "
                   "the primary's.  Without this constraint, two highly correlated signals "
                   "each at PRIMARY importance would effectively double-count the same "
                   "macroeconomic signal."),
                _note("Trigger: runs automatically on pipeline Pass 5 after each country upsert "
                      "(audit_signal_correlations()), logged as [CORR AUDIT] WARN for flagged pairs.  "
                      "Full matrix computed on-demand in Weight Audit page with min_periods=24 months."),
                _p("Action: for each flagged pair, identify which signal is the primary anchor "
                   "and reduce the secondary's importance.  Examples applied: cpi_core→STRONG "
                   "(was PRIMARY, r≈0.92 with pce_core); breakeven_10y→VOLATILE "
                   "(r≈0.90 with breakeven_5y)."),
                _sub("3 — Monte Carlo Sensitivity"),
                _p("Holds the latest Z-scores fixed and perturbs each signal's importance by "
                   "N(0, 15%) multiplicatively across 500 trials, recomputing normalised growth "
                   "and inflation scores each time.  The results show how much the regime label "
                   "depends on the specific importance values chosen."),
                _note("Trigger: on-demand only — not part of the pipeline.  Runs when the "
                      "Weight Audit page loads or Re-run is clicked (~1–2 seconds for 500 trials)."),
                _p("How to interpret the outputs:"),
                _table(
                    ["Output", "What it shows", "Healthy reading"],
                    [
                        ["Scatter cloud",
                         "Each dot is one trial; colour = quadrant. "
                         "A tight cluster means the composite is stable across weight uncertainty.",
                         "Cloud contained within one quadrant"],
                        ["Donut chart",
                         "Percentage of trials landing in each regime label.",
                         "≥ 80% in the base quadrant"],
                        ["Caption %",
                         "Share of trials confirming the unperturbed (base) quadrant.",
                         "≥ 80% confirms a robust reading; < 60% is fragile"],
                    ]
                ),
                _p("How to act on the output: a fragile reading (scatter straddling a boundary, "
                   "donut split across two regimes) means the current regime label is sensitive "
                   "to weight assumptions.  Inspect which signals are near zero and whether "
                   "their importance tier is justified.  Adjust importance in "
                   "config/countries/{cc}_composites.yaml and re-run."),
                _note("Current use: informational + manual config tuning."),
                _table(
                    ["Audit", "Trigger", "Output", "Action threshold"],
                    [
                        ["Force Balance",
                         "Pipeline Pass 5 (auto) + Weight Audit on-demand",
                         "Bar chart + [BALANCE] log",
                         "G/I ratio outside 0.75–1.33"],
                        ["Correlation Audit",
                         "Pipeline Pass 5 (auto) + Weight Audit on-demand",
                         "Heatmap + flagged-pairs table + [CORR AUDIT] log",
                         "|r| > 0.80 in same basket"],
                        ["Monte Carlo",
                         "Weight Audit on-demand only",
                         "Scatter + donut (500 trials, ±15%)",
                         "< 80% same-quadrant confirmation"],
                    ]
                ),
                _sub("4 — Importance Editor"),
                _p("The Weight Audit page (/weight-audit) provides an in-browser editor for "
                   "signal importance values. All signals for the selected country are shown in "
                   "a table with their current importance, tier, base_share, and quality_factor. "
                   "Editing the importance column immediately updates the live G/I ratio preview. "
                   "A mandatory Reason field must be filled before saving — every change is "
                   "written to both the YAML file (config/countries/{cc}_composites.yaml) and "
                   "the weight_change_log table in DuckDB."),
                _note("Trigger: manual only — the user edits values and clicks Save. "
                      "YAML comment annotations (tier labels, CORR AUDIT flags) are preserved "
                      "line-by-line; PyYAML is not used to avoid stripping inline comments."),
                _sub("5 — GDP-Regression Calibration (Growth basket)"),
                _p("The calibration tool (indicators/calibrate.py) regresses each growth signal's "
                   "Z-score against the real GDP Z-score ({cc}.master.gdp_real) using OLS "
                   "to derive empirically grounded importance weights. "
                   "Monthly signals are resampled to quarterly mean before regression. "
                   "Signals with an invert=True flag are negated so all betas are directionally "
                   "consistent with GDP."),
                _p("Methodology:"),
                _table(
                    ["Step", "Detail"],
                    [
                        ["OLS",              "linregress(signal_z_quarterly, gdp_z_quarterly)"],
                        ["Positive filter",  "Signals with β ≤ 0 receive no recommendation — "
                                             "user decides whether to adjust manually (Option B)"],
                        ["Normalise",        "Positive betas → contribution_share = β / Σ(β⁺)"],
                        ["Scale",            "contribution_share / max_share × 0.95, floor 0.10 "
                                             "→ maps naturally onto the PRIMARY–VOLATILE importance range"],
                        ["Output",           "Table: β, R², p-value, contribution_share, "
                                             "recommended_imp, current_importance, Δ"],
                    ]
                ),
                _note("The regression is advisory — results are displayed in the UI and the user "
                      "chooses which signals to update. 'Apply Selected' populates the Importance "
                      "Editor for review; the user then confirms with Save. "
                      "Minimum 20 common quarterly observations required to run regression on a signal."),
                _sub("6 — Weight Change History"),
                _p("Every importance change saved from the editor is logged to the "
                   "weight_change_log DuckDB table with: timestamp, country, signal, basket, "
                   "old value, new value, delta, source (manual / regression), and user reason. "
                   "The Weight History page (/weight-history) presents this log as a browsable, "
                   "filterable table. The Reason column is editable — click Save Notes to "
                   "update or add reasoning at any time after the fact."),
                _note("This log is the audit trail for all human judgement calls on importance. "
                      "It is stored in DuckDB and persists across sessions and container rebuilds."),
            ], title="12 · Weight Calibration & Audit"),

            # 13 ── Cycle Health Index ─────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "13 · Cycle Health Index",
                    [
                        "The Cycle Health Index is a compact Global Overview diagnostic that "
                        "combines real growth, the policy-rate cost of credit, inflation, and "
                        "the debt burden into one short-cycle health reading. It is display-only: "
                        "it does not feed the stored regime quadrant, force composites, or any "
                        "allocation logic.",
                        "Interpretation: CHI asks whether the economy's real growth is "
                        "large enough to absorb the current cost of credit and price pressure. In "
                        "plain language, it is a quick read on whether credit conditions are still "
                        "supporting expansion or beginning to choke it. It links the short-term "
                        "debt cycle (growth, rates, inflation) with a simple long-term debt-cycle "
                        "drag (Debt/GDP above or below target).",
                        "The raw version uses real GDP growth minus the policy rate minus headline "
                        "inflation. This avoids double-counting price changes: nominal growth can "
                        "rise simply because inflation rose, and inflation is already a subtractive "
                        "term in the index. Positive values mean real growth is high relative to credit cost and price "
                        "pressure; negative values mean rates and inflation are dragging harder "
                        "than growth is expanding.",
                        "The debt-adjusted version adds the long-term debt-cycle constraint by "
                        "subtracting separate public and private debt gaps. Public debt is "
                        "government debt/GDP minus its target; private debt is the average of "
                        "available household and corporate debt/GDP minus its target. If private "
                        "debt is unavailable for a country, the model falls back to public-only debt drag.",
                        "Stage thresholds can be fixed or adaptive. Adaptive mode uses k times the "
                        "standard deviation of that country's CHI history, so the same labels remain "
                        "meaningful across countries and volatility regimes. Component contributions "
                        "can also be decayed by observation age, pulling stale values toward neutral "
                        "with an exponential half-life.",
                        "Conditional weighting (added 2026-07-05): wg/wr/wi default to an equal "
                        "0.30/0.30/0.30 split, but tilt toward whichever pillar is most active — "
                        "if inflation exceeds 5% annualized, wi rises to 0.35; otherwise if growth "
                        "is below 1% annualized, wr rises to 0.35 (the cost of capital becomes the "
                        "primary lever near the zero lower bound). Debt-gap weights (wp/wv) are "
                        "unaffected. Only one tilt applies at a time.",
                        "Nominal vs. real policy rate (added 2026-07-05): CHI uses the nominal "
                        "policy rate by design, not an oversight — it moves faster than a real rate "
                        "(which lags inflation data), is directly observable with no estimation "
                        "error, and doesn't double-count since inflation is already its own "
                        "separate subtractive term. A 'use_real_policy_rate' config flag (default "
                        "off) switches to a realized real policy rate (nominal minus contemporaneous "
                        "inflation) for users who want strict consistency with the Rate force "
                        "elsewhere, which prefers real rates.",
                    ],
                    tables=[
                        (
                            ["Formula", "Definition"],
                            [
                                ["Raw CHI", "CHI_raw = Real GDP growth - Policy rate - Inflation"],
                                ["Debt-adjusted CHI", "CHI_debt_adj = wg*RealGrowth - wr*Policy - wi*Inflation - wp*(PublicDebt/GDP - PublicTarget) - wv*(PrivateDebt/GDP - PrivateTarget)"],
                                ["Adaptive thresholds", "positive = +k*σ(CHI_debt_adj); negative = -k*σ(CHI_debt_adj)"],
                                ["Stage rule", "Expansion if CHI_debt_adj >= positive threshold; Late/Tight if <= negative threshold; Neutral otherwise"],
                            ],
                        ),
                        (
                            ["Stage", "Meaning", "Typical read-through"],
                            [
                                ["Expansion", "Growth is strong enough relative to rates, inflation, and debt drag.", "Credit is still relatively supportive; the short-term cycle has room to run."],
                                ["Neutral", "Growth, rates, inflation, and debt drag are roughly balanced.", "Transition zone; watch momentum and corroborating indicators."],
                                ["Late / Tight", "Rates, inflation, or debt burden are overwhelming growth.", "Late-cycle or early-contraction pressure; credit conditions are becoming a drag."],
                            ],
                        ),
                        (
                            ["Input", "Role in the index", "Higher value means"],
                            [
                                ["Real GDP growth", "Real output engine; positive contribution.", "More real capacity to service debt and absorb rates/inflation."],
                                ["Policy rate", "Cost of short-term credit; subtractive contribution.", "Tighter financing conditions."],
                                ["Inflation", "Price-pressure drag; subtractive contribution.", "More purchasing-power erosion and policy-tightening risk."],
                                ["Public debt gap", "Fiscal balance-sheet constraint; subtractive when above target.", "Less fiscal flexibility and more sensitivity to rates."],
                                ["Private debt gap", "Household/corporate leverage constraint; subtractive when above target.", "More private-sector refinancing and debt-service pressure."],
                                ["Freshness decay", "Confidence filter applied to aged observations.", "Stale data contributes less to the current index."],
                            ],
                        ),
                        (
                            ["Setting", "Default"],
                            [
                                ["Growth weight (wg)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['growth']:.2f}"],
                                ["Policy-rate weight (wr)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['policy_rate']:.2f}"],
                                ["Inflation weight (wi)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['inflation']:.2f}"],
                                ["Public debt weight (wp)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['public_debt_gap']:.2f}"],
                                ["Private debt weight (wv)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['private_debt_gap']:.2f}"],
                                ["Public debt target", f"{CYCLE_HEALTH_DEFAULT_CONFIG['debt_targets']['public']:.0f}% of GDP"],
                                ["Private debt target", f"{CYCLE_HEALTH_DEFAULT_CONFIG['debt_targets']['private']:.0f}% of GDP"],
                                ["Threshold mode", str(CYCLE_HEALTH_DEFAULT_CONFIG['threshold_mode'])],
                                ["Adaptive threshold multiplier", f"{CYCLE_HEALTH_DEFAULT_CONFIG['threshold_sigma_multiplier']:.2f} × σ"],
                                ["Freshness half-life", f"{CYCLE_HEALTH_DEFAULT_CONFIG['freshness_half_life_months']:.1f} months"],
                            ],
                        ),
                    ],
                    notes=[
                        "Cycle Health settings are edited from the Global Overview configuration "
                        "modal and persist in browser localStorage. They do not mutate YAML or DB state.",
                        "The guidance document includes portfolio-allocation language, but this "
                        "dashboard remains diagnostic only. No allocation or trade rule is produced.",
                        "CHI is not a recession model. It is a compact lens to triage macro-cycle "
                        "pressure and should be cross-checked against force composites, debt stress, "
                        "credit spreads, labor data, and data-quality flags.",
                    ],
                )),
                _p("The Cycle Health Index appears on the Global Overview table as three columns: "
                   "raw CHI, debt-adjusted CHI, and the interpreted weighted stage."),
                _sub("What CHI is measuring"),
                _p("CHI is a cycle-pressure gauge. It compares the economy's real growth engine "
                   "against the two forces that most directly eat into that growth: the policy-rate "
                   "cost of credit and inflation. The debt-adjusted version adds slower-moving "
                   "balance-sheet constraints: public debt measures fiscal space, while private "
                   "debt measures household/corporate leverage where those series are available."),
                _p("A rising CHI means the growth/rate/inflation/debt mix is becoming easier for "
                   "the economy to carry. A falling CHI means the mix is becoming more restrictive. "
                   "The level tells you where the pressure sits now; the direction tells you whether "
                   "the cycle is improving or deteriorating."),
                _sub("How to read the stage labels"),
                _table(
                    ["Stage", "Meaning", "What to check next"],
                    [
                        ["Expansion",
                         "Debt-adjusted CHI is above the positive threshold. Growth is strong enough "
                         "relative to rates, inflation, and debt drag.",
                         "Confirm with Growth composite breadth, credit health, and inflation momentum."],
                        ["Neutral",
                         "Debt-adjusted CHI is between thresholds. The system is balanced or in transition.",
                         "Watch the month-to-month direction and whether force scores agree or conflict."],
                        ["Late / Tight",
                         "Debt-adjusted CHI is below the negative threshold. Rates, inflation, or debt "
                         "burden are overwhelming growth.",
                         "Check debt stress, lending standards, credit spreads, unemployment, and fiscal balance."],
                    ],
                ),
                _sub("Input interpretation"),
                _table(
                    ["Input", "Role", "Audit question"],
                    [
                        ["Real GDP growth", "Positive term; proxy for real output growth.", "Is real activity expanding fast enough to carry financing costs?"],
                        ["Policy rate", "Negative term; proxy for the marginal cost of credit.", "Is policy restrictive relative to income growth?"],
                        ["Inflation", "Negative term; captures purchasing-power erosion and tightening pressure.", "Is inflation forcing tighter policy or absorbing nominal growth?"],
                        ["Public debt gap", "Negative term when government debt/GDP is above target.", "Is fiscal leverage amplifying the short-cycle signal?"],
                        ["Private debt gap", "Negative term when household/corporate debt/GDP is above target.", "Is private leverage creating credit-cycle fragility?"],
                        ["Freshness decay", "Exponential age filter applied to component contributions.", "Is the current reading relying on stale observations?"],
                    ],
                ),
                _sub("Formulas"),
                _table(
                    ["Formula", "Definition"],
                    [
                        ["Raw CHI", "CHI_raw = Real GDP growth - Policy rate - Inflation"],
                        ["Debt-adjusted CHI", "CHI_debt_adj = wg*RealGrowth - wr*Policy - wi*Inflation - wp*PublicDebtGap - wv*PrivateDebtGap"],
                        ["Freshness", "component_used = component_value * 0.5^(age_months / half_life_months)"],
                        ["Adaptive thresholds", "threshold = ± k * standard_deviation(CHI_debt_adj history)"],
                    ],
                ),
                _sub("Default configuration"),
                _table(
                    ["Setting", "Default"],
                    [
                        ["Growth weight (wg)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['growth']:.2f}"],
                        ["Policy-rate weight (wr)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['policy_rate']:.2f}"],
                        ["Inflation weight (wi)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['inflation']:.2f}"],
                        ["Public debt weight (wp)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['public_debt_gap']:.2f}"],
                        ["Private debt weight (wv)", f"{CYCLE_HEALTH_DEFAULT_CONFIG['weights']['private_debt_gap']:.2f}"],
                        ["Public debt target", f"{CYCLE_HEALTH_DEFAULT_CONFIG['debt_targets']['public']:.0f}% of GDP"],
                        ["Private debt target", f"{CYCLE_HEALTH_DEFAULT_CONFIG['debt_targets']['private']:.0f}% of GDP"],
                        ["Threshold mode", str(CYCLE_HEALTH_DEFAULT_CONFIG['threshold_mode'])],
                        ["Adaptive threshold multiplier", f"{CYCLE_HEALTH_DEFAULT_CONFIG['threshold_sigma_multiplier']:.2f} × σ"],
                        ["Fixed positive threshold", f"{CYCLE_HEALTH_DEFAULT_CONFIG['positive_threshold']:+.2f}"],
                        ["Fixed negative threshold", f"{CYCLE_HEALTH_DEFAULT_CONFIG['negative_threshold']:+.2f}"],
                        ["Freshness half-life", f"{CYCLE_HEALTH_DEFAULT_CONFIG['freshness_half_life_months']:.1f} months"],
                        ["Policy rate basis",
                         "realized real (nominal − inflation)" if CYCLE_HEALTH_DEFAULT_CONFIG.get("use_real_policy_rate")
                         else "nominal (default)"],
                    ],
                ),
                _sub("Conditional weighting & rate basis (added 2026-07-05)"),
                _p("The wg/wr/wi weights above are the base 0.30/0.30/0.30 split, but tilt "
                   "dynamically toward whichever pillar is currently most active: if inflation is "
                   "above 5% annualized, wi rises to 0.35; otherwise if growth is below 1% "
                   "annualized, wr rises to 0.35 — the cost of capital becomes the primary lever "
                   "near the zero lower bound. Only one tilt applies at a time; wp/wv are always "
                   "unaffected."),
                _p("The policy-rate term uses the nominal rate by design: it moves faster than a "
                   "real rate (no lag waiting on inflation data), is directly observable with no "
                   "estimation error, and doesn't double-count inflation since it's already its "
                   "own separate subtractive term in the formula. A 'use_real_policy_rate' config "
                   "flag (default off, shown above) switches to a realized real policy rate "
                   "(nominal minus contemporaneous inflation) for consistency with the Rate force "
                   "elsewhere, which prefers real rates."),
                _p("Stage labels are based on the debt-adjusted value: Expansion at or above "
                   "the positive threshold, Late / Tight at or below the negative threshold, and "
                   "Neutral between the two. In adaptive mode, these thresholds are computed from "
                   "the selected country's own CHI history; in fixed mode, the configured numeric "
                   "thresholds are used directly."),
                _note("Important limitation: CHI is an explanatory diagnostic, not a standalone "
                      "forecast. A negative reading can reflect healthy anti-inflation tightening, "
                      "a growth slowdown, excessive debt drag, or some combination of all three. "
                      "Use it to identify what deserves attention, then audit the component values "
                      "and the broader force pages."),
                _note("Settings are browser-local and can be copied from the Global Overview "
                      "configuration modal. The copied payload is:"),
                html.Pre(
                    _cycle_config_clipboard_text(CYCLE_HEALTH_DEFAULT_CONFIG),
                    style={
                        "fontSize": "0.72rem",
                        "color": "var(--muted-color)",
                        "backgroundColor": "var(--card-bg)",
                        "border": "1px solid var(--border-color)",
                        "borderRadius": "4px",
                        "padding": "10px",
                        "whiteSpace": "pre-wrap",
                    },
                ),
            ], title="13 · Cycle Health Index"),

            # 14 ── Deferred & Out of Scope ─────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "14 · Deferred Items",
                    ["Items deferred out of the current scope."],
                    tables=[(
                        ["Item", "Status"],
                        [
                            ["Risk-parity weighting, portfolio construction", "Out of scope — Allocation Layer project"],
                            ["WB WGI governance scores (Lens H)", "Deferred — WB v2 API deleted these series"],
                            ["EM-DAT disaster losses (Lens I)",   "Deferred — slot built, binding empty"],
                            ["ADF stationarity tests on debt ratios (B3)", "Planned — diagnostic only"],
                            ["Rolling-window sensitivity grid (C3, K1)",   "Phase 3 back-test"],
                            ["Expanding-window Z-scores for back-test (C4)", "✅ Built — indicators/backtest.py replays on expanding-window shift(1) Z-scores, and the composites_pit table (2026-10-07) publishes the same construction for downstream consumers. See §19"],
                            ["OLS weight calibration (I1)",        "✅ Live — indicators/calibrate.py; advisory, user confirms changes"],
                            ["Dynamic momentum windows (D2)",      "Phase 3 — requires regime labels as input"],
                            ["Daily EA/KR equity index (Volatility force)", "Deferred — no free daily feed; monthly proxy in use, see data_source_wishlist.md"],
                            ["MOVE-equivalent bond volatility",   "Deferred — no free FRED series confirmed yet"],
                            ["Credit-spread volatility component", "Deferred — buildable from existing spread signals, not yet built"],
                            ["ECB/BOK loan-demand series (Credit force, EZ/KR)", "Deferred — US-side resolved (DRSDCILM); EZ/KR unconfirmed"],
                            ["Debt-service-to-consumption/investment ratios", "Deferred — needs free PCE/investment denominator series"],
                            ["Forward-looking Fed policy expectations", "✅ Closed 2026-07-06 — and closed by REJECTION. FEDTARMD (the FOMC dot-plot median) is a future-dated forecast snapshot, not an observation, so it cannot be a signal. policy.rate_expectations (2y yield − fed funds) was built instead, and the G3 vintage backtest confirmed its slot at CONTEXT 0.45 (incremental IC +0.15). Punch item A1, closed"],
                            ["Investment-layer roadmap (regime-conditional returns, factor tilts, risk budgeting)", "Out of scope — Allocation Layer project; see ray_dalio_review_log.md #12"],
                        ]
                    )],
                )),
                _table(
                    ["Item", "Status"],
                    [
                        ["Risk-parity weighting, portfolio construction", "Out of scope — Allocation Layer project"],
                        ["WB WGI governance scores (Lens H)", "Deferred — WB v2 API deleted these series"],
                        ["EM-DAT disaster losses (Lens I)",   "Deferred — slot built, binding empty"],
                        ["ADF stationarity tests on debt ratios (B3)", "Planned — diagnostic only"],
                        ["Rolling-window sensitivity grid (C3, K1)",   "Phase 3 back-test"],
                        ["Expanding-window Z-scores for back-test (C4)", "✅ Built — indicators/backtest.py replays on expanding-window shift(1) Z-scores, and the composites_pit table (2026-10-07) publishes the same construction for downstream consumers. See §19"],
                        ["OLS weight calibration (I1)",        "✅ Live — indicators/calibrate.py; advisory, user confirms changes via Importance Editor"],
                        ["Dynamic momentum windows (D2)",      "Phase 3 — requires regime labels as input"],
                        ["Daily EA/KR equity index (Volatility force)",
                         "Deferred 2026-07-05 — no free daily equity feed exists via FRED for the "
                         "Euro Area or Korea; a monthly-return realized-vol proxy is in use instead. "
                         "See docs/Guidance/data_source_wishlist.md."],
                        ["MOVE-equivalent bond volatility",
                         "Deferred 2026-07-05 — no free FRED series confirmed yet for a US bond-market "
                         "volatility index."],
                        ["Credit-spread volatility component",
                         "Deferred 2026-07-05 — buildable in-house (rolling std of existing high-yield "
                         "spread/Treasury-yield signals), just not built yet."],
                        ["ECB/BOK loan-demand series (Credit force, EZ/KR)",
                         "Deferred 2026-07-05 — US side resolved (DRSDCILM confirmed free, pairs with "
                         "existing DRTSCILM); ECB Bank Lending Survey / BoK equivalent unconfirmed."],
                        ["Debt-service-to-consumption / -to-investment ratios (Debt Stress)",
                         "Deferred 2026-07-05 — needs a free consumption (FRED PCE) or investment "
                         "denominator series; not yet sourced."],
                        ["Forward-looking Fed policy expectations (Rate force)",
                         "✅ Closed 2026-07-06 — and closed by REJECTION, not by shipping "
                         "FEDTARMD.  The FOMC dot-plot median is a future-dated forecast "
                         "snapshot, not an observation of anything, so it cannot be a signal "
                         "under this project's contract.  Ray's own pick was built instead: "
                         "policy.rate_expectations = 2y yield − fed funds, which the G3 vintage "
                         "backtest confirmed earns its slot at CONTEXT 0.45 (incremental "
                         "information coefficient +0.15).  Punch item A1, closed."],
                        ["Investment-layer roadmap (regime-conditional returns, factor tilts, dynamic "
                         "risk budgeting, scenario testing)",
                         "Out of scope for this repo — candidate for the separate Allocation Layer "
                         "project. Concrete 5-step roadmap logged in "
                         "docs/Guidance/ray_dalio_review_log.md, punch item #12."],
                    ]
                ),
            ], title="14 · Deferred Items"),

            # 15 ── Revision Log ────────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "15 · Revision Log",
                    [
                        "A running log of methodology changes that alter what a number on this "
                        "dashboard means or how it is computed — as distinct from docs/worklog.md, "
                        "which logs every session at implementation-level detail. Add an entry here "
                        "whenever a change affects a formula, weight, threshold, or classification "
                        "rule described elsewhere on this page, so a reader can see at a glance "
                        "what changed and when without re-deriving it from the source code.",
                    ],
                    tables=[(
                        ["Date", "Change", "Sections affected"],
                        [
                            ["2026-12-12", "**`/signals/inflation` band relabelled, and the gate it is not placed beside it.** The force page drew ±`iz` dashed bands on the inflation composite chart and labelled them \"regime threshold\" in both the banner and the caption. Since 2026-10-08 that band gates nothing — it is a relative-Z reference band, while the chip turns on |inflation − target| in percentage points — so a newcomer reading \"±0.21 regime threshold\" there would take it for the chip rule. The band is now named \"Relative-Z band\", with a tooltip that disowns the chip, and a new **Target gap** banner cell carries the live gap against the ±0.5pp gate. The gate itself cannot be drawn on that chart, whose y-axis is in standard deviations, which is why it is a number rather than a second band. Growth's ±`gz` band keeps the name regime threshold, because there it is the chip's own gate. Finding C2 of the 2026-12-10 audit, deferred there as a design call and resolved on the owner's instruction. Display only; no computation changed.", "8, 15"],
                            ["2026-12-10", "**Documentation audit** (docs/doc_audit_2026-12-10.md). The dashboard went public and the banner on every page now points newcomers at the User Guide, so both that page and this one were audited claim-by-claim against the code. 17 drifted statements were found on /guide and 23 here, the worst being that both pages still described the inflation chip as a dual Z + momentum condition — a rule retired two months earlier. Also corrected here: the stored-quadrant table had Expansion and Inflationary Boom swapped against `_QUADRANT_LABELS`; the §8 dynamic-threshold paragraph said \"ON by default\" and \"off by default\" within one paragraph; the rendered confidence FORMULA was still the retired quadrant-agreement equation; and §11's copy text had said \"Japan is next\" since June. New §19 (limits), and §5 re-titled to separate momentum from breadth. No computation changed.", "1, 5, 7, 8, 11, 14, 15, 17, 19 (new)"],
                            ["2026-10-09", "**Statistical bound established and recorded as a result, not a caveat** (indicators/panel.py). A regime→bond-return relationship CANNOT be demonstrated at conventional significance on this data. Three attempts: one country on overlapping forward windows looked significant and was an artifact of the overlap; independent-episode sampling killed it (the US inflation chip has fired in essentially one macro episode in 43 years); pooling 11 countries looked significant again (t −2.83 / −4.11) until co-movement was accounted for — mean pairwise correlation of monthly bond returns +0.42, so 11 countries are worth **2.1** effective and 4,191 country-months are worth ~800, giving adjusted t of **−1.24 / −1.80**, neither clearing 2. Effect sizes are correctly signed and stable; the evidence to call them real is not there. Use the chips as diagnosis, which is what Ray said they were for. No formula changed — what changed is what the dashboard claims.", "8, 19"],
                            ["2026-10-09", "`signals.surprise` populated (0 → 345k of 368k rows) after passing Ray's incremental-R² gate, with real Philadelphia Fed SPF forecasts wired for growth.unemployment / payrolls / industrial_prod (33% of the US growth basket). **A bug of ours, shipped 2026-10-08 and fixed 2026-10-09:** the SPF industrial-production forecast was on a different index base than INDPRO (ratio 2.08 in 1985-95 → 1.05 today), which made that surprise average −1.84σ. Fixed by chaining growth RATES instead of comparing levels; a regression test now fails if any SPF surprise drifts past 0.5σ. Anything that pulled `signals.surprise` before 2026-10-09 must re-pull.", "3, 19"],
                            ["2026-10-08", "Ray's impulse/persistence taxonomy completed (Ruling 2, same session): the inflation basket is classified into a flexible-price **impulse** and a sticky **persistence** sub-index, published side by side on the Command Center. Completing it surfaced a coverage fact that changes how ten of the fourteen inflation reads should be used: **only the US, Euro Area, UK and South Korea have a persistence member at all** (basket weight share 0.80 / 0.68 / 0.61 / 0.61). The other ten run on headline or annual CPI alone, which is a flexible price, so their inflation composite is a LEADING impulse index rather than a current-state gauge — now stated on the chip itself and in §19. Trimmed-mean measures are deliberately EXCLUDED from the persistence index: they are the external benchmarks the chip audit grades this dashboard against, and making them inputs would make that audit circular.", "7, 8, 11, 19"],
                            ["2026-10-07", "**`*_momentum` renamed `*_breadth`** across all six forces — model field, database column, every internal read, and the UI labels. These were always the SHARE of contributing signals moving in the force's positive direction, never a rate of change, and the old name collided with the genuine month-on-month momentum shown in the same UI. Deliberately unchanged: the per-signal \"Momentum\" direction column and the \"Momentum Z (12mo)\" / \"Δ MoM\" readouts, which ARE momentum. Additive — the `*_momentum` columns are kept and still written with the identical value, so no consumer breaks.", "5"],
                            ["2026-10-06", "Page and navigation consolidation. Three pages were merged away and two renamed, and every retired route is kept as an alias so existing links land on the charts rather than a \"not found\". Fed Monitor absorbed the standalone **Yield Curve** page as its new section ① and the **Central Bank Monitor** as section ⑦ (the one country-reactive section on an otherwise US-only page). **Valuations** merged into the Bubble Gauge page. Case Study Monitor → **Debt Cycle Monitor**; Validator Audit → **Regime Validator** — labels only: module names, routes and nav ids are unchanged on purpose.", "17"],
                            ["2026-10-08", "**Inflation chip re-anchored to the central bank TARGET.** The gate is now |inflation − target| beyond ±`bands.tolerance_pp` (0.5pp), held for `sustained_months`, from `indicators.inflation_anchor.gap_series`. The relative-Z gate and the `im` momentum gate are both retired, and the `im` slider is removed. Ray's 2026-10-03 Ruling 1, built then but wired only to a display card until now: \"inflation has a target... that\'s the anchor\", and growth and inflation \"are different animals and must not share a framework\". The momentum gate only ever stood in for a level gate that did not work — `dyn_iz` was pinned at its 0.15σ floor for 10 of 14 countries while typical |inflation Z| ran 2.3–4.6× that, so the level cleared in 85% of months and momentum did 64 of the 82 percentage points of gating. Measured effect: the inflation chip goes from 18% to 67% of months decisive, median episode 1.3 → 9.8 months, flip rate 1.9 → 1.4/yr. Growth is unchanged and deliberately still relative. `composites.growth_score` / `inflation_score` are unchanged in value; only the displayed chip moves.", "8, 15"],
                            ["2026-10-08", "**Inflation chip re-anchored to the central bank TARGET.** The gate is now |inflation − target| beyond ±`bands.tolerance_pp` (0.5pp), held for `sustained_months`, from `indicators.inflation_anchor.gap_series`. The relative-Z gate and the `im` momentum gate are both retired, and the `im` slider is removed. Ray's 2026-10-03 Ruling 1, built then but wired only to a display card until now: \"inflation has a target... that\'s the anchor\", and growth and inflation \"are different animals and must not share a framework\". The momentum gate only ever stood in for a level gate that did not work — `dyn_iz` was pinned at its 0.15σ floor for 10 of 14 countries while typical |inflation Z| ran 2.3–4.6× that, so the level cleared in 85% of months and momentum did 64 of the 82 percentage points of gating. Measured effect: the inflation chip goes from 18% to 67% of months decisive, median episode 1.3 → 9.8 months, flip rate 1.9 → 1.4/yr. Growth is unchanged and deliberately still relative. `composites.growth_score` / `inflation_score` are unchanged in value; only the displayed chip moves.", "8, 15"],
                        ["2026-10-07", "`confidence` REDEFINED as **Chip Direction Agreement**, and computed in the pipeline rather than live in the dashboard. It had been measuring agreement with the four-season QUADRANT, derived from a raw `score >= 0` sign split that ignored the regime thresholds entirely — the rule retired on 2026-07-06 when seasons became display-only map geography. It now carries the metric the dashboard actually shows: the share of the basket moving with the chip's heading (the sign of the composite's MoM delta). New per-force `growth_dir_agreement` / `inflation_dir_agreement` columns; `confidence` is their mean. Moving the computation into the engine also fixed two drifts in the dashboard's own version: it measured EVERY signal carrying force=='growth' (19 for the US) rather than the 12 that build the composite, and it never flipped `invert` signals, so a FALLING unemployment rate counted as disagreeing with a RISING growth chip. One implementation, over the same basket the score uses. Historical values changed; METHODOLOGY_VERSION bumped to 2026.10.07 so a consumer can tell this from a change in the world.", "8, 15"],
                            ["2026-10-07", "Published-feed fixes for downstream consumers. (1) New **composites_pit** table — a SECOND composite series alongside `composites`, same baskets and weights but expanding-window shift(1) Z-scores, so a month is scored only against observations strictly before it. `composites` is unchanged and still recomputes all history under the current rule (one consistent lens is the point of a diagnostic); what it cannot ALSO be is as-known-at-the-time, since its Z-scores run against each series' full history. Measured US gap: growth correlates 0.942 and disagrees on sign in 14.6% of months, inflation 0.654 / 24.5%. Read composites_pit for anything FITTED across time. (2) New `methodology_version` + `config_hash` stamps on both tables — manual version keyed to this log, automatic config digest because a manual version never catches an importance-editor edit or a regression recalibration. (3) **`*_momentum` renamed to `*_breadth`** across all six forces: these columns are the SHARE of contributing signals moving in the force's positive direction, never a rate of change — the old name collided with the genuine MoM-delta momentum this project also publishes. UI labels follow (Signals section headers and force-detail banner/card now read Breadth); the per-signal direction column and the Momentum Z (Δ MoM) readouts are unchanged because those ARE momentum. The `*_momentum` DB columns are kept and still written as a deprecated mirror, backfilled across all history, so no consumer breaks. No change to any formula, weight or threshold VALUE.", "15"],
                            ["2026-10-07", "Regime-threshold persistence fixed — returning browsers were running retired classifier rules. The thresholds live in a localStorage store, and every read site did `stored or _DEFAULT_THRESHOLDS` (a whole-dict swap) then `.get(key, <literal>)`, so a key PRESENT in an old stored dict beat the new default outright. Two live consequences: a store written 2026-06-25..2026-10-03 carries im=0.0, which degenerates the inflation chip's momentum gate into a bare sign test (US 2026-10 read Disinflation off a −0.0023 drift instead of Transition); and a store written before 2026-07-09 has no \"dynamic\" key, where five files each guessed a different fallback (charting.py True; command_center / user_guide / audit_benchmarks False; relative_view None) — so ONE browser rendered dynamic and static chips side by side off one dataset, and the flag alone changes a US chip in 132/538 months (25%). Now: every read goes through resolve_thresholds() (one boundary resolve) and thr() (no hand-typed fallbacks anywhere), and the store carries a version stamp, so a value written against older defaults is migrated to the current ones while a choice made under today's rules — im=0.0 or dynamic off included — is honored exactly. Dynamic mode is ON by default for everyone who has not deliberately turned it off since this version. No change to any formula, weight or threshold VALUE.", "8, 15"],
                            ["2026-10-06", "Growth chip made level-gated; momentum demoted to a sub-state (Ray consult + external validation). The growth chip no longer requires ΔMoM > gm — Z beyond ±gz, sustained, is the whole rule. Validated against NBER recession dating (independent of every series ingested here): of 209 months above the growth level gate, ZERO are inside an NBER recession, while the Transition bucket the old rule pushed high-but-flat months into is 23%-within-a-year of one. Momentum moved to a secondary annotation (accelerating / flat / fading, band gm, default 0.05→0.04) shown beside the chip on Command Center and Regime History — kept as an annotation rather than a label because the split only half-reproduces on the Chicago Fed's independently-weighted CFNAI-MA3 (54% sub-state agreement; separation +0.39pp→+0.21pp). The INFLATION chip deliberately keeps its momentum gate (im, unchanged at 0.05): the gate cuts its flip rate 33%→9% and did nothing for growth. Rejected on evidence from the same consult: Ray's fixed level_thresh=0.7 (superseded by his own dynamic vol-scaled thresholds), his volatility-scaled momentum gate (collapses separation to +0.01pp), and his 'tail end of an unsustainable expansion' rationale (flat readings are the FURTHEST of any growth state from the next recession, 77 months median).", "8, 15"],
                            ["2026-08-19", "Ray Dalio consult (debt-growth-vs-income + productivity tactics): (1) new debt_income_spread feature — Spread = DebtGrowthRate − IncomeGrowthRate per sector (household/corporate/government), computed as YoY %-change of the existing debt/GDP ratio signals (no new sourcing needed); reserve-currency (US/EZ/JP) vs other-country tolerance tiers; warning/critical flags surfaced on Command Center, Debt Stress, and Relative Cycles alongside Sovereign Squeeze (kept as a distinct badge, not conflated). (2) ProdScore-vs-Growth-Z divergence read ('Early-stage competitive advantage' / 'Unsustainable-expansion watch') on the Productivity force-detail page and Command Center's Productivity Trend card, reusing the same gz threshold the Growth chip uses. (3) new growth.relative_ulc signal (OECD/IMF REER unit-labor-cost-based index via FRED, verified live for 10/14 countries; CN/IN/BR/ID documented as a gap) feeding a new Relative Cycles competitiveness ranking table.", "9, 7, — (new data lens)"],
                            ["2026-07-18", "Annual-signal carry math fixed (TFP/R&D showed BLANK with current data): per-frequency carry cap A 15→36mo and time-decay hard_drop_months 12→36 (annual obs are stamped at period START and the successor print lands ~26–34mo later — the caps blanked every annual signal for the back half of its natural cycle); new per-binding stale_after_days override for slow publishers (TFP 850d, WB R&D 1100d) so the is_stale flag matches each source's real cadence. Age-decay (grace + half-life) now does the honest down-weighting in between.", "7"],
                            ["2026-07-17", "US data audit: household/corporate debt-to-GDP moved off laggy BIS repackagings to derived Z.1 ratios (CMDEBT/GDP, BCNSDODNS/GDP — corporate concept narrows ~75%→~45%, equilibrium reset 70→43); TFP source Penn World Table→BLS MFPNFBS (2023→2025-current); weekly staleness window 12→18d; fed.custody_holdings (weekly, live) added as the foreign-demand pulse.", "2, 7, 9, 17"],
                            ["2026-07-10", "Fed Monitor page added (/fed) — a US Federal Reserve dashboard from a two-part Digital Ray consult: five sections (short-term cycle, rates-vs-inflation, balance sheet/liquidity, turning points, and MP1→MP2→MP3 late-cycle monetization per 'How Countries Go Broke'). 8 new fed.* FRED series isolated under a 'fed' force (page only, not composites/data-score); 4 of Ray's AI-supplied FRED IDs corrected before binding. See §17.", "17 (new)"],
                            ["2026-07-10", "Composite age-decay made schedule-aware (Digital Ray consult): decay runs on max(0, fill_age − release_grace[freq]) (grace D0/M1/Q4/A14) so a quarterly signal keeps full weight through its normal release window and only decays once overdue — was raw fill-age. Aligns the composite with the is_stale flag and the debt-stress module.", "7"],
                            ["2026-07-10", "Data Confidence badge (§16): per-country + per-force A–D grade from freshness / directness / depth; shown on Global Overview + Command Center. Diagnostic only — does not feed any composite or the regime label.", "16 (new)"],
                            ["2026-07-10", "Rate column + Cycle Health Index compute for all 14 countries via per-country fallbacks (rate: policy → 3m interbank → 10y; inflation: monthly CPI → annual IMF bridge) — were US/EZ-only.", "11, 13"],
                            ["2026-07-10", "Live national data sources: UK ONS, Japan e-Stat, Brazil BCB, Indonesia BPS — UK/JP/BR/ID inflation moved off dead OECD mirrors / IMF bridges to live feeds; data-confidence C→B for UK/JP/ID.", "2, 11"],
                            ["2026-07-07", "Country coverage expanded to 14 economies on Digital-Ray's advice: added Brazil + his top-4 missing commodity/trade hubs (Canada #1, Australia #2, Mexico #3, Indonesia #4) — the set was heavy on debt-cycle pillars and light on the commodity-exporter axis. ~154 new signals; all 5 run the private/sovereign two-vote stage split (BR/ID use a policy rate for the spreads as they have no free bond yield, CA/AU/MX use a live 10y). Ray also flagged Germany/Luxembourg as borderline-redundant with the EZ aggregate (kept, per user request)", "11"],
                            ["2026-07-07", "D4 manual-load infrastructure: drop-folder pattern (MANUAL_DATA_DIR) + pipeline Pass 3.8 for sources with no free API — order.governance (V-Dem liberal-democracy index, 8 countries) + order.geopolitical_risk (GPR country index, 7 countries; LU not in the GPR set) as provider:Manual bindings; missing file = pending SLOT (never a failure), malformed file fails loudly; converters scripts/prepare_vdem.py + prepare_gpr.py; see docs/manual_data.md", "— (new data lens)"],
                            ["2026-07-07", "India + Germany + Luxembourg rollouts: 86 new signals (IN 31 / DE 29 / LU 26) — 306 total across 9 economies; all three carry BIS household+corporate credit so all three run the private/sovereign two-vote stage split; DE = richest non-US dataset (live HICP, Eurostat IP, 2-signal rate basket); LU flagged as financial-center read (credit 420% GDP = intra-group vehicles); IN has live IP + 10y yield (richer than CN)", "11"],
                            ["2026-07-07", "China rollout (Phase 2): 32 signals via WB/IMF harmonized + FRED-mirrored BIS/OECD feeds — BIS 3-sector credit (2nd country with a real private/sovereign stage-vote split), monthly trade as the live growth read, 3m interbank as the only free market rate, CPI on the IMF annual bridge, COFER RMB share; stage = leveraging on both votes", "11"],
                            ["2026-07-06", "Debt-cycle stage classifier made sovereign-aware (Ray ruling): two votes (private/sovereign), headline = worse of the two by severity, debt-stock capped size-weighted mean (90th pct), 70/30 household/gov debt-service blend, refinancing-gap early trigger, independent SOVEREIGN SQUEEZE flag surfaced on Command Center/Debt Stress/Relative Cycles", "9"],
                            ["2026-07-06", "Workbench overlay gained an Independent-axis toggle (TV multiple-price-scales): each series on its own auto-scaled y-axis so a small-range series is not flattened by a large-range one; values read from the unified crosshair; persisted in saved views", "— (display only)"],
                            ["2026-07-06", "Workbench added (/workbench), replacing Chart Overlay + Data Explorer: TV-style omnibox search over all 321 plottable series (signals, composites, debt stress, raw cache), overlay + stacked modes with per-series transforms (raw/rebase/pct-from-start/YoY/Z), synced crosshair, per-series inspector drawer, saved views (JSON) + URL deep links + presets", "— (display only)"],
                            ["2026-07-06", "Fixed the long-standing raw-vs-processed dtype bug (merge_asof datetime64[us] vs [ns]) — the suite's one known failure is gone; 421 tests, zero exclusions", "10"],
                            ["2026-07-06", "UI cleanup: retired the pre-Ray surfaces — standalone Regime Classifier page/engine, Streamlit :8501 proof, TradingView :8503/:8004 SPA (all archived), deprecated composites.yaml deleted; Regime History help panel + agreement labels rewritten to chip language; Weight Audit Monte Carlo now classifies trials by threshold-aware season zones instead of sign quadrants", "8, 12 (display + cleanup)"],
                            ["2026-07-06", "User Guide added (/guide): 9-lesson training course on the Ray-reviewed tools — machine big picture, debt-cycle hook, dials, chips/thresholds/windows, map, stress-vs-stage, productivity/order, diversification, reading routine; live data per lesson; Ray pedagogy pass (3 newcomer traps front-loaded)", "— (education, no formula change)"],
                            ["2026-07-06", "Dynamic thresholds re-paired with the window unification: every call site now computes Ray 7-step thresholds on the ACTIVE (windowed) score series the classifier sees, not full-history columns; Regime Map geometry/lines follow the SELECTED month's dynamic thresholds when stepping back in time; hover labels are per-row (each month judged against its own thresholds)", "8"],
                            ["2026-07-06", "Unification audit (Ray rulings): canonical rolling-window defaults 48m growth / 90m inflation everywhere (rolling composite columns backfilled for ALL countries — were US-only); Command Center honors the sidebar windows; cross-country views normalize every country on the same canonical window", "2, 8"],
                            ["2026-07-06", "Regime Map: four-season names demoted to seasonal-archetype backdrop beyond the ±threshold lines only; inside the band the label is 'Transition — no clear season' (threshold-aware _season_label replaces all sign-based quadrant derivations)", "8"],
                            ["2026-07-06", "Confidence renamed to Chip Direction Agreement: per-force % of signals moving with the chip's heading (sign of composite MoM delta), G/I sub-metrics; legacy quadrant-based definition retired from display", "8"],
                            ["2026-07-06", "United Kingdom rolled out (Phase 2): 27 signals, all 6 force composites, stage classifier (current: squeeze, 0.53 confidence — the strongest stage read of any country) — monthly CPI ages out 2025-03 (IMF bridge covers); volatility is the monthly proxy (no free daily FTSE)", "7 (GB-specific coverage notes)"],
                            ["2026-07-06", "Phase G3 backtest verdicts: direction validation survives ALFRED vintage replay (wrong-direction ~0% on as-known data); rate_expectations keeps its Rate-basket slot at CONTEXT 0.45 (incremental IC +0.15 on fwd bond returns); dynamic thresholds stay opt-in; stage classifier calibration confirmed except late-engaging 2007 squeeze", "7, 8, 9 (validation, no formula change)"],
                            ["2026-07-05", "Japan rolled out (roadmap Phase F): 25 signals, all 6 force composites, stage classifier (current: reflation) — inflation is IMF-annual-bridge-only (no free monthly JP CPI); volatility is true daily Nikkei realized vol", "7 (JP-specific coverage notes)"],
                            ["2026-07-05", "Relative Cycles page added (/relative): per-country regime + stage + order cards and growth/inflation cycle-correlation heatmaps (full history + last 10y) — display-only, no formula changes (roadmap Phase E)", "— (display only)"],
                            ["2026-07-05", "Big-cycle ORDER lens added (roadmap Phase D): order.gini (WB) + order.reserve_currency_share (IMF COFER via new SDMX API) — structural signals, feed no composite; Command Center Big-cycle card live-partial (governance/GPR deferred)", "— (new data lens)"],
                            ["2026-07-05", "Long-term debt-cycle STAGE classifier added (leveraging / squeeze / deleveraging / reflation; 5-feature weighted-condition vote, config-driven thresholds, 3-quarter mode smoothing) — Cycle Stage card + Debt Stress page timeline (roadmap Phase C)", "9"],
                            ["2026-07-05", "Command Center added as the default landing page (/): regime strip with divergence badge, short-cycle lever cards, debt-stress + DSR, productivity-vs-cycle, what-changed feed — display-only synthesis, no formula changes (roadmap Phase CC)", "8, 9 (display only)"],
                            ["2026-07-05", "Productivity Trend promoted to a first-class per-country composite (productivity_score) with its own Signals section and force-detail page overlaying cyclical growth (roadmap Phase B)", "7"],
                            ["2026-07-05", "Credit force: added SLOOS loan-demand (demand side); Rate force: added rate_expectations = 2Y minus fed funds (Ray's pick after the dot-plot proved non-viable) (roadmap Phase A)", "7"],
                            ["2026-07-05", "Regime classifier: added an opt-in dynamic-threshold algorithm (country-vol-scaled + credit/volatility-adjusted, off by default)", "8"],
                            ["2026-07-05", "Documented what actually feeds the regime label (Growth+Inflation direct; Credit indirect via dynamic thresholds; Rate/Volatility/Debt Stress/CHI not in the label) + input-flow diagram", "8"],
                            ["2026-07-05", "Volatility force: restructured into a real basket composite (realized vol + VIX for US, monthly proxy for EZ/KR), replacing the old raw-VIX display", "7"],
                            ["2026-07-05", "Cycle Health Index: conditional growth/rate/inflation weight tilt; nominal/real policy-rate toggle", "13"],
                            ["2026-07-05", "Long-Term Debt Stress: dynamic stock/flow weighting formula; missing-annual-data interpolation; sparse-country minimum-viable component set documented", "9"],
                            ["2026-07-05", "Growth composite: GDP-regression calibration applied to the 9 cyclical signals; 3 long-run productivity-trend signals added", "7"],
                            ["2026-07-05", "Inflation composite: merged 5Y/10Y TIPS breakevens into one blended signal to remove double-counting", "7"],
                            ["2026-06-28", "Global Overview: added the Cycle Health Index (raw + debt-adjusted, adaptive thresholds, freshness decay)", "13"],
                            ["2026-06-26", "Added Rate and Credit force composites with per-signal age-decay half-lives; force detail sub-pages", "7"],
                            ["2026-06-25", "Regime classification restructured from a single 4-quadrant label to two independent Growth/Inflation chips with configurable dual-condition (Z + momentum) thresholds", "8"],
                            ["2026-06-23", "Weight calibration system: importance tiers, force-balance rule, GDP-regression calibration tool, Weight Audit page", "7, 12"],
                            ["2026-06-19", "Long-Term Debt Stress indicator added (7-component composite with staleness decay)", "9"],
                            ["2026-06-18", "Composites engine added: Growth Score, Inflation Score, Regime Quadrant, Confidence, Disequilibrium", "7, 8"],
                        ]
                    )],
                    notes=["See docs/Guidance/ray_dalio_review_log.md for the full session-by-session "
                           "detail behind the 2026-07-05 entries (a systematic review against a Ray "
                           "Dalio AI persona, with a 24-item punch list)."],
                )),
                _p("A running log of methodology changes that alter what a number on this "
                   "dashboard means or how it is computed — as distinct from docs/worklog.md, "
                   "which logs every session at implementation-level detail.  Add an entry here "
                   "whenever a change affects a formula, weight, threshold, or classification rule "
                   "described elsewhere on this page."),
                _table(
                    ["Date", "Change", "Sections affected"],
                    [
                        ["2026-12-12", "**`/signals/inflation` band relabelled, and the gate it is not placed beside it.** The force page drew ±`iz` dashed bands on the inflation composite chart and labelled them \"regime threshold\" in both the banner and the caption. Since 2026-10-08 that band gates nothing — it is a relative-Z reference band, while the chip turns on |inflation − target| in percentage points — so a newcomer reading \"±0.21 regime threshold\" there would take it for the chip rule. The band is now named \"Relative-Z band\", with a tooltip that disowns the chip, and a new **Target gap** banner cell carries the live gap against the ±0.5pp gate. The gate itself cannot be drawn on that chart, whose y-axis is in standard deviations, which is why it is a number rather than a second band. Growth's ±`gz` band keeps the name regime threshold, because there it is the chip's own gate. Finding C2 of the 2026-12-10 audit, deferred there as a design call and resolved on the owner's instruction. Display only; no computation changed.", "8, 15"],
                        ["2026-12-10", "**Documentation audit** (docs/doc_audit_2026-12-10.md). The dashboard went public and the banner on every page now points newcomers at the User Guide, so both that page and this one were audited claim-by-claim against the code. 17 drifted statements were found on /guide and 23 here, the worst being that both pages still described the inflation chip as a dual Z + momentum condition — a rule retired two months earlier. Also corrected here: the stored-quadrant table had Expansion and Inflationary Boom swapped against `_QUADRANT_LABELS`; the §8 dynamic-threshold paragraph said \"ON by default\" and \"off by default\" within one paragraph; the rendered confidence FORMULA was still the retired quadrant-agreement equation; and §11's copy text had said \"Japan is next\" since June. New §19 (limits), and §5 re-titled to separate momentum from breadth. No computation changed.", "1, 5, 7, 8, 11, 14, 15, 17, 19 (new)"],
                        ["2026-10-09", "**Statistical bound established and recorded as a result, not a caveat** (indicators/panel.py). A regime→bond-return relationship CANNOT be demonstrated at conventional significance on this data. Three attempts: one country on overlapping forward windows looked significant and was an artifact of the overlap; independent-episode sampling killed it (the US inflation chip has fired in essentially one macro episode in 43 years); pooling 11 countries looked significant again (t −2.83 / −4.11) until co-movement was accounted for — mean pairwise correlation of monthly bond returns +0.42, so 11 countries are worth **2.1** effective and 4,191 country-months are worth ~800, giving adjusted t of **−1.24 / −1.80**, neither clearing 2. Effect sizes are correctly signed and stable; the evidence to call them real is not there. Use the chips as diagnosis, which is what Ray said they were for. No formula changed — what changed is what the dashboard claims.", "8, 19"],
                        ["2026-10-09", "`signals.surprise` populated (0 → 345k of 368k rows) after passing Ray's incremental-R² gate, with real Philadelphia Fed SPF forecasts wired for growth.unemployment / payrolls / industrial_prod (33% of the US growth basket). **A bug of ours, shipped 2026-10-08 and fixed 2026-10-09:** the SPF industrial-production forecast was on a different index base than INDPRO (ratio 2.08 in 1985-95 → 1.05 today), which made that surprise average −1.84σ. Fixed by chaining growth RATES instead of comparing levels; a regression test now fails if any SPF surprise drifts past 0.5σ. Anything that pulled `signals.surprise` before 2026-10-09 must re-pull.", "3, 19"],
                        ["2026-10-08", "Ray's impulse/persistence taxonomy completed (Ruling 2, same session): the inflation basket is classified into a flexible-price **impulse** and a sticky **persistence** sub-index, published side by side on the Command Center. Completing it surfaced a coverage fact that changes how ten of the fourteen inflation reads should be used: **only the US, Euro Area, UK and South Korea have a persistence member at all** (basket weight share 0.80 / 0.68 / 0.61 / 0.61). The other ten run on headline or annual CPI alone, which is a flexible price, so their inflation composite is a LEADING impulse index rather than a current-state gauge — now stated on the chip itself and in §19. Trimmed-mean measures are deliberately EXCLUDED from the persistence index: they are the external benchmarks the chip audit grades this dashboard against, and making them inputs would make that audit circular.", "7, 8, 11, 19"],
                        ["2026-10-07", "**`*_momentum` renamed `*_breadth`** across all six forces — model field, database column, every internal read, and the UI labels. These were always the SHARE of contributing signals moving in the force's positive direction, never a rate of change, and the old name collided with the genuine month-on-month momentum shown in the same UI. Deliberately unchanged: the per-signal \"Momentum\" direction column and the \"Momentum Z (12mo)\" / \"Δ MoM\" readouts, which ARE momentum. Additive — the `*_momentum` columns are kept and still written with the identical value, so no consumer breaks.", "5"],
                        ["2026-10-06", "Page and navigation consolidation. Three pages were merged away and two renamed, and every retired route is kept as an alias so existing links land on the charts rather than a \"not found\". Fed Monitor absorbed the standalone **Yield Curve** page as its new section ① and the **Central Bank Monitor** as section ⑦ (the one country-reactive section on an otherwise US-only page). **Valuations** merged into the Bubble Gauge page. Case Study Monitor → **Debt Cycle Monitor**; Validator Audit → **Regime Validator** — labels only: module names, routes and nav ids are unchanged on purpose.", "17"],
                        ["2026-08-19", "Ray Dalio consult (debt-growth-vs-income + productivity tactics): (1) new debt_income_spread feature — Spread = DebtGrowthRate − IncomeGrowthRate per sector (household/corporate/government), computed as YoY %-change of the existing debt/GDP ratio signals (no new sourcing needed); reserve-currency (US/EZ/JP) vs other-country tolerance tiers; warning/critical flags surfaced on Command Center, Debt Stress, and Relative Cycles alongside Sovereign Squeeze (kept as a distinct badge, not conflated). (2) ProdScore-vs-Growth-Z divergence read ('Early-stage competitive advantage' / 'Unsustainable-expansion watch') on the Productivity force-detail page and Command Center's Productivity Trend card, reusing the same gz threshold the Growth chip uses. (3) new growth.relative_ulc signal (OECD/IMF REER unit-labor-cost-based index via FRED, verified live for 10/14 countries; CN/IN/BR/ID documented as a gap) feeding a new Relative Cycles competitiveness ranking table.", "9, 7, — (new data lens)"],
                        ["2026-07-10", "Fed Monitor page added (/fed) — a US Federal Reserve dashboard from a two-part Digital Ray consult: five sections (short-term cycle, rates-vs-inflation, balance sheet/liquidity, turning points, and MP1→MP2→MP3 late-cycle monetization per 'How Countries Go Broke'). 8 new fed.* FRED series isolated under a 'fed' force so they feed the page only, NOT the composites or data-confidence score; 4 of Ray's AI-supplied FRED IDs were verified/corrected before binding. See §17.", "17 (new)"],
                        ["2026-07-10", "Composite age-decay made schedule-aware (Digital Ray consult): decay now runs on max(0, fill_age − release_grace[freq]) with grace D0/M1/Q4/A14, so a lower-frequency signal (e.g. quarterly GDP) keeps FULL weight through its normal release window and only decays once genuinely overdue — was raw fill-age (pure recency). Aligns the growth/inflation composite with the is_stale flag and the debt-stress module.", "7"],
                        ["2026-07-10", "Data Confidence badge added (§16): per-country + per-force A–D grade from freshness (is_stale + age), directness (proxy/constructed) and depth (basket size, thin baskets capped); shown on Global Overview (chip per country) and Command Center (header chip + per-force caveat on the Growth/Inflation dials). Diagnostic only — does NOT feed any composite or the regime label.", "16 (new)"],
                        ["2026-07-10", "Rate column + Cycle Health Index now compute for all 14 countries via per-country fallbacks (rate: policy → 3m interbank → 10y yield; inflation: monthly CPI → annual IMF bridge for JP) — were US/EZ-only.", "11, 13"],
                        ["2026-07-10", "Live national data sources added: UK ONS (CPI/retail/IP/unemployment; free, unregistered), Japan e-Stat (monthly CPI; free operator key), Brazil BCB SGS (IPCA/PNAD/Selic; no key), Indonesia BPS (CPI; free operator key). UK/JP/BR/ID inflation moved off dead OECD mirrors / annual IMF bridges to live feeds; data-confidence C→B for UK/JP/ID, stronger-B for BR.", "2, 11"],
                        ["2026-07-07", "Country coverage expanded to 14 economies on Digital-Ray's advice: added Brazil + his top-4 missing commodity/trade hubs (Canada #1, Australia #2, Mexico #3, Indonesia #4) — the set was heavy on debt-cycle pillars and light on the commodity-exporter axis. ~154 new signals; all 5 run the private/sovereign two-vote stage split (BR/ID use a policy rate for the spreads as they have no free bond yield, CA/AU/MX use a live 10y). Ray also flagged Germany/Luxembourg as borderline-redundant with the EZ aggregate (kept, per user request)", "11"],
                            ["2026-07-07", "D4 manual-load infrastructure: drop-folder pattern (MANUAL_DATA_DIR) + pipeline Pass 3.8 for sources with no free API — order.governance (V-Dem liberal-democracy index, 8 countries) + order.geopolitical_risk (GPR country index, 7 countries; LU not in the GPR set) as provider:Manual bindings; missing file = pending SLOT (never a failure), malformed file fails loudly; converters scripts/prepare_vdem.py + prepare_gpr.py; see docs/manual_data.md", "— (new data lens)"],
                            ["2026-07-07", "India + Germany + Luxembourg rollouts: 86 new signals (IN 31 / DE 29 / LU 26) — 306 total across 9 economies; all three carry BIS household+corporate credit so all three run the private/sovereign two-vote stage split; DE = richest non-US dataset (live HICP, Eurostat IP, 2-signal rate basket); LU flagged as financial-center read (credit 420% GDP = intra-group vehicles); IN has live IP + 10y yield (richer than CN)", "11"],
                            ["2026-07-07", "China rollout (Phase 2): 32 signals via WB/IMF harmonized + FRED-mirrored BIS/OECD feeds — BIS 3-sector credit (2nd country with a real private/sovereign stage-vote split), monthly trade as the live growth read, 3m interbank as the only free market rate, CPI on the IMF annual bridge, COFER RMB share; stage = leveraging on both votes", "11"],
                            ["2026-07-06", "Debt-cycle stage classifier made sovereign-aware (Ray ruling): two votes (private/sovereign), headline = worse of the two by severity, debt-stock capped size-weighted mean (90th pct), 70/30 household/gov debt-service blend, refinancing-gap early trigger, independent SOVEREIGN SQUEEZE flag surfaced on Command Center/Debt Stress/Relative Cycles", "9"],
                        ["2026-07-06", "Workbench overlay gained an Independent-axis toggle (TV multiple-price-scales): each series on its own auto-scaled y-axis so a small-range series is not flattened by a large-range one; values read from the unified crosshair; persisted in saved views", "— (display only)"],
                        ["2026-07-06", "Workbench added (/workbench), replacing Chart Overlay + Data Explorer: TV-style omnibox search over all 321 plottable series (signals, composites, debt stress, raw cache), overlay + stacked modes with per-series transforms (raw/rebase/pct-from-start/YoY/Z), synced crosshair, per-series inspector drawer, saved views (JSON) + URL deep links + presets", "— (display only)"],
                        ["2026-07-06", "Fixed the long-standing raw-vs-processed dtype bug (merge_asof datetime64[us] vs [ns]) — the suite's one known failure is gone; 421 tests, zero exclusions", "10"],
                        ["2026-07-06", "UI cleanup: retired the pre-Ray surfaces — standalone Regime Classifier page/engine, Streamlit :8501 proof, TradingView :8503/:8004 SPA (all archived), deprecated composites.yaml deleted; Regime History help panel + agreement labels rewritten to chip language; Weight Audit Monte Carlo now classifies trials by threshold-aware season zones instead of sign quadrants", "8, 12 (display + cleanup)"],
                        ["2026-07-06", "User Guide added (/guide): 9-lesson training course on the Ray-reviewed tools — machine big picture, debt-cycle hook, dials, chips/thresholds/windows, map, stress-vs-stage, productivity/order, diversification, reading routine; live data per lesson; Ray pedagogy pass (3 newcomer traps front-loaded)", "— (education, no formula change)"],
                        ["2026-07-06", "Dynamic thresholds re-paired with the window unification: every call site now computes Ray 7-step thresholds on the ACTIVE (windowed) score series the classifier sees, not full-history columns; Regime Map geometry/lines follow the SELECTED month's dynamic thresholds when stepping back in time; hover labels are per-row (each month judged against its own thresholds)", "8"],
                        ["2026-07-06", "Unification audit (Ray rulings): canonical rolling-window defaults 48m growth / 90m inflation everywhere (rolling composite columns backfilled for ALL countries — were US-only); Command Center honors the sidebar windows; cross-country views normalize every country on the same canonical window", "2, 8"],
                        ["2026-07-06", "Regime Map: four-season names demoted to seasonal-archetype backdrop beyond the ±threshold lines only; inside the band the label is 'Transition — no clear season' (threshold-aware _season_label replaces all sign-based quadrant derivations)", "8"],
                        ["2026-07-06", "Confidence renamed to Chip Direction Agreement: per-force % of signals moving with the chip's heading (sign of composite MoM delta), G/I sub-metrics; legacy quadrant-based definition retired from display", "8"],
                        ["2026-07-06", "United Kingdom rolled out (Phase 2): 27 signals, all 6 force composites, stage classifier (current: squeeze, 0.53 confidence — the strongest stage read of any country) — monthly CPI ages out 2025-03 (IMF bridge covers); volatility is the monthly proxy (no free daily FTSE)", "7 (GB-specific coverage notes)"],
                        ["2026-07-06", "Phase G3 backtest verdicts: direction validation survives ALFRED vintage replay (wrong-direction ~0% on as-known data); rate_expectations keeps its Rate-basket slot at CONTEXT 0.45 (incremental IC +0.15 on fwd bond returns); dynamic thresholds stay opt-in; stage classifier calibration confirmed except late-engaging 2007 squeeze", "7, 8, 9 (validation, no formula change)"],
                        ["2026-07-05", "Japan rolled out (roadmap Phase F): 25 signals, all 6 force composites, stage classifier (current: reflation) — inflation is IMF-annual-bridge-only (no free monthly JP CPI); volatility is true daily Nikkei realized vol", "7 (JP-specific coverage notes)"],
                        ["2026-07-05", "Relative Cycles page added (/relative): per-country regime + stage + order cards and growth/inflation cycle-correlation heatmaps (full history + last 10y) — display-only, no formula changes (roadmap Phase E)", "— (display only)"],
                        ["2026-07-05", "Big-cycle ORDER lens added (roadmap Phase D): order.gini (WB) + order.reserve_currency_share (IMF COFER via new SDMX API) — structural signals, feed no composite; Command Center Big-cycle card live-partial (governance/GPR deferred)", "— (new data lens)"],
                        ["2026-07-05", "Long-term debt-cycle STAGE classifier added (leveraging / squeeze / deleveraging / reflation; 5-feature weighted-condition vote, config-driven thresholds, 3-quarter mode smoothing) — Cycle Stage card + Debt Stress page timeline (roadmap Phase C)", "9"],
                        ["2026-07-05", "Command Center added as the default landing page (/): regime strip with divergence badge, short-cycle lever cards, debt-stress + DSR, productivity-vs-cycle, what-changed feed — display-only synthesis, no formula changes (roadmap Phase CC)", "8, 9 (display only)"],
                        ["2026-07-05", "Productivity Trend promoted to a first-class per-country composite (productivity_score) with its own Signals section and force-detail page overlaying cyclical growth (roadmap Phase B)", "7"],
                        ["2026-07-05", "Credit force: added SLOOS loan-demand (demand side); Rate force: added rate_expectations = 2Y minus fed funds (Ray's pick after the dot-plot proved non-viable) (roadmap Phase A)", "7"],
                        ["2026-07-05", "Regime classifier: added an opt-in dynamic-threshold algorithm (country-vol-scaled + credit/volatility-adjusted, off by default)", "8"],
                        ["2026-07-05", "Documented what actually feeds the regime label (Growth+Inflation direct; Credit indirect via dynamic thresholds; Rate/Volatility/Debt Stress/CHI not in the label) + input-flow diagram", "8"],
                        ["2026-07-05", "Volatility force: restructured into a real basket composite (realized vol + VIX for US, monthly proxy for EZ/KR), replacing the old raw-VIX display", "7"],
                        ["2026-07-05", "Cycle Health Index: conditional growth/rate/inflation weight tilt; nominal/real policy-rate toggle", "13"],
                        ["2026-07-05", "Long-Term Debt Stress: dynamic stock/flow weighting formula; missing-annual-data interpolation; sparse-country minimum-viable component set documented", "9"],
                        ["2026-07-05", "Growth composite: GDP-regression calibration applied to the 9 cyclical signals; 3 long-run productivity-trend signals added", "7"],
                        ["2026-07-05", "Inflation composite: merged 5Y/10Y TIPS breakevens into one blended signal to remove double-counting", "7"],
                        ["2026-06-28", "Global Overview: added the Cycle Health Index (raw + debt-adjusted, adaptive thresholds, freshness decay)", "13"],
                        ["2026-06-26", "Added Rate and Credit force composites with per-signal age-decay half-lives; force detail sub-pages", "7"],
                        ["2026-06-25", "Regime classification restructured from a single 4-quadrant label to two independent Growth/Inflation chips with configurable dual-condition (Z + momentum) thresholds", "8"],
                        ["2026-06-23", "Weight calibration system: importance tiers, force-balance rule, GDP-regression calibration tool, Weight Audit page", "7, 12"],
                        ["2026-06-19", "Long-Term Debt Stress indicator added (7-component composite with staleness decay)", "9"],
                        ["2026-06-18", "Composites engine added: Growth Score, Inflation Score, Regime Quadrant, Confidence, Disequilibrium", "7, 8"],
                    ]
                ),
                _note("See docs/Guidance/ray_dalio_review_log.md for the full session-by-session "
                      "detail behind the 2026-07-05 entries (a systematic review against a Ray "
                      "Dalio AI persona, with a 24-item punch list)."),
            ], title="15 · Revision Log"),

            # 16 ── Data Confidence Score ───────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "16 · Data Confidence Score",
                    [
                        "A diagnostic is only as trustworthy as the data under it. Every country "
                        "carries an A–D 'Data Confidence' grade — overall and per force — computed "
                        "from three properties already tracked on each signal. It is DISPLAY ONLY: "
                        "it does not feed any composite, the regime label, the stage classifier, or "
                        "the CHI. It is shown as a chip after each country on the Global Overview "
                        "and as a header chip plus a per-force caveat on the Command Center dials "
                        "(e.g. 'C · 5 signals · 4 stale, 2 proxy').",
                        "Per scored force (growth / inflation / rate / credit) the 0–100 score is a "
                        "weighted blend of three factors; the country's overall grade is the "
                        "weighted average across those forces (growth + inflation weighted most).",
                    ],
                    tables=[(
                        ["Factor", "Weight", "How it's measured"],
                        [
                            ["Freshness", "0.45", "Fraction of active signals that are current. is_stale=false → 1.0; stale is graded by age (≤12mo 0.5, ≤24mo 0.25, older 0.1) so a normal lag isn't punished like an abandoned feed"],
                            ["Directness", "0.30", "Fraction that are native data, not is_proxy / is_constructed (proxy = 0.5); low_history applies a small extra penalty"],
                            ["Depth", "0.25", "min(n_signals / 5, 1) — a read on 2 signals is shakier than one on 8"],
                        ]
                    ), (
                        ["Score", "Grade", "Reading"],
                        [
                            ["≥ 85", "A", "High confidence — rich, fresh, native"],
                            ["70–84", "B", "Good"],
                            ["55–69", "C", "Thin / stale / proxy-reliant"],
                            ["< 55", "D", "Low confidence"],
                        ]
                    )],
                    notes=[
                        "Thin baskets are capped: a force with only 1 signal can score at most C; "
                        "with 2, at most B — no matter how fresh, a one-signal read can't be "
                        "high-confidence.",
                        "Grades are relative and honest: today US/EZ = A (rich native data), most "
                        "others B/C. Registering national-source API keys (e-Stat, BoK, BPS) or "
                        "finding live feeds upgrades the affected countries by replacing stale/proxy "
                        "stand-ins.",
                    ],
                )),
                _p("Every country carries an A–D 'Data Confidence' grade — overall and per force — "
                   "computed from freshness (is_stale + age), directness (proxy/constructed) and "
                   "depth (basket size). DISPLAY ONLY: it does not feed any composite, the regime "
                   "label, the stage classifier or the CHI. Shown as a chip on the Global Overview "
                   "and a header chip + per-force caveat on the Command Center dials."),
                _table(
                    ["Factor", "Weight", "How it's measured"],
                    [
                        ["Freshness", "0.45", "Fraction current (is_stale=false → 1.0; stale graded by age: ≤12mo 0.5, ≤24mo 0.25, older 0.1)"],
                        ["Directness", "0.30", "Fraction native, not proxy/constructed (proxy → 0.5); low_history a small extra penalty"],
                        ["Depth", "0.25", "min(n / 5, 1); thin baskets capped (1 signal ≤ C, 2 ≤ B)"],
                    ]
                ),
                _table(
                    ["Score", "Grade"],
                    [["≥ 85", "A"], ["70–84", "B"], ["55–69", "C"], ["< 55", "D"]]
                ),
                _note("Source: dashboard/data_score.py. Diagnostic only — it grades how much to "
                      "trust each read, and never changes a read."),
            ], title="16 · Data Confidence Score"),

            # 17 ── Fed Monitor ─────────────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "17 · Fed Monitor  (US, /fed)",
                    [
                        "A US Federal Reserve monitoring dashboard built from a two-part Digital Ray "
                        "consult (logged in docs/Guidance/ray_dalio_review_log.md, 2026-07-10). It "
                        "curates signals we already ingest plus 8 new fed.* series into five "
                        "sections of time-series charts, each with the current value and Ray's "
                        "named threshold. The fed.* series are isolated under a 'fed' force so they "
                        "feed THIS PAGE ONLY — not the growth/inflation composites, the regime "
                        "label, or the Data Confidence score.",
                        "The fifth section is the heart of Ray's 'How Countries Go Broke' work: the "
                        "MP1 → MP2 → MP3 progression (interest-rate policy → QE/printing → outright "
                        "debt monetization). The tell for the dangerous turn isn't QE itself — it's "
                        "QE done to fund the government and cap yields rather than to stimulate.",
                    ],
                    tables=[(
                        ["Section", "Key signals & Ray's thresholds"],
                        [
                            ["1 Short-term cycle", "Fed funds; real policy rate (>0 tight, <0 easy); 2y−funds expectations; 2y/10y slope (inversion leads recession); SLOOS; corporate spread"],
                            ["2 Rates vs inflation", "Real rate; 5y5y forward inflation vs 2% (behind/ahead); core PCE; breakevens"],
                            ["3 Balance sheet / liquidity", "Fed assets YoY (QE/QT); Fed Treasury holdings; bank reserves; ON RRP (near-zero = QT bites reserves)"],
                            ["4 Turning points", "2y/10y inversion; real rate crossing 0; reserves/GDP ≈ 7% scarcity; 10y ACM term premium; HY-spread compression"],
                            ["⑥ Late-cycle monetization", "Fed share of marketable debt (>20-25% & rising); Fed % of net new issuance (>30-40%); remittances/deferred asset (<0 = Fed losses); foreign share (falling); federal interest ÷ revenue (>15-20% danger)"],
                            ["⑦ Central bank balance sheets", "The one country-reactive section on an otherwise hardcoded-US page: US / Euro Area / Japan, the three central banks with a live free source. Absorbed the standalone /central-bank page 2026-10-06; GB has no live free balance-sheet series"],
                        ]
                    )],
                    notes=[
                        "8 new fed.* FRED series: bank reserves (TOTRESNS), ON RRP (RRPONTSYD), 5y5y "
                        "forward (T5YIFR), Fed Treasury holdings (TREAST), marketable debt "
                        "(MVMTD027MNFRBDAL), remittances/deferred asset (RESPPLLOPNWW), foreign "
                        "holdings (FDHBFIN), 10y term premium (THREEFYTP10 — the ACM/Kim-Wright "
                        "estimate, FRED-mirrored). Fed share, foreign share, reserves/GDP, federal "
                        "interest/revenue and net-issuance share are computed inline on the page.",
                        "Per our 'never invent series IDs' rule, all IDs were verified against FRED "
                        "before binding — which caught FOUR wrong IDs in Ray's AI output (Fed "
                        "Treasuries is TREAST not WSHOMCB (MBS); the 10y real yield is DFII10 not "
                        "T10YFF (a spread); etc.).",
                        "digitalray.ai output is an AI approximation of Ray Dalio's framework, not "
                        "vetted by Ray Dalio.",
                    ],
                )),
                _p("A US Federal Reserve dashboard (/fed) from a Digital Ray consult: seven sections "
                   "of time-series charts — short-term cycle, rates-vs-inflation, balance "
                   "sheet/liquidity, turning points, and MP1→MP2→MP3 late-cycle monetization (the "
                   "'How Countries Go Broke' panel). Curates existing signals + 8 new fed.* series "
                   "(isolated 'fed' force — page only, not the composites/regime/data-score)."),
                _table(
                    ["Section", "Key signals & Ray's thresholds"],
                    [
                        ["① Yield curve", "Full term structure today; 10y−2y through time. Absorbed the standalone /yield-curve page 2026-10-06"],
                        ["② Short-term cycle", "Fed funds vs 2y Treasury; real policy rate; 2y−funds; 2y/10y slope; SLOOS; corp spread"],
                        ["③ Rates vs inflation", "Real rate; 5y5y forward vs 2%; core PCE; breakevens"],
                        ["④ Balance sheet / liquidity", "Fed assets YoY; Fed Treasury holdings; reserves; ON RRP"],
                        ["⑤ Turning points", "2y/10y inversion; real rate crossing 0; reserves/GDP ≈ 7%; 10y term premium; HY spread"],
                        ["⑥ Late-cycle monetization", "Fed share of debt (>20-25%); Fed % of net new issuance (>30-40%); remittances/deferred asset (<0); foreign share; federal interest/revenue (>15-20%)"],
                        ["⑦ Central bank balance sheets", "The one section that follows the country selector — US / Euro Area / Japan. Absorbed the standalone /central-bank page 2026-10-06. The Bank of England has no live free balance-sheet source: every FRED series for it is discontinued or years stale, which is a genuine gap"],
                    ]
                ),
                _note("Source: dashboard/fed_monitor.py + 8 fed.* bindings. All FRED IDs verified "
                      "(4 of Ray's AI-supplied IDs were wrong and corrected). digitalray.ai output "
                      "is an AI approximation of Dalio's framework, not vetted by Ray Dalio."),
            ], title="17 · Fed Monitor"),

            # 18 ── Market Expectations ─────────────────────────────────────────
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "18 · Market Expectations  (US, /market-expectations)",
                    [
                        "A market-implied expectations lens from a Digital Ray consult "
                        "(docs/Guidance/ray_dalio_review_log.md, 2026-07-15). Ray's point: the "
                        "market continuously prices in future growth and inflation, and every asset "
                        "is valued off the discount rate — so you can read those expectations "
                        "straight off Treasury and TIPS yields.",
                        "The core identity is the discount-rate decomposition: a nominal Treasury "
                        "yield = the real (TIPS) yield + breakeven inflation. Breakeven = nominal − "
                        "TIPS; market-implied inflation E(π) ≈ breakeven − inflation risk premium; "
                        "and the real (TIPS) yield is Ray's proxy for real-growth expectations. Six "
                        "isolated market.* FRED series feed THIS PAGE ONLY — not the composites, the "
                        "regime label, the stage classifier, or the Data Confidence score.",
                    ],
                    tables=[(
                        ["Gauge", "Formula", "FRED series"],
                        [
                            ["Nominal discount rate", "the Treasury yield itself", "DGS5, DGS10"],
                            ["Real rate (growth signal)", "the TIPS yield (direct)", "DFII5, DFII10"],
                            ["Breakeven inflation", "nominal − TIPS (same maturity)", "T5YIE, T10YIE (= DGS − DFII)"],
                            ["Inflation expectations E(π)", "breakeven − risk premium (≈ breakeven)", "T5YIE, T10YIE"],
                            ["1y expected inflation", "Cleveland-Fed model, direct", "EXPINF1YR"],
                            ["Expectations-curve slope", "10y − 5y breakeven", "T10YIE − T5YIE"],
                            ["The 2×2 read", "3-month Δ breakeven vs Δ real yield", "T10YIE, DFII10"],
                        ]
                    )],
                    notes=[
                        "Reading (Ray's illustrative thresholds): 5y breakeven 2–3% moderate, >3.5% "
                        "concern, <1.5% deflation risk; real yield ~0–1% typical, >1% restrictive, "
                        "<0 weak-growth/deflation; BEI slope positive = inflation building later, "
                        "negative = near-term shock fading. The 2×2: Δbreakeven↑ & Δreal↑ = inflation "
                        "and growth expectations both rising (tightening); ↑/↓ = stagflation-lean; "
                        "↓/↑ = disinflation with firm growth; ↓/↓ = easing.",
                        "Overlaps existing signals (inflation.breakeven_avg, policy.real_fed_funds, "
                        "fed.fwd_inflation_5y5y, fed.term_premium_10y) but adds the decomposition "
                        "view, standalone market real yields, the 1y expectation, the BEI-curve "
                        "slope, and the 2×2 diagnostic. FRED IDs verified per the house rule — the "
                        "check caught that DFII2 (2y TIPS) doesn't exist, so the term-premium leg "
                        "uses the ACM series (fed.term_premium_10y) instead.",
                        "digitalray.ai output is an AI approximation of Ray Dalio's framework, not "
                        "vetted by Ray Dalio.",
                    ],
                )),
                _p("A market-implied expectations page (/market-expectations) from a Digital Ray "
                   "consult: the discount-rate decomposition (nominal = real + breakeven), the "
                   "inflation-expectations curve (1y/5y/10y), market real yields, the BEI-curve "
                   "slope, and Ray's Breakeven×Real-Yield 2×2 read. Six isolated market.* FRED "
                   "series — page only, not the composites/regime/stage/data-score."),
                _table(
                    ["Gauge", "Formula", "FRED series"],
                    [
                        ["Nominal discount rate", "Treasury yield", "DGS5, DGS10"],
                        ["Real rate (growth signal)", "TIPS yield", "DFII5, DFII10"],
                        ["Breakeven inflation", "nominal − TIPS", "T5YIE, T10YIE"],
                        ["1y expected inflation", "Cleveland-Fed model", "EXPINF1YR"],
                        ["Expectations-curve slope", "10y − 5y breakeven", "T10YIE − T5YIE"],
                        ["2×2 read", "3m Δ breakeven vs Δ real yield", "T10YIE, DFII10"],
                    ]
                ),
                _note("Source: dashboard/market_expectations.py + 7 market.* bindings. All FRED IDs "
                      "verified. digitalray.ai output is an AI approximation of Dalio's framework, "
                      "not vetted by Ray Dalio."),
            ], title="18 · Market Expectations"),

            # 19 ── Limits ──────────────────────────────────────────────────────
            # Added 2026-12-10 with the documentation audit. Every section above
            # documents what the machine computes; nothing documented what it has
            # NOT been shown to do, which on a public site is the omission that
            # can actually mislead. Sources are named per claim.
            dbc.AccordionItem([
                _copy_btn(_section_text(
                    "19 · Limits of This Methodology",
                    [
                        "Every section above says what the machine computes. This one says what "
                        "it has NOT been shown to do, and what its numbers must not be used for. "
                        "These are findings with measurements behind them, not disclaimers.",

                        "1 - NO DEMONSTRATED RELATIONSHIP TO ASSET RETURNS. A regime->bond-return "
                        "relationship cannot be demonstrated at conventional statistical "
                        "significance on this data. It was tested three ways in October 2026 "
                        "(indicators/panel.py, indicators/backtest_g3.py). (a) One country on "
                        "overlapping forward windows produced a significant result, and it was an "
                        "artifact of the overlap - the same months counted many times. "
                        "(b) Sampling independent episodes killed it: the US inflation chip has "
                        "fired in essentially one macro episode in 43 years, and one episode is "
                        "one observation. Ray's own bar for this kind of claim is 10-15 "
                        "independent occurrences. (c) Pooling 11 countries looked significant "
                        "again - t of -2.83 and -4.11, comfortably past the usual bar of 2 - "
                        "until co-movement was accounted for. Mean pairwise correlation of "
                        "monthly bond returns across the panel is +0.42, so the 11 countries are "
                        "worth about 2.1 independent ones and the 4,191 country-months are worth "
                        "roughly 800. Corrected, t falls to -1.24 and -1.80. Neither clears 2. "
                        "The effect sizes come out correctly signed and stable across "
                        "specifications, which is encouraging; the evidence to call them real is "
                        "not there.",

                        "The general lesson, which applies to any macro panel: a large sample of "
                        "correlated observations is a small sample. Anyone quoting a t-statistic "
                        "computed on ~5,000 country-months of macro data is overstating their "
                        "evidence by roughly the square root of five. This project did it and had "
                        "to withdraw it.",

                        "WHAT THE CHIPS ARE FOR: diagnosis - knowing where in the machine you "
                        "are. That is a different and more modest claim than prediction, and it "
                        "is the claim this dashboard makes.",

                        "2 - A STATE IS NOT AN ENVIRONMENT. The regime chip reports a STATE: a "
                        "LEVEL - where is the economy now, relative to where it should be. A "
                        "level legitimately has a middle, which is why Transition exists and is "
                        "the modal reading. The All-Weather four-box framework (see the Assets by "
                        "Environment page) reports an ENVIRONMENT: a DEVIATION - did growth or "
                        "inflation come in above or below what was already priced. A deviation "
                        "structurally cannot have a middle, because the sign of a continuous "
                        "variable is positive or negative with probability 1; that is why the "
                        "four boxes cover 100% of months and no Transition can appear in them. "
                        "Both readings are correct and they answer different questions. RULE: "
                        "never call both of them a 'regime', never use the chip as a beta input, "
                        "and never display a box as 'what regime are we in'. Prices already embed "
                        "the expected level - a bond does not care that inflation is 3%, it cares "
                        "that inflation came in above the 3% that was already discounted. Measured "
                        "confirmation on gold, which is not mechanically tied to any of these "
                        "regressors: the level is the WEAKEST of the three bases (R-squared 0.011 "
                        "level, 0.022 change, 0.018 discounted), which is exactly what 'the level "
                        "is the discounted part' predicts. Full reasoning: "
                        "docs/Guidance/regime_state_vs_environment_2026-10-08.md.",

                        "3 - `composites` IS NOT POINT-IN-TIME; `composites_pit` IS. The "
                        "`composites` table is deliberately rewritten in full on every pipeline "
                        "run, so that when a threshold, weight or formula changes, ALL of history "
                        "is re-read under the current rule and every month is comparable with "
                        "every other month. That is correct for reading the machine and it is not "
                        "changing. It is wrong for fitting a model across time, for two separate "
                        "reasons: a past row is not stable, and a full-history Z-score is "
                        "statistical look-ahead (a 2010 row is scored against a distribution that "
                        "runs through today). `composites_pit` carries the same baskets and "
                        "weights on expanding-window shift(1) Z-scores, so each month is scored "
                        "only against observations strictly before it. The two differ "
                        "materially: for the US, growth correlation 0.942 with the sign "
                        "disagreeing in 14.6% of months, and inflation correlation 0.654 with the "
                        "sign disagreeing in 24.5%. RULE: read `composites_pit` for anything "
                        "FITTED across time, `composites` for reading the machine. Neither is "
                        "vintage-corrected. Both carry a `methodology_version` and a `config_hash` "
                        "so a consumer can tell 'the world changed' from 'the Indicators Machine "
                        "changed its mind'. See docs/consumer_contract.md.",

                        "4 - TEN OF FOURTEEN INFLATION COMPOSITES ARE A LEADING INDICATOR, NOT A "
                        "MEASUREMENT. Ray's taxonomy (2026-10-03, Ruling 2) splits inflation into "
                        "a flexible-price IMPULSE and a sticky PERSISTENCE. Only the US, Euro "
                        "Area, UK and South Korea have a persistence member in their basket at "
                        "all - a core or wage measure - with basket weight shares of 0.80, 0.68, "
                        "0.61 and 0.61. The other ten (Japan, China, India, Germany, Luxembourg, "
                        "Brazil, Canada, Australia, Mexico, Indonesia) run on headline or annual "
                        "CPI alone, which is a flexible price, for the plain reason that free "
                        "data for the others does not exist. A flexible-price index turns earlier "
                        "than a core-weighted one: in Ray's own framing that half-year lead is 'a "
                        "feature, not a bug', but it means such an index LEADS the trend rather "
                        "than measuring where the trend is now. The Command Center says so on the "
                        "chip. Note this is a statement about the composite, not about the chip's "
                        "gate, which is anchored to target for all fourteen.",

                        "5 - REVISIONS ARE ONLY MODELLED FOR THE US. Point-in-time VINTAGES - "
                        "what a number looked like before the statistical agency revised it - are "
                        "available from FRED/ALFRED only, which in practice means US series. "
                        "Every other country is read on latest-revised data and carries "
                        "vintage_available=false. A backtest on revised data flatters itself; the "
                        "G3 vintage replay (US only) is the one place this project has tested "
                        "against as-known data.",

                        "6 - FOUR COMPOSITES ARE TOO FLAT TO FIT A BETA TO. A "
                        "composite_variance_flags check warns that the Brazil, Mexico, Indonesia "
                        "and China inflation composites have standard deviations of 0.016-0.177, "
                        "which is too little variation to support a fitted coefficient. They are "
                        "fine to read; they are not fine to regress against.",
                    ],
                    tables=[(
                        ["Claim", "Status", "Where the measurement lives"],
                        [
                            ["The chips describe where the economy is", "Supported - and it is what they are for", "Sections 7-8; Regime Validator page"],
                            ["The chips predict asset returns", "NOT demonstrated at conventional significance, even pooled across 11 countries", "indicators/panel.py; indicators/backtest_g3.py"],
                            ["The chips rarely point the wrong DIRECTION", "Supported on US vintage data (wrong-direction ~0%)", "docs/backtests/pit_regime_backtest_g3_us.md"],
                            ["A chip can serve as an All-Weather environment input", "NO - a state is a level, an environment is a deviation", "docs/Guidance/regime_state_vs_environment_2026-10-08.md"],
                            ["`composites` rows are stable over time", "NO - by design. Use `composites_pit` for anything fitted", "docs/consumer_contract.md"],
                            ["Every country's inflation composite measures current inflation", "NO - ten of fourteen are flexible-price only, so they lead", "indicators/inflation_anchor.basket_split_composition"],
                            ["Any country's data is revision-corrected", "US only", "Section 2; indicators/backtest_g3.py"],
                        ]
                    )],
                    notes=[
                        "None of this is a reason to distrust the dashboard. It is the difference "
                        "between a diagnostic instrument, which this is, and a forecasting model, "
                        "which it is not and does not claim to be.",
                        "If a future session finds evidence that moves any row of the table "
                        "above, the place to record it is Section 15, and the claim column here "
                        "should change with it.",
                    ],
                )),
                _p("Every section above says what the machine computes.  This one says what it "
                   "has NOT been shown to do.  These are findings with measurements behind them, "
                   "not disclaimers."),
                _sub("1 — No demonstrated relationship to asset returns"),
                _p("A regime→bond-return relationship cannot be demonstrated at conventional "
                   "statistical significance on this data.  It was tested three ways in October "
                   "2026.  One country on overlapping forward windows produced a significant "
                   "result, and it was an artifact of the overlap — the same months counted many "
                   "times over.  Sampling independent episodes killed it: the US inflation chip "
                   "has fired in essentially one macro episode in 43 years, and one episode is "
                   "one observation, against Ray's own bar of 10–15.  Pooling 11 countries "
                   "looked significant again, and that is the instructive failure."),
                _table(
                    ["Test", "t-statistic", "Verdict"],
                    [
                        ["Single country, overlapping forward windows", "significant",
                         "Artifact — the same months counted many times"],
                        ["Independent episodes only", "n too small",
                         "One macro episode in 43 years is one observation"],
                        ["11-country pool, naive", "−2.83 / −4.11",
                         "Looks significant; treats 4,191 country-months as independent"],
                        ["11-country pool, corrected for co-movement", "−1.24 / −1.80",
                         "Neither clears 2 — this is the honest number"],
                    ]
                ),
                _p("The correction is the whole point.  Mean pairwise correlation of monthly bond "
                   "returns across the panel is +0.42, so the eleven countries are worth about "
                   "2.1 independent ones and the 4,191 country-months are worth roughly 800.  "
                   "The effect sizes come out correctly signed and stable across specifications, "
                   "which is encouraging; the evidence to call them real is not there."),
                _note("The general lesson, for any macro panel: a large sample of correlated "
                      "observations is a small sample.  Anyone quoting a t-statistic computed on "
                      "~5,000 country-months is overstating their evidence by roughly the square "
                      "root of five.  This project did it and had to withdraw it.  "
                      "Source: indicators/panel.py."),
                _p("What the chips ARE for: diagnosis — knowing where in the machine you are.  "
                   "That is a different and more modest claim than prediction, and it is the "
                   "claim this dashboard makes."),
                _sub("2 — A state is not an environment"),
                _p("The regime chip reports a STATE: a level — where is the economy now, "
                   "relative to where it should be.  A level legitimately has a middle, which is "
                   "why Transition exists and is the modal reading.  The All-Weather four-box "
                   "framework on the Assets by Environment page reports an ENVIRONMENT: a "
                   "deviation — did growth or inflation come in above or below what was already "
                   "priced.  A deviation structurally cannot have a middle, because the sign of a "
                   "continuous variable is positive or negative with probability 1.  That is why "
                   "the four boxes cover 100% of months and no Transition can appear in them."),
                _table(
                    ["", "Regime chip (this dashboard)", "All-Weather box"],
                    [
                        ["Question it answers", "Where is the economy vs its own history / target",
                         "Did it come in above or below what was priced"],
                        ["What it measures", "a LEVEL", "a DEVIATION"],
                        ["Has a middle?", "yes — legitimately", "no — structurally"],
                        ["Correct consumer", "humans reading the dashboard", "a beta regression"],
                    ]
                ),
                _note("Rule: never call both of them a ‘regime’; never use the chip as a beta "
                      "input; never display a box as ‘what regime are we in’.  Prices already "
                      "embed the expected level — a bond does not care that inflation is 3%, it "
                      "cares that inflation came in above the 3% that was already discounted.  "
                      "Measured confirmation on gold, which is not mechanically tied to any of "
                      "these regressors: the level is the WEAKEST of the three bases (R² 0.011 "
                      "level, 0.022 change, 0.018 discounted) — exactly what ‘the level is the "
                      "discounted part’ predicts.  "
                      "Full reasoning: docs/Guidance/regime_state_vs_environment_2026-10-08.md."),
                _sub("3 — `composites` is not point-in-time; `composites_pit` is"),
                _p("The `composites` table is deliberately rewritten in full on every pipeline "
                   "run, so that when a threshold, weight or formula changes, ALL of history is "
                   "re-read under the current rule and every month is comparable with every "
                   "other month.  That is correct for reading the machine and it is not "
                   "changing.  It is wrong for fitting a model across time, for two separate "
                   "reasons: a past row is not stable, and a full-history Z-score is statistical "
                   "look-ahead — a 2010 row is scored against a distribution running through "
                   "today, which 2010 did not have.  `composites_pit` carries the same baskets "
                   "and weights on expanding-window shift(1) Z-scores, so each month is scored "
                   "only against observations strictly before it."),
                _table(
                    ["US, live vs point-in-time", "Correlation", "Sign disagrees"],
                    [
                        ["growth_score", "0.942", "14.6% of months"],
                        ["inflation_score", "0.654", "24.5% of months"],
                    ]
                ),
                _note("Rule: read `composites_pit` for anything FITTED across time, `composites` "
                      "for reading the machine.  Neither is vintage-corrected.  Both carry a "
                      "`methodology_version` and a `config_hash`, so a consumer can tell ‘the "
                      "world changed’ from ‘the Indicators Machine changed its mind’ — the "
                      "manual version catches formula changes, the hash catches a weight edited "
                      "through the importance editor, which no version string would.  "
                      "See docs/consumer_contract.md."),
                _sub("4 — Ten of fourteen inflation composites lead rather than measure"),
                _p("Ray's taxonomy (2026-10-03, Ruling 2) splits inflation into a flexible-price "
                   "IMPULSE and a sticky PERSISTENCE, published side by side.  Only four "
                   "countries have a persistence member in their basket at all — a core or wage "
                   "measure.  The other ten run on headline or annual CPI alone, which is a "
                   "flexible price, for the plain reason that free data for the others does not "
                   "exist.  A flexible-price index turns earlier than a core-weighted one: in "
                   "Ray's framing that half-year lead is ‘a feature, not a bug’, but it means "
                   "such an index LEADS the trend rather than measuring where it is now."),
                _table(
                    ["Country", "Persistence share of basket weight", "How to read its inflation composite"],
                    [
                        ["United States", "0.80", "Current-state gauge (core PCE, core CPI, wages)"],
                        ["Euro Area", "0.68", "Current-state gauge (core HICP, labour cost index)"],
                        ["United Kingdom", "0.61", "Current-state gauge (core CPI)"],
                        ["South Korea", "0.61", "Current-state gauge (core CPI)"],
                        ["JP, CN, IN, DE, LU, BR, CA, AU, MX, ID", "0.00",
                         "LEADING impulse index — flexible-price only"],
                    ]
                ),
                _note("This is a statement about the COMPOSITE, not about the chip's gate.  The "
                      "chip is anchored to the central bank's target for all fourteen countries "
                      "(Section 8); it is the continuous composite, and the relative-Z secondary "
                      "read built from it, that carries this caveat.  "
                      "Source: indicators.inflation_anchor.basket_split_composition, verified "
                      "live 2026-12-10."),
                _note("Trimmed-mean and median price measures are deliberately EXCLUDED from the "
                      "persistence index even though Ray listed them, because they are the "
                      "independent external benchmarks the chip audit grades this dashboard "
                      "against.  Making them inputs would make that audit circular and destroy "
                      "the only outside check there is.  Enforced by a test."),
                _sub("5 — Revisions are only modelled for the US"),
                _p("Point-in-time VINTAGES — what a number looked like before the statistical "
                   "agency revised it — are available from FRED/ALFRED only, which in practice "
                   "means US series.  Every other country is read on latest-revised data and "
                   "carries vintage_available=false.  A backtest on revised data flatters itself; "
                   "the G3 vintage replay (US only) is the one place this project has tested "
                   "against as-known data."),
                _sub("6 — Four inflation composites are too flat to fit a beta to"),
                _p("A variance check warns that the Brazil, Mexico, Indonesia and China "
                   "inflation composites have standard deviations of 0.016–0.177 — too little "
                   "variation to support a fitted coefficient.  They are fine to read; they are "
                   "not fine to regress against."),
                _note("None of this is a reason to distrust the dashboard.  It is the difference "
                      "between a diagnostic instrument, which this is, and a forecasting model, "
                      "which it is not and does not claim to be.  If a future session finds "
                      "evidence that moves any of these claims, the place to record it is "
                      "Section 15."),
            ], title="19 · Limits of This Methodology"),

        ], start_collapsed=True, always_open=True),

    ], className="pe-2 pt-1", style={"maxWidth": "1100px", "margin": "0 auto"})
