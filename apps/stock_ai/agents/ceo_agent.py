"""
agents/ceo_agent.py
Buildway Tech (HK) Limited ??CEO Agent
Role: Main coordinator ??receives user request, orchestrates all agents,
combines outputs into a unified report package
"""

import logging
from typing import Dict, Any, Optional, List
from core.agent_personas import get_persona
from core.config import APP_VERSION, BUILD_STAGE
from core.data_confidence import (
    INVALID,
    INVALID_MARKET_DATA_MESSAGE,
    INVALID_PDF_NOTICE,
    PARTIAL_DATA_WARNING,
    confidence_label,
)
from core.safe_math import safe_number
from core.utils import normalize_hk_ticker, get_timestamp
from core.news_intelligence import not_connected_result
from apps.stock_ai.data.sample_data import get_sample_market_data, get_sample_financial_history, get_sample_news_sentiment

from apps.stock_ai.agents.market_data_agent import MarketDataAgent
from apps.stock_ai.agents.financial_analyst_agent import FinancialAnalystAgent
from apps.stock_ai.agents.risk_management_agent import RiskManagementAgent
from apps.stock_ai.agents.news_intelligence_agent import NewsIntelligenceAgent
from apps.stock_ai.agents.hk_ipo_agent import HKIPOAgent
from apps.stock_ai.agents.portfolio_manager_agent import PortfolioManagerAgent
from apps.stock_ai.agents.investment_committee_agent import InvestmentCommitteeAgent

# v4.0 engines ??wiring fix
try:
    from core.source_registry import build_source_registry, compute_coverage_pct, compute_confidence_level
    _HAS_SOURCE_REGISTRY = True
except ImportError:
    _HAS_SOURCE_REGISTRY = False

try:
    from core.market_snapshot_engine import build_market_snapshot
    _HAS_MARKET_SNAPSHOT_ENGINE = True
except ImportError:
    _HAS_MARKET_SNAPSHOT_ENGINE = False

try:
    from core.competitive_landscape_engine import build_competitive_landscape
    _HAS_COMPETITIVE_LANDSCAPE = True
except ImportError:
    _HAS_COMPETITIVE_LANDSCAPE = False

try:
    from core.investment_conclusion_engine import build_investment_conclusion
    _HAS_INVESTMENT_CONCLUSION = True
except ImportError:
    _HAS_INVESTMENT_CONCLUSION = False


logger = logging.getLogger(__name__)


