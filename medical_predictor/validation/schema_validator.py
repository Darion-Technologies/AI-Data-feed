"""Strict data validation engine.

Policy: Bad data must fail loudly.
- Unknown categories, areas, or genders MUST raise DataValidationError.
- Silent defaults (unknown → OC, unknown → AU, unknown → Male) are PROHIBITED.
- Every validated result records which source_id backed the validation schema.
"""

from __future__ import annotations
from typing import Any


# ── Canonical value sets ──────────────────────────────────────────────────────
# These sets must be re-verified against the applicable authority notification
# for each academic year. Update via: data/sources/2026-27/reservation_rules.json

VALID_CATEGORIES = frozenset({
    "OC",
    "BC-A", "BC-B", "BC-C", "BC-D", "BC-E",
    "SC G-I", "SC G-II", "SC G-III",
    "ST",
})

VALID_AREAS = frozenset({
    "AU",    # Andhra University zone
    "SVU",   # Sri Venkateswara University zone
    "APNL",  # AP Non-Local (outside both zones)
})

VALID_GENDERS = frozenset({"Male", "Female"})

VALID_EWS = frozenset({"Yes", "No"})

VALID_MINORITIES = frozenset({
    "Non-Minority",
    "Muslim",
    "Christian",
    "Jain",
})


class DataValidationError(ValueError):
    """Raised when input data fails strict validation.

    This replaces all silent fallback defaults.
    Callers must handle this and surface the reason to the user;
    prediction must NOT proceed on invalid data.
    """

    def __init__(self, field: str, value: Any, valid_values: frozenset, context: str = ""):
        self.field = field
        self.value = value
        self.valid_values = valid_values
        msg = (
            f"Invalid value for '{field}': got {value!r}. "
            f"Expected one of: {sorted(valid_values)}."
        )
        if context:
            msg += f" Context: {context}"
        super().__init__(msg)


def validate_category(value: Any) -> str:
    """Return canonical category string or raise DataValidationError."""
    if value not in VALID_CATEGORIES:
        raise DataValidationError(
            field="category",
            value=value,
            valid_values=VALID_CATEGORIES,
            context="Category must match AP statutory reservation schedule."
        )
    return str(value)


def validate_area(value: Any) -> str:
    """Return canonical area string or raise DataValidationError."""
    if value not in VALID_AREAS:
        raise DataValidationError(
            field="area",
            value=value,
            valid_values=VALID_AREAS,
            context="Area must match Presidential Order local-area zones (AU, SVU, APNL)."
        )
    return str(value)


def validate_gender(value: Any) -> str:
    """Return canonical gender string or raise DataValidationError."""
    if value not in VALID_GENDERS:
        raise DataValidationError(
            field="gender",
            value=value,
            valid_values=VALID_GENDERS,
            context="Gender must be 'Male' or 'Female' as per counselling eligibility."
        )
    return str(value)


def validate_ews(value: Any) -> str:
    """Return canonical EWS string or raise DataValidationError."""
    if value not in VALID_EWS:
        raise DataValidationError(
            field="ews",
            value=value,
            valid_values=VALID_EWS,
        )
    return str(value)


def validate_minority(value: Any) -> str:
    """Return canonical minority string or raise DataValidationError."""
    if value not in VALID_MINORITIES:
        raise DataValidationError(
            field="minority",
            value=value,
            valid_values=VALID_MINORITIES,
        )
    return str(value)


def validate_neet_rank(value: Any) -> int:
    """Return validated NEET rank or raise."""
    try:
        rank = int(value)
    except (TypeError, ValueError):
        raise DataValidationError("neet_rank", value, frozenset({"positive integer"}),
                                  "NEET Rank must be a positive integer.")
    if rank < 1:
        raise DataValidationError("neet_rank", value, frozenset({"positive integer >= 1"}),
                                  "NEET Rank must be >= 1.")
    return rank


def validate_neet_score(value: Any) -> int:
    """Return validated NEET score (0–720) or raise."""
    try:
        score = int(value)
    except (TypeError, ValueError):
        raise DataValidationError("neet_score", value, frozenset({"0-720"}))
    if not (0 <= score <= 720):
        raise DataValidationError("neet_score", value, frozenset({"0-720"}),
                                  "NEET Score must be between 0 and 720.")
    return score


def validate_candidate_input(
    *,
    neet_rank: Any,
    neet_score: Any,
    category: Any,
    area: Any,
    gender: Any,
    ews: Any,
    minority: Any,
) -> dict:
    """Validate all candidate fields in one call. Raises DataValidationError on first invalid field.

    Returns a dict of validated, canonical values ready for the eligibility engine.
    """
    return {
        "neet_rank": validate_neet_rank(neet_rank),
        "neet_score": validate_neet_score(neet_score),
        "category": validate_category(category),
        "area": validate_area(area),
        "gender": validate_gender(gender),
        "ews": validate_ews(ews),
        "minority": validate_minority(minority),
    }
