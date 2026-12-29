"""Baseline version manager for auditable continuous learning lineage."""

import math
from uuid import UUID

from engine.learning.models import BaselineUpdateProposal, BaselineVersion


class BaselineVersionManager:
    """Manages baseline version lifecycle, provenance lineage, and equality comparisons."""

    def create_version(
        self,
        approved_proposal: BaselineUpdateProposal,
        parent_version: BaselineVersion | None = None,
    ) -> BaselineVersion:
        """Create an immutable BaselineVersion from an approved proposal.

        Args:
            approved_proposal: Validated and APPROVED BaselineUpdateProposal.
            parent_version: Optional immediate parent BaselineVersion.

        Returns:
            New BaselineVersion with incremented version number and lineage pointer.

        Raises:
            ValueError: If proposal status is not APPROVED.
        """
        if approved_proposal.status != "APPROVED":
            raise ValueError(
                f"Cannot create a baseline version from proposal '{approved_proposal.proposal_id}' "
                f"with status '{approved_proposal.status}'. Proposal must be APPROVED."
            )

        if parent_version is None:
            version_number = 1
            parent_version_id = None
        else:
            version_number = parent_version.version_number + 1
            parent_version_id = parent_version.version_id

        return BaselineVersion(
            site_id=approved_proposal.site_id,
            parameter=approved_proposal.parameter,
            version_number=version_number,
            statistics=approved_proposal.proposed_statistics,
            source_observation_ids=list(approved_proposal.source_observation_ids),
            parent_version_id=parent_version_id,
        )

    def same_statistics(
        self,
        version_a: BaselineVersion,
        version_b: BaselineVersion,
        tolerance: float = 1e-7,
    ) -> bool:
        """Compare aggregate statistics between two baseline versions for equality."""
        stats_a = version_a.statistics
        stats_b = version_b.statistics

        if stats_a.sample_count != stats_b.sample_count:
            return False

        if not math.isclose(stats_a.mean, stats_b.mean, abs_tol=tolerance):
            return False

        if not math.isclose(stats_a.standard_deviation, stats_b.standard_deviation, abs_tol=tolerance):
            return False

        if not math.isclose(stats_a.minimum, stats_b.minimum, abs_tol=tolerance):
            return False

        if not math.isclose(stats_a.maximum, stats_b.maximum, abs_tol=tolerance):
            return False

        return True

    def lineage(
        self,
        version: BaselineVersion,
        lookup: dict[UUID, BaselineVersion] | None = None,
    ) -> list[UUID]:
        """Reconstruct version ancestry from oldest (root) to newest.

        Args:
            version: Current BaselineVersion.
            lookup: Optional mapping of version_id to BaselineVersion for traversing parent links.

        Returns:
            List of UUIDs ordered chronologically from root version to current version.
        """
        if lookup is None:
            if version.parent_version_id is not None:
                return [version.parent_version_id, version.version_id]
            return [version.version_id]

        chain: list[UUID] = [version.version_id]
        curr = version
        visited: set[UUID] = {version.version_id}

        while curr.parent_version_id is not None:
            parent_id = curr.parent_version_id
            if parent_id in visited:
                break  # Prevent cycle
            visited.add(parent_id)
            chain.append(parent_id)
            if parent_id in lookup:
                curr = lookup[parent_id]
            else:
                break

        chain.reverse()
        return chain