class CEOAgent:
    """
    CEO Agent ??Master Coordinator
    Orchestrates the full multi-agent analysis pipeline.
    Receives user input, delegates to specialist agents, assembles final report package.
    """

    AGENT_NAME = "CEO Agent"
    AGENT_ROLE = "Master coordinator for the multi-agent analysis pipeline"

    def __init__(self):
        # Instantiate all specialist agents
        self.market_agent = MarketDataAgent()
        self.financial_agent = FinancialAnalystAgent()
        self.risk_agent = RiskManagementAgent()
        self.news_agent = NewsIntelligenceAgent()
        self.ipo_agent = HKIPOAgent()
        self.portfolio_agent = PortfolioManagerAgent()
        self.ic_agent = InvestmentCommitteeAgent()
        self.agent_status: Dict[str, str] = {}
        self.agent_error_log: List[str] = []

    def run_agent_safely(self, agent_name, agent_callable, fallback_data):
        """Run an agent without allowing one failure to stop orchestration."""
        self.agent_status[agent_name] = "running"
        try:
            result = agent_callable()
            self.agent_status[agent_name] = "摰?"
            return result
        except Exception as exc:
            logger.exception("%s failed: %s", agent_name, exc)
            # Fallback succeeded ??? (not 憭望?, since we have a result)
            self.agent_status[agent_name] = "?"
            self.agent_error_log.append(f"{agent_name} ???: {str(exc)}")
            if isinstance(fallback_data, dict):
                fallback = dict(fallback_data)
                fallback["status"] = "fallback"
                fallback["failed_agent"] = agent_name
                fallback["warning"] = fallback.get("warning") or "Agent failed; fallback data was used."
                return fallback
            return fallback_data

    def run_analysis(
        self,
        ticker: str,
        company_name: Optional[str] = None,
        risk_preference: str = "銝剔?",
        report_type: str = "擐葛?∠巨?箄???勗?",
        portfolio_size_hkd: Optional[float] = None,
        manual_news: Optional[List[Dict]] = None,
        progress_callback=None,
    ) -> Dict[str, Any]:
        """
        Main entry point. Run the full multi-agent analysis pipeline.

        Args:
            ticker: HK stock code (e.g. '3416' or '3416.HK')
            company_name: Optional company name override
            risk_preference: '靽?' | '銝剔?' | '?脣?'
            portfolio_size_hkd: Optional portfolio size for position sizing
            manual_news: Optional list of manually entered news items
            progress_callback: Optional callable(step, total, message) for UI progress

        Returns:
            Complete report package dict
        """
        normalized_ticker = normalize_hk_ticker(ticker)
        analysis_context = {
            "stock_code": normalized_ticker,
            "company_name": company_name or "",
            "investor_style": risk_preference,
            "report_type": report_type,
            "language": "zh-HK",
        }
        print(f"[CEO Agent] Received stock_code = {analysis_context['stock_code']}")
        self.agent_status = {
            "CEO Agent": "running",
            "Market Data Agent": "pending",
            "Financial Analyst Agent": "pending",
            "Risk Agent": "pending",
            "News Intelligence Agent": "pending",
            "Portfolio Manager Agent": "pending",
            "Investment Committee Agent": "pending",
        }
        self.agent_error_log = []
        total_steps = 7

        def _progress(step: int, message: str):
            if progress_callback:
                progress_callback(step, total_steps, message)

        # ?? Step 1: Market Data ???????????????????????????????????????????????
        _progress(1, f"?? 撣?豢?隞??嚗迤?函??{normalized_ticker} 撣?豢?...")
        market_data = self.run_agent_safely(
            "Market Data Agent",
            lambda: self.market_agent.fetch(
                normalized_ticker,
                company_name,
                analysis_context=analysis_context,
            ),
            self._fallback_market_data(analysis_context),
        )
        market_data["ticker"] = analysis_context["stock_code"]
        data_confidence = market_data.get("data_confidence", "LOW")
        analysis_context["data_confidence"] = data_confidence
        analysis_context["data_confidence_label"] = market_data.get("data_confidence_label", confidence_label(data_confidence))

        if data_confidence == INVALID:
            self.agent_status.update({
                "Financial Analyst Agent": "skipped",
                "Risk Agent": "skipped",
                "News Intelligence Agent": "skipped",
                "Portfolio Manager Agent": "skipped",
                "Investment Committee Agent": "skipped",
                "CEO Agent": "摰?",
            })
            _progress(7, "Invalid ticker; using fallback analysis outputs.")
            financial_history = self._invalid_financial_history(analysis_context)
            financial_analysis = self._invalid_financial_analysis(analysis_context)
            risk_analysis = self._invalid_risk_analysis(analysis_context, risk_preference)
            news_analysis = self._invalid_news_analysis(analysis_context)
            portfolio_analysis = self._invalid_portfolio_analysis(analysis_context, risk_preference)
            ic_result = self._invalid_ic_result(analysis_context)
            agent_opinions = self._build_agent_opinions(
                analysis_context,
                market_data,
                financial_analysis,
                risk_analysis,
                news_analysis,
                portfolio_analysis,
                ic_result,
            )
            return self._assemble_report_package(
                ticker=normalized_ticker,
                analysis_context=analysis_context,
                market_data=market_data,
                financial_history=financial_history,
                financial_analysis=financial_analysis,
                risk_analysis=risk_analysis,
                news_analysis=news_analysis,
                portfolio_analysis=portfolio_analysis,
                ic_result=ic_result,
                agent_opinions=agent_opinions,
                risk_preference=risk_preference,
            )

        financial_history = self.run_agent_safely(
            "Market Data Agent",
            lambda: self.market_agent.get_financial_history(normalized_ticker),
            self._fallback_financial_history(analysis_context),
        )
        financial_history["ticker"] = analysis_context["stock_code"]

        # ?? Step 2: Financial Analysis ????????????????????????????????????????
        _progress(2, "? 鞎∪???撣思誨??甇??脰?DCF?摯?澆???..")
        financial_analysis = self.run_agent_safely(
            "Financial Analyst Agent",
            lambda: self.financial_agent.analyze(
                market_data,
                financial_history,
                analysis_context=analysis_context,
            ),
            self._fallback_financial_analysis(analysis_context),
        )

        # ?? Step 3: Risk Analysis ?????????????????????????????????????????????
        _progress(3, "?? 憸券蝞∠?隞??嚗迤?刻?隡啣?蝬剖漲憸券...")
        risk_analysis = self.run_agent_safely(
            "Risk Agent",
            lambda: self.risk_agent.analyze(
                market_data,
                financial_analysis,
                risk_preference,
                analysis_context=analysis_context,
            ),
            self._fallback_risk_analysis(analysis_context, risk_preference),
        )

        # ?? Step 4: News Intelligence ?????????????????????????????????????????
        _progress(4, "? ?啗??隞??嚗迤?典????湔?蝺?..")
        news_analysis = self.run_agent_safely(
            "News Intelligence Agent",
            lambda: self.news_agent.analyze(
                normalized_ticker,
                company_name=market_data.get("company_name"),
                manual_news=manual_news,
                analysis_context=analysis_context,
            ),
            self._fallback_news_analysis(analysis_context),
        )

        # ?? Step 5: Portfolio Management ??????????????????????????????????????
        _progress(5, "?? ??蝯?蝞∠?隞??嚗迤?刻?蝞?撱箄降...")
        portfolio_analysis = self.run_agent_safely(
            "Portfolio Manager Agent",
            lambda: self.portfolio_agent.analyze(
                market_data,
                risk_analysis,
                financial_analysis,
                risk_preference=risk_preference,
                portfolio_size_hkd=portfolio_size_hkd,
                analysis_context=analysis_context,
            ),
            self._fallback_portfolio_analysis(analysis_context, risk_preference),
        )

        # ?? Step 6: Investment Committee ??????????????????????????????????????
        _progress(6, "??儭???憪?誨??甇??脰??蝯?撖?..")
        ic_result = self.run_agent_safely(
            "Investment Committee Agent",
            lambda: self.ic_agent.deliberate(
                market_data,
                financial_analysis,
                risk_analysis,
                news_analysis,
                portfolio_analysis,
                analysis_context=analysis_context,
            ),
            self._fallback_ic_result(analysis_context),
        )
        self.agent_status["CEO Agent"] = "摰?"
        agent_opinions = self._build_agent_opinions(
            analysis_context,
            market_data,
            financial_analysis,
            risk_analysis,
            news_analysis,
            portfolio_analysis,
            ic_result,
        )

        # ?? Step 7: Assemble Report Package ???????????????????????????????????
        _progress(7, "?? 甇??游??勗?...")
        report_package = self._assemble_report_package(
            ticker=normalized_ticker,
            analysis_context=analysis_context,
            market_data=market_data,
            financial_history=financial_history,
            financial_analysis=financial_analysis,
            risk_analysis=risk_analysis,
            news_analysis=news_analysis,
            portfolio_analysis=portfolio_analysis,
            ic_result=ic_result,
            agent_opinions=agent_opinions,
            risk_preference=risk_preference,
        )

        # ?? v4.0 engine injection ?????????????????????????????????????????????
        report_package = self._inject_v4_engines(report_package)

        return report_package

    def _assemble_report_package(
        self,
        ticker: str,
        analysis_context: Dict[str, Any],
        market_data: Dict[str, Any],
        financial_history: Dict[str, Any],
        financial_analysis: Dict[str, Any],
        risk_analysis: Dict[str, Any],
        news_analysis: Dict[str, Any],
        portfolio_analysis: Dict[str, Any],
        ic_result: Dict[str, Any],
        agent_opinions: List[Dict[str, Any]],
        risk_preference: str,
    ) -> Dict[str, Any]:
        """Assemble all agent outputs into a unified report package."""
        return {
            # ?? Metadata ??????????????????????????????????????????????????????
            "report_metadata": {
                "ticker": ticker,
                "stock_code": analysis_context["stock_code"],
                "company_name": analysis_context.get("company_name") or market_data.get("company_name", ticker),
                "generated_at": get_timestamp(),
                "report_type": analysis_context.get("report_type", "擐葛?∠巨?箄???勗?"),
                "version": APP_VERSION,
                "build_stage": BUILD_STAGE,
                "brand": "Buildway Tech (HK) Limited",
                "risk_preference": risk_preference,
                "analysis_context": analysis_context,
                "is_demo": market_data.get("is_demo", True),
                "data_source": market_data.get("data_source", "蝷箇??豢?"),
                "data_confidence": market_data.get("data_confidence", "LOW"),
                "data_confidence_label": market_data.get("data_confidence_label", confidence_label(market_data.get("data_confidence", "LOW"))),
                "data_confidence_notice": self._data_confidence_notice(market_data, financial_analysis),
                "data_completeness_note": self._data_confidence_notice(market_data, financial_analysis),
                "agent_status": dict(self.agent_status),
                "agent_error_log": list(self.agent_error_log),
                "failed_agents": self._failed_agents(),
            },

            # ?? Agent Outputs ?????????????????????????????????????????????????
            "market_data": market_data,
            "financial_history": financial_history,
            "financial_analysis": financial_analysis,
            "risk_analysis": risk_analysis,
            "news_analysis": news_analysis,
            "portfolio_analysis": portfolio_analysis,
            "ic_result": ic_result,
            "agent_opinions": agent_opinions,
            "agent_status": dict(self.agent_status),
            "agent_error_log": list(self.agent_error_log),

            # ?? Top-level Summary (for quick access) ??????????????????????????
            "summary": {
                "ticker": ticker,
                "stock_code": analysis_context["stock_code"],
                "company_name": analysis_context.get("company_name") or market_data.get("company_name", ""),
                "current_price": market_data.get("current_price", 0),
                "sector": market_data.get("sector", ""),
                "data_confidence": market_data.get("data_confidence", "LOW"),
                "data_confidence_label": market_data.get("data_confidence_label", confidence_label(market_data.get("data_confidence", "LOW"))),
                "verdict": ic_result.get("verdict", "neutral"),
                "verdict_icon": ic_result.get("verdict_meta", {}).get("icon", "?"),
                "risk_score": risk_analysis.get("composite_risk_score", 5),
                "risk_label": risk_analysis.get("risk_label", "銝剔?憸券 ?"),
                "valuation_low": financial_analysis.get("valuation_range", {}).get("low", 0),
                "valuation_mid": financial_analysis.get("valuation_range", {}).get("mid", 0),
                "valuation_high": financial_analysis.get("valuation_range", {}).get("high", 0),
                "health_grade": financial_analysis.get("health_score", {}).get("grade", "N/A"),
                "suggested_position_pct": portfolio_analysis.get("suggested_position_pct", 0),
                "executive_summary": ic_result.get("executive_summary", ""),
            },

            # ?? IPO Module Status ?????????????????????????????????????????????
            "ipo_module": self.ipo_agent.get_status(),
        }

    def _inject_v4_engines(self, report_package: Dict[str, Any]) -> Dict[str, Any]:
        """
        v4.0 wiring fix: inject source_registry, market_snapshot, competitive_landscape,
        and investment_conclusion into the report_package after assembly.
        Safe ??never raises; falls back to empty dict on any error.
        """
        ticker = report_package.get("report_metadata", {}).get("ticker", "")

        # ?? source_registry ???????????????????????????????????????????????????
        if _HAS_SOURCE_REGISTRY:
            try:
                registry = build_source_registry(report_package)
                report_package["source_registry"] = registry
                report_package["data_coverage_pct"] = compute_coverage_pct(registry)
                report_package["confidence_level"] = compute_confidence_level(registry)
            except Exception as exc:
                logger.warning("[CEO] source_registry injection failed: %s", exc)
                report_package.setdefault("source_registry", {})

        # ?? market_snapshot_engine ????????????????????????????????????????????
        if _HAS_MARKET_SNAPSHOT_ENGINE:
            try:
                snap = build_market_snapshot(report_package.get("market_data", {}))
                report_package["market_snapshot_v4"] = snap
            except Exception as exc:
                logger.warning("[CEO] market_snapshot_engine injection failed: %s", exc)

        # ?? competitive_landscape ?????????????????????????????????????????????
        if _HAS_COMPETITIVE_LANDSCAPE and ticker:
            try:
                landscape = build_competitive_landscape(ticker, report_package)
                report_package["competitive_landscape"] = landscape
            except Exception as exc:
                logger.warning("[CEO] competitive_landscape injection failed: %s", exc)

        # ?? investment_conclusion ?????????????????????????????????????????????
        if _HAS_INVESTMENT_CONCLUSION:
            try:
                conclusion = build_investment_conclusion(
                    market_snapshot=report_package.get("market_snapshot_v4") or report_package.get("market_data", {}),
                    financial_data=report_package.get("financial_analysis", {}),
                    risk_assessment=report_package.get("risk_analysis", {}),
                    agent_opinions=report_package.get("agent_opinions", []),
                    competitive_landscape=report_package.get("competitive_landscape", {}),
                    source_registry=report_package.get("source_registry", {}),
                )
                report_package["investment_conclusion"] = conclusion
            except Exception as exc:
                logger.warning("[CEO] investment_conclusion injection failed: %s", exc)

        return report_package

    def _failed_agents(self) -> List[str]:
        return [agent for agent, status in self.agent_status.items() if status == "憭望?"]

    def _data_confidence_notice(self, market_data: Dict[str, Any], financial_analysis: Dict[str, Any]) -> str:
        if market_data.get("data_confidence") == INVALID:
            return INVALID_PDF_NOTICE
        if market_data.get("data_confidence") in {"LOW", "MEDIUM"} or financial_analysis.get("missing_data_flags"):
            return PARTIAL_DATA_WARNING
        return ""

    def _fallback_market_data(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        stock_code = analysis_context["stock_code"]
        data = get_sample_market_data(stock_code)
        data.update({
            "ticker": stock_code,
            "company_name": analysis_context.get("company_name") or "",
            "status": "fallback",
            "summary": "Market data fallback is active.",
            "warning": "Market data agent unavailable; fallback data was used.",
            "missing_data_flags": ["market_data agent unavailable"],
        })
        return data

    def _fallback_financial_history(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        data = get_sample_financial_history(analysis_context["stock_code"])
        data.update({
            "status": "fallback",
            "warning": "Financial history agent unavailable; fallback data was used.",
        })
        return data

    def _fallback_financial_analysis(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        stock_code = analysis_context["stock_code"]
        return {
            "ticker": stock_code,
            "status": "fallback",
            "summary": "Financial analysis fallback is active.",
            "warning": "Financial analysis agent unavailable; fallback data was used.",
            "valuation": "N/A",
            "confidence": 0,
            "is_demo": True,
            "metrics": {"net_debt": 0, "ev_ebitda": 0, "ev_revenue": 0, "dividend_yield": 0},
            "dcf": {"base_intrinsic_price": 0, "scenarios": {}},
            "comps": {"company_pe": 0, "company_pb": 0, "company_ev_ebitda": 0},
            "valuation_range": {
                "current_price": 0,
                "low": 0,
                "mid": 0,
                "high": 0,
                "upside_to_mid": 0,
                "upside_to_high": 0,
                "downside_to_low": 0,
                "verdict": "valuation unavailable",
            },
            "health_score": {"dimension_scores": {}, "overall_score": 0, "grade": "N/A"},
            "sector": "擐葛銝??砍",
            "data_warning": "Financial data is incomplete; fallback data was used.",
            "missing_data_flags": ["financial_analysis agent unavailable"],
        }

    def _invalid_financial_history(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "status": "stopped",
            "years": [],
            "revenue": [],
            "ebitda": [],
            "net_income": [],
            "free_cash_flow": [],
            "warning": INVALID_MARKET_DATA_MESSAGE,
        }

    def _invalid_financial_analysis(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        stock_code = analysis_context["stock_code"]
        return {
            "ticker": stock_code,
            "status": "stopped",
            "summary": INVALID_MARKET_DATA_MESSAGE,
            "warning": INVALID_MARKET_DATA_MESSAGE,
            "valuation": "N/A",
            "confidence": 0,
            "is_demo": False,
            "data_confidence": INVALID,
            "metrics": {"net_debt": 0, "ev_ebitda": 0, "ev_revenue": 0, "dividend_yield": 0},
            "dcf": {"base_intrinsic_price": 0, "scenarios": {}},
            "comps": {"company_pe": 0, "company_pb": 0, "company_ev_ebitda": 0},
            "valuation_range": {
                "current_price": 0,
                "low": 0,
                "mid": 0,
                "high": 0,
                "upside_to_mid": 0,
                "upside_to_high": 0,
                "downside_to_low": 0,
                "verdict": "valuation unavailable",
            },
            "health_score": {"dimension_scores": {}, "overall_score": 0, "grade": "N/A"},
            "sector": "",
            "data_warning": INVALID_MARKET_DATA_MESSAGE,
            "missing_data_flags": ["invalid_or_unconfirmed_ticker"],
        }

    def _invalid_risk_analysis(self, analysis_context: Dict[str, Any], risk_preference: str) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "status": "stopped",
            "summary": INVALID_MARKET_DATA_MESSAGE,
            "warning": INVALID_MARKET_DATA_MESSAGE,
            "confidence": 0,
            "is_demo": False,
            "data_confidence": INVALID,
            "composite_risk_score": 10.0,
            "risk_label": "?⊥?閰摯",
            "risk_color": "#C0392B",
            "dimension_scores": {},
            "risk_weights": {},
            "narratives": {},
            "scenarios": {},
            "risk_preference": risk_preference,
            "recommendation_note": "Invalid ticker; risk recommendation is unavailable.",
        }

    def _invalid_news_analysis(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "status": "stopped",
            "summary": INVALID_MARKET_DATA_MESSAGE,
            "warning": INVALID_MARKET_DATA_MESSAGE,
            "confidence": 0,
            "data_confidence": INVALID,
            "sentiment_analysis": {
                "score": 0,
                "label": "unavailable",
                "confidence": "N/A",
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
            },
            "market_signals": [],
        }

    def _invalid_portfolio_analysis(self, analysis_context: Dict[str, Any], risk_preference: str) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "status": "stopped",
            "summary": INVALID_MARKET_DATA_MESSAGE,
            "warning": INVALID_MARKET_DATA_MESSAGE,
            "confidence": 0,
            "is_demo": False,
            "data_confidence": INVALID,
            "risk_preference": risk_preference,
            "framework": {},
            "risk_score": 10,
            "suggested_position_pct": 0,
            "kelly_fraction": 0,
            "dollar_amounts": None,
            "risk_metrics": {},
            "portfolio_fit": {"portfolio_fits": {}, "best_fit": risk_preference, "health_grade": "N/A"},
            "educational_disclaimer": "Educational use only; no investment advice is provided.",
            "position_rationale": "Invalid ticker; portfolio position is unavailable.",
        }

    def _invalid_ic_result(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "company_name": "",
            "status": "stopped",
            "summary": INVALID_MARKET_DATA_MESSAGE,
            "warning": INVALID_MARKET_DATA_MESSAGE,
            "confidence": 0,
            "is_demo": False,
            "data_confidence": INVALID,
            "timestamp": get_timestamp(),
            "verdict": "unavailable",
            "verdict_meta": {"icon": "!", "color": "#C0392B", "description": "Invalid ticker"},
            "ic_scores": {},
            "investment_thesis": [INVALID_MARKET_DATA_MESSAGE],
            "key_risks": [],
            "key_catalysts": [],
            "executive_summary": INVALID_MARKET_DATA_MESSAGE,
            "risk_warning": INVALID_PDF_NOTICE,
            "data_quality_note": INVALID_PDF_NOTICE,
        }

    def _fallback_risk_analysis(self, analysis_context: Dict[str, Any], risk_preference: str) -> Dict[str, Any]:
        stock_code = analysis_context["stock_code"]
        dimension_scores = {
            "liquidity risk": 6,
            "debt risk": 6,
            "cash flow risk": 6,
            "market risk": 6,
            "policy risk": 6,
            "sector risk": 6,
            "governance risk": 6,
        }
        weights = {key: 1 / len(dimension_scores) for key in dimension_scores}
        return {
            "ticker": stock_code,
            "status": "fallback",
            "summary": "Risk analysis fallback is active.",
            "warning": "Risk analysis agent unavailable; fallback data was used.",
            "confidence": 0,
            "is_demo": True,
            "composite_risk_score": 6.0,
            "risk_label": "銝剔?憸券",
            "risk_color": "#F39C12",
            "dimension_scores": dimension_scores,
            "risk_weights": weights,
            "narratives": {},
            "scenarios": {},
            "risk_preference": risk_preference,
            "recommendation_note": "Fallback risk recommendation is for reference only.",
        }

    def _fallback_news_analysis(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        stock_code = analysis_context["stock_code"]
        data = not_connected_result(stock_code)
        data.update({
            "ticker": stock_code,
            "status": "not_connected",
            "summary": "News service is not connected.",
            "warning": "News service unavailable; no live news data was used.",
            "confidence": 0,
        })
        return data
        data = get_sample_news_sentiment(stock_code)
        data.update({
            "ticker": stock_code,
            "status": "fallback",
            "summary": "News fallback is active.",
            "warning": "News agent unavailable; fallback data was used.",
            "confidence": 0,
            "sentiment_analysis": {
                "score": 0.5,
                "label": "neutral",
                "confidence": "medium",
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
            },
            "market_signals": [],
        })
        return data

    def _fallback_portfolio_analysis(self, analysis_context: Dict[str, Any], risk_preference: str) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "status": "fallback",
            "summary": "Portfolio fallback is active.",
            "warning": "Portfolio agent unavailable; fallback data was used.",
            "confidence": 0,
            "is_demo": True,
            "risk_preference": risk_preference,
            "framework": {},
            "risk_score": 6,
            "suggested_position_pct": 0,
            "kelly_fraction": 0,
            "dollar_amounts": None,
            "risk_metrics": {},
            "portfolio_fit": {"portfolio_fits": {}, "best_fit": risk_preference, "health_grade": "N/A"},
            "educational_disclaimer": "Educational use only; no investment advice is provided.",
            "position_rationale": "Portfolio position is unavailable while fallback data is active.",
        }

    def _fallback_ic_result(self, analysis_context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ticker": analysis_context["stock_code"],
            "company_name": analysis_context.get("company_name") or "",
            "status": "fallback",
            "summary": "??憪??????舐",
            "warning": "Investment committee agent unavailable; fallback result was used.",
            "confidence": 0,
            "is_demo": True,
            "timestamp": get_timestamp(),
            "verdict": "neutral",
            "verdict_meta": {"icon": "!", "color": "#F39C12", "description": "Fallback committee result"},
            "ic_scores": {},
            "investment_thesis": ["Agent output unavailable; fallback result was used."],
            "key_risks": [],
            "key_catalysts": [],
            "executive_summary": "Agent output unavailable; fallback result was used.",
            "risk_warning": "Fallback result is for reference only.",
            "data_quality_note": "Agent output is incomplete.",
        }

    def _build_agent_opinions(
        self,
        analysis_context: Dict[str, Any],
        market_data: Dict[str, Any],
        financial_analysis: Dict[str, Any],
        risk_analysis: Dict[str, Any],
        news_analysis: Dict[str, Any],
        portfolio_analysis: Dict[str, Any],
        ic_result: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Build autonomous agent views for the discussion table."""
        stock_code = analysis_context["stock_code"]
        if market_data.get("data_confidence") == INVALID:
            return [
                {
                    "Agent": "Market Data Agent",
                    "Position": "Market data stopped",
                    "View": INVALID_MARKET_DATA_MESSAGE,
                    "Positive": "No confirmed market data.",
                    "Concern": "Ticker cannot be confirmed.",
                    "Confidence": "0/10",
                    "Impact": "stopped",
                },
                {
                    "Agent": "Investment Committee Agent",
                    "Position": "Committee stopped",
                    "View": "Invalid ticker; no investment view is available.",
                    "Positive": "No recommendation is issued.",
                    "Concern": "Review ticker validity before analysis.",
                    "Confidence": "0/10",
                    "Impact": "unavailable",
                },
            ]
        price = safe_number(market_data.get("current_price"))
        volume = safe_number(market_data.get("volume"))
        risk_score = safe_number(risk_analysis.get("composite_risk_score"), 5)
        valuation = financial_analysis.get("valuation_range", {})
        upside = safe_number(valuation.get("upside_to_mid"))
        sentiment = news_analysis.get("sentiment_analysis", {})
        position = safe_number(portfolio_analysis.get("suggested_position_pct"))
        health = financial_analysis.get("health_score", {})
        missing_flags = financial_analysis.get("missing_data_flags", [])

        positive_rating_allowed = risk_score < 7 and not (risk_score >= 6 and upside < 0.1)
        disagreement = (
            "Risk and valuation views diverge."
            if upside > 0 and risk_score >= 6
            else "Agent views are broadly aligned."
        )

        rows = [
            ("CEO Agent", f"{stock_code} orchestration complete.", "Pipeline completed.", "Review data quality before use.", 8 if not missing_flags else 6, "neutral"),
            ("Market Data Agent", f"Current price HK${price:.2f}; volume {volume:,.0f}.", "Market data is available.", "Coverage may be incomplete.", 7 if price > 0 else 4, "neutral"),
            ("Financial Analyst Agent", f"Upside to midpoint is {upside * 100:.1f}%; health grade {health.get('grade', 'N/A')}.", "Valuation range was produced.", "Missing data may reduce confidence.", 7 if not missing_flags else 5, "positive" if upside > 0.1 else "neutral"),
            ("Risk Management Agent", f"Composite risk score is {risk_score:.1f}/10.", "Risk profile was assessed.", "High risk can constrain allocation.", 8 if risk_score >= 6 else 7, "negative" if risk_score >= 7 else "neutral"),
            ("News Intelligence Agent", f"Sentiment score is {safe_number(sentiment.get('score'), 0.5):.2f}.", "News sentiment was reviewed.", "News source coverage may be limited.", 6, "neutral"),
            ("Portfolio Manager Agent", f"Suggested position is {position * 100:.1f}%.", "Position sizing framework was applied.", "Allocation depends on portfolio context.", 8, "neutral"),
            ("Investment Committee Agent", disagreement, "Committee summary is available.", "Risk and data quality remain key checks.", 7, "positive" if positive_rating_allowed and upside > 0 else "neutral"),
        ]

        opinions = []
        for agent, view, positive, concern, confidence, impact in rows:
            persona = get_persona(agent)
            opinions.append({
                "Agent": agent,
                "Position": persona["positioning"],
                "View": view,
                "Positive": positive,
                "Concern": concern,
                "Confidence": f"{confidence}/10",
                "Impact": impact,
            })
        return opinions

    def get_agent_roster(self) -> List[Dict[str, str]]:
        """Return the full agent roster for display."""
        return [
            {"name": self.AGENT_NAME, "role": self.AGENT_ROLE, "status": "瘣餉?"},
            {"name": self.market_agent.AGENT_NAME, "role": self.market_agent.AGENT_ROLE, "status": "瘣餉?"},
            {"name": self.financial_agent.AGENT_NAME, "role": self.financial_agent.AGENT_ROLE, "status": "瘣餉?"},
            {"name": self.risk_agent.AGENT_NAME, "role": self.risk_agent.AGENT_ROLE, "status": "瘣餉?"},
            {"name": self.news_agent.AGENT_NAME, "role": self.news_agent.AGENT_ROLE, "status": "瘣餉?"},
            {"name": self.ipo_agent.AGENT_NAME, "role": self.ipo_agent.AGENT_ROLE, "status": "Phase 2.5 ??"},
            {"name": self.portfolio_agent.AGENT_NAME, "role": self.portfolio_agent.AGENT_ROLE, "status": "瘣餉?"},
            {"name": self.ic_agent.AGENT_NAME, "role": self.ic_agent.AGENT_ROLE, "status": "瘣餉?"},
        ]
