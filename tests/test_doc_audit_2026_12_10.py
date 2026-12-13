"""Guards for the 2026-12-10 documentation audit (docs/doc_audit_2026-12-10.md).

Why these exist. The audit found 40 wrong statements across /guide and
/methodology, and two of them were REGRESSIONS of bugs this project had already
caught once: both pages described the Inflation chip as momentum-gated (a rule
retired 2026-10-08), and §8 said dynamic thresholds were "off by default" (ON
since 2026-07-09). A prose claim that contradicts the engine is invisible to
every other test in this suite, which is exactly how it survived two months.

So the rules the audit settled get a test each. Two kinds:
  * SOURCE GREPS, for claims that must never reappear in the prose. Crude on
    purpose: a phrase is cheap to check and a reader cannot tell the difference
    between prose that is subtly wrong and prose that is plainly wrong.
  * RENDERED CHECKS, for things that must be on screen and must agree with the
    values the engine actually uses.
"""
from __future__ import annotations

import pathlib
import re

import pytest

from dash import no_update

import dashboard.user_guide as ug

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_GUIDE_SRC = (_ROOT / "dashboard" / "user_guide.py").read_text()
_METH_SRC = (_ROOT / "dashboard" / "methodology.py").read_text()


def _text(component) -> str:
    """Flatten a Dash tree to its visible text."""
    out: list[str] = []

    def walk(node):
        if isinstance(node, str):
            out.append(node)
            return
        if isinstance(node, (list, tuple)):
            for n in node:
                walk(n)
            return
        for attr in ("children", "title"):
            val = getattr(node, attr, None)
            if val is not None:
                walk(val)

    walk(component)
    return " ".join(out)


@pytest.fixture(scope="module")
def guide_text() -> str:
    return _text(ug.render_guide("US", "carbon", {"page": "/guide"}, None, 48, 90))


@pytest.fixture(scope="module")
def meth_text() -> str:
    import dashboard.methodology as meth
    return _text(meth.get_layout())


# ── The retired inflation rule must not come back ─────────────────────────────

_RETIRED_INFLATION_CLAIMS = [
    # Exact phrasings that were live on these pages before the audit.
    "inflation chip also needs the momentum to agree",
    "unlike growth it DOES require momentum to agree",
    "INFLATION keeps the dual condition",
    "its momentum gate is what buys that caution",
    "Z > +iz  AND  ΔMoM > im",
    "Z > +iz  AND  ΔMoM > im",
]


@pytest.mark.parametrize("claim", _RETIRED_INFLATION_CLAIMS)
def test_no_page_claims_the_inflation_chip_is_momentum_gated(claim):
    """The `im` gate was retired 2026-10-08 (METHODOLOGY_VERSION 2026.10.08).

    `_classify_regime` gates the inflation chip on |inflation - target| alone.
    A page that still describes a momentum condition teaches a reader to
    misread a live chip, which is worse than saying nothing.
    """
    assert claim not in _GUIDE_SRC, f"/guide still says: {claim}"
    assert claim not in _METH_SRC, f"/methodology still says: {claim}"


def test_im_is_not_presented_as_a_live_threshold():
    """`im` is not in `_DEFAULT_THRESHOLDS` at all; its slider was removed."""
    from dashboard.charting import _DEFAULT_THRESHOLDS

    assert "im" not in _DEFAULT_THRESHOLDS
    # The methodology page may mention `im` only to say it is retired.
    for match in re.finditer(r"im = 0\.0\d", _METH_SRC):
        pytest.fail(f"methodology still quotes a live default for im: {match.group(0)}")


def test_both_pages_state_the_inflation_gate_in_percentage_points(guide_text, meth_text):
    from dashboard.charting import _inflation_tolerance_pp

    tol = _inflation_tolerance_pp()
    assert "distance from target" in meth_text.lower()
    assert "percentage point" in meth_text.lower()
    assert "target" in guide_text.lower()
    assert f"{tol:.1f}pp" in guide_text or f"{tol:.2f}pp" in guide_text, (
        "the guide must name the actual tolerance the classifier uses")


