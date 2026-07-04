"""Specialist agents and the canonical execution roster."""
from .filings import FilingsRAGAgent
from .financial import FinancialStatementAgent
from .macro import MacroeconomicAgent
from .news import NewsIntelligenceAgent
from .risk import RiskAssessmentAgent
from .sentiment import SocialSentimentAgent
from .technical import TechnicalAnalysisAgent
from .valuation import ValuationAgent

#: Agents the orchestrator runs (in parallel). Order is display order only.
SPECIALIST_AGENT_CLASSES = [
    FinancialStatementAgent,
    ValuationAgent,
    TechnicalAnalysisAgent,
    NewsIntelligenceAgent,
    FilingsRAGAgent,
    SocialSentimentAgent,
    MacroeconomicAgent,
    RiskAssessmentAgent,
]

__all__ = [
    "FinancialStatementAgent",
    "ValuationAgent",
    "TechnicalAnalysisAgent",
    "NewsIntelligenceAgent",
    "FilingsRAGAgent",
    "SocialSentimentAgent",
    "MacroeconomicAgent",
    "RiskAssessmentAgent",
    "SPECIALIST_AGENT_CLASSES",
]
