"""Prediction Adapter — Phase 6.

Bridges the legacy app.py interface to the new domain architecture.

This adapter:
  1. Validates input through schema_validator (DataValidationError replaces silent defaults)
  2. Loads colleges from SeatMatrixRepository (real data, real colleges, no synthetic pools)
  3. Runs deterministic eligibility via EligibilityEngine
  4. Returns INSUFFICIENT_DATA probability honestly via ProbabilityEstimator
  5. Produces the same dict structure app.py consumes, so no UI rewrite is needed

Migration path:
  - Stage 1 (now): Adapter uses new domain layer, returns honest labels
  - Stage 2 (when historical data loaded): ProbabilityEstimator.estimate() returns real probabilities
  - Stage 3 (final): Remove adapter, wire app.py directly to domain layer

Forbidden adapter behaviours:
  - May NOT call prediction_engine.run_full_prediction()
  - May NOT use multipliers (1.35, 1.45, etc.)
  - May NOT return 'CONFIRMED', 'HIGH CHANCE' without calibrated probability
  - May NOT display 'Official' if no source is verified
"""

from __future__ import annotations

import os
import sys

# Ensure package root is on path for standalone execution
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import pandas as pd
from typing import Optional

from validation.schema_validator import validate_candidate_input, DataValidationError
from domain.seat_matrix import SeatMatrixRepository, CollegeRecord
from domain.models import LikelihoodLabel, CounsellingAuthority
from rule_engine.rules import RuleRegistry
from rule_engine.eligibility import EligibilityEngine
from prediction.probability import ProbabilityEstimator, format_label_for_ui
from data.provenance import get_registry


# ── Module-level singletons (loaded once per session) ──────────────────────────

_repo: Optional[SeatMatrixRepository] = None
_rules: Optional[RuleRegistry] = None
_eligibility: Optional[EligibilityEngine] = None
_estimator: Optional[ProbabilityEstimator] = None


def _init():
    global _repo, _rules, _eligibility, _estimator
    if _repo is None:
        _repo = SeatMatrixRepository.load("2026-27")
        _rules = RuleRegistry.load_defaults("2026-27")
        _eligibility = EligibilityEngine(_rules)
        _estimator = ProbabilityEstimator()


# ── Candidate merit standing (real data from merit list) ──────────────────────

def compute_standing(
    df_merit: pd.DataFrame,
    neet_rank: int,
    neet_score: int,
    category: str,
    area: str,
    gender: str,
    ews: str,
    minority: str,
) -> dict:
    """Compute candidate's real competitive standing from the official merit list.

    Falls back to estimated percentile if candidate is not found in the list.
    No multipliers used — all figures derived directly from the CSV data.
    """
    total = len(df_merit)

    # Locate candidate in merit list (rank-based lookup)
    matched = df_merit[df_merit["Rank"] == neet_rank] if "Rank" in df_merit.columns else pd.DataFrame()
    if matched.empty:
        matched = df_merit[df_merit["NEET_Score"] == neet_score].head(1) if "NEET_Score" in df_merit.columns else pd.DataFrame()

    if not matched.empty:
        row = matched.iloc[0]
        matched_name = "From Merit List"
        reg_id = str(row.get("Registration_No", row.get("Reg_No", "—")))
        roll_no = str(row.get("Roll_No", row.get("Rollno", "—")))
    else:
        matched_name = "Manual Entry (not on merit list)"
        reg_id = "—"
        roll_no = "—"

    # State merit rank — position by NEET score descending
    if "NEET_Score" in df_merit.columns:
        state_merit_rank = int((df_merit["NEET_Score"] > neet_score).sum()) + 1
    else:
        state_merit_rank = neet_rank  # fallback

    state_percentile = round(100.0 * (total - state_merit_rank) / max(1, total), 2)

    # Category-specific ranks
    cat_col = next((c for c in df_merit.columns if c.lower() in ("category", "caste", "cat")), None)
    area_col = next((c for c in df_merit.columns if c.lower() in ("area", "zone", "local_area")), None)
    gender_col = next((c for c in df_merit.columns if c.lower() in ("gender", "sex")), None)
    score_col = "NEET_Score" if "NEET_Score" in df_merit.columns else None

    cat_mask = df_merit[cat_col] == category if cat_col else pd.Series([True] * total)
    area_mask = df_merit[area_col] == area if area_col else pd.Series([True] * total)
    gender_mask = df_merit[gender_col] == gender if gender_col else pd.Series([True] * total)

    total_in_category = int(cat_mask.sum())
    total_in_area = int(area_mask.sum())

    if score_col:
        state_category_rank = int(((df_merit[score_col] > neet_score) & cat_mask).sum()) + 1
        area_category_rank = int(((df_merit[score_col] > neet_score) & cat_mask & area_mask).sum()) + 1
        female_area_category_rank = int(
            ((df_merit[score_col] > neet_score) & cat_mask & area_mask & gender_mask).sum()
        ) + 1 if gender == "Female" else 0
    else:
        state_category_rank = state_merit_rank
        area_category_rank = state_merit_rank
        female_area_category_rank = 0

    total_in_area_category = int((cat_mask & area_mask).sum())

    return {
        "neet_rank": neet_rank,
        "neet_score": neet_score,
        "category": category,
        "area": area,
        "gender": gender,
        "ews": ews,
        "minority": minority,
        "matched_name": matched_name,
        "reg_id": reg_id,
        "roll_no": roll_no,
        "total_applicants": total,
        "state_merit_rank": state_merit_rank,
        "state_percentile": state_percentile,
        "state_category_rank": state_category_rank,
        "area_category_rank": area_category_rank,
        "female_area_category_rank": female_area_category_rank,
        "total_in_category": total_in_category,
        "total_in_area_category": total_in_area_category,
    }


