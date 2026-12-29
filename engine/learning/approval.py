"""Baseline approval policy for validating baseline update proposals.

Architectural Rules:
- Conservative software gatekeeper before committing baseline modifications.
- Validates mathematical consistency, sample size increments, and distribution bounds.
- Rejects non-finite values, negative standard deviations, and invalid extrema.
"""

import math

from engine.learning.models import BaselineUpdateProposal


class BaselineApprovalPolicy:
    """Evaluates BaselineUpdateProposal instances against deterministic validation rules.

    Prototype Notice:
    Approval confirms compliance with deterministic software data hygiene rules.
    It does NOT imply real-world disaster risk verification or meteorological validity.
    """

    def approve(self, proposal: BaselineUpdateProposal) -> BaselineUpdateProposal:
        """Validate and decide whether to approve or reject a baseline update proposal.

        Args:
            proposal: BaselineUpdateProposal to validate.

        Returns:
            Updated BaselineUpdateProposal with status APPROVED or REJECTED.
        """
        rejection_reasons: list[str] = []

        # Rule 1: Added sample count must be positive
        if proposal.added_sample_count <= 0:
            rejection_reasons.append("Proposal contains no new eligible observation samples.")

        # Rule 2: Proposed sample count must be strictly greater than previous
        if proposal.proposed_sample_count <= proposal.previous_sample_count:
            rejection_reasons.append(
                f"Proposed sample count ({proposal.proposed_sample_count}) must exceed "
                f"previous sample count ({proposal.previous_sample_count})."
            )

        # Rule 3: Sample count arithmetic consistency
        if proposal.proposed_sample_count != proposal.previous_sample_count + proposal.added_sample_count:
            rejection_reasons.append(
                f"Sample count arithmetic mismatch: {proposal.previous_sample_count} + "
                f"{proposal.added_sample_count} != {proposal.proposed_sample_count}."
            )

        # Rule 4: Source observation IDs count consistency
        if len(proposal.source_observation_ids) != proposal.added_sample_count:
            rejection_reasons.append(
                f"Source observation IDs count ({len(proposal.source_observation_ids)}) does not "
                f"match added sample count ({proposal.added_sample_count})."
            )

        # Rule 5: Finite statistical values
        stats = proposal.proposed_statistics
        for name, val in [
            ("mean", stats.mean),
            ("standard_deviation", stats.standard_deviation),
            ("minimum", stats.minimum),
            ("maximum", stats.maximum),
        ]:
            if not math.isfinite(val):
                rejection_reasons.append(f"Proposed statistic '{name}' is non-finite ({val}).")

        # Rule 6: Non-negative standard deviation
        if stats.standard_deviation < 0.0:
            rejection_reasons.append(
                f"Proposed standard deviation ({stats.standard_deviation}) cannot be negative."
            )

        # Rule 7: Valid distribution bounds (minimum <= mean <= maximum)
        eps = 1e-9
        if stats.minimum - eps > stats.mean or stats.mean - eps > stats.maximum:
            rejection_reasons.append(
                f"Proposed distribution bounds violated: minimum ({stats.minimum:.4f}) <= "
                f"mean ({stats.mean:.4f}) <= maximum ({stats.maximum:.4f}) must hold."
            )

        # Rule 8: Global extrema preservation
        if proposal.previous_sample_count > 0:
            prev = proposal.previous_statistics
            if stats.minimum > prev.minimum + eps:
                rejection_reasons.append(
                    f"Proposed minimum ({stats.minimum}) exceeds previous minimum ({prev.minimum})."
                )
            if stats.maximum < prev.maximum - eps:
                rejection_reasons.append(
                    f"Proposed maximum ({stats.maximum}) is less than previous maximum ({prev.maximum})."
                )

        # Return updated proposal with approved or rejected status
        new_status = "REJECTED" if rejection_reasons else "APPROVED"
        return proposal.model_copy(
            update={
                "status": new_status,
                "rejection_reasons": rejection_reasons,
            }
        )
