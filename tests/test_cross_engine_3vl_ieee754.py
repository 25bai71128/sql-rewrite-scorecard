"""Tests for the cross-engine SQL 3VL NULL, IEEE-754, and 100k-row benchmark."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "benchmarks") not in sys.path:
    sys.path.insert(0, str(ROOT / "benchmarks"))

import cross_engine_3vl_ieee754_bench as bench  # noqa: E402


def test_3vl_rules_match_oracle_on_supported_engines():
    res = bench.run_3vl_rule_suite()
    summary = res["summary"]
    assert summary["total_rules"] == 10
    assert summary["expected_sound_count"] == 3
    assert summary["expected_unsound_count"] == 7

    for eng in ("sqlite3", "duckdb", "polars", "datafusion"):
        eng_sum = summary["per_engine_oracle_agreement"][eng]
        assert eng_sum["supported_rules"] >= 8
        assert eng_sum["agreed_with_oracle"] == eng_sum["supported_rules"]


def test_ieee754_audit_detects_cross_engine_divergences():
    audit = bench.run_ieee754_semantics_audit()
    assert audit["engines"]["sqlite3"]["converts_nan_to_null"] is True
    assert audit["engines"]["duckdb"]["converts_nan_to_null"] is False
    assert audit["divergences"]["has_topk_divergence"] is True
    assert audit["divergences"]["has_distinct_count_divergence"] is True


def test_latency_benchmark_agrees_across_engines_and_renders_markdown():
    lat = bench.run_100k_latency_benchmark(n_rows=5_000, warmup=1, repeats=3)
    assert lat["all_top20_group_ids_match"] is True
    assert lat["all_result_hashes_match"] is True
    for eng in ("sqlite3", "duckdb", "polars", "datafusion"):
        assert lat["engines"][eng]["p50_ms"] > 0.0
        assert lat["engines"][eng]["rows_per_sec_p50"] > 0

    report = bench.run_all(n_rows=5_000)
    md = bench.render_markdown(report)
    assert "Lean-4 3VL NULL Rewrite Soundness Matrix" in md
    assert "IEEE-754" in md
