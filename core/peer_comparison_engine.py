"""
FOS v5.0 Phase A - Peer Comparison Engine.

Builds a lightweight sector peer table from hk_stock_master_data.json first,
with optional report payload overrides for the subject company.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.safe_math import safe_float
from core.utils import normalize_hk_ticker


MASTER_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "hk_stock_master_data.json"

SUPPORTED_SECTORS = {
    "banking": ("銀行", "bank"),
    "technology": ("科技", "technology", "internet", "semiconductor"),
    "insurance": ("保險", "insurance"),
    "property": ("地產", "property", "real estate", "reit"),
    "energy": ("能源", "energy", "oil", "gas", "coal"),
}

SECTOR_LABELS = {
    "banking": "銀行",
    "technology": "科技",
    "insurance": "保險",
    "property": "地產",
    "energy": "能源",
}

METRIC_FIELDS = ("pe_ratio", "pb_ratio", "roe", "dividend_yield", "market_cap", "revenue_growth")


def _load_master_data() -> dict[str, dict[str, Any]]:
    try:
        with open(MASTER_DATA_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _text_blob(data: dict[str, Any]) -> str:
    keys = ("sector", "sector_zh", "sector_en", "market_type", "market_type_zh", "business", "business_zh", "business_en")
    return " ".join(str(data.get(key, "")) for key in keys).lower()


def classify_sector(data: dict[str, Any]) -> str:
    blob = _text_blob(data)
    for sector_key, tokens in SUPPORTED_SECTORS.items():
        if any(token.lower() in blob for token in tokens):
            return sector_key
    return ""


def _metric(value: Any) -> float | None:
    number = safe_float(value)
    return number if number != 0 else None


def _revenue_growth(data: dict[str, Any]) -> float | None:
    value = data.get("revenue_growth")
    if isinstance(value, list):
        values = [safe_float(item) for item in value if item is not None]
        values = [item for item in values if item != 0]
        if values:
            return values[-1]
    direct = _metric(value)
    if direct is not None:
        return direct
    revenue = safe_float(data.get("revenue") or data.get("revenue_ttm"))
    prior = safe_float(data.get("revenue_prior") or data.get("revenue_previous") or data.get("revenue_ttm_prior"))
    if revenue and prior:
        return (revenue - prior) / prior
    return None


def _company_name(ticker: str, data: dict[str, Any]) -> str:
    return str(data.get("name_zh") or data.get("company_name_zh") or data.get("company_name") or data.get("name_en") or ticker)


def _row(ticker: str, data: dict[str, Any], subject: bool = False) -> dict[str, Any]:
    return {
        "ticker": ticker,
        "company_name": _company_name(ticker, data),
        "sector": SECTOR_LABELS.get(classify_sector(data), data.get("sector_zh") or data.get("sector") or ""),
        "pe_ratio": _metric(data.get("pe_ratio") or data.get("pe")),
        "pb_ratio": _metric(data.get("pb_ratio") or data.get("pb")),
        "roe": _metric(data.get("roe")),
        "dividend_yield": _metric(data.get("dividend_yield")),
        "market_cap": _metric(data.get("market_cap")),
        "market_cap_bn": _metric(data.get("market_cap_bn")) or (safe_float(data.get("market_cap")) / 1_000_000_000 if safe_float(data.get("market_cap")) else None),
        "revenue_growth": _revenue_growth(data),
        "is_subject": subject,
    }


def _subject_payload(report_package: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(report_package, dict):
        return {}
    merged: dict[str, Any] = {}
    for key in ("company_metadata", "market_data", "financial_analysis", "financial_data"):
        value = report_package.get(key)
        if isinstance(value, dict):
            merged.update(value)
    return merged


def _merge_subject_data(master: dict[str, Any], report_package: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(master or {})
    payload = _subject_payload(report_package)
    for key in METRIC_FIELDS + ("revenue", "revenue_ttm", "name_zh", "name_en", "company_name", "company_name_zh", "sector", "sector_zh", "sector_en"):
        if payload.get(key) not in (None, "", "N/A"):
            merged[key] = payload[key]
    return merged


def _peer_universe(master: dict[str, dict[str, Any]], sector_key: str) -> list[tuple[str, dict[str, Any]]]:
    if not sector_key:
        return []
    return [(ticker, data) for ticker, data in master.items() if classify_sector(data) == sector_key]


def _rank_value(rows: list[dict[str, Any]], key: str, reverse: bool = False) -> dict[str, Any] | None:
    values = [row for row in rows if row.get(key) is not None]
    if not values:
        return None
    return sorted(values, key=lambda row: row.get(key), reverse=reverse)[0]


def _peer_verdict(subject: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    if not subject or not rows:
        return "同行資料不足，暫未形成比較結論。"
    ticker = subject.get("ticker", "")
    verdicts = []
    cheapest = _rank_value(rows, "pe_ratio")
    fastest = _rank_value(rows, "revenue_growth", reverse=True)
    strongest = _rank_value(rows, "roe", reverse=True)
    richest_yield = _rank_value(rows, "dividend_yield", reverse=True)

    if cheapest and cheapest.get("ticker") == ticker:
        verdicts.append("估值最便宜")
    if fastest and fastest.get("ticker") == ticker:
        verdicts.append("收入增長最快")
    if strongest and strongest.get("ticker") == ticker:
        verdicts.append("盈利能力最強")
    if richest_yield and richest_yield.get("ticker") == ticker:
        verdicts.append("股息回報最高")
    if verdicts:
        return f"{ticker}：" + "，".join(verdicts) + "。"

    parts = []
    if cheapest:
        parts.append(f"{cheapest['ticker']} 估值最便宜")
    if fastest:
        parts.append(f"{fastest['ticker']} 收入增長最快")
    if strongest:
        parts.append(f"{strongest['ticker']} 盈利能力最強")
    return "；".join(parts) + "。" if parts else "同行指標接近，暫未見單一公司明顯領先。"


def build_peer_comparison(ticker: str, report_package: dict[str, Any] | None = None, limit: int = 6) -> dict[str, Any]:
    normalized = normalize_hk_ticker(ticker)
    master = _load_master_data()
    subject_master = master.get(normalized, {})
    subject_data = _merge_subject_data(subject_master, report_package)
    sector_key = classify_sector(subject_data)
    peers_raw = _peer_universe(master, sector_key)

    rows = []
    seen = set()
    subject_row = _row(normalized, subject_data, subject=True)
    rows.append(subject_row)
    seen.add(normalized)

    for peer_ticker, peer_data in sorted(peers_raw, key=lambda item: safe_float(item[1].get("market_cap")), reverse=True):
        if peer_ticker in seen:
            continue
        rows.append(_row(peer_ticker, peer_data))
        seen.add(peer_ticker)
        if len(rows) >= max(2, limit):
            break

    peer_group = [
        {"ticker": row["ticker"], "company_name": row["company_name"], "sector": row["sector"]}
        for row in rows
    ]
    return {
        "peer_group": peer_group,
        "comparison_table": rows,
        "peer_verdict": _peer_verdict(subject_row, rows),
        "sector": SECTOR_LABELS.get(sector_key, ""),
        "data_source": "hk_stock_master_data.json",
    }
