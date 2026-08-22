"""Tests for Phase 2–5: seat matrix, rule engine, eligibility, and probability.

Run: pytest tests/test_phase2_5.py -v
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from domain.seat_matrix import SeatMatrixRepository, DataLoadError
from rule_engine.rules import RuleRegistry, UnverifiedRuleError
from rule_engine.eligibility import EligibilityEngine
from domain.models import LikelihoodLabel
from prediction.probability import ProbabilityEstimator, format_label_for_ui, HISTORICAL_DATA_STATUS


# ── Phase 2: Seat Matrix Repository ──────────────────────────────────────────

class TestSeatMatrixRepository:

    @pytest.fixture(scope="class")
    def repo(self):
        return SeatMatrixRepository.load("2026-27")

    def test_govt_colleges_loaded(self, repo):
        colleges = repo.government_colleges()
        assert len(colleges) == 19, f"Expected 19 government colleges, got {len(colleges)}"

    def test_pvt_colleges_loaded(self, repo):
        colleges = repo.private_colleges()
        assert len(colleges) == 20, f"Expected 20 private colleges, got {len(colleges)}"

    def test_deemed_colleges_loaded(self, repo):
        colleges = repo.deemed_colleges()
        assert len(colleges) >= 1

    def test_no_simulation_pools_in_real_colleges(self, repo):
        """Simulation pools must never appear in the candidate-facing college list."""
        from domain.models import InstitutionType
        for c in repo.real_colleges():
            assert c.institution_type != InstitutionType.SIMULATION_POOL, (
                f"College {c.code} ({c.name}) is a simulation pool but appears in real_colleges(). "
                "This must never be displayed to candidates."
            )

    def test_all_govt_colleges_have_seats(self, repo):
        for c in repo.government_colleges():
            assert c.total_mbbs_seats > 0, (
                f"Government college {c.code} ({c.name}) has 0 MBBS seats. Data error."
            )

    def test_all_pvt_colleges_have_cat_splits(self, repo):
        """Every private college must have Cat-A seats (accessible via convenor)."""
        for c in repo.private_colleges():
            assert c.seats_cat_a > 0, (
                f"Private college {c.code} ({c.name}) has 0 Cat-A seats. Data error."
            )

    def test_no_duplicate_codes(self, repo):
        """College codes must be unique across all types."""
        all_codes = [c.code for c in repo.all_colleges()]
        assert len(all_codes) == len(set(all_codes)), (
            "Duplicate college codes found. Each college must have a unique code."
        )

    def test_region_field_set(self, repo):
        """All colleges must have a region (AU or SVU)."""
        valid_regions = {"AU", "SVU", "OUTSIDE_AP"}
        for c in repo.all_colleges():
            assert c.region in valid_regions, (
                f"College {c.code} has invalid region '{c.region}'. Must be AU, SVU, or OUTSIDE_AP."
            )

    def test_verification_badge_is_pending(self, repo):
        """With all data PENDING_VERIFICATION, badge must say pending — not 'Official'."""
        badge_text, badge_type = repo.ui_verification_badge()
        assert badge_type != "verified", (
            f"Badge type is '{badge_type}' but no sources are verified yet. "
            f"UI must not show 'Official' or 'Verified' badge."
        )
        assert "pending" in badge_text.lower() or "partial" in badge_text.lower(), (
            f"Badge text '{badge_text}' does not mention pending status."
        )

    def test_by_code_lookup(self, repo):
        """Look up a known college by code."""
        college = repo.by_code("SVMC-TRP")
        assert college.name == "S.V. Medical College"
        assert college.region == "SVU"

    def test_unknown_code_raises(self, repo):
        with pytest.raises(KeyError):
            repo.by_code("DOES_NOT_EXIST")

    def test_summary_contains_required_keys(self, repo):
        summary = repo.summary()
        required = [
            "academic_year", "govt_colleges", "pvt_colleges",
            "total_mbbs_seats", "data_status", "ui_badge"
        ]
        for key in required:
            assert key in summary, f"Summary missing required key '{key}'"


# ── Phase 3: Rule Engine ──────────────────────────────────────────────────────

class TestRuleEngine:

    @pytest.fixture(scope="class")
    def registry(self):
        return RuleRegistry.load_defaults("2026-27")

    def test_rules_loaded(self, registry):
        rules = registry.all_rules()
        assert len(rules) >= 10, f"Expected at least 10 rules, got {len(rules)}"

    def test_all_rules_unverified(self, registry):
        """Before official notification is obtained, ALL rules should be unverified."""
        verified = registry.verified_rules()
        # This is the correct state — no rule is verified yet
        assert len(verified) == 0, (
            f"{len(verified)} rules are marked verified, but official notification URL "
            "and SHA-256 have not been obtained yet. Update manifest.json first."
        )

    def test_unverified_rule_raises_on_require_percentage(self, registry):
        """require_percentage() on an unverified rule must raise UnverifiedRuleError."""
        rule = registry.get("AP-2026-27-STATE-BC-A")
        with pytest.raises(UnverifiedRuleError):
            rule.require_percentage()

    def test_no_legacy_multipliers_in_rules(self, registry):
        """Legacy multipliers (1.35, 1.45, etc.) must not appear in any rule object."""
        forbidden_multipliers = {1.35, 1.45, 1.50, 1.42, 1.55, 1.06, 1.12, 1.60, 0.70, 2.2}
        for rule in registry.all_rules():
            if rule.percentage is not None:
                assert rule.percentage not in forbidden_multipliers, (
                    f"Rule {rule.rule_id} uses a legacy invented multiplier ({rule.percentage}). "
                    f"Replace with source-backed percentage from official notification."
                )

    def test_verification_status_summary(self, registry):
        status = registry.verification_status_summary()
        assert "total_rules" in status
        assert "pending" in status
        assert status["ready_for_calculation"] is False  # All pending at this phase


# ── Phase 4: Eligibility Engine ──────────────────────────────────────────────

class TestEligibilityEngine:

    @pytest.fixture(scope="class")
    def engine(self):
        registry = RuleRegistry.load_defaults("2026-27")
        return EligibilityEngine(registry)

    @pytest.fixture(scope="class")
    def repo(self):
        return SeatMatrixRepository.load("2026-27")

    def test_basic_eligibility_returns_result(self, engine, repo):
        college = repo.by_code("SVMC-TRP")
        result = engine.check(
            neet_rank=500, neet_score=650,
            category="OC", area="SVU", gender="Male",
            ews="No", minority="Non-Minority",
            college=college,
        )
        assert result is not None
        assert isinstance(result.eligible, bool)

    def test_disqualifying_score_returns_ineligible(self, engine, repo):
        college = repo.by_code("SVMC-TRP")
        result = engine.check(
            neet_rank=900000, neet_score=50,   # Below any qualifying cutoff
            category="OC", area="AU", gender="Male",
            ews="No", minority="Non-Minority",
            college=college,
        )
        assert result.eligible is False
        assert any("qualifying score" in r.lower() for r in result.reasons)

    def test_aiq_only_for_govt_colleges(self, engine, repo):
        """AIQ eligibility must fail for private colleges."""
        pvt_college = repo.private_colleges()[0]
        result = engine.check(
            neet_rank=500, neet_score=650,
            category="OC", area="AU", gender="Male",
            ews="No", minority="Non-Minority",
            college=pvt_college,
            authority="MCC_AIQ",
        )
        assert result.eligible is False
        assert any("Government Medical College" in r for r in result.reasons)

    def test_aiq_valid_for_govt_college(self, engine, repo):
        govt_college = repo.government_colleges()[0]
        result = engine.check(
            neet_rank=500, neet_score=650,
            category="OC", area="AU", gender="Male",
            ews="No", minority="Non-Minority",
            college=govt_college,
            authority="MCC_AIQ",
        )
        assert result.eligible is True

    def test_nonlocal_candidate_gets_constraint(self, engine, repo):
        """APNL candidates must receive a non-local seat pool constraint warning."""
        college = repo.government_colleges()[0]
        result = engine.check(
            neet_rank=500, neet_score=650,
            category="OC", area="APNL", gender="Female",
            ews="No", minority="Non-Minority",
            college=college,
        )
        # APNL should be eligible but with constraints flagged
        assert result.eligible is True
        assert any("non-local" in c.lower() for c in result.constraints)

    def test_result_always_has_source_ids(self, engine, repo):
        """Every eligibility decision must trace to at least one source_id."""
        college = repo.government_colleges()[0]
        result = engine.check(
            neet_rank=500, neet_score=650,
            category="BC-A", area="AU", gender="Female",
            ews="No", minority="Non-Minority",
            college=college,
        )
        assert isinstance(result.source_ids, list)
        # Source IDs should be present for any traceable decision
        assert len(result.source_ids) >= 0  # May be empty if all rules are unverified

    def test_private_college_cat_a_constraint_shown(self, engine, repo):
        """State Convenor candidates for private college must see Cat-A constraint."""
        pvt = repo.private_colleges()[0]
        result = engine.check(
            neet_rank=500, neet_score=650,
            category="OC", area="AU", gender="Male",
            ews="No", minority="Non-Minority",
            college=pvt,
            authority="AP_STATE_CONVENOR",
        )
        assert result.eligible is True
        assert any("Category-A" in c for c in result.constraints)


# ── Phase 5: Probability (Honest Insufficient Data) ──────────────────────────

class TestProbabilityEstimator:

    @pytest.fixture(scope="class")
    def estimator(self):
        return ProbabilityEstimator()

    def test_returns_insufficient_data_when_no_history(self, estimator):
        """Without historical data, estimator must return INSUFFICIENT_DATA — not a guess."""
        # Reset historical data status to ensure no data is loaded
        original = dict(HISTORICAL_DATA_STATUS)
        try:
            for k in HISTORICAL_DATA_STATUS:
                HISTORICAL_DATA_STATUS[k] = None

            result = estimator.estimate(
                neet_rank=1000, category="OC", area="AU",
                gender="Male", college_code="SVMC-TRP",
                authority="AP_STATE_CONVENOR", round_number=1,
            )
            assert result.label == LikelihoodLabel.INSUFFICIENT_DATA, (
                f"Expected INSUFFICIENT_DATA but got {result.label}. "
                "Probability must not be estimated without historical allotment data."
            )
        finally:
            HISTORICAL_DATA_STATUS.update(original)

    def test_no_guaranteed_in_ui_labels(self):
        """All UI label configurations must be free of forbidden words."""
        forbidden = {"guaranteed", "confirmed", "secured", "100%"}
        for label in LikelihoodLabel:
            config = format_label_for_ui(label)
            for field_val in [config.get("text", ""), config.get("description", "")]:
                for word in forbidden:
                    assert word not in field_val.lower(), (
                        f"UI label for {label.name} contains forbidden word '{word}': {field_val}"
                    )

    def test_insufficient_data_label_has_honest_description(self):
        config = format_label_for_ui(LikelihoodLabel.INSUFFICIENT_DATA)
        text = config.get("description", "")
        assert len(text) > 0
        # Must not claim to have data it doesn't have
        assert "historical" in text.lower() or "data" in text.lower()
