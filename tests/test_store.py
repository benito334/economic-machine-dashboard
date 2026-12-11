"""Integration tests for store/store.py — uses a real in-memory DuckDB, no mocks."""
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from indicators.models import (
    CompositeSnapshot, DebtCycleStageSnapshot, DebtStressSnapshot, Signal, ValidatorVerdict,
)
from store.store import (
    _drain as drain,
    delete_future_signals,
    get_connection,
    init_schema,
    log_weight_changes,
    query_latest,
    query_series,
    update_inflation_rolling,
    update_rolling_composites,
    upsert_composites,
    upsert_composites_pit,
    upsert_debt_cycle_stage,
    upsert_debt_stress,
    upsert_signals,
    upsert_validator_verdicts,
)


@pytest.fixture
def conn(tmp_path):
    db = tmp_path / "test.duckdb"
    c = get_connection(db)
    init_schema(c)
    yield c
    c.close()


def _signal(**kwargs) -> Signal:
    defaults = dict(
        id="us.growth.payrolls",
        country="US",
        force="growth",
        lead_lag="coincident",
        as_of=date(2024, 1, 1),
        value=0.025,
        units="yoy_pct",
        zscore=0.5,
        level_percentile=0.65,
        change_1m=0.001,
        change_3m=0.003,
        change_12m=-0.002,
        direction="rising",
        equilibrium_estimate=0.015,
        distance_from_equilibrium=0.010,
        provider="FRED",
        source_tier="free",
        vintage_available=False,
        linkage="test linkage",
        source="FRED:PAYEMS",
    )
    defaults.update(kwargs)
    return Signal(**defaults)


class TestInitSchema:
    def test_signals_table_exists(self, conn):
        result = conn.execute("SELECT COUNT(*) FROM signals").fetchone()
        assert result[0] == 0


class TestUpsertSignals:
    def test_insert_one(self, conn):
        sig = _signal()
        n = upsert_signals(conn, [sig])
        assert n == 1
        count = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        assert count == 1

    def test_insert_multiple(self, conn):
        sigs = [
            _signal(as_of=date(2024, m, 1)) for m in range(1, 7)
        ]
        n = upsert_signals(conn, sigs)
        assert n == 6
        count = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        assert count == 6

    def test_upsert_replaces_duplicate(self, conn):
        sig1 = _signal(value=0.025)
        upsert_signals(conn, [sig1])
        sig2 = _signal(value=0.030)  # same id + as_of, different value
        upsert_signals(conn, [sig2])
        count = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        assert count == 1
        val = conn.execute("SELECT value FROM signals").fetchone()[0]
        assert abs(val - 0.030) < 1e-10


