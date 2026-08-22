"""Seat Matrix Repository — Phase 2.

Loads, validates, and serves authoritative college and seat data.
All data is sourced from data/sources/{year}/ JSON files.
Source traceability is enforced via ProvenanceRegistry.

Usage:
    from domain.seat_matrix import SeatMatrixRepository
    repo = SeatMatrixRepository.load(academic_year="2026-27")
    govt_colleges = repo.government_colleges()
    report = repo.reconciliation_report()
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import List, Optional

from domain.models import (
    Institution,
    InstitutionType,
    SeatMatrix,
    CounsellingAuthority,
)
from validation.seat_reconciler import reconcile, ReconciliationReport, ReconciliationError


# Base paths — relative to this file's package location
_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_HERE)
_SOURCES_BASE = os.path.join(_PROJECT_ROOT, "data", "sources")


@dataclass
class CollegeRecord:
    """Flat, loaded record from the JSON source files.
    Combines Institution identity with SeatMatrix figures for convenience queries.
    """
    code: str
    name: str
    city: str
    district: str
    region: str
    college_type: str            # maps to InstitutionType
    total_mbbs_seats: int
    aiq_seats: int = 0
    state_quota_seats: int = 0
    seats_cat_a: int = 0
    seats_cat_b: int = 0
    seats_cat_c: int = 0
    fee_annual_cat_a_inr: Optional[int] = None
    fee_annual_cat_b_inr: Optional[int] = None
    source_id: str = ""
    fee_source_id: str = ""
    status: str = "PENDING_VERIFICATION"
    hospital_beds: int = 0
    established: Optional[int] = None
    nmc_code: str = ""
    affiliation: str = ""
    notes: str = ""

    @property
    def is_verified(self) -> bool:
        return self.status.lower() == "verified"

    @property
    def institution_type(self) -> InstitutionType:
        mapping = {
            "Government Medical College": InstitutionType.GOVERNMENT_MEDICAL,
            "Private Medical College": InstitutionType.PRIVATE_MEDICAL,
            "Deemed University": InstitutionType.DEEMED_UNIVERSITY,
            "Government Dental College": InstitutionType.GOVERNMENT_DENTAL,
            "Private Dental College": InstitutionType.PRIVATE_DENTAL,
        }
        return mapping.get(self.college_type, InstitutionType.SIMULATION_POOL)

    def to_institution(self) -> Institution:
        return Institution(
            code=self.code,
            name=self.name,
            district=self.district,
            region=self.region,
            entity_type=self.institution_type,
            source_id=self.source_id,
            total_mbbs_seats=self.total_mbbs_seats,
            hospital_beds=self.hospital_beds,
            established=self.established,
            affiliation=self.affiliation,
        )


class DataLoadError(Exception):
    """Raised when source data files are missing or malformed."""
    pass


class SeatMatrixRepository:
    """Authoritative in-memory store for all AP college + seat data.

    Load once per session:
        repo = SeatMatrixRepository.load("2026-27")

    All public methods return read-only snapshots; nothing mutates after load.
    """

    def __init__(self, academic_year: str):
        self._year = academic_year
        self._govt: List[CollegeRecord] = []
        self._pvt: List[CollegeRecord] = []
        self._deemed: List[CollegeRecord] = []
        self._dental: List[CollegeRecord] = []
        self._by_code: dict[str, CollegeRecord] = {}
        self._data_status: str = "PENDING_VERIFICATION"

    # ── Factory ──────────────────────────────────────────────────────────────

    @classmethod
    def load(cls, academic_year: str = "2026-27") -> "SeatMatrixRepository":
        """Load from source JSON files for the given academic year."""
        repo = cls(academic_year)
        base = os.path.join(_SOURCES_BASE, academic_year)

        repo._govt = repo._load_file(
            os.path.join(base, "colleges_govt.json"),
            source_label="Government",
        )
        repo._pvt = repo._load_file(
            os.path.join(base, "colleges_pvt.json"),
            source_label="Private",
        )
        repo._deemed = repo._load_file(
            os.path.join(base, "colleges_deemed.json"),
            source_label="Deemed",
        )

        dental_path = os.path.join(base, "colleges_dental.json")
        if os.path.exists(dental_path):
            repo._dental = repo._load_file(dental_path, source_label="Dental")

        all_records = repo._govt + repo._pvt + repo._deemed + repo._dental
        for r in all_records:
            if r.code in repo._by_code:
                raise DataLoadError(
                    f"Duplicate college code '{r.code}' in {academic_year} data. "
                    f"Each college must have a unique code."
                )
            repo._by_code[r.code] = r

        # Determine overall data status
        all_verified = all(r.is_verified for r in all_records)
        any_verified = any(r.is_verified for r in all_records)
        if all_verified:
            repo._data_status = "VERIFIED"
        elif any_verified:
            repo._data_status = "PARTIAL"
        else:
            repo._data_status = "PENDING_VERIFICATION"

        return repo

    def _load_file(self, path: str, source_label: str) -> List[CollegeRecord]:
        if not os.path.exists(path):
            raise DataLoadError(
                f"Required data file missing: {path}. "
                f"Cannot load {source_label} colleges without source data."
            )
        with open(path, "r") as f:
            data = json.load(f)
        colleges = data.get("colleges", [])
        records = []
        for c in colleges:
            records.append(CollegeRecord(
                code=c["code"],
                name=c["name"],
                city=c.get("city", ""),
                district=c.get("district", ""),
                region=c.get("region", "AU"),
                college_type=c.get("type", ""),
                total_mbbs_seats=c.get("total_mbbs_seats", 0),
                aiq_seats=c.get("aiq_seats", 0),
                state_quota_seats=c.get("state_quota_seats", 0),
                seats_cat_a=c.get("seats_cat_a", 0),
                seats_cat_b=c.get("seats_cat_b", 0),
                seats_cat_c=c.get("seats_cat_c", 0),
                fee_annual_cat_a_inr=c.get("fee_annual_cat_a_inr"),
                fee_annual_cat_b_inr=c.get("fee_annual_cat_b_inr"),
                source_id=c.get("source_id", ""),
                fee_source_id=c.get("fee_source_id", ""),
                status=c.get("status", "PENDING_VERIFICATION"),
                hospital_beds=c.get("hospital_beds", 0),
                established=c.get("established"),
                nmc_code=c.get("nmc_code", ""),
                affiliation=c.get("affiliation", ""),
            ))
        return records

    # ── Public Query API ─────────────────────────────────────────────────────

    def government_colleges(self) -> List[CollegeRecord]:
        return list(self._govt)

    def private_colleges(self) -> List[CollegeRecord]:
        return list(self._pvt)

    def deemed_colleges(self) -> List[CollegeRecord]:
        return list(self._deemed)

    def dental_colleges(self) -> List[CollegeRecord]:
        return list(self._dental)

    def all_colleges(self) -> List[CollegeRecord]:
        return self._govt + self._pvt + self._deemed + self._dental

    def real_colleges(self) -> List[CollegeRecord]:
        """Excludes simulation pools — safe to display to candidates."""
        return [c for c in self.all_colleges()
                if c.institution_type != InstitutionType.SIMULATION_POOL]

    def by_region(self, region: str) -> List[CollegeRecord]:
        return [c for c in self.all_colleges() if c.region == region]

    def by_code(self, code: str) -> CollegeRecord:
        if code not in self._by_code:
            raise KeyError(f"College code '{code}' not found in {self._year} data.")
        return self._by_code[code]

    def state_convenor_colleges(self) -> List[CollegeRecord]:
        """Colleges accessible via AP State Convenor route (Govt + Private Cat-A)."""
        return self._govt + self._pvt

    # ── Seat Totals ──────────────────────────────────────────────────────────

    def total_govt_mbbs_seats(self) -> int:
        return sum(c.total_mbbs_seats for c in self._govt)

    def total_pvt_mbbs_seats(self) -> int:
        return sum(c.total_mbbs_seats for c in self._pvt)

    def total_mbbs_seats(self) -> int:
        return sum(c.total_mbbs_seats for c in self._govt + self._pvt + self._deemed)

    def total_cat_a_seats(self) -> int:
        return sum(c.seats_cat_a for c in self._pvt)

    def total_cat_b_seats(self) -> int:
        return sum(c.seats_cat_b for c in self._pvt)

    def total_cat_c_seats(self) -> int:
        return sum(c.seats_cat_c for c in self._pvt)

    # ── Verification Badge ───────────────────────────────────────────────────

    def ui_verification_badge(self) -> tuple[str, str]:
        """Returns (badge_text, badge_type) for the UI.
        badge_type is one of: 'verified', 'partial', 'pending'.
        """
        if self._data_status == "VERIFIED":
            return "✅ Official Data Verified", "verified"
        if self._data_status == "PARTIAL":
            n_verified = sum(1 for c in self.all_colleges() if c.is_verified)
            total = len(self.all_colleges())
            return f"⚠️ {n_verified}/{total} colleges verified", "partial"
        return "⚠️ Data pending official verification", "pending"

    # ── Reconciliation ───────────────────────────────────────────────────────

    def reconciliation_report(self) -> ReconciliationReport:
        """Run seat total reconciliation. Returns a detailed report."""
        govt_raw = [{"total_seats": c.total_mbbs_seats} for c in self._govt]
        pvt_raw = [{
            "total_seats": c.total_mbbs_seats,
            "seats_cat_a": c.seats_cat_a,
            "seats_cat_b": c.seats_cat_b,
            "seats_cat_c": c.seats_cat_c,
        } for c in self._pvt]
        deemed_raw = [{"total_seats": c.total_mbbs_seats} for c in self._deemed]
        dental_raw = [{"total_seats": c.total_mbbs_seats, "type": c.college_type}
                      for c in self._dental]
        return reconcile(govt_raw, pvt_raw, deemed_raw, dental_raw)

    def assert_reconciliation(self) -> None:
        """Raise ReconciliationError if any seat total fails to match official figures."""
        report = self.reconciliation_report()
        if not report.passed:
            raise ReconciliationError(
                f"Seat matrix reconciliation failed with {len(report.errors)} error(s).\n"
                + report.display()
            )

    # ── Summary ──────────────────────────────────────────────────────────────

    def summary(self) -> dict:
        badge, badge_type = self.ui_verification_badge()
        return {
            "academic_year": self._year,
            "govt_colleges": len(self._govt),
            "pvt_colleges": len(self._pvt),
            "deemed_colleges": len(self._deemed),
            "dental_colleges": len(self._dental),
            "total_mbbs_seats": self.total_mbbs_seats(),
            "govt_mbbs_seats": self.total_govt_mbbs_seats(),
            "pvt_mbbs_seats": self.total_pvt_mbbs_seats(),
            "cat_a_seats": self.total_cat_a_seats(),
            "cat_b_seats": self.total_cat_b_seats(),
            "cat_c_seats": self.total_cat_c_seats(),
            "data_status": self._data_status,
            "ui_badge": badge,
            "ui_badge_type": badge_type,
        }
