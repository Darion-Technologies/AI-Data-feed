"""Canonical domain models for AP NEET UG Counselling Intelligence Platform.

Separates authoritative entities from derived/predicted data.

Design principle:
  Institution ≠ Seat ≠ Quota ≠ Historical Outcome ≠ Prediction

Every entity that carries authoritative data must carry a source_id
pointing to a record in data/provenance/manifest.json.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


# ── Enumerations ──────────────────────────────────────────────────────────────

class InstitutionType(Enum):
    GOVERNMENT_MEDICAL = "Government Medical College"
    PRIVATE_MEDICAL = "Private Medical College"
    DEEMED_UNIVERSITY = "Deemed University"
    GOVERNMENT_DENTAL = "Government Dental College"
    PRIVATE_DENTAL = "Private Dental College"
    SIMULATION_POOL = "Simulation Pool"  # NOT a real college — for modelling only


class CounsellingAuthority(Enum):
    AP_STATE_CONVENOR = "AP State Convenor (Dr. YSRUHS)"
    AP_PRIVATE_MANAGEMENT = "AP Private Management Quota"
    AP_PRIVATE_NRI = "AP Private NRI Quota"
    MCC_AIQ = "MCC All India Quota"
    MCC_DEEMED = "MCC Deemed Universities"
    AP_DENTAL_STATE = "AP Dental State Convenor"
    AP_DENTAL_MANAGEMENT = "AP Dental Management Quota"


class QuotaType(Enum):
    OPEN_MERIT = "Open Merit"
    CATEGORY_VERTICAL = "Category Vertical Reservation"
    WOMEN_HORIZONTAL = "Women Horizontal Reservation"
    LOCAL_AREA = "Local Area (Presidential Order)"
    NON_LOCAL = "Non-Local (Presidential Order)"
    CAT_A_CONVENOR = "Category-A (Convenor)"
    CAT_B_MANAGEMENT = "Category-B (Management)"
    CAT_C_NRI = "Category-C (NRI)"
    AIQ = "All India Quota (AIQ)"
    EWS = "EWS"


class LikelihoodLabel(Enum):
    """Honest, calibrated likelihood labels. No 'GUARANTEED' or 'CONFIRMED'."""
    VERY_HIGH = "Very High Likelihood"      # calibrated >85%
    HIGH = "High Likelihood"                # calibrated 70-85%
    COMPETITIVE = "Competitive"             # calibrated 50-70%
    BORDERLINE = "Borderline / Reach"       # calibrated 25-50%
    LOW = "Low Likelihood"                  # calibrated <25%
    INELIGIBLE = "Ineligible"
    INSUFFICIENT_DATA = "Insufficient Historical Data"


# ── Core Authoritative Domain Models ─────────────────────────────────────────

@dataclass
class SourcedValue:
    """A data value that carries its authoritative provenance."""
    value: object
    source_id: str
    effective_year: str
    note: str = ""


@dataclass
class Institution:
    """An actual accredited medical or dental institution.

    Simulation pools must use entity_type = InstitutionType.SIMULATION_POOL.
    They must NEVER be presented as real colleges in the UI.
    """
    code: str
    name: str
    district: str
    region: str                      # "AU" or "SVU"
    entity_type: InstitutionType
    source_id: str                   # Points to manifest.json
    total_mbbs_seats: int = 0
    total_bds_seats: int = 0
    hospital_beds: int = 0
    established: Optional[int] = None
    affiliation: str = ""
    source_url: Optional[str] = None
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    verified_at: Optional[str] = None
    notes: str = ""

    @property
    def is_real_institution(self) -> bool:
        return self.entity_type != InstitutionType.SIMULATION_POOL


@dataclass
class SeatMatrix:
    """Seat allocation breakdown for a given institution, authority, and academic year.

    Separate from Institution — seat counts can change yearly without
    changing the institution record.
    """
    institution_code: str
    authority: CounsellingAuthority
    academic_year: str
    source_id: str
    total_seats: int = 0
    seats_open_merit: Optional[int] = None      # State Govt open pool
    seats_cat_a_convenor: Optional[int] = None  # Private Cat-A
    seats_cat_b_management: Optional[int] = None
    seats_cat_c_nri: Optional[int] = None
    seats_aiq: Optional[int] = None             # Government AIQ (15%)
    seats_state_quota: Optional[int] = None     # Government State (85%)
    fee_annual_cat_a: Optional[int] = None
    fee_annual_cat_b: Optional[int] = None
    fee_source_id: Optional[str] = None
    notes: str = ""


@dataclass
class ReservationRule:
    """A source-backed reservation rule for a specific authority and year.

    NO percentage should be hardcoded without this record.
    """
    rule_id: str
    authority: CounsellingAuthority
    academic_year: str
    source_id: str                  # Must point to manifest.json
    category: str
    percentage: Optional[float] = None    # None if not yet verified
    quota_type: QuotaType = QuotaType.CATEGORY_VERTICAL
    effective_from: Optional[str] = None
    notes: str = ""

    def require_percentage(self) -> float:
        """Return percentage or raise if not yet source-backed."""
        if self.percentage is None:
            raise ValueError(
                f"Rule {self.rule_id}: percentage not set. "
                f"Verify from source '{self.source_id}' before using in allocation."
            )
        return self.percentage


@dataclass
class CandidateInput:
    """Validated candidate input context. Only created after schema validation passes."""
    neet_rank: int
    neet_score: int
    category: str
    area: str
    gender: str
    ews: str
    minority: str
    # Optional — populated when matched from official merit list
    candidate_id: Optional[str] = None     # Anonymized: "AP-XXXXX", not real name
    registration_hash: Optional[str] = None


@dataclass
class EligibilityResult:
    """Explainable eligibility decision for a candidate–institution–quota combination."""
    eligible: bool
    rules_applied: List[str] = field(default_factory=list)
    source_ids: List[str] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)       # Why ineligible
    constraints: List[str] = field(default_factory=list)   # Soft constraints


@dataclass
class CalibrationInfo:
    """Metadata about the probability estimate's calibration quality."""
    model_version: str
    data_version: str
    academic_year: str
    historical_sample_size: int
    calibration_method: str           # "platt" | "isotonic" | "beta" | "uncalibrated"
    brier_score: Optional[float] = None
    ece: Optional[float] = None
    is_calibrated: bool = False
    notes: str = ""


@dataclass
class ProbabilityEstimate:
    """A round-specific, calibrated probability estimate.

    NEVER use the words 'guaranteed', 'confirmed', or 'secured' here.
    """
    institution_code: str
    authority: CounsellingAuthority
    round_number: int
    estimated_probability: float         # Calibrated: 0.0–1.0
    uncertainty_lower: Optional[float] = None
    uncertainty_upper: Optional[float] = None
    label: LikelihoodLabel = LikelihoodLabel.INSUFFICIENT_DATA
    calibration: Optional[CalibrationInfo] = None
    explanation: Optional[str] = None
    risk_factors: List[str] = field(default_factory=list)
    positive_factors: List[str] = field(default_factory=list)

    @property
    def display_probability(self) -> str:
        return f"{self.estimated_probability * 100:.0f}%"

    @property
    def uncertainty_band(self) -> Optional[str]:
        if self.uncertainty_lower and self.uncertainty_upper:
            return f"{self.uncertainty_lower*100:.0f}%–{self.uncertainty_upper*100:.0f}%"
        return None
