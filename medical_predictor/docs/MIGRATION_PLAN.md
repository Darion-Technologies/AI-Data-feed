# AP NEET UG Counselling Intelligence Platform — Migration Plan

> **Principle:** 100% rule/data accuracy + statistically validated prediction + zero unsupported claims.
> 
> Every percentage, cutoff, seat count, and quota rule must trace to an official source document before it can be used in a prediction. Bad data must fail loudly.

---

## Phase 0 — Legacy Freeze ✅ DONE

**Goal:** Stop the damage before starting the fix.

| Action | Status |
|--------|--------|
| `git tag legacy-heuristic-predictor` | ✅ Done |
| Document all arbitrary multipliers in `LEGACY_CLAIMS.md` | ✅ Done |
| List all synthetic entities masquerading as colleges | ✅ Done |
| Document all silent fallback defaults (unknown → OC, etc.) | ✅ Done |

> [!IMPORTANT]
> The legacy `prediction_engine.py` is **frozen**. Do NOT merge new features into it. All new work goes into the `domain/`, `validation/`, and `rule_engine/` packages.

---

## Phase 1 — Source-of-Truth Architecture ✅ DONE

**Goal:** Every authoritative claim must trace to a verifiable document.

| Action | Status |
|--------|--------|
| `data/provenance/manifest.json` — 7 official sources registered | ✅ Done |
| `data/provenance.py` — ProvenanceRegistry engine | ✅ Done |
| `validation/schema_validator.py` — strict validation, no silent defaults | ✅ Done |
| `validation/seat_reconciler.py` — automated seat total reconciliation | ✅ Done |
| `domain/models.py` — canonical domain model | ✅ Done |
| `tests/test_foundations.py` — 15 P0 golden tests (15/15 pass) | ✅ Done |

> [!CAUTION]
> All 7 sources are `PENDING_VERIFICATION`. **No source has SHA-256 or official URL yet.**
> The UI must display `⚠️ Data sources pending official verification` — not `✅ 2026-27 Official Data Active`.
> Update `manifest.json` as each official document is obtained.

---

## Phase 2 — College & Seat Master (Next)

**Goal:** Replace synthetic pool entities with real, verifiable college data.

### Files to create

| File | Purpose |
|------|---------|
| `data/sources/2026-27/colleges_govt.json` | 19 government MBBS colleges with NMC codes |
| `data/sources/2026-27/colleges_pvt.json` | 20 private MBBS colleges (Cat-A/B/C splits) |
| `data/sources/2026-27/colleges_deemed.json` | Deemed universities |
| `data/sources/2026-27/colleges_dental.json` | 16 dental colleges |
| `data/sources/2026-27/fee_structure.json` | Fee per college from AFRC gazette |
| `domain/seat_matrix.py` | SeatMatrixRepository loading and validating above |

### Verification gate

Before publishing: `seat_reconciler.assert_reconciliation(...)` must pass.

> [!WARNING]
> Synthetic entries `GOVT_EXPANSION_POOL` and `SPECIAL_BALANCE_POOL` must be moved to `simulation/pools.py` and **clearly annotated as simulation artefacts**. They must never appear in the college list presented to candidates.

---

## Phase 3 — Reservation Rule Engine (After Phase 2)

**Goal:** Replace hardcoded percentages with source-backed, versioned rule objects.

### Approach

Each reservation rule becomes a `ReservationRule` domain object:

```python
ReservationRule(
    rule_id="AP-2026-27-CATEGORY-OC",
    authority=CounsellingAuthority.AP_STATE_CONVENOR,
    academic_year="2026-27",
    source_id="AP-YSRUHS-2026-27-RESERVATION-RULES-001",
    category="OC",
    percentage=None,   # ← MUST remain None until official notification is obtained
    quota_type=QuotaType.OPEN_MERIT,
    notes="Awaiting official gazette to confirm exact OC/Open Merit percentage for 2026-27"
)
```

> [!IMPORTANT]
> **`ReservationRule.require_percentage()` will raise** if called while `percentage is None`. This is the circuit-breaker preventing the engine from running on unverified quotas.

### Percentages that must NOT be hardcoded without source

