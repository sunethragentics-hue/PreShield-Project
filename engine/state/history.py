"""In-memory state history storage for testing and demonstrations."""

from collections import defaultdict
from engine.state.models import StateAssessment


class StateHistory:
    """Lightweight in-memory history tracker for state assessments by site identifier.

    Architectural Rule:
    This class is strictly an in-memory test and verification harness. It has zero
    database, SQLAlchemy, or persistent storage dependencies.
    """

    def __init__(self) -> None:
        self._history: dict[str, list[StateAssessment]] = defaultdict(list)

    def append(self, assessment: StateAssessment) -> None:
        """Record a state assessment into the site's in-memory chronological history."""
        self._history[assessment.site_id].append(assessment)

    def latest(self, site_id: str) -> StateAssessment | None:
        """Retrieve the most recent state assessment for the requested site."""
        site_records = self._history.get(site_id, [])
        return site_records[-1] if site_records else None

    def get(self, site_id: str) -> list[StateAssessment]:
        """Retrieve all state assessments recorded for the requested site in chronological order."""
        return list(self._history.get(site_id, []))

    get_history = get

    def clear(self, site_id: str | None = None) -> None:
        """Clear state assessment history for a specific site or all sites."""
        if site_id is not None:
            self._history.pop(site_id, None)
        else:
            self._history.clear()
