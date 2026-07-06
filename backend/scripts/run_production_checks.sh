#!/bin/bash
# =============================================================================
# run_production_checks.sh
# Pre-production gate — runs all checks that must pass before a production deploy.
#
# Usage:
#   bash scripts/run_production_checks.sh
#
# Exit codes:
#   0  All checks passed
#   1  One or more checks failed
# =============================================================================

set -euo pipefail

PASS=0
FAIL=0
FAILED_CHECKS=()

# Colours
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No colour

header() {
    echo ""
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
}

run_check() {
    local name="$1"
    shift
    echo -e "\n${YELLOW}▶ $name${NC}"
    if "$@"; then
        echo -e "${GREEN}✅ PASSED: $name${NC}"
        ((PASS++))
    else
        echo -e "${RED}❌ FAILED: $name${NC}"
        ((FAIL++))
        FAILED_CHECKS+=("$name")
    fi
}

# =============================================================================
# 1. Architecture Validation
# =============================================================================
header "1. Architecture Validation"

run_check "Layer dependency check" \
    python scripts/validate_architecture.py

run_check "Performance budget consistency" \
    python scripts/check_performance_budget.py

# =============================================================================
# 2. Code Quality
# =============================================================================
header "2. Code Quality"

run_check "Ruff linting" \
    ruff check app/ tests/

run_check "Black formatting check" \
    black --check app/ tests/

run_check "MyPy type checking" \
    mypy app/

# =============================================================================
# 3. Security Scanning
# =============================================================================
header "3. Security Scanning"

run_check "Safety — dependency vulnerabilities" \
    safety check

run_check "Bandit — Python security issues" \
    bandit -r app/ -f text -ll  # -ll = only HIGH and CRITICAL

# =============================================================================
# 4. Tests
# =============================================================================
header "4. Tests"

run_check "Unit tests with coverage (≥80%)" \
    pytest tests/unit/ --cov=app --cov-fail-under=80 -q --tb=short

run_check "Performance tests — budget enforcement" \
    pytest tests/performance/ -q --tb=short

# Integration tests require DB + Redis — skip if not available
if [ "${SKIP_INTEGRATION_TESTS:-false}" = "false" ]; then
    run_check "Integration tests" \
        pytest tests/integration/ -q --tb=short
else
    echo -e "${YELLOW}⚠ Integration tests skipped (SKIP_INTEGRATION_TESTS=true)${NC}"
fi

# =============================================================================
# 5. No Secrets in Code
# =============================================================================
header "5. Secrets Check"

run_check "No hardcoded API keys or passwords" bash -c "
    ! grep -rn --include='*.py' \
        -e 'api_key\s*=\s*[\"'"'"'][A-Za-z0-9_\-]\{20,\}' \
        -e 'password\s*=\s*[\"'"'"'][^\"'"'"']\{8,\}' \
        app/ 2>/dev/null | grep -v '\.example\|test\|mock\|placeholder\|your_'
"

run_check "No .env file committed" bash -c "
    ! git ls-files --error-unmatch .env 2>/dev/null
"

# =============================================================================
# Summary
# =============================================================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}  SUMMARY${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "  ${GREEN}Passed: $PASS${NC}"
echo -e "  ${RED}Failed: $FAIL${NC}"

if [ $FAIL -gt 0 ]; then
    echo ""
    echo -e "${RED}  Failed checks:${NC}"
    for check in "${FAILED_CHECKS[@]}"; do
        echo -e "${RED}    ✗ $check${NC}"
    done
    echo ""
    echo -e "${RED}❌ Production checks FAILED. Fix all issues before deploying.${NC}"
    exit 1
else
    echo ""
    echo -e "${GREEN}✅ All production checks PASSED. Safe to deploy.${NC}"
    exit 0
fi