# ── Dynamic thresholds: ON by default, and said so ────────────────────────────

def test_no_page_says_dynamic_thresholds_are_off_by_default():
    """ON since 2026-07-09. §8 previously asserted both inside one paragraph.

    Scoped to the exact phrasings that were live, rather than a bare grep for
    "off by default": `conc_adj` IS off by default and must keep saying so, and
    the 2026-07-05 revision-log entry correctly records that dynamic thresholds
    shipped off — a revision log records what happened, not what is true now.
    """
    from dashboard.charting import _DEFAULT_THRESHOLDS

    assert _DEFAULT_THRESHOLDS["dynamic"] is True
    retired = [
        "Off by default — existing behavior is unchanged unless a user opts in",
        "(Ray Dalio algorithm)' checkbox, off by default",
        "The optional Ray algorithm",
        "opt-in and off by default",
    ]
    for phrase in retired:
        assert phrase not in _GUIDE_SRC, f"/guide still says: {phrase}"
        assert phrase not in _METH_SRC, f"/methodology still says: {phrase}"


def test_dynamic_threshold_prose_says_it_is_on():
    """The positive form of the same guard, so that a future rewrite cannot
    simply drop the statement instead of correcting it."""
    for src, name in ((_GUIDE_SRC, "/guide"), (_METH_SRC, "/methodology")):
        assert "on by default" in src.lower(), f"{name} does not say dynamic is on"


# ── The stored quadrant table must match the engine ───────────────────────────

def test_methodology_quadrant_table_matches_the_engine():
    """Both copies of §8's table had Expansion and Inflationary Boom swapped.

    `_QUADRANT_LABELS` is the only authority: (growth_up, inflation_up).
    """
    from indicators.composites import _QUADRANT_LABELS

    assert _QUADRANT_LABELS[(True, True)] == "Inflationary Boom"
    assert _QUADRANT_LABELS[(True, False)] == "Expansion"
    # The wrong pairing, as it was written on the page.
    wrong = ('["Stored quadrant", "Expansion",             '
             '"growth_score ≥ 0  AND  inflation_score ≥ 0"')
    assert wrong not in _METH_SRC
    assert 'growth_score ≥ 0  AND  inflation_score < 0",  "DB' not in _METH_SRC


# ── The statistical bound has to be stated, on both pages ─────────────────────

def test_guide_states_the_statistical_bound(guide_text):
    """The audit's most important finding was an ABSENCE.

    Neither page said that a regime->return relationship cannot be shown at
    conventional significance on this data (indicators/panel.py). On a public
    page that teaches people to read a chip and then discusses "when a chip
    flips", that omission is the one that can mislead.
    """
    low = guide_text.lower()
    assert "cannot be demonstrated" in low
    assert "diagnos" in low
    # The pooling arithmetic, in the plain-language form the North Star asks for.
    assert "2.1" in guide_text, "the effective-sample figure must be on the page"


def test_methodology_has_a_limits_section(meth_text):
    assert "19 · Limits of This Methodology" in meth_text
    low = meth_text.lower()
    assert "cannot be demonstrated at conventional" in low
    assert "+0.42" in meth_text, "the co-movement figure is the whole argument"


# ── State vs environment: CLAUDE.md §1b ───────────────────────────────────────

def test_both_pages_distinguish_state_from_environment(guide_text, meth_text):
    for text, name in ((guide_text, "/guide"), (meth_text, "/methodology")):
        low = text.lower()
        assert "state" in low and "environment" in low, name
        assert "deviation" in low, f"{name} must say what an environment measures"


def test_guide_links_the_asset_environments_page():
    assert "/asset-environments" in _GUIDE_SRC


# ── Breadth is not momentum ───────────────────────────────────────────────────

