"""Probability Estimator — Phase 5 Skeleton.

This module is the PLANNED home for calibrated probability estimation.
It currently returns LikelihoodLabel.INSUFFICIENT_DATA for all predictions
because the required historical round-level allotment data has not been loaded.

When to activate:
  1. Load at least 2 years of round-level allotment data into data/historical/
  2. Validate the historical dataset against the provenance manifest
  3. Implement calibration (isotonic ≥500 samples, Platt 100-500, beta <100)
  4. Cross-validate: train on 2023 + 2024, test on 2025
  5. Confirm Brier Score < 0.20 before enabling production predictions
  6. Update HISTORICAL_DATA_STATUS below to reflect actual data loaded

FORBIDDEN:
  - Do NOT return a numeric probability without historical calibration
  - Do NOT use the legacy multiplier model (1.35, 1.45, etc.)
  - Do NOT use static cutoff ratios
  - Do NOT display 'High Chance' or 'Confirmed' without calibration
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List

from domain.models import LikelihoodLabel, ProbabilityEstimate, CalibrationInfo, CounsellingAuthority


# ── Historical data readiness ─────────────────────────────────────────────────
# Update this dict as you load historical allotment data.
# None = not yet loaded.
HISTORICAL_DATA_STATUS = {
    "2023-24": None,   # Not yet loaded: need round-1 through round-4 allotment data
    "2024-25": None,   # Not yet loaded
    "2025-26": None,   # Not yet loaded
}

MINIMUM_YEARS_REQUIRED = 2
MINIMUM_SAMPLES_FOR_ANY_ESTIMATE = 30   # Below this → INSUFFICIENT_DATA, no estimate
MINIMUM_SAMPLES_FOR_PLATT = 100
MINIMUM_SAMPLES_FOR_ISOTONIC = 500


def _years_loaded() -> int:
    return sum(1 for v in HISTORICAL_DATA_STATUS.values() if v is not None)


def historical_data_ready() -> bool:
    return _years_loaded() >= MINIMUM_YEARS_REQUIRED


# ── Probability Estimator ─────────────────────────────────────────────────────

class ProbabilityEstimator:
    """Phase 5 probability estimator.

    Currently returns INSUFFICIENT_DATA for all colleges because historical
    allotment data has not been loaded.

    When historical data is available, this class will:
    1. Look up historical allotment outcomes for:
       - This college
       - This category
       - This round number
       - Ranks in [candidate_rank - band, candidate_rank + band]
    2. Fit a calibration model (isotonic/Platt/beta depending on sample size)
    3. Return a ProbabilityEstimate with uncertainty bands
    """

    def __init__(self):
        self._data_loaded = historical_data_ready()
        self._years_loaded = _years_loaded()

    def estimate(
        self,
        *,
        neet_rank: int,
        category: str,
        area: str,
        gender: str,
        college_code: str,
        authority: str,
        round_number: int,
    ) -> ProbabilityEstimate:
        """Return a probability estimate (or INSUFFICIENT_DATA if not yet calibrated)."""

        if not self._data_loaded:
            return ProbabilityEstimate(
                institution_code=college_code,
                authority=CounsellingAuthority.AP_STATE_CONVENOR,
                round_number=round_number,
                estimated_probability=0.0,
                label=LikelihoodLabel.INSUFFICIENT_DATA,
                calibration=CalibrationInfo(
                    model_version="none",
                    data_version="no-historical-data",
                    academic_year="2026-27",
                    historical_sample_size=0,
                    calibration_method="uncalibrated",
                    is_calibrated=False,
                    notes=(
                        f"Historical allotment data not yet loaded. "
                        f"Years available: {self._years_loaded}/{MINIMUM_YEARS_REQUIRED} required. "
                        f"Load round-level allotment data for 2023-24 and 2024-25 to enable predictions."
                    )
                ),
                explanation=(
                    "Probability cannot be estimated without historical allotment data. "
                    "This is NOT a prediction — it is an honest acknowledgement that the "
                    "required data has not been loaded yet."
                ),
            )

        # ── FUTURE IMPLEMENTATION ─────────────────────────────────────────────
        # When historical data is loaded, implement:
        #
        # 1. Fetch historical outcomes:
        #    outcomes = historical_store.query(
        #        college_code=college_code,
        #        category=category,
        #        round_number=round_number,
        #        rank_range=(neet_rank * 0.85, neet_rank * 1.15),
        #    )
        #
        # 2. Choose calibration method by sample size:
        #    if len(outcomes) >= 500:
        #        model = IsotonicCalibrator()
        #    elif len(outcomes) >= 100:
        #        model = PlattCalibrator()
        #    elif len(outcomes) >= 30:
        #        model = BetaCalibrator()
        #    else:
        #        return INSUFFICIENT_DATA estimate
        #
        # 3. Fit model, get probability + 90% credible interval
        #
        # 4. Map to LikelihoodLabel:
        #    if p > 0.85: VERY_HIGH
        #    elif p > 0.70: HIGH
        #    elif p > 0.50: COMPETITIVE
        #    elif p > 0.25: BORDERLINE
        #    else: LOW
        #
        # 5. Return ProbabilityEstimate with calibration metadata

        raise NotImplementedError(
            "Historical data is loaded but probability calibration is not yet implemented. "
            "Implement the calibration pipeline before enabling production predictions."
        )


# ── UI-safe label formatter ───────────────────────────────────────────────────

def format_label_for_ui(label: LikelihoodLabel, probability: Optional[float] = None) -> dict:
    """Return a safe UI display dict for a likelihood label.

    Never uses 'Confirmed', 'Guaranteed', or 'Secured'.
    """
    label_config = {
        LikelihoodLabel.VERY_HIGH: {
            "text": "Very High Likelihood",
            "color": "#22c55e",
            "icon": "📈",
            "description": "Historical data shows very high allotment rates for this rank range."
        },
        LikelihoodLabel.HIGH: {
            "text": "High Likelihood",
            "color": "#84cc16",
            "icon": "✅",
            "description": "Historical data shows good allotment rates for this rank range."
        },
        LikelihoodLabel.COMPETITIVE: {
            "text": "Competitive",
            "color": "#eab308",
            "icon": "⚡",
            "description": "Competitive — outcome depends on final counselling round dynamics."
        },
        LikelihoodLabel.BORDERLINE: {
            "text": "Borderline / Reach",
            "color": "#f97316",
            "icon": "⚠️",
            "description": "This is a reach college based on historical rank patterns."
        },
        LikelihoodLabel.LOW: {
            "text": "Low Likelihood",
            "color": "#ef4444",
            "icon": "📉",
            "description": "Historical data shows low allotment rates for this rank range."
        },
        LikelihoodLabel.INELIGIBLE: {
            "text": "Ineligible",
            "color": "#6b7280",
            "icon": "🚫",
            "description": "Not eligible for this college/quota based on current eligibility rules."
        },
        LikelihoodLabel.INSUFFICIENT_DATA: {
            "text": "Insufficient Historical Data",
            "color": "#6b7280",
            "icon": "📊",
            "description": (
                "Historical allotment data is not yet available for this college/category combination. "
                "This is an honest limitation — no prediction is made without data."
            )
        },
    }
    config = label_config.get(label, label_config[LikelihoodLabel.INSUFFICIENT_DATA])
    if probability is not None and label not in (LikelihoodLabel.INELIGIBLE, LikelihoodLabel.INSUFFICIENT_DATA):
        config["probability_display"] = f"{probability * 100:.0f}%"
    return config