class TestUpsertDebtStress:
    def test_replaces_same_quarter_and_rejects_future(self, conn):
        current = date.today()
        quarter_start = date(current.year, ((current.month - 1) // 3) * 3 + 1, 1)
        future = date(current.year + 1, 3, 31)
        upsert_debt_stress(conn, [
            DebtStressSnapshot(country="US", as_of=quarter_start, stress_score=0.1),
        ])
        inserted = upsert_debt_stress(conn, [
            DebtStressSnapshot(country="US", as_of=current, stress_score=0.2),
            DebtStressSnapshot(country="US", as_of=future, stress_score=9.0),
        ])
        rows = conn.execute(
            "SELECT as_of, stress_score FROM debt_stress_snapshots ORDER BY as_of"
        ).fetchall()
        assert inserted == 1
        assert rows == [(current, 0.2)]

    def test_empty_list_returns_zero(self, conn):
        assert upsert_signals(conn, []) == 0

    def test_idempotent_rerun(self, conn):
        sigs = [_signal(as_of=date(2024, m, 1)) for m in range(1, 4)]
        upsert_signals(conn, sigs)
        upsert_signals(conn, sigs)  # second identical run
        count = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        assert count == 3  # no duplicates

    def test_none_value_stored(self, conn):
        sig = _signal(value=None, zscore=None)
        upsert_signals(conn, [sig])
        row = conn.execute("SELECT value, zscore FROM signals").fetchone()
        assert row[0] is None
        assert row[1] is None


class TestQueryLatest:
    def test_returns_one_row_per_id(self, conn):
        sigs = [
            _signal(id="us.growth.payrolls", as_of=date(2024, m, 1)) for m in range(1, 6)
        ] + [
            _signal(id="us.inflation.cpi_core", as_of=date(2024, m, 1), force="inflation") for m in range(1, 4)
        ]
        upsert_signals(conn, sigs)
        df = query_latest(conn)
        assert set(df["id"]) == {"us.growth.payrolls", "us.inflation.cpi_core"}

    def test_returns_max_date(self, conn):
        sigs = [_signal(as_of=date(2024, m, 1), value=float(m)) for m in range(1, 6)]
        upsert_signals(conn, sigs)
        df = query_latest(conn)
        row = df[df["id"] == "us.growth.payrolls"].iloc[0]
        assert str(row["as_of"])[:10] == "2024-05-01"
        assert abs(row["value"] - 5.0) < 1e-9


class TestQuerySeries:
    def test_full_series(self, conn):
        sigs = [_signal(as_of=date(2024, m, 1)) for m in range(1, 7)]
        upsert_signals(conn, sigs)
        df = query_series(conn, "us.growth.payrolls")
        assert len(df) == 6

    def test_filtered_by_start(self, conn):
        sigs = [_signal(as_of=date(2024, m, 1)) for m in range(1, 7)]
        upsert_signals(conn, sigs)
        df = query_series(conn, "us.growth.payrolls", start="2024-04-01")
        assert len(df) == 3  # Apr, May, Jun


class TestDeleteFutureSignals:
    def test_removes_only_future_rows(self, conn):
        upsert_signals(conn, [
            _signal(as_of=date(2024, 1, 1)),
            _signal(as_of=date(2099, 1, 1)),
        ])

        assert delete_future_signals(conn) == 1
        rows = query_series(conn, "us.growth.payrolls")
        assert list(rows["as_of"].dt.year) == [2024]


# ── Storage-growth regression (root cause of the 10.9 GB signals.duckdb) ──────────────
# DELETE-then-INSERT on a PRIMARY KEY table never reclaims the deleted tuples in DuckDB, so
# rewriting the full history every pipeline run leaked a table copy per run. Upserts must
# update in place: physical rows must stay equal to live rows however often we re-run.

def _physical_rows(conn, table: str) -> int:
    conn.execute("CHECKPOINT")
    return conn.execute(
        f"SELECT COALESCE(SUM(m), 0) FROM (SELECT row_group_id, MAX(count) m "
        f"FROM pragma_storage_info('{table}') GROUP BY 1)"
    ).fetchone()[0]


class TestUpsertDoesNotLeakStorage:
    def test_signals_rerun_does_not_grow_physical_rows(self, conn):
        sigs = [_signal(as_of=date(2020, m, 1)) for m in range(1, 13)]
        for _ in range(6):
            upsert_signals(conn, sigs)
        assert conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0] == 12
        assert _physical_rows(conn, "signals") == 12

    def test_composites_rerun_does_not_grow_physical_rows(self, conn):
        snaps = [CompositeSnapshot(country="US", as_of=date(2020, m, 28), growth_score=0.1 * m)
                 for m in range(1, 13)]
        for _ in range(6):
            upsert_composites(conn, snaps)
        assert conn.execute("SELECT COUNT(*) FROM composites").fetchone()[0] == 12
        assert _physical_rows(conn, "composites") == 12

    def test_debt_stress_and_stage_rerun_do_not_grow(self, conn):
        qs = [date(2020, 3, 31), date(2020, 6, 30), date(2020, 9, 30), date(2020, 12, 31)]
        stress = [DebtStressSnapshot(country="US", as_of=q, stress_score=0.1) for q in qs]
        stage = [DebtCycleStageSnapshot(country="US", as_of=q, stage="reflation") for q in qs]
        for _ in range(6):
            upsert_debt_stress(conn, stress)
            upsert_debt_cycle_stage(conn, stage)
        assert _physical_rows(conn, "debt_stress_snapshots") == 4
        assert _physical_rows(conn, "debt_cycle_stage_snapshots") == 4

    def test_validator_verdicts_rerun_does_not_grow(self, conn):
        v = [ValidatorVerdict(country="US", as_of=date(2026, 1, 1), axis="growth",
                              validator_key="cfnai_ma3", verdict="AGREE")]
        for _ in range(6):
            upsert_validator_verdicts(conn, v)
        assert conn.execute("SELECT COUNT(*) FROM validator_verdicts").fetchone()[0] == 1
        assert _physical_rows(conn, "validator_verdicts") == 1


class TestUpsertSemantics:
    def test_composites_replace_same_month_with_new_as_of(self, conn):
        upsert_composites(conn, [CompositeSnapshot(country="US", as_of=date(2020, 5, 10),
                                                   growth_score=1.0)])
        upsert_composites(conn, [CompositeSnapshot(country="US", as_of=date(2020, 5, 20),
                                                   growth_score=2.0)])
        rows = conn.execute("SELECT as_of, growth_score FROM composites").fetchall()
        assert rows == [(date(2020, 5, 20), 2.0)]

    def test_composites_other_months_and_countries_untouched(self, conn):
        upsert_composites(conn, [
            CompositeSnapshot(country="US", as_of=date(2020, 4, 30), growth_score=1.0),
            CompositeSnapshot(country="EZ", as_of=date(2020, 5, 10), growth_score=3.0),
        ])
        upsert_composites(conn, [CompositeSnapshot(country="US", as_of=date(2020, 5, 20),
                                                   growth_score=2.0)])
        rows = conn.execute(
            "SELECT country, as_of, growth_score FROM composites ORDER BY country, as_of"
        ).fetchall()
        assert rows == [("EZ", date(2020, 5, 10), 3.0), ("US", date(2020, 4, 30), 1.0),
                        ("US", date(2020, 5, 20), 2.0)]

    def test_base_composite_upsert_preserves_rolling_columns(self, conn):
        upsert_composites(conn, [CompositeSnapshot(country="US", as_of=date(2020, 5, 28),
                                                   growth_score=1.0)])
        conn.execute("UPDATE composites SET growth_score_48m = 7.5, inflation_score_90m = -2.5")
        upsert_composites(conn, [CompositeSnapshot(country="US", as_of=date(2020, 5, 28),
                                                   growth_score=1.5)])
        row = conn.execute(
            "SELECT growth_score, growth_score_48m, inflation_score_90m FROM composites"
        ).fetchone()
        assert row == (1.5, 7.5, -2.5)

    def test_signals_upsert_updates_value_in_place(self, conn):
        upsert_signals(conn, [_signal(value=0.01)])
        upsert_signals(conn, [_signal(value=0.02, zscore=1.25)])
        assert conn.execute("SELECT value, zscore FROM signals").fetchone() == (0.02, 1.25)

    def test_debt_stage_replaces_same_quarter(self, conn):
        upsert_debt_cycle_stage(conn, [DebtCycleStageSnapshot(country="US", as_of=date(2020, 3, 15),
                                                              stage="squeeze")])
        upsert_debt_cycle_stage(conn, [DebtCycleStageSnapshot(country="US", as_of=date(2020, 3, 31),
                                                              stage="reflation")])
        assert conn.execute("SELECT as_of, stage FROM debt_cycle_stage_snapshots").fetchall() == [
            (date(2020, 3, 31), "reflation")]


class TestUpsertRejectsDuplicateKeysInBatch:
    """ON CONFLICT DO UPDATE silently keeps only the first row of a same-key group in the
    source rowset — verified against this DuckDB build, no error raised. The old
    DELETE-then-INSERT this replaced would have hit the PRIMARY KEY and failed loudly on
    the same input, so _upsert_in_place must reject it instead of upserting one arbitrary
    row and discarding the rest unnoticed."""

    def test_signals_duplicate_id_and_as_of_raises(self, conn):
        dup = [_signal(value=0.01), _signal(value=0.02)]
        with pytest.raises(ValueError, match="duplicate-key"):
            upsert_signals(conn, dup)
        assert conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0] == 0

    def test_composites_duplicate_country_and_as_of_raises(self, conn):
        dup = [
            CompositeSnapshot(country="US", as_of=date(2020, 5, 28), growth_score=1.0),
            CompositeSnapshot(country="US", as_of=date(2020, 5, 28), growth_score=2.0),
        ]
        with pytest.raises(ValueError, match="duplicate-key"):
            upsert_composites(conn, dup)
        assert conn.execute("SELECT COUNT(*) FROM composites").fetchone()[0] == 0

    def test_validator_verdicts_duplicate_full_key_raises(self, conn):
        dup = [
            ValidatorVerdict(country="US", as_of=date(2026, 1, 1), axis="growth",
                             validator_key="cfnai_ma3", verdict="AGREE"),
            ValidatorVerdict(country="US", as_of=date(2026, 1, 1), axis="growth",
                             validator_key="cfnai_ma3", verdict="CONTRADICT"),
        ]
        with pytest.raises(ValueError, match="duplicate-key"):
            upsert_validator_verdicts(conn, dup)
        assert conn.execute("SELECT COUNT(*) FROM validator_verdicts").fetchone()[0] == 0

    def test_distinct_keys_in_same_batch_still_succeed(self, conn):
        # Guard against a false positive: rows with different keys must upsert normally.
        upsert_signals(conn, [_signal(as_of=date(2024, 1, 1)), _signal(as_of=date(2024, 2, 1))])
        assert conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0] == 2


