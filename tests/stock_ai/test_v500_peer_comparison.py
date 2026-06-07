"""
FOS v5.0 Phase A peer comparison QA.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.peer_comparison_engine import build_peer_comparison, classify_sector
from core.report_builder import ReportBuilder


PASSED: list[str] = []
FAILED: list[str] = []


def ok(name: str, msg: str = "") -> None:
    PASSED.append(name)
    print(f"  PASS  {name}" + (f" - {msg}" if msg else ""))


def fail(name: str, msg: str) -> None:
    FAILED.append(name)
    print(f"  FAIL  {name} - {msg}")


def test_supported_sector_classification() -> None:
    samples = {
        "banking": {"sector": "銀行 / 金融"},
        "technology": {"sector": "科技 / 互聯網"},
        "insurance": {"sector": "保險 / 金融"},
        "property": {"sector": "地產 / 香港"},
        "energy": {"sector": "能源 / 石油天然氣"},
    }
    for expected, payload in samples.items():
        assert classify_sector(payload) == expected, (expected, payload)
    ok("supported-sector-classification")


def test_9988_peer_comparison_shape() -> None:
    result = build_peer_comparison("9988.HK")
    assert isinstance(result.get("peer_group"), list), result
    assert isinstance(result.get("comparison_table"), list), result
    assert isinstance(result.get("peer_verdict"), str), result
    assert result["peer_group"], result
    assert result["comparison_table"], result
    assert result["comparison_table"][0]["ticker"] == "9988.HK", result["comparison_table"][0]
    for field in ("pe_ratio", "pb_ratio", "roe", "dividend_yield", "market_cap", "revenue_growth"):
        assert field in result["comparison_table"][0], field
    ok("9988-peer-comparison-shape", result.get("peer_verdict", ""))


def test_subject_payload_override_and_verdict() -> None:
    package = {
        "market_data": {
            "ticker": "9988.HK",
            "pe_ratio": 1.0,
            "revenue_growth": 0.99,
            "roe": 99.0,
        }
    }
    result = build_peer_comparison("9988.HK", package)
    verdict = result["peer_verdict"]
    assert "9988.HK" in verdict, verdict
    assert "估值最便宜" in verdict, verdict
    assert "收入增長最快" in verdict, verdict
    assert "盈利能力最強" in verdict, verdict
    ok("subject-payload-verdict", verdict)


def test_report_builder_includes_v5_peer_payload() -> None:
    market = {
        "ticker": "9988.HK",
        "company_name": "Alibaba Group",
        "current_price": 82.35,
        "pe_ratio": 14.8,
        "pb_ratio": 1.6,
        "market_cap": 1_580_000_000_000,
        "revenue_ttm": 941_000_000_000,
        "net_income_ttm": 79_000_000_000,
        "roe": 8.6,
        "dividend_yield": 1.2,
    }
    sections = ReportBuilder().build({
        "report_metadata": {"stock_code": "9988.HK"},
        "market_data": market,
        "financial_analysis": market,
        "risk_analysis": {"composite_risk_score": 4.1, "risk_items": [{"risk_name": "市場風險", "score_raw": 4.1}]},
        "news_analysis": {},
    })
    assert "peer_comparison_v5" in sections, sections.keys()
    assert sections["peer_comparison_v5"].get("comparison_table"), sections["peer_comparison_v5"]
    ok("report-builder-peer-v5")


def run_all() -> bool:
    print("=" * 60)
    print("FOS v5.0 Phase A Peer Comparison QA Suite")
    print("=" * 60)
    for test in (
        test_supported_sector_classification,
        test_9988_peer_comparison_shape,
        test_subject_payload_override_and_verdict,
        test_report_builder_includes_v5_peer_payload,
    ):
        try:
            test()
        except Exception as exc:
            fail(test.__name__, str(exc))

    total = len(PASSED) + len(FAILED)
    print("\n" + "=" * 60)
    print(f"RESULT: {len(PASSED)}/{total} PASS")
    if FAILED:
        print(f"FAILED: {FAILED}")
    else:
        print("FOS v5.0 Phase A Peer Comparison QA: ALL PASS")
    print("=" * 60)
    return not FAILED


if __name__ == "__main__":
    sys.exit(0 if run_all() else 1)