| Rule | Legacy value | Status |
|------|-------------|--------|
| Local Area (Presidential Order) | 85% | Needs GO 371-D URL |
| AIQ (Government colleges only) | 15% | Needs MCC notification URL |
| Women Horizontal | 33.33% | Needs YSRUHS 2026-27 notification |
| EWS | 10% | Needs gazette |
| OC / Open Merit | "50%" (incorrect framing) | Needs complete allocation procedure |
| BC-A through BC-E | 7%–5% (legacy guesses) | Needs AP Reservation Act + notification |
| SC, ST | legacy values | Needs AP Reservation Act |

---

## Phase 4 — Eligibility Engine

**Goal:** Replace multiplier-based heuristics with deterministic eligibility rules.

### Architecture

```
CandidateInput (validated)
        ↓
EligibilityEngine.compute(candidate, institution, authority)
        ↓
EligibilityResult(eligible: bool, rules_applied: [str], source_ids: [str], reasons: [str])
```

The eligibility engine must:
1. Look up the candidate's `area` and apply the correct Presidential Order zone rule
2. Apply the authority's current reservation matrix
3. Return every rule ID applied so the prediction can be explained to the candidate

### Forbidden patterns

```python
# ❌ Legacy — PROHIBITED
if category == "BC-A":
    adjusted_rank = rank / 1.35   # Invented multiplier

# ✅ New pattern
rule = rule_engine.get("BC-A", authority, year)
is_eligible = rule.require_percentage() > 0   # Backed by source
```

---

## Phase 5 — Historical Calibration Pipeline

**Goal:** Replace heuristic "90%" guesses with statistically calibrated probabilities.

### Data Requirements (before any model can be trained)

| Dataset | Status |
|---------|--------|
| Round 1–4 allotment data (2023-24) | ❌ Not yet loaded |
| Round 1–4 allotment data (2024-25) | ❌ Not yet loaded |
| Round 1–4 allotment data (2025-26) | ❌ Not yet loaded |
| Seat vacating / surrender data | ❌ Not yet loaded |
| Stray vacancy round data | ❌ Not yet loaded |

> [!CAUTION]
> **No calibration model should be trained until at least 2 years of round-level allotment data are loaded and validated.** Until then, the system must display `Insufficient Historical Data` rather than invented percentages.

### Calibration method selection

| Condition | Recommended method |
|-----------|-------------------|
| ≥ 500 samples per category per college | Isotonic regression (non-parametric) |
| 100–500 samples | Platt scaling (logistic) |
| < 100 samples | Beta calibration or "Insufficient Data" |
| No historical data | Display `Insufficient Historical Data` |

---

## Phase 6 — Uncertainty Quantification

Every `ProbabilityEstimate` must include an uncertainty band:

```python
ProbabilityEstimate(
    estimated_probability=0.78,
    uncertainty_lower=0.64,   # 90% credible interval lower
    uncertainty_upper=0.89,   # 90% credible interval upper
    label=LikelihoodLabel.HIGH,
    explanation="Based on 3-year historical allotment data for this category/college combination."
)
```

---

## Phase 7 — Deployment Regression Gate

A `run_regression_gate.sh` script that blocks deployment if:

1. Any of the 15 P0 golden tests fail
2. Seat reconciliation diverges from official totals
3. Any `LikelihoodLabel` contains forbidden words (`GUARANTEED`, `CONFIRMED`, `SECURED`, `100%`)
4. Any `ReservationRule` is used without a `source_id`
5. Brier Score degrades more than 0.03 vs. the previous production model

---

## Forbidden Words Registry

These words are permanently banned from user-facing prediction output:

| Word | Reason |
|------|--------|
| `Guaranteed` | No pre-allotment claim can guarantee an outcome |
| `Confirmed` | Confirmation happens only after official allotment |
| `Secured` | Same — outcome not yet determined |
| `100% Accurate` | Model accuracy claim — unsupported before validation |
| `Official` | Must not be displayed if source status ≠ `verified` |

---

## Source Verification Checklist

Before going to production, obtain and register for each source:

- [ ] Official gazette URL
- [ ] Publication date
- [ ] SHA-256 of the PDF
- [ ] Retrieved date
- [ ] Update `manifest.json` status to `verified`
- [ ] Re-run `assert_reconciliation()` after updating data
