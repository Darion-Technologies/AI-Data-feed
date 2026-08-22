"""Seat matrix reconciliation validator.

Generates assertions and a reconciliation report for the official AP seat matrix.

Every seat total must be mathematically verifiable. If any assertion fails,
the system raises ReconciliationError and blocks data publication.

These totals are sourced from NMC public data (source_id: NMC-2026-27-STATE-MATRIX-AP-001).
They MUST be re-verified against the official gazette notification each academic year.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List


class ReconciliationError(Exception):
    """Raised when seat totals fail to reconcile. Blocks data publication."""
    pass


@dataclass
class ReconciliationReport:
    checks: list
    passed: bool
    errors: list

    def display(self) -> str:
        lines = ["=== AP NEET UG 2026-27 Seat Matrix Reconciliation ==="]
        for c in self.checks:
            status = "✓" if c["pass"] else "✗ FAIL"
            lines.append(f"  {status}  {c['label']:<45}  {c['actual']:>6} (expected {c['expected']})")
        lines.append("")
        if self.passed:
            lines.append("  ✅ All seat totals reconcile.")
        else:
            lines.append("  ❌ RECONCILIATION FAILED — Do not publish data.")
            for e in self.errors:
                lines.append(f"  → {e}")
        return "\n".join(lines)


# ── Expected authoritative totals (source: NMC-2026-27-STATE-MATRIX-AP-001) ──
# Update these each year from the official gazette notification.
EXPECTED = {
    "govt_mbbs_colleges":    19,
    "govt_mbbs_seats":       3415,
    "pvt_mbbs_colleges":     20,
    "pvt_mbbs_seats":        3800,
    "pvt_mbbs_seats_cat_a":  1900,
    "pvt_mbbs_seats_cat_b":  1330,
    "pvt_mbbs_seats_cat_c":  570,
    "deemed_mbbs_seats":     250,
    "total_mbbs_seats":      7465,
    "aiq_mbbs_seats":        803,
    "state_quota_mbbs_seats": 6662,
    "govt_dental_colleges":  2,
    "govt_dental_seats":     160,
    "pvt_dental_colleges":   14,
    "pvt_dental_seats":      1280,
    "total_dental_seats":    1440,
}


def reconcile(
    govt_colleges: list,
    pvt_colleges: list,
    deemed_colleges: list,
    dental_colleges: list,
) -> ReconciliationReport:
    """Run all reconciliation assertions and return a full report."""
    checks = []
    errors = []

    def check(label: str, actual: int, expected: int) -> None:
        passed = actual == expected
        checks.append({"label": label, "actual": actual, "expected": expected, "pass": passed})
        if not passed:
            errors.append(f"{label}: got {actual}, expected {expected} (diff {actual - expected:+d})")

    # Government Medical Colleges
    actual_govt_count = len(govt_colleges)
    actual_govt_seats = sum(c["total_seats"] for c in govt_colleges)
    check("Government Medical Colleges (count)", actual_govt_count, EXPECTED["govt_mbbs_colleges"])
    check("Government MBBS Seats (total)", actual_govt_seats, EXPECTED["govt_mbbs_seats"])

    # Private Medical Colleges
    actual_pvt_count = len(pvt_colleges)
    actual_pvt_seats = sum(c["total_seats"] for c in pvt_colleges)
    actual_cat_a = sum(c.get("seats_cat_a", 0) for c in pvt_colleges)
    actual_cat_b = sum(c.get("seats_cat_b", 0) for c in pvt_colleges)
    actual_cat_c = sum(c.get("seats_cat_c", 0) for c in pvt_colleges)
    check("Private Medical Colleges (count)", actual_pvt_count, EXPECTED["pvt_mbbs_colleges"])
    check("Private MBBS Seats (total)", actual_pvt_seats, EXPECTED["pvt_mbbs_seats"])
    check("Private MBBS Seats — Category-A (50%)", actual_cat_a, EXPECTED["pvt_mbbs_seats_cat_a"])
    check("Private MBBS Seats — Category-B (35%)", actual_cat_b, EXPECTED["pvt_mbbs_seats_cat_b"])
    check("Private MBBS Seats — Category-C (15%)", actual_cat_c, EXPECTED["pvt_mbbs_seats_cat_c"])

    # Deemed
    actual_deemed = sum(c["total_seats"] for c in deemed_colleges)
    check("Deemed / Pool MBBS Seats", actual_deemed, EXPECTED["deemed_mbbs_seats"])

    # Grand Total MBBS
    actual_total_mbbs = actual_govt_seats + actual_pvt_seats + actual_deemed
    check("Total AP MBBS Seats (all types)", actual_total_mbbs, EXPECTED["total_mbbs_seats"])

    # AIQ + State Quota splits
    # Note: AIQ applies to 15% of Government seats only (not private).
    # These are handled by MCC centrally. Must be re-verified from MCC gazette each year.
    actual_aiq = round(actual_govt_seats * 0.15)  # Approximation until official figure sourced
    actual_state_quota = actual_total_mbbs - actual_aiq
    check("AIQ Seats (approx 15% of Govt)", actual_aiq, EXPECTED["aiq_mbbs_seats"])
    check("State Quota Pool (total - AIQ)", actual_state_quota, EXPECTED["state_quota_mbbs_seats"])

    # Dental Colleges
    govt_dental = [c for c in dental_colleges if "Government" in c.get("type", "")]
    pvt_dental = [c for c in dental_colleges if "Private" in c.get("type", "")]
    actual_govt_dental_seats = sum(c["total_seats"] for c in govt_dental)
    actual_pvt_dental_seats = sum(c["total_seats"] for c in pvt_dental)
    actual_total_dental = sum(c["total_seats"] for c in dental_colleges)
    check("Government Dental Colleges (count)", len(govt_dental), EXPECTED["govt_dental_colleges"])
    check("Government Dental (BDS) Seats", actual_govt_dental_seats, EXPECTED["govt_dental_seats"])
    check("Private Dental (BDS) Seats", actual_pvt_dental_seats, EXPECTED["pvt_dental_seats"])
    check("Total Dental (BDS) Seats (all)", actual_total_dental, EXPECTED["total_dental_seats"])

    overall_passed = len(errors) == 0
    return ReconciliationReport(checks=checks, passed=overall_passed, errors=errors)


def assert_reconciliation(
    govt_colleges: list,
    pvt_colleges: list,
    deemed_colleges: list,
    dental_colleges: list,
) -> ReconciliationReport:
    """Run reconciliation and raise ReconciliationError if any check fails."""
    report = reconcile(govt_colleges, pvt_colleges, deemed_colleges, dental_colleges)
    if not report.passed:
        raise ReconciliationError(
            f"Seat matrix reconciliation failed with {len(report.errors)} error(s):\n" +
            "\n".join(f"  → {e}" for e in report.errors) +
            "\n\nDo not publish or use this data until all totals reconcile."
        )
    return report