def test_methodology_separates_breadth_from_momentum(meth_text):
    """`*_momentum` -> `*_breadth`, 2026-10-07. §5 presented breadth as a
    momentum metric, which is the conflation the rename existed to end."""
    assert "5 · Momentum & Breadth" in meth_text
    low = meth_text.lower()
    assert "headcount" in low or "share of" in low
    assert "force momentum breadth" not in low, "half-renamed"


# ── Coverage of the pages the public banner now sends people to ───────────────

def test_guide_covers_the_newly_public_pages(guide_text):
    for page in ("Valuations & Bubbles", "AI Capex Cycle", "Debt Cycle Monitor",
                 "Regime Validator"):
        assert page in guide_text, f"no lesson mentions {page}"


def test_guide_states_ai_capex_is_phase_1(guide_text):
    """Tier-1 triggers only; there is no stage classifier. Saying otherwise
    would promise a read the page cannot give."""
    assert "Phase 1 of a planned 4" in guide_text or "Phase 1 of 4" in guide_text
    assert "no stage classifier" in guide_text.lower()


def test_guide_does_not_name_a_retired_page_as_live():
    """Yield Curve, Central Bank Monitor and Valuations were folded away on
    2026-10-06. A walkthrough naming one as its own page strands a reader."""
    for retired in ("the Yield Curve page", "the Central Bank Monitor page",
                    "the Valuations page"):
        assert retired not in _GUIDE_SRC


def test_fed_monitor_section_count_matches_the_page(meth_text):
    assert "five sections" not in meth_text.lower().split("2026-07-10")[0]
    assert "⑦ Central bank balance sheets" in meth_text


# ── The leading-index caveat ──────────────────────────────────────────────────

@pytest.mark.parametrize("country,has_sticky", [("US", True), ("EZ", True),
                                                ("GB", True), ("KR", True),
                                                ("JP", False), ("LU", False),
                                                ("BR", False), ("ID", False)])
def test_guide_tells_the_truth_about_this_countrys_inflation_basket(country, has_sticky):
    """Ten of fourteen baskets are flexible-price only, so their composite
    LEADS the trend. The guide must say which case the selected country is."""
    from indicators.inflation_anchor import basket_split_composition

    assert basket_split_composition(country)["has_both"] is has_sticky
    text = _text(ug.render_guide(country, "carbon", {"page": "/guide"}, None, 48, 90))
    if has_sticky:
        assert "sticky leg" in text
    else:
        assert 'has no "sticky" component' in text, (
            "a flexible-price-only basket must be named as such")
        assert "leading indicator" in text.lower()


# ── The teaching diagram must be on the Regime Map's own axes ─────────────────

def test_seasons_diagram_uses_the_maps_axes():
    """`_fig_seasons` plotted "Inflation Z" with ±iz lines while the live map
    plots distance from target in pp. A diagram on different axes from the page
    it teaches is worse than no diagram."""
    from dashboard.charting import _inflation_tolerance_pp

    fig = ug._fig_seasons("carbon", 0.3, _inflation_tolerance_pp(), 0.5, 1.26)
    assert "distance from target" in fig.layout.yaxis.title.text.lower()
    assert "pp" in fig.layout.yaxis.title.text.lower()
    assert "Inflation Z" not in (fig.layout.yaxis.title.text or "")


# ── Every lesson has to survive every country ─────────────────────────────────

_ALL_COUNTRIES = ["US", "EZ", "GB", "JP", "KR", "CN", "IN", "DE", "LU",
                  "BR", "CA", "AU", "MX", "ID"]


@pytest.mark.parametrize("country", _ALL_COUNTRIES)
def test_guide_renders_for_every_country(country):
    """A lesson that throws for Luxembourg is a broken page, and no other test
    in this suite would notice: the guide weaves live data into all 13 lessons,
    so a single missing series takes the whole route down."""
    out = ug.render_guide(country, "carbon", {"page": "/guide"}, None, 48, 90)
    assert out is not no_update
    text = _text(out)
    assert "machine in one picture" in text
    assert "What this machine does not tell you" in text