# ── DuckDB 2.0 pending-result regression ─────────────────────────────────────────────
# `conn.execute()` returns the connection, so fetching only PART of a result (fetchone,
# fetchmany) leaves that result's stream open. DuckDB 2.0 made register()/unregister()
# refuse to run while one is — so every pipeline run died at Pass 1 on 2.0.1, because
# delete_future_signals() counts with fetchone() and upsert_signals() registers its
# staging frame straight after. The suite never caught it: nothing left a partial fetch
# before a write. These tests leave one deliberately, which is the only way this class
# of bug is visible from a test rather than from a production run.

def _leave_pending_result(conn) -> None:
    """Leave an unfinished result stream on the connection, as a partial fetch does."""
    conn.execute("SELECT * FROM signals UNION ALL SELECT * FROM signals").fetchone()


def _pending_results_block_register(conn) -> bool:
    """True on the DuckDB versions where this bug can bite (2.0+)."""
    _leave_pending_result(conn)
    try:
        conn.register("_probe", pd.DataFrame({"a": [1]}))
        conn.unregister("_probe")
        return False
    except duckdb.Error:
        return True
    finally:
        drain(conn)


class TestPendingResultDoesNotBreakWrites:
    def test_the_guard_is_testing_something_on_this_duckdb(self, conn):
        """Records which DuckDB this run exercised — the tests below are only a real
        test of the fix on 2.0+, and silently vacuous on 1.x."""
        upsert_signals(conn, [_signal()])
        blocks = _pending_results_block_register(conn)
        assert blocks is (int(duckdb.__version__.split(".")[0]) >= 2)

    def test_upsert_signals_after_partial_fetch(self, conn):
        upsert_signals(conn, [_signal(as_of=date(2024, 1, 1))])
        _leave_pending_result(conn)
        assert upsert_signals(conn, [_signal(as_of=date(2024, 2, 1))]) == 1
        assert query_series(conn, "us.growth.payrolls").shape[0] == 2

    def test_delete_future_signals_leaves_no_pending_result_when_none_found(self, conn):
        """The actual Pass-1 sequence, and the case that bit production: with NO future
        rows the function counts and returns, so nothing drains the count's stream and
        the next register() dies. With a future row the follow-up DELETE replaced the
        stream by luck — which is why the same code looked fine whenever the DB happened
        to hold a forecast-dated row."""
        upsert_signals(conn, [_signal(as_of=date(2024, 1, 1))])
        assert delete_future_signals(conn) == 0
        assert upsert_signals(conn, [_signal(as_of=date(2024, 2, 1))]) == 1

    def test_delete_future_signals_leaves_no_pending_result_when_rows_found(self, conn):
        upsert_signals(conn, [_signal(as_of=date(2024, 1, 1)),
                              _signal(as_of=date(2099, 1, 1))])
        assert delete_future_signals(conn) == 1
        assert upsert_signals(conn, [_signal(as_of=date(2024, 2, 1))]) == 1

    def test_every_upsert_survives_a_pending_result(self, conn):
        """All five upserts and both rolling updates go through one connection."""
        qs = [date(2020, 3, 31), date(2020, 6, 30)]
        writes = [
            lambda: upsert_signals(conn, [_signal(as_of=date(2020, 1, 1))]),
            lambda: upsert_composites(
                conn, [CompositeSnapshot(country="US", as_of=date(2020, 1, 31),
                                         growth_score=0.4)]),
            lambda: upsert_composites_pit(
                conn, "US", pd.DataFrame({"growth_score": [0.2, 0.3]},
                                         index=pd.to_datetime(["2020-01-31", "2020-02-29"]))),
            lambda: upsert_debt_stress(
                conn, [DebtStressSnapshot(country="US", as_of=q, stress_score=0.1)
                       for q in qs]),
            lambda: upsert_debt_cycle_stage(
                conn, [DebtCycleStageSnapshot(country="US", as_of=q, stage="reflation")
                       for q in qs]),
            lambda: upsert_validator_verdicts(
                conn, [ValidatorVerdict(country="US", as_of=date(2026, 1, 1), axis="growth",
                                        validator_key="cfnai_ma3", verdict="AGREE")]),
            lambda: update_rolling_composites(
                conn, [CompositeSnapshot(country="US", as_of=date(2020, 1, 31),
                                         growth_score=0.4, inflation_score=0.1,
                                         disequilibrium_score=0.2)], "48m", "12m"),
            lambda: update_inflation_rolling(
                conn, [CompositeSnapshot(country="US", as_of=date(2020, 1, 31),
                                         inflation_score=0.1)], "90m"),
            lambda: log_weight_changes(
                conn, [{"country": "US", "signal_id": "us.growth.payrolls",
                        "basket": "growth", "old_importance": 0.5,
                        "new_importance": 0.7}]),
        ]
        for write in writes:
            upsert_signals(conn, [_signal()])        # give the probe rows to stream
            _leave_pending_result(conn)
            assert write() >= 0

    def test_staging_view_is_cleaned_up_after_a_failed_write(self, conn):
        """A refused batch must still unregister, so the next write can register again —
        the unregister is drained for the same reason the register is."""
        dupes = [_signal(as_of=date(2024, 1, 1)), _signal(as_of=date(2024, 1, 1))]
        with pytest.raises(ValueError, match="duplicate-key"):
            upsert_signals(conn, dupes)
        assert upsert_signals(conn, [_signal(as_of=date(2024, 3, 1))]) == 1
        assert query_series(conn, "us.growth.payrolls").shape[0] == 1

    def test_store_never_leaves_a_partial_fetch(self):
        """Source guard. A `.fetchone()` in the store layer is the bug itself: use
        `_scalar()`, which fetches to exhaustion. Readers elsewhere open and close their
        own connection, so the rule is enforced here, where writes register frames."""
        import ast
        tree = ast.parse((Path(__file__).resolve().parents[1] / "store" / "store.py").read_text())
        partial = [
            node.func.attr for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("fetchone", "fetchmany")
        ]
        assert partial == [], f"store.py leaves a partial fetch: {partial}"
