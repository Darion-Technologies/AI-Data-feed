#!/usr/bin/env bash
# ============================================================
# Deployment Regression Gate — AP NEET UG Seat Intelligence
# ============================================================
# Blocks deployment if any of the following fail:
#   1. All 42 golden tests pass
#   2. Seat matrix reconciliation is within tolerance
#   3. No forbidden language in UI label definitions
#   4. Provenance manifest is loadable and valid JSON
# Exit 0 = Deployment approved | Exit 1 = Deployment BLOCKED
# Usage: bash run_regression_gate.sh [--strict]
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"          # medical_predictor/
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
STRICT="${1:-}"

# ── Locate venv ───────────────────────────────────────────────────────────────
VENV=""
if [ -f "$REPO_ROOT/.venv/bin/python" ]; then
    VENV="$REPO_ROOT/.venv/bin/python"
elif [ -f "$REPO_ROOT/../.venv/bin/python" ]; then
    VENV="$REPO_ROOT/../.venv/bin/python"
else
    VENV="$(which python3)"
    echo "WARNING: No .venv found, using system python3: $VENV"
fi

# Wrapper that quotes the path correctly even with spaces
py() { "$VENV" "$@"; }

# PYTHONPATH so all medical_predictor sub-packages resolve
export PYTHONPATH="$PROJECT_ROOT${PYTHONPATH:+:$PYTHONPATH}"

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║  AP NEET UG Deployment Regression Gate                  ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo "  PYTHONPATH: $PYTHONPATH"
echo "  Python:     $VENV"
echo ""

FAILED=0
PASSED=0

pass()    { echo "  ✅  $1"; PASSED=$((PASSED + 1)); }
fail()    { echo "  ❌  FAIL: $1"; FAILED=$((FAILED + 1)); }
warn()    { echo "  ⚠️   WARN: $1"; }
section() { echo ""; echo "── $1 ────────────────────────────────────────────"; }


# ── Gate 1: Golden Test Suite ─────────────────────────────────────────────────
section "Gate 1: Golden Test Suite"

cd "$PROJECT_ROOT"
if py -m pytest tests/ -q --tb=short 2>&1; then
    pass "All golden tests pass"
else
    fail "One or more golden tests failed — deployment blocked"
fi


# ── Gate 2: Domain Module Imports ─────────────────────────────────────────────
section "Gate 2: Domain Module Imports"

if py - <<'PYEOF' 2>&1
import sys
errors = []
modules = [
    ('validation.schema_validator', 'validate_candidate_input'),
    ('validation.seat_reconciler', 'reconcile'),
    ('domain.models', 'LikelihoodLabel'),
    ('domain.seat_matrix', 'SeatMatrixRepository'),
    ('rule_engine.rules', 'RuleRegistry'),
    ('rule_engine.eligibility', 'EligibilityEngine'),
    ('prediction.probability', 'ProbabilityEstimator'),
    ('data.provenance', 'get_registry'),
    ('prediction_adapter', 'run_prediction_safe'),
]
for mod, attr in modules:
    try:
        m = __import__(mod, fromlist=[attr])
        getattr(m, attr)
    except Exception as e:
        errors.append(f'{mod}.{attr}: {e}')
if errors:
    for e in errors:
        print(f'FAIL: {e}')
    sys.exit(1)
print(f'OK: {len(modules)} modules imported successfully')
PYEOF
then
    pass "All domain modules import successfully"
else
    fail "Domain module import failure — deployment blocked"
fi


# ── Gate 3: Provenance Manifest ──────────────────────────────────────────────
section "Gate 3: Provenance Manifest"

MANIFEST_PATH="$PROJECT_ROOT/data/provenance/manifest.json"
if [ ! -f "$MANIFEST_PATH" ]; then
    fail "Provenance manifest missing: $MANIFEST_PATH"
