"""
Specialized agents for the multi-agent orchestration system.

This module contains concrete implementations of specialized agents that extend
the base agent framework with domain-specific capabilities.
"""

from .document_analyzer import DocumentAnalyzer
from .data_extractor import DataExtractor
from .legal_reviewer import LegalReviewer
from .financial_analyzer import FinancialAnalyzer
from .summary_generator import SummaryGenerator

__all__ = [
    "DocumentAnalyzer",
    "DataExtractor", 
    "LegalReviewer",
    "FinancialAnalyzer",
    "SummaryGenerator"
]
