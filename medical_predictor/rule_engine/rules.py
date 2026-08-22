"""Reservation Rule Engine — Phase 3.

All reservation percentages must be source-backed before they can be used.
No percentage is hardcoded without a corresponding source_id in the manifest.

Architecture:
  RuleRegistry loads rules from data/sources/{year}/reservation_rules.json
  Each rule holds a percentage (or None if not yet verified).
  Calling rule.require_percentage() raises if the source is not verified.

This replaces ALL legacy multipliers (1.35, 1.45, 1.50, etc.) and
all hardcoded constants (85%, 50%, 33.33%, 15%, etc.).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Optional, List, Dict


# ── Rule object ───────────────────────────────────────────────────────────────

@dataclass
class ReservationRule:
    """A source-backed reservation rule.

    percentage is ALWAYS None until the official source is obtained and
    the status in manifest.json is updated to 'verified'.

    Calling require_percentage() on an unverified rule raises — this is the
    circuit breaker that prevents the engine from running on invented data.
    """
    rule_id: str
    authority: str
    academic_year: str
    source_id: str
    category: str
    quota_type: str
    percentage: Optional[float]     # None = not yet source-backed
    horizontal: bool = False        # True for Women / PwD / EWS overlays
    notes: str = ""
    verified: bool = False

    def require_percentage(self) -> float:
        """Return the percentage, or raise if not yet source-backed."""
        if self.percentage is None or not self.verified:
            raise UnverifiedRuleError(
                f"Rule '{self.rule_id}' cannot be used: percentage not verified. "
                f"Obtain the official document for source '{self.source_id}', "
                f"confirm the value, update manifest.json status to 'verified', "
                f"then set percentage in reservation_rules.json."
            )
        return self.percentage

    def display_percentage(self) -> str:
        if self.percentage is not None and self.verified:
            return f"{self.percentage:.1f}%"
        return "Pending verification"


class UnverifiedRuleError(Exception):
    """Raised when a rule's percentage is used before official source is obtained."""
    pass


# ── Rule definitions (source-backed, percentages set to None until verified) ──

# These are the SKELETON rules. Each percentage is None.
# When you obtain the official gazette notification for 2026-27:
#   1. Confirm the exact percentage from the notification
#   2. Update manifest.json source_id status to "verified"
#   3. Set the percentage value here (or in reservation_rules.json)
#
# Source required: AP-YSRUHS-2026-27-RESERVATION-RULES-001

