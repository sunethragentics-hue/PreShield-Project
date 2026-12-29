"""Temporal feature extraction and multi-sensor evidence aggregation module."""

from engine.features.evidence import EvidenceAggregator, EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.features.temporal import DEFAULT_TREND_TOLERANCE, TemporalFeatureBuilder

__all__ = [
    "DEFAULT_TREND_TOLERANCE",
    "EvidenceAggregator",
    "EvidenceSnapshot",
    "TemporalFeature",
    "TemporalFeatureBuilder",
    "TrendDirection",
]