def test_guide_warns_returning_readers_that_the_rules_changed(guide_text):
    """Somebody who learned the old rule should be told, not left to find out
    by contradiction."""
    assert "2026-10-06" in guide_text and "2026-10-08" in guide_text


def test_methodology_revision_log_records_the_october_changes():
    """§15's whole job. It stopped at 2026-10-08 and was missing the page
    consolidation, the breadth rename, the statistical bound and this audit."""
    for date in ("2026-10-06", "2026-10-07", "2026-10-08", "2026-10-09",
                 "2026-12-10"):
        assert _METH_SRC.count(f'["{date}"') >= 2, (
            f"{date} must appear in BOTH copies of the revision log table "
            "(the copy-button block and the rendered one)")


# ── Deep links must survive a full page load (finding C4) ─────────────────────

def test_root_redirect_also_checks_the_browsers_own_location():
    """Every deep link on the public site redirected to /relative.

    `page-trigger` is a dcc.Store whose initial data is `{"page": "/"}`, and
    the root-normalising clientside callback sets no prevent_initial_call. So
    on EVERY full page load it fired once against that initial value, saw "/",
    and rewrote the URL — whatever path the visitor asked for. A bookmarked or
    shared /guide landed on Relative Cycles. In-app navigation was unaffected,
    which is why it went unnoticed.

    Guarded by source inspection because the bug lives in a JavaScript string
    that no Python-side test can execute: the callback must consult the
    browser's own location, not the store's initial value alone.
    """
    src = (_ROOT / "dashboard" / "charting.py").read_text()
    # The store still carries a meaningful initial value — that part is fine,
    # other callbacks rely on it. The redirect must not trust it alone.
    assert 'dcc.Store(id="page-trigger",         data={"page": "/"})' in src
    assert "window.location" in src, (
        "the root redirect must read the browser's own pathname, or the "
        "store's initial {'page': '/'} redirects every deep link")
    start = src.index('if (p === ')
    guard = src[start:start + 120]
    assert "here === '/'" in guard, (
        f"the redirect guard lost its location check: {guard!r}")


# ──────────────────────────────────────────────────────────────────────────────
# C2 — the /signals/inflation band label (fixed 2026-12-12, after the audit)
#
# The Inflation chip has been gated on distance from the central bank's target
# in percentage points since 2026-10-08. The ±iz band on /signals/inflation is
# a relative-Z reference band, not that gate, and the page used to call it the
# "regime threshold" in both the banner and the chart caption. These guard the
# relabel AND the Target gap cell that was added so the page is not merely less
# wrong but actually shows the number the chip turns on.
# ──────────────────────────────────────────────────────────────────────────────


def test_inflation_band_is_not_called_a_regime_threshold():
    from dashboard import force_detail as fd

    assert fd._BAND_LABEL["inflation"] == "Relative-Z band"
    assert "regime threshold" not in fd._BAND_NOUN["inflation"]
    assert fd._BAND_NOUN["inflation"] == "relative-Z reference band"


def test_growth_band_is_still_called_a_regime_threshold():
    """Growth's ±gz band IS the Growth chip's gate — relabelling it would be
    the opposite error. The asymmetry is the whole point of the fix."""
    from dashboard import force_detail as fd

    assert fd._BAND_NOUN["growth"] == "regime threshold"
    assert fd._BAND_LABEL["growth"] == "Threshold"


def test_inflation_banner_shows_the_target_gap_that_gates_the_chip():
    from dashboard import force_detail as fd

    html_str = _text(fd._build_banner(
        "inflation", 0.12, 0.5, 6, 7, 4,
        {"gz": 0.5, "iz": 0.21, "dynamic": True},
        "Full", None, {"gz": 0.5, "iz": 0.5, "dynamic": True},
        gap_pp=1.26, tolerance_pp=0.5,
    ))
    assert "Target gap" in html_str
    assert "+1.26pp" in html_str
    assert "Relative-Z band" in html_str
    # and the band must not claim to be the gate
    assert "regime threshold" not in html_str.lower()