_SKELETON_RULES = [
    # ── Government / State Convenor Vertical Reservation ─────────────────────
    {
        "rule_id": "AP-2026-27-STATE-OC",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "OC",
        "quota_type": "OPEN_MERIT",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Open Competition / Open Merit. NOT a fixed percentage bucket. "
                 "OC seats are what remain after all vertical reservations are filled. "
                 "Confirm the exact procedure from the official notification."
    },
    {
        "rule_id": "AP-2026-27-STATE-BC-A",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "BC-A",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Backward Class-A vertical reservation. Confirm from AP Reservation Act + 2026-27 notification."
    },
    {
        "rule_id": "AP-2026-27-STATE-BC-B",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "BC-B",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Backward Class-B vertical reservation. Confirm from AP Reservation Act + 2026-27 notification."
    },
    {
        "rule_id": "AP-2026-27-STATE-BC-C",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "BC-C",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Backward Class-C vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-BC-D",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "BC-D",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Backward Class-D vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-BC-E",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "BC-E",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Backward Class-E (Minority Muslims) vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-SC-GI",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "SC G-I",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Scheduled Caste Group-I vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-SC-GII",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "SC G-II",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Scheduled Caste Group-II vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-SC-GIII",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "SC G-III",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Scheduled Caste Group-III (Converted Christians) vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-ST",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "ST",
        "quota_type": "CATEGORY_VERTICAL",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Scheduled Tribe vertical reservation."
    },
    {
        "rule_id": "AP-2026-27-STATE-EWS",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "OC",
        "quota_type": "EWS",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "EWS horizontal/vertical reservation (103rd Amendment). Confirm applicability and percentage from 2026-27 notification."
    },
    # ── Horizontal Reservations ───────────────────────────────────────────────
    {
        "rule_id": "AP-2026-27-WOMEN-HORIZONTAL",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "ALL",
        "quota_type": "WOMEN_HORIZONTAL",
        "percentage": None,
        "horizontal": True,
        "verified": False,
        "notes": "Women's horizontal reservation applied within each vertical category. "
                 "Confirm exact percentage from 2026-27 notification. "
                 "Legacy code assumed 33.33% — DO NOT use without official source."
    },
    # ── Local Area Reservation ────────────────────────────────────────────────
    {
        "rule_id": "AP-PRESIDENTIAL-ORDER-LOCAL-AU",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "PERMANENT",
        "source_id": "AP-GO-371D-LOCAL-AREA-RULES",
        "category": "ALL",
        "quota_type": "LOCAL_AREA",
        "percentage": None,
        "horizontal": True,
        "verified": False,
        "notes": "Local area preference for AU zone. "
                 "Legacy code assumed 85% AU + 15% other. "
                 "Verify exact allocation from Presidential Order GO 371-D currently in force. "
                 "Bifurcation (2014) may have modified these percentages for the residual AP state."
    },
    {
        "rule_id": "AP-PRESIDENTIAL-ORDER-LOCAL-SVU",
        "authority": "AP_STATE_CONVENOR",
        "academic_year": "PERMANENT",
        "source_id": "AP-GO-371D-LOCAL-AREA-RULES",
        "category": "ALL",
        "quota_type": "LOCAL_AREA",
        "percentage": None,
        "horizontal": True,
        "verified": False,
        "notes": "Local area preference for SVU zone. Same verification requirement as AU zone."
    },
    # ── AIQ (Government Colleges Only) ────────────────────────────────────────
    {
        "rule_id": "MCC-2026-27-AIQ-GOVT-ONLY",
        "authority": "MCC_AIQ",
        "academic_year": "2026-27",
        "source_id": "MCC-2026-27-AIQ-SEAT-MATRIX-AP",
        "category": "ALL",
        "quota_type": "AIQ",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "AIQ applies ONLY to Government Medical Colleges (nominally 15% of govt seats). "
                 "Confirm exact figure from MCC seat matrix notification for 2026-27. "
                 "Private and deemed colleges are NOT in AIQ pool via state convenor route."
    },
    # ── Private College Splits ────────────────────────────────────────────────
    {
        "rule_id": "AP-2026-27-PVT-CAT-A-SPLIT",
        "authority": "AP_PRIVATE_MANAGEMENT",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "ALL",
        "quota_type": "CAT_A_CONVENOR",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Category-A = Convenor quota in private colleges. Nominally 50%. "
                 "Confirm from YSRUHS 2026-27 notification."
    },
    {
        "rule_id": "AP-2026-27-PVT-CAT-B-SPLIT",
        "authority": "AP_PRIVATE_MANAGEMENT",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "ALL",
        "quota_type": "CAT_B_MANAGEMENT",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Category-B = Management quota. Nominally 35%. Confirm from notification."
    },
    {
        "rule_id": "AP-2026-27-PVT-CAT-C-SPLIT",
        "authority": "AP_PRIVATE_MANAGEMENT",
        "academic_year": "2026-27",
        "source_id": "AP-YSRUHS-2026-27-RESERVATION-RULES-001",
        "category": "ALL",
        "quota_type": "CAT_C_NRI",
        "percentage": None,
        "horizontal": False,
        "verified": False,
        "notes": "Category-C = NRI quota. Nominally 15%. Confirm from notification."
    },
]


# ── Registry ──────────────────────────────────────────────────────────────────

class RuleRegistry:
    """In-memory registry of all reservation rules for a given academic year.

    Rules with percentage=None (unverified) can be queried but will raise
    UnverifiedRuleError if their percentage is required for calculation.
    """

    def __init__(self, rules: List[ReservationRule]):
        self._rules: Dict[str, ReservationRule] = {r.rule_id: r for r in rules}

    @classmethod
    def load_defaults(cls, academic_year: str = "2026-27") -> "RuleRegistry":
        """Load the skeleton rules (all unverified) for the given year."""
        rules = [ReservationRule(**r) for r in _SKELETON_RULES
                 if r["academic_year"] in (academic_year, "PERMANENT")]
        return cls(rules)

    def get(self, rule_id: str) -> ReservationRule:
        if rule_id not in self._rules:
            raise KeyError(
                f"Rule '{rule_id}' not found in registry. "
                f"Register it in rule_engine/rules.py before using it."
            )
        return self._rules[rule_id]

    def all_rules(self) -> List[ReservationRule]:
        return list(self._rules.values())

    def verified_rules(self) -> List[ReservationRule]:
        return [r for r in self._rules.values() if r.verified]

    def unverified_rules(self) -> List[ReservationRule]:
        return [r for r in self._rules.values() if not r.verified]

    def verification_status_summary(self) -> dict:
        total = len(self._rules)
        verified = len(self.verified_rules())
        return {
            "total_rules": total,
            "verified": verified,
            "pending": total - verified,
            "ready_for_calculation": verified == total,
            "ui_message": (
                "✅ All reservation rules verified" if verified == total
                else f"⚠️ {total - verified} reservation rule(s) pending official verification"
            )
        }