# ── College prediction result builder ────────────────────────────────────────

def _build_college_entry(
    college: CollegeRecord,
    eligibility_result,
    probability_estimate,
    label_config: dict,
    quota_type: str = "Government Convenor",
) -> dict:
    """Build a single college prediction dict in the format app.py expects."""
    label = probability_estimate.label

    # Map new honest label to legacy badge text (no 'CONFIRMED' or 'HIGH CHANCE')
    badge_map = {
        LikelihoodLabel.VERY_HIGH: "📈 Very High",
        LikelihoodLabel.HIGH: "✅ High",
        LikelihoodLabel.COMPETITIVE: "⚡ Competitive",
        LikelihoodLabel.BORDERLINE: "⚠️ Borderline",
        LikelihoodLabel.LOW: "📉 Low",
        LikelihoodLabel.INELIGIBLE: "🚫 Ineligible",
        LikelihoodLabel.INSUFFICIENT_DATA: "📊 Data Pending",
    }

    prob_status_map = {
        LikelihoodLabel.VERY_HIGH: "VERY HIGH",
        LikelihoodLabel.HIGH: "HIGH",
        LikelihoodLabel.COMPETITIVE: "COMPETITIVE",
        LikelihoodLabel.BORDERLINE: "BORDERLINE",
        LikelihoodLabel.LOW: "LOW",
        LikelihoodLabel.INELIGIBLE: "INELIGIBLE",
        LikelihoodLabel.INSUFFICIENT_DATA: "DATA PENDING",
    }

    tier_map = {
        LikelihoodLabel.VERY_HIGH: "Tier 1",
        LikelihoodLabel.HIGH: "Tier 2",
        LikelihoodLabel.COMPETITIVE: "Tier 3",
        LikelihoodLabel.BORDERLINE: "Tier 3",
        LikelihoodLabel.LOW: "Tier 4",
        LikelihoodLabel.INELIGIBLE: "Ineligible",
        LikelihoodLabel.INSUFFICIENT_DATA: "Unclassified",
    }

    prob_pct = (
        int(probability_estimate.estimated_probability * 100)
        if label not in (LikelihoodLabel.INELIGIBLE, LikelihoodLabel.INSUFFICIENT_DATA)
        else 0
    )

    # Honesty notes surfaced to the user
    constraints = eligibility_result.constraints if eligibility_result.eligible else []
    data_note = label_config.get("description", "")

    return {
        "code": college.code,
        "name": college.name,
        "district": college.district,
        "region": college.region,
        "type": college.college_type,
        "tier": tier_map.get(label, "Unclassified"),
        "total_seats": college.total_mbbs_seats,
        "cat_a_seats": college.seats_cat_a,
        "cat_b_seats": college.seats_cat_b,
        "cat_c_seats": college.seats_cat_c,
        "hospital_beds": college.hospital_beds,
        "source_id": college.source_id,
        "status": college.status,
        "badge": badge_map.get(label, "📊 Data Pending"),
        "probability_status": prob_status_map.get(label, "DATA PENDING"),
        "probability_percentage": prob_pct,
        "label": label,
        "label_color": label_config.get("color", "#6b7280"),
        "eligible": eligibility_result.eligible,
        "eligibility_reasons": eligibility_result.reasons,
        "constraints": constraints,
        "data_note": data_note,
        "rules_applied": eligibility_result.rules_applied,
        "source_ids": eligibility_result.source_ids,
        "quota_type": quota_type,
        # Legacy fields kept for backward-compatibility with app.py display code
        "calculated_cutoff": 0,       # Not used — no heuristic cutoffs
        "expected_round": "TBD",      # Requires historical data
        "fee_cat_a": college.fee_annual_cat_a_inr or 0,
        "fee_cat_b": college.fee_annual_cat_b_inr or 0,
        "description": (
            f"Source: {college.source_id} | Status: {college.status}. "
            f"{data_note}"
        ),
    }


