# Legacy Heuristic Predictor — Claims Registry

This document records every claim made by the legacy system (tag: `legacy-heuristic-predictor`) before the V2 rewrite.

## Claims Made in the Legacy UI

| Claim | Location | Status |
|-------|----------|--------|
| `🟢 2026-27 Official Data Active` | Header badge | **Unverified** — no SHA-256, no source URL, no retrieval date |
| `CONFIRMED` | College probability badge | **Misleading** — heuristic cutoff ratio, not calibrated probability |
| `HIGH CHANCE` | College probability badge | **Unsupported** — no historical calibration |
| `Admission Confidence Index` | Gauge label | **Misleading** — raw score, not calibrated probability |
| `Verified from official source` | KPI cards | **Unverified** — no provenance record |
| `100% Guaranteed` | Verdict text | **Removed** but logic implies it |

## Arbitrary Multipliers That Must Be Removed

These coefficients were invented without official notification source:

```python
BC_A_multiplier     = 1.35   # Invented
BC_B_multiplier     = 1.45   # Invented
BC_C_multiplier     = 1.50   # Invented
BC_D_multiplier     = 1.42   # Invented
BC_E_multiplier     = 1.55   # Invented
Female_multiplier   = 1.06   # Invented
EWS_multiplier      = 1.12   # Invented
Minority_multiplier = 1.60   # Invented
NonLocal_multiplier = 0.70   # Invented
CategoryB_multiplier = 2.2   # Invented
```

## Synthetic Entities Masquerading as Colleges

```python
"GOVT_EXPANSION_POOL"  # Not a real college
"SPECIAL_BALANCE_POOL" # Not a real college
```

These must be moved to `simulation/pools.py` and clearly marked `entity_type: simulation_pool`.

## Hardcoded Constants Without Source

```python
WOMEN_HORIZONTAL_PERCENT = 33.33   # Source: AP Counselling Notification — MUST be verified per year
LOCAL_AREA_PERCENT = 85            # Source: Presidential Order 371-D — MUST be verified per authority
OC_PERCENT = 50                    # Incorrect framing — Open Merit ≠ OC reserved bucket
AIQ_PERCENT = 15                   # Applies to Govt only — source needed per year
```

## Data Mutations That Must Fail Loudly

```python
unknown_category → silently maps to "OC"   # MUST raise DataValidationError
unknown_area     → silently maps to "AU"   # MUST raise DataValidationError
unknown_gender   → silently maps to "Male" # MUST raise DataValidationError
```

> These will be replaced in V2 with strict validation that blocks prediction on unknown values.