def test_inflation_banner_target_gap_degrades_when_the_anchor_is_unavailable():
    from dashboard import force_detail as fd

    html_str = _text(fd._build_banner(
        "inflation", 0.12, 0.5, 6, 7, 4,
        {"gz": 0.5, "iz": 0.21, "dynamic": True},
        "Full", None, {"gz": 0.5, "iz": 0.5, "dynamic": True},
        gap_pp=None, tolerance_pp=0.5,
    ))
    assert "Target gap" in html_str
    assert "Transition" in html_str   # the tooltip's honest answer


def test_growth_banner_has_no_target_gap_cell():
    from dashboard import force_detail as fd

    html_str = _text(fd._build_banner(
        "growth", 0.505, 0.6, 11, 12, 8,
        {"gz": 0.279, "iz": 0.5, "dynamic": True},
        "48m", None, {"gz": 0.5, "iz": 0.5, "dynamic": True},
    ))
    assert "Target gap" not in html_str


def test_inflation_composite_card_caption_disowns_the_band():
    """The chart caption is the other place the band was called the regime
    threshold. The gate cannot be drawn on this chart's axis at all — it is in
    percentage points and the y-axis is in sigma — so the caption has to say so
    rather than leave the dashed lines to be read as the gate."""
    import pandas as pd
    from dashboard.force_detail import _build_force_cards

    dates = pd.date_range("2024-01-01", periods=24, freq="MS")
    hist = pd.DataFrame({
        "as_of": dates,
        "inflation_score": [0.30] * 24,
        "inflation_breadth": [0.6] * 24,
    })
    text = _text(_build_force_cards(
        "inflation", [], {}, {}, hist, pd.DataFrame(), pd.DataFrame(),
        thresholds={"gz": 0.5, "iz": 0.21, "dynamic": True},
        base_thresholds={"gz": 0.5, "iz": 0.5, "dynamic": True},
    )[0])
    assert "relative-Z reference band" in text, text
    assert "not the Inflation chip's gate" in text, text
    assert "percentage points" in text, text


def test_force_page_band_caption_is_not_hardcoded_per_force():
    """Source guard: the caption must read its noun from _BAND_NOUN, so a
    future edit cannot re-hardcode "regime threshold" for every force."""
    src = (_ROOT / "dashboard" / "force_detail.py").read_text()
    assert "_BAND_NOUN.get(force" in src, "caption no longer reads _BAND_NOUN"
    assert 'Dashed lines = {tv_str} dynamic regime threshold' not in src
    assert 'Dashed lines = {tv_str} regime threshold.' not in src


def test_revision_log_records_the_band_relabel_in_both_copies():
    src = (_ROOT / "dashboard" / "methodology.py").read_text()
    assert src.count('["2026-12-12"') == 2, (
        "§15 entries must appear in BOTH the copy-section text and the rendered table"
    )
    assert src.count("Relative-Z band") >= 1


def test_regime_history_gate_chips_are_not_signed_readings():
    """Found while verifying the C2 fix: `I·GAP(PP) +0.50` read as a live gap
    of half a point when it is the 0.5pp TOLERANCE — Luxembourg's real gap that
    month was +2.87pp. Every number in that readout is a gate half-width."""
    import dashboard.charting as charting

    def _txt(node):
        if isinstance(node, str):
            return node
        ch = getattr(node, "children", None)
        if ch is None:
            return ""
        return "".join(_txt(c) for c in ch) if isinstance(ch, list) else _txt(ch)

    text = "".join(_txt(c) for c in charting._threshold_display_chips(
        {"gz": 0.226, "iz": 0.150, "gm": 0.04, "dynamic": True},
        {"gz": 0.50, "iz": 0.50, "gm": 0.04, "dynamic": True},
    ))
    assert "±0.23" in text, text
    assert "+0.23" not in text, "a gate half-width must not render with a + sign"
    assert "gap gate" in text.lower(), text
