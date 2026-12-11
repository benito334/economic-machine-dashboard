"""Tests for the validation-only external benchmark panel (Dalio chip audit).

The most important test here is `test_no_benchmark_is_also_an_input_signal` —
it is the structural guard against the audit becoming circular.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from indicators import audit_benchmarks as ab

_CONFIG = Path(__file__).parents[1] / "config"


# ── Registry integrity ───────────────────────────────────────────────────────

def test_registry_keys_unique():
    keys = [b.key for b in ab.ALL_BENCHMARKS]
    assert len(keys) == len(set(keys))
    fred = [b.fred_id for b in ab.ALL_BENCHMARKS]
    assert len(fred) == len(set(fred))


def test_registry_fields_valid():
    for b in ab.ALL_BENCHMARKS:
        assert b.axis in ("growth", "inflation"), b.key
        assert b.kind in ("relative", "rate", "flag", "expect"), b.key
        assert b.orientation in (1, -1), b.key
        assert b.frequency in ("d", "w", "m", "q"), b.key
        assert b.independence.strip(), f"{b.key} must document its input overlap"


def test_benchmarks_for_partitions_registry():
    assert ab.benchmarks_for("growth") == ab.GROWTH_BENCHMARKS
    assert ab.benchmarks_for("inflation") == ab.INFLATION_BENCHMARKS
    with pytest.raises(ValueError):
        ab.benchmarks_for("credit")


def test_no_benchmark_is_also_an_input_signal():
    """Circularity guard: a benchmark may never be bound as a live signal.

    If this fails, something added a validation series to a country's bindings
    and the audit is now grading the dashboard against part of itself.
    """
    bench_ids = {b.fred_id for b in ab.ALL_BENCHMARKS}
    bound: set[str] = set()
    paths = [_CONFIG / "us_bindings.yaml"]
    paths += sorted((_CONFIG / "countries").glob("*_bindings.yaml"))
    for p in paths:
        if not p.exists():
            continue
        doc = yaml.safe_load(p.read_text()) or {}
        for binding in (doc.get("bindings") or []):
            sid = binding.get("series_id")
            if isinstance(sid, str):
                bound.add(sid)
    overlap = bench_ids & bound
    assert not overlap, (
        f"Validation-only benchmarks bound as live signals: {sorted(overlap)}. "
        "Remove them from the bindings or from the benchmark registry — the "
        "audit must never grade the composite against its own inputs."
    )


# ── State classification ─────────────────────────────────────────────────────

def _bench(**kw) -> ab.Benchmark:
    base = dict(key="x", fred_id="X", title="t", axis="growth", kind="relative",
                frequency="m", independence="n/a")
    base.update(kw)
    return ab.Benchmark(**base)


def test_publisher_thresholds_take_precedence():
    b = _bench(thresholds={"below": -0.70, "above": 0.70})
    assert ab._benchmark_state(b, 0.9, -5.0)[0] == "Above"
    assert ab._benchmark_state(b, -0.9, 5.0)[0] == "Below"
    assert ab._benchmark_state(b, 0.0, 5.0)[0] == "Neutral"


def test_orientation_inverts_publisher_threshold():
    """Sahm/recession flags fire HIGH to mean WEAK growth."""
    b = _bench(orientation=-1, thresholds={"above": 0.5})
    assert ab._benchmark_state(b, 0.8, None)[0] == "Below"


def test_unfired_flag_reads_neutral():
    b = _bench(orientation=-1, thresholds={"above": 0.5})
    assert ab._benchmark_state(b, 0.0, None)[0] == "Neutral"


def test_sigma_fallback_and_orientation():
    b = _bench()
    assert ab._benchmark_state(b, 1.0, 1.2)[0] == "Above"
    assert ab._benchmark_state(b, 1.0, -1.2)[0] == "Below"
    assert ab._benchmark_state(b, 1.0, 0.1)[0] == "Neutral"
    inv = _bench(orientation=-1)
    assert ab._benchmark_state(inv, 1.0, 1.2)[0] == "Below"


def test_unknown_state_without_history():
    assert ab._benchmark_state(_bench(), None, None)[0] == "Unknown"
    assert ab._benchmark_state(_bench(), 1.0, float("nan"))[0] == "Unknown"


# ── Verdict grid ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("chip,state,expected", [
    ("Growth", "Above", "AGREE"),
    ("Retraction", "Below", "AGREE"),
    ("Transition", "Neutral", "AGREE"),
    ("Inflation", "Above", "AGREE"),
    ("Disinflation", "Below", "AGREE"),
    ("Growth", "Below", "CONTRADICT"),
    ("Retraction", "Above", "CONTRADICT"),
    ("Inflation", "Below", "CONTRADICT"),
    ("Disinflation", "Above", "CONTRADICT"),
    ("Growth", "Neutral", "PARTIAL"),
    ("Transition", "Above", "PARTIAL"),
    ("Growth", "Unknown", "UNKNOWN"),
])
def test_verdict_grid(chip, state, expected):
    assert ab._verdict(chip, state) == expected


# ── Lead/lag ─────────────────────────────────────────────────────────────────

def test_best_lag_detects_our_series_leading():
    """Our series leads theirs by 3 months → best_lag must be +3."""
    idx = pd.date_range("2000-01-31", periods=140, freq="ME")
    wave = pd.Series(np.sin(np.arange(140) / 6.0), index=idx)
    ours = wave
    theirs = wave.shift(3)          # they repeat our move 3 months later
    out = ab.best_lag(ours, theirs)
    assert out["best_lag"] == 3
    assert out["corr_at_best"] > 0.95


def test_best_lag_zero_when_aligned():
    idx = pd.date_range("2000-01-31", periods=140, freq="ME")
    wave = pd.Series(np.sin(np.arange(140) / 6.0), index=idx)
    assert ab.best_lag(wave, wave.copy())["best_lag"] == 0


def test_best_lag_needs_history():
    idx = pd.date_range("2020-01-31", periods=10, freq="ME")
    s = pd.Series(range(10), index=idx, dtype=float)
    assert ab.best_lag(s, s)["best_lag"] is None


# ── Episodes ─────────────────────────────────────────────────────────────────

def test_disagreement_episode_detected_and_min_length_enforced():
    idx = pd.date_range("2000-01-31", periods=12, freq="ME")
    ours = pd.Series([1.5] * 12, index=idx)
    theirs = pd.Series([-1.5] * 4 + [1.5] * 6 + [-1.5] * 2, index=idx)
    eps = ab.disagreement_episodes(ours, theirs)
    assert len(eps) == 1                      # the 2-month clash is below the floor
    assert eps[0]["months"] == 4
    assert eps[0]["start"] == "2000-01-31"


def test_small_moves_are_not_disagreements():
    idx = pd.date_range("2000-01-31", periods=12, freq="ME")
    ours = pd.Series([0.2] * 12, index=idx)
    theirs = pd.Series([-0.2] * 12, index=idx)
    assert ab.disagreement_episodes(ours, theirs) == []


def test_episode_orientation_applied():
    idx = pd.date_range("2000-01-31", periods=6, freq="ME")
    ours = pd.Series([1.5] * 6, index=idx)
    theirs = pd.Series([-1.5] * 6, index=idx)
    assert ab.disagreement_episodes(ours, theirs, orientation=1)
    # inverted benchmark now agrees — no episode
    assert ab.disagreement_episodes(ours, theirs, orientation=-1) == []


# ── Resampling ───────────────────────────────────────────────────────────────

def test_quarterly_is_held_forward_within_the_quarter_only():
    idx = pd.to_datetime(["2020-01-01", "2020-04-01"])
    s = pd.Series([1.0, 2.0], index=idx)
    out = ab._to_monthly(s, "q")
    assert out.loc["2020-01-31"] == 1.0
    assert out.loc["2020-03-31"] == 1.0      # carried within the quarter
    assert out.loc["2020-04-30"] == 2.0


def test_weekly_is_averaged_into_months():
    idx = pd.date_range("2020-01-04", periods=4, freq="W-SAT")
    s = pd.Series([1.0, 2.0, 3.0, 4.0], index=idx)
    out = ab._to_monthly(s, "w")
    assert out.loc["2020-01-31"] == pytest.approx(2.5)


def test_rolling_z_is_centred():
    idx = pd.date_range("2000-01-31", periods=80, freq="ME")
    s = pd.Series(np.random.default_rng(0).normal(5, 2, 80), index=idx)
    z = ab.rolling_z(s, 48).dropna()
    assert abs(z.mean()) < 1.0
    assert not z.isna().all()


# ── Blind mode ───────────────────────────────────────────────────────────────

def test_blind_pack_withholds_our_read(monkeypatch):
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    rng = np.random.default_rng(1)

    def fake_panel(axis, force_refresh=False):
        return pd.DataFrame(
            {b.key: pd.Series(rng.normal(0, 1, 120), index=idx)
             for b in ab.benchmarks_for(axis)}
        )

    monkeypatch.setattr(ab, "load_benchmark_panel", fake_panel)
    pack = ab.build_blind_pack(country="US")
    blob = str(pack)
    assert pack["blind"] is True
    assert "chip" not in pack
    # Blind rows must carry no prose about our own system either — a reviewer who
    # learns a chip exists can start reasoning backwards from it.
    for leaked in ("chip", "verdict", "AGREE", "CONTRADICT", "growth_score",
                   "spearman", "composite", "dashboard", "our chip",
                   "our basket", "OVERLAPS"):
        assert leaked not in blob, f"blind pack leaked {leaked!r}"
    assert set(pack["axes"]) == {"growth", "inflation"}
    for axis in ("growth", "inflation"):
        rows = pack["axes"][axis]["benchmarks"]
        assert rows and all("state" in r for r in rows)


def test_blind_pack_respects_as_of(monkeypatch):
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")

    def fake_panel(axis, force_refresh=False):
        return pd.DataFrame(
            {b.key: pd.Series(np.arange(120, dtype=float), index=idx)
             for b in ab.benchmarks_for(axis)}
        )

    monkeypatch.setattr(ab, "load_benchmark_panel", fake_panel)
    pack = ab.build_blind_pack(country="US", as_of="2015-06-30")
    row = pack["axes"]["growth"]["benchmarks"][0]
    assert row["latest_date"] <= "2015-06-30"


def test_unavailable_benchmark_is_reported_not_zeroed(monkeypatch):
    monkeypatch.setattr(ab, "load_benchmark_panel",
                        lambda axis, force_refresh=False: pd.DataFrame())
    pack = ab.build_blind_pack(country="US")
    rows = pack["axes"]["growth"]["benchmarks"]
    assert all(r.get("status") == "UNAVAILABLE" for r in rows)


# ── Window resolution ────────────────────────────────────────────────────────

def test_window_column_falls_back_when_empty():
    hist = pd.DataFrame({
        "growth_score": [1.0, 2.0],
        "growth_score_48m": [np.nan, np.nan],
        "inflation_score": [1.0, 2.0],
        "inflation_score_90m": [0.5, 0.6],
    })
    assert ab._window_column(hist, "growth", 48) == "growth_score"
    assert ab._window_column(hist, "inflation", 90) == "inflation_score_90m"
    assert ab._window_column(hist, "growth", None) == "growth_score"
    assert ab._window_column(hist, "growth", 36) == "growth_score"


# ── persist_validator_verdicts (docs/external_validators_plan.md, 2026-10-03) ─
# Runs entirely through an in-memory DuckDB connection (passed explicitly via
# `conn=`), seeded with fake composite history — chip_state() now threads
# `conn` all the way down (the pipeline fix, 2026-10-03: a second connection
# to the real DB with a different read_only configuration while the
# pipeline's own was open raised "Can't open a connection to same database
# file with a different configuration") — so both the read (chip_state) and
# the write (upsert_validator_verdicts) go through the same connection, and
# the real production file is never touched here.

def _mem_conn():
    import duckdb
    from indicators.models import CompositeSnapshot
    from store.store import init_schema, upsert_composites

    conn = duckdb.connect(":memory:")
    init_schema(conn)
    idx = pd.date_range("2015-01-31", periods=120, freq="ME")
    rng = np.random.default_rng(42)
    snaps = [
        CompositeSnapshot(
            country="US", as_of=d.date(),
            growth_score=float(rng.normal(0, 1)), inflation_score=float(rng.normal(0, 1)),
            n_growth_signals=10, n_inflation_signals=5, n_forces=5,
        )
        for d in idx
    ]
    upsert_composites(conn, snaps)
    return conn


def test_persist_writes_one_row_per_benchmark(monkeypatch):
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    rng = np.random.default_rng(2)

    def fake_panel(axis, force_refresh=False):
        return pd.DataFrame(
            {b.key: pd.Series(rng.normal(0, 1, 120), index=idx)
             for b in ab.benchmarks_for(axis)}
        )

    monkeypatch.setattr(ab, "load_benchmark_panel", fake_panel)
    conn = _mem_conn()
    n_growth = len(ab.GROWTH_BENCHMARKS)
    n_inflation = len(ab.INFLATION_BENCHMARKS)

    n = ab.persist_validator_verdicts(country="US", conn=conn)
    assert n == n_growth + n_inflation

    from store.store import query_latest_validator_verdicts
    df = query_latest_validator_verdicts(conn, "US")
    assert len(df) == n_growth + n_inflation
    assert set(df["axis"]) == {"growth", "inflation"}
    assert set(df["verdict"]).issubset({"AGREE", "PARTIAL", "CONTRADICT", "UNKNOWN"})
    # chip_label is threaded down from the axis-level result into every row
    assert df["chip_label"].notna().all()


# ── The 2026-12-11 regression: `:memory:` cannot catch this class of bug ─────
# The two tests above passed throughout a period when Pass 10 wrote ZERO rows in
# production. `_mem_conn()` is `duckdb.connect(":memory:")`, which has no file —
# so a reader that ignores the threaded `conn` and opens `DB_PATH` read_only
# reaches a *different* database and quietly succeeds. In the pipeline both point
# at one file, two configurations collide, and `ConnectionException` is swallowed
# by Pass 10's best-effort `except`.
#
# That is what happened: the 2026-10-08 inflation re-anchor wired `gap_series`
# into `chip_state` and called it without `conn`, reintroducing — at a new call
# site — the exact bug the 2026-10-03 fix had removed. `validator_verdicts`
# stopped gaining rows after 2026-10-09 and nothing failed. The table is what
# CreovaOne's adapter reads.
#
# So the guard cannot be "does it work on an in-memory DB". It has to be either
# "no second connection is opened at all" or "it works against a real file".

def _file_conn(tmp_path, monkeypatch):
    """A writable FILE-backed connection, with every DB_PATH a reader might use
    pointed at that same file — so an unthreaded read hits the real conflict."""
    import duckdb
    from indicators.models import CompositeSnapshot
    from store.store import init_schema, upsert_composites

    db = tmp_path / "audit.duckdb"
    monkeypatch.setattr("store.store.DB_PATH", db)
    monkeypatch.setattr("indicators.audit_benchmarks.DB_PATH", db)
    monkeypatch.setattr("indicators.inflation_anchor.DB_PATH", db)

    conn = duckdb.connect(str(db))
    init_schema(conn)
    idx = pd.date_range("2015-01-31", periods=120, freq="ME")
    rng = np.random.default_rng(42)
    upsert_composites(conn, [
        CompositeSnapshot(
            country="US", as_of=d.date(),
            growth_score=float(rng.normal(0, 1)), inflation_score=float(rng.normal(0, 1)),
            n_growth_signals=10, n_inflation_signals=5, n_forces=5,
        )
        for d in idx
    ])
    return conn


def _fake_panel_factory(seed):
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    rng = np.random.default_rng(seed)

    def fake_panel(axis, force_refresh=False):
        return pd.DataFrame(
            {b.key: pd.Series(rng.normal(0, 1, 120), index=idx)
             for b in ab.benchmarks_for(axis)}
        )
    return fake_panel


def test_persist_opens_no_second_connection(monkeypatch):
    """Nothing in the pass may open its own connection when one was handed in.

    Stronger than checking one call site: this fails for ANY reader in the
    chain that forgets to thread `conn`, which is how the same bug came back
    at a new call site five weeks after it was fixed at the old one.
    """
    import duckdb
    monkeypatch.setattr(ab, "load_benchmark_panel", _fake_panel_factory(7))
    conn = _mem_conn()

    opened: list = []

    def refuse(*args, **kwargs):
        opened.append((args, kwargs))
        raise AssertionError(
            f"persist_validator_verdicts opened its own connection: "
            f"{args[:1]} {kwargs} — thread the caller's `conn` instead"
        )

    monkeypatch.setattr(duckdb, "connect", refuse)
    n = ab.persist_validator_verdicts(country="US", conn=conn)
    assert opened == []
    assert n == len(ab.GROWTH_BENCHMARKS) + len(ab.INFLATION_BENCHMARKS)


def test_persist_works_against_a_real_file_like_the_pipeline(tmp_path, monkeypatch):
    """The pipeline's actual shape: a writable connection to a real file.

    An unthreaded reader opening the same path read_only raises
    "Can't open a connection to same database file with a different
    configuration than existing connections" here, exactly as in production.
    """
    monkeypatch.setattr(ab, "load_benchmark_panel", _fake_panel_factory(8))
    conn = _file_conn(tmp_path, monkeypatch)

    n = ab.persist_validator_verdicts(country="US", conn=conn)
    assert n == len(ab.GROWTH_BENCHMARKS) + len(ab.INFLATION_BENCHMARKS)

    from store.store import query_latest_validator_verdicts
    assert len(query_latest_validator_verdicts(conn, "US")) == n
    conn.close()


def test_chip_state_threads_its_conn_into_gap_series(monkeypatch):
    """The specific call site that broke, asserted directly.

    `chip_state` reads the inflation gap to classify the inflation chip; that
    read must go through the caller's connection like every other one.
    """
    from indicators import inflation_anchor

    seen: dict = {}
    real = inflation_anchor.gap_series

    def spy(country, *args, conn=None, **kwargs):
        seen["conn"] = conn
        return real(country, *args, conn=conn, **kwargs)

    monkeypatch.setattr(inflation_anchor, "gap_series", spy)
    conn = _mem_conn()
    ab.chip_state(country="US", conn=conn)
    assert seen["conn"] is conn, "chip_state did not pass its conn to gap_series"


def test_persist_is_idempotent_on_rerun(monkeypatch):
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    rng = np.random.default_rng(3)

    def fake_panel(axis, force_refresh=False):
        return pd.DataFrame(
            {b.key: pd.Series(rng.normal(0, 1, 120), index=idx)
             for b in ab.benchmarks_for(axis)}
        )

    monkeypatch.setattr(ab, "load_benchmark_panel", fake_panel)
    conn = _mem_conn()

    ab.persist_validator_verdicts(country="US", conn=conn)
    ab.persist_validator_verdicts(country="US", conn=conn)  # re-run, same day

    from store.store import query_latest_validator_verdicts
    df = query_latest_validator_verdicts(conn, "US")
    expected = len(ab.GROWTH_BENCHMARKS) + len(ab.INFLATION_BENCHMARKS)
    assert len(df) == expected  # no duplicates from the second run