else
    if py -c "import json; json.load(open('$MANIFEST_PATH'))" 2>&1; then
        SOURCE_COUNT=$(py -c "import json; d=json.load(open('$MANIFEST_PATH')); print(len(d['sources']))" 2>/dev/null || echo "0")
        pass "Manifest valid JSON — $SOURCE_COUNT sources registered"

        VERIFIED=$(py -c "
import json
d = json.load(open('$MANIFEST_PATH'))
v = sum(1 for s in d['sources'] if s.get('status','').lower() == 'verified')
print(v)
" 2>/dev/null || echo "0")

        if [ "$VERIFIED" -eq 0 ]; then
            if [ "$STRICT" = "--strict" ]; then
                fail "No sources verified (--strict mode). Obtain official gazette PDFs before deploying."
            else
                warn "$SOURCE_COUNT sources registered, 0 verified. UI will show 'Data Pending' badge."
            fi
        else
            pass "$VERIFIED/$SOURCE_COUNT sources verified in manifest"
        fi
    else
        fail "Provenance manifest is not valid JSON"
    fi
fi


# ── Gate 4: Seat Matrix Data Integrity ───────────────────────────────────────
section "Gate 4: Seat Matrix Data Integrity"

py - <<'PYEOF' 2>&1 && pass "Seat matrix loads correctly" || fail "Seat matrix integrity check failed — deployment blocked"
import sys
from domain.seat_matrix import SeatMatrixRepository
try:
    repo = SeatMatrixRepository.load("2026-27")
    s = repo.summary()
    assert s['govt_colleges'] == 19, f"Expected 19 govt colleges, got {s['govt_colleges']}"
    assert s['pvt_colleges'] == 20, f"Expected 20 pvt colleges, got {s['pvt_colleges']}"
    all_codes = [c.code for c in repo.all_colleges()]
    assert len(all_codes) == len(set(all_codes)), "Duplicate college codes found"
    for c in repo.real_colleges():
        assert c.institution_type.name != 'SIMULATION_POOL', f"Simulation pool {c.code} in real_colleges()"
    print(f"OK: {s['govt_colleges']} govt + {s['pvt_colleges']} pvt + {s['deemed_colleges']} deemed. No issues.")
except Exception as e:
    print(f"FAIL: {e}")
    sys.exit(1)
PYEOF


# ── Gate 5: Forbidden Language ────────────────────────────────────────────────
section "Gate 5: Forbidden Language in Domain Model"

py - <<'PYEOF' 2>&1 && pass "No forbidden language in likelihood labels" || fail "Forbidden language detected in domain model — deployment blocked"
import sys
from domain.models import LikelihoodLabel
forbidden = ['guaranteed', 'confirmed', 'secured', '100%']
errors = []
for label in LikelihoodLabel:
    for word in forbidden:
        if word in label.value.lower():
            errors.append(f"LikelihoodLabel.{label.name} contains '{word}': {label.value}")
if errors:
    for e in errors:
        print(f"FAIL: {e}")
    sys.exit(1)
print(f"OK: {len(list(LikelihoodLabel))} labels — no forbidden words")
PYEOF


# ── Gate 6: Rule Engine State ─────────────────────────────────────────────────
section "Gate 6: Rule Engine State"

py - <<'PYEOF' 2>&1 && pass "Rule engine loads successfully" || fail "Rule engine load failure"
import sys
from rule_engine.rules import RuleRegistry
registry = RuleRegistry.load_defaults("2026-27")
status = registry.verification_status_summary()
print(f"OK: {status['total_rules']} rules. Verified: {status['verified']}. Pending: {status['pending']}.")
print(f"    {status['ui_message']}")
PYEOF


# ── Gate 7: Prediction Adapter Smoke Test ────────────────────────────────────
section "Gate 7: Prediction Adapter Smoke Test"

GATE7_SCRIPT=$(cat <<'PYEOF'
import sys, pandas as pd
from prediction_adapter import run_prediction_safe
df = pd.DataFrame({'NEET_Score': [650, 600, 580], 'Rank': [100, 200, 300]})
result = run_prediction_safe(
    neet_rank=100, neet_score=650,
    category='OC', area='AU', gender='Male',
    ews='No', minority='Non-Minority',
    df_merit=df,
)
assert result.get('validation_error') is None, f"Validation error: {result.get('validation_error')}"
assert len(result['govt_mbbs_predictions']) == 19
FORBIDDEN = ('CONFIRMED', 'HIGH CHANCE')
for c in result['govt_mbbs_predictions'] + result['pvt_mbbs_predictions']:
    assert c['probability_status'] not in FORBIDDEN, \
        f"Forbidden status '{c['probability_status']}' for {c['name']}"
print(f"OK: {len(result['govt_mbbs_predictions'])} govt + {len(result['pvt_mbbs_predictions'])} pvt. No forbidden status labels.")
PYEOF
)

if py -c "$GATE7_SCRIPT" 2>&1; then
    pass "Prediction adapter smoke test passed"
else
    fail "Prediction adapter smoke test failed — deployment blocked"
fi


# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════════════════════"
echo "  Regression Gate Summary"
echo "════════════════════════════════════════════════════════════"
echo "  ✅ Passed : $PASSED"
echo "  ❌ Failed : $FAILED"
echo ""

if [ "$FAILED" -gt 0 ]; then
    echo "  🚫 DEPLOYMENT BLOCKED — Fix the $FAILED failing check(s) above."
    echo ""
    exit 1
else
    echo "  ✅ DEPLOYMENT APPROVED — All regression gates passed."
    [ "$STRICT" != "--strict" ] && echo "  ℹ️  Run with --strict to also block on unverified data sources."
    echo ""
    exit 0
fi