# ── Main entry point (replaces run_full_prediction) ───────────────────────────

def run_prediction(
    *,
    neet_rank: int,
    neet_score: int,
    category: str,
    area: str,
    gender: str,
    ews: str,
    minority: str,
    df_merit: pd.DataFrame,
) -> dict:
    """Run the full domain-based prediction pipeline.

    Returns a dict with the same top-level keys as the legacy prediction_engine,
    but with honest labels and full provenance traceability.

    Raises DataValidationError if any input value is unknown/invalid.
    This replaces the legacy silent-default behaviour.
    """
    _init()

    # ── Step 1: Strict validation (no silent defaults) ─────────────────────
    validated = validate_candidate_input(
        neet_rank=neet_rank,
        neet_score=neet_score,
        category=category,
        area=area,
        gender=gender,
        ews=ews,
        minority=minority,
    )

    # ── Step 2: Candidate standing from real merit list data ──────────────
    standing = compute_standing(
        df_merit=df_merit,
        neet_rank=validated["neet_rank"],
        neet_score=validated["neet_score"],
        category=validated["category"],
        area=validated["area"],
        gender=validated["gender"],
        ews=validated["ews"],
        minority=validated["minority"],
    )

    # ── Step 3: Data verification badge ──────────────────────────────────
    badge_text, badge_type = _repo.ui_verification_badge()
    prov = get_registry()
    source_badge = prov.site_verification_badge()

    # ── Step 4: Eligibility + probability per college ─────────────────────
    govt_predictions = []
    pvt_predictions = []
    deemed_predictions = []
    bds_predictions = []

    # Government colleges — State Convenor route
    for college in _repo.government_colleges():
        elig = _eligibility.check(
            neet_rank=validated["neet_rank"],
            neet_score=validated["neet_score"],
            category=validated["category"],
            area=validated["area"],
            gender=validated["gender"],
            ews=validated["ews"],
            minority=validated["minority"],
            college=college,
            authority="AP_STATE_CONVENOR",
        )
        prob = _estimator.estimate(
            neet_rank=validated["neet_rank"],
            category=validated["category"],
            area=validated["area"],
            gender=validated["gender"],
            college_code=college.code,
            authority="AP_STATE_CONVENOR",
            round_number=1,
        )
        label_cfg = format_label_for_ui(prob.label, prob.estimated_probability if prob.estimated_probability > 0 else None)
        govt_predictions.append(
            _build_college_entry(college, elig, prob, label_cfg, "Government Convenor")
        )

    # Private colleges — State Convenor (Cat-A) route
    for college in _repo.private_colleges():
        elig = _eligibility.check(
            neet_rank=validated["neet_rank"],
            neet_score=validated["neet_score"],
            category=validated["category"],
            area=validated["area"],
            gender=validated["gender"],
            ews=validated["ews"],
            minority=validated["minority"],
            college=college,
            authority="AP_STATE_CONVENOR",
        )
        prob = _estimator.estimate(
            neet_rank=validated["neet_rank"],
            category=validated["category"],
            area=validated["area"],
            gender=validated["gender"],
            college_code=college.code,
            authority="AP_STATE_CONVENOR",
            round_number=1,
        )
        label_cfg = format_label_for_ui(prob.label, prob.estimated_probability if prob.estimated_probability > 0 else None)
        pvt_predictions.append(
            _build_college_entry(college, elig, prob, label_cfg, "Category-A Convenor")
        )

    # Deemed — MCC route
    for college in _repo.deemed_colleges():
        elig = _eligibility.check(
            neet_rank=validated["neet_rank"],
            neet_score=validated["neet_score"],
            category=validated["category"],
            area=validated["area"],
            gender=validated["gender"],
            ews=validated["ews"],
            minority=validated["minority"],
            college=college,
            authority="MCC_DEEMED",
        )
        prob = _estimator.estimate(
            neet_rank=validated["neet_rank"],
            category=validated["category"],
            area=validated["area"],
            gender=validated["gender"],
            college_code=college.code,
            authority="MCC_DEEMED",
            round_number=1,
        )
        label_cfg = format_label_for_ui(prob.label)
        deemed_predictions.append(
            _build_college_entry(college, elig, prob, label_cfg, "MCC Deemed")
        )

    # ── Step 5: Aggregate verdict ─────────────────────────────────────────
    eligible_govt = [c for c in govt_predictions if c["eligible"]]
    eligible_pvt = [c for c in pvt_predictions if c["eligible"]]
    all_eligible = eligible_govt + eligible_pvt + deemed_predictions

    # Honest verdict — never claims confirmation before allotment
    if not all_eligible:
        verdict_title = "⚠️ No eligible colleges found"
        verdict_message = (
            "Based on the entered profile, no colleges were found as eligible under the "
            "current data. Verify your inputs and check the source verification status."
        )
        verdict_color = "red"
    elif len(eligible_govt) > 0:
        verdict_title = f"📊 Structural Eligibility: {len(eligible_govt)} Govt + {len(eligible_pvt)} Private"
        verdict_message = (
            f"Your profile is structurally eligible for {len(eligible_govt)} government college(s) "
            f"and {len(eligible_pvt)} private college(s) under the current rules. "
            f"Admission likelihood will be displayed as '{LikelihoodLabel.INSUFFICIENT_DATA.value}' "
            f"until historical allotment data is loaded. "
            f"Data status: {source_badge}"
        )
        verdict_color = "green"
    else:
        verdict_title = f"📊 Structural Eligibility: {len(eligible_pvt)} Private Colleges"
        verdict_message = (
            f"Your profile is structurally eligible for {len(eligible_pvt)} private college(s). "
            f"Historical probability estimates are pending data load. "
            f"Data status: {source_badge}"
        )
        verdict_color = "blue"

    return {
        "standing": standing,
        "govt_mbbs_predictions": govt_predictions,
        "pvt_mbbs_predictions": pvt_predictions,
        "deemed_mbbs_predictions": deemed_predictions,
        "bds_predictions": bds_predictions,
        "verdict_title": verdict_title,
        "verdict_message": verdict_message,
        "verdict_color": verdict_color,
        "confirmed_govt_count": len(eligible_govt),
        "confirmed_pvt_a_count": len(eligible_pvt),
        "data_badge": badge_text,
        "data_badge_type": badge_type,
        "source_badge": source_badge,
        "validation_error": None,
        # Seat matrix summary
        "seat_summary": _repo.summary(),
        # Rule verification status
        "rule_status": _rules.verification_status_summary(),
    }


