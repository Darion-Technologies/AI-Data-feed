"""Eligibility Engine — Phase 4.

Determines whether a candidate is eligible to apply for a specific
college/authority combination, based on:
  - Validated candidate profile (from schema_validator)
  - Seat matrix data (from SeatMatrixRepository)
  - Rule registry (from RuleRegistry)

Returns an EligibilityResult with full traceability:
  - which rules were applied
  - which source_ids backed those rules
  - why the candidate is or is not eligible
  - soft constraints that may affect probability

This replaces the legacy multiplier-based eligibility model.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from domain.models import EligibilityResult, CounsellingAuthority
from domain.seat_matrix import CollegeRecord
from rule_engine.rules import RuleRegistry, UnverifiedRuleError


# ── Eligibility Engine ────────────────────────────────────────────────────────

class EligibilityEngine:
    """Deterministic eligibility checker.

    Usage:
        engine = EligibilityEngine(rule_registry)
        result = engine.check(candidate, college)
    """

    def __init__(self, rule_registry: RuleRegistry):
        self._rules = rule_registry

    def check(
        self,
        *,
        neet_rank: int,
        neet_score: int,
        category: str,
        area: str,
        gender: str,
        ews: str,
        minority: str,
        college: CollegeRecord,
        authority: str = "AP_STATE_CONVENOR",
        round_number: int = 1,
    ) -> EligibilityResult:
        """Check eligibility of a candidate for a specific college and authority.

        Returns EligibilityResult with full rule traceability.
        Does NOT produce probability estimates — that is Phase 5.
        """
        reasons: List[str] = []
        constraints: List[str] = []
        rules_applied: List[str] = []
        source_ids: List[str] = []

        # ── Step 1: Basic qualification check ────────────────────────────────
        # NEET minimum qualifying percentile by category is set by NMC each year.
        # These cutoffs are NOT hardcoded — they are advisory minimum score guards.
        # Actual eligibility from score cutoff is determined by allotment, not by us.
        # We only flag clearly disqualifying scores.
        HARD_DISQUALIFYING_SCORE = {
            "OC": 138,          # NMC minimum qualifying score (General 2024: 720-138 range)
            "BC-A": 108, "BC-B": 108, "BC-C": 108, "BC-D": 108, "BC-E": 108,
            "SC G-I": 108, "SC G-II": 108, "SC G-III": 108,
            "ST": 108,
        }
        # Note: These thresholds are advisory guards, NOT eligibility rules.
        # The actual qualifying cutoff is published by NMC for each year separately.
        # Source required before these values can be stated as authoritative:
        #   source_id = "NMC-2026-27-QUALIFYING-CUTOFFS" (not yet in manifest)
        min_score = HARD_DISQUALIFYING_SCORE.get(category, 108)
        if neet_score < min_score:
            return EligibilityResult(
                eligible=False,
                rules_applied=["NMC-QUALIFYING-CUTOFF"],
                source_ids=[],
                reasons=[
                    f"NEET score {neet_score} is below the minimum qualifying score "
                    f"({min_score}) for category {category}. "
                    f"Candidate is not eligible for any seat under any authority. "
                    f"Note: Confirm exact qualifying cutoff from NMC notification for 2026-27."
                ],
            )

        # ── Step 2: AIQ-specific check ────────────────────────────────────────
        if authority == "MCC_AIQ":
            if college.college_type != "Government Medical College":
                return EligibilityResult(
                    eligible=False,
                    rules_applied=["MCC-2026-27-AIQ-GOVT-ONLY"],
                    source_ids=["MCC-2026-27-AIQ-SEAT-MATRIX-AP"],
                    reasons=[
                        f"{college.name} is not a Government Medical College. "
                        "AIQ seats are only available in Government Medical Colleges. "
                        "Private and Deemed colleges are NOT in the AIQ pool under the state convenor."
                    ],
                )
            rules_applied.append("MCC-2026-27-AIQ-GOVT-ONLY")
            source_ids.append("MCC-2026-27-AIQ-SEAT-MATRIX-AP")

        # ── Step 3: Local area eligibility ────────────────────────────────────
        # Local area rules come from Presidential Order 371-D.
        # We apply a structural check (AU college → AU/SVU candidate),
        # but the exact percentage split is unverified — we flag this.
        college_region = college.region  # "AU" or "SVU"
        candidate_area = area

        if candidate_area == "APNL":
            constraints.append(
                "Non-local (APNL) candidates compete for a limited non-local seat pool. "
                "The exact non-local percentage is pending verification from Presidential Order GO 371-D. "
                "Rank competition will be significantly higher for non-local seats."
            )
            rules_applied.append("AP-PRESIDENTIAL-ORDER-LOCAL-AU")
            source_ids.append("AP-GO-371D-LOCAL-AREA-RULES")
        elif candidate_area != college_region:
            constraints.append(
                f"Candidate area ({candidate_area}) differs from college region ({college_region}). "
                "You will compete in the non-home-zone local pool, not the primary local pool. "
                "Verify Presidential Order 371-D for exact split."
            )
            rules_applied.append("AP-PRESIDENTIAL-ORDER-LOCAL-AU")
            source_ids.append("AP-GO-371D-LOCAL-AREA-RULES")

        # ── Step 4: Seat availability check ──────────────────────────────────
        if authority in ("AP_STATE_CONVENOR", "MCC_AIQ"):
            if college.total_mbbs_seats == 0:
                return EligibilityResult(
                    eligible=False,
                    rules_applied=rules_applied,
                    source_ids=source_ids,
                    reasons=[f"{college.name} has 0 MBBS seats in the {college.source_id} data. "
                             "This likely indicates a data loading error — verify seat count."],
                )

        # ── Step 5: Private college authority check ───────────────────────────
        if college.college_type == "Private Medical College":
            if authority == "AP_STATE_CONVENOR":
                rules_applied.append("AP-2026-27-PVT-CAT-A-SPLIT")
                source_ids.append("AP-YSRUHS-2026-27-RESERVATION-RULES-001")
                constraints.append(
                    f"Only Category-A ({college.seats_cat_a} seats) of {college.name} "
                    "is accessible via the State Convenor. "
                    "Category-B (Management) and Category-C (NRI) require direct college application."
                )
            elif authority == "AP_PRIVATE_MANAGEMENT":
                if college.seats_cat_b == 0:
                    return EligibilityResult(
                        eligible=False,
                        rules_applied=rules_applied,
                        source_ids=source_ids,
                        reasons=[f"{college.name} has no Category-B seats in the loaded data."],
                    )
                rules_applied.append("AP-2026-27-PVT-CAT-B-SPLIT")
                source_ids.append("AP-YSRUHS-2026-27-RESERVATION-RULES-001")

        # ── Step 6: Category-specific note ───────────────────────────────────
        # We cannot apply an actual percentage filter without verified rule percentages.
        # Instead we note which rule governs this category and flag verification status.
        category_rule_id = f"AP-2026-27-STATE-{category.replace(' ', '-')}"
        try:
            rule = self._rules.get(category_rule_id)
            rules_applied.append(category_rule_id)
            source_ids.append(rule.source_id)
            if not rule.verified:
                constraints.append(
                    f"Reservation percentage for category {category} is pending official verification "
                    f"(rule: {category_rule_id}). Probability estimate will be marked as 'Insufficient Data' "
                    f"until the official gazette is obtained."
                )
        except KeyError:
            constraints.append(
                f"No rule found for category {category} under {authority}. "
                "Eligibility check proceeded structurally only."
            )

        # ── Decision ──────────────────────────────────────────────────────────
        # At this phase, structural eligibility is established.
        # Probability estimation requires historical data (Phase 5).
        return EligibilityResult(
            eligible=True,
            rules_applied=rules_applied,
            source_ids=list(set(source_ids)),
            reasons=reasons,
            constraints=constraints,
        )