def run_prediction_safe(
    *,
    neet_rank: int,
    neet_score: int,
    category: str,
    area: str,
    gender: str,
    ews: str,
    minority: str,
    df_merit: pd.DataFrame,
) -> dict:
    """Safe wrapper — catches DataValidationError and surfaces it to the UI.

    Use this from app.py instead of run_prediction() directly.
    """
    try:
        return run_prediction(
            neet_rank=neet_rank, neet_score=neet_score,
            category=category, area=area, gender=gender,
            ews=ews, minority=minority, df_merit=df_merit,
        )
    except DataValidationError as e:
        # Return a structured error for the UI to display
        return {
            "validation_error": str(e),
            "standing": {
                "neet_rank": neet_rank, "neet_score": neet_score,
                "category": category, "area": area, "gender": gender,
                "ews": ews, "minority": minority,
                "matched_name": "—", "reg_id": "—", "roll_no": "—",
                "total_applicants": 0, "state_merit_rank": 0,
                "state_percentile": 0.0, "state_category_rank": 0,
                "area_category_rank": 0, "female_area_category_rank": 0,
                "total_in_category": 0, "total_in_area_category": 0,
            },
            "govt_mbbs_predictions": [],
            "pvt_mbbs_predictions": [],
            "deemed_mbbs_predictions": [],
            "bds_predictions": [],
            "verdict_title": "⚠️ Input Validation Error",
            "verdict_message": f"Invalid input detected. Prediction blocked. Reason: {e}",
            "verdict_color": "red",
            "confirmed_govt_count": 0,
            "confirmed_pvt_a_count": 0,
        }
