"""
Model Repository — Centralised scoring configuration.

This module serves as the 'Model Repository' shown in the architecture diagram.
All scoring thresholds, engine weights, grade boundaries, and credit multipliers
are defined here. In production, these would be loaded from a versioned model
registry (e.g., MLflow, SageMaker Model Registry).
"""

MODEL_VERSION = "v1.2.0"

# ── Engine Weights ─────────────────────────────────────────────
# The three engines combine into the composite score using these weights.
ENGINE_WEIGHTS = {
    "triangulation": 0.30,
    "cash_flow": 0.40,
    "fraud_risk": 0.30,
}

# ── Triangulation Engine Config ────────────────────────────────
TRIANGULATION_CONFIG = {
    "variance_threshold_pct": 20,      # Flag if GST vs Bank vs UPI variance > 20%
    "gst_filing_weight": 0.40,         # Weight for GST filing quality
    "cross_check_weight": 0.60,        # Weight for revenue cross-verification
}

# ── Cash Flow Engine Config ────────────────────────────────────
CASH_FLOW_CONFIG = {
    "min_healthy_amb": 100000,          # ₹1 Lakh minimum healthy AMB
    "max_acceptable_bounces": 2,        # More than 2 bounces = high risk
    "dr_cr_skew_limit": 0.85,           # Debit > 85% of credit = flag
    "balance_volatility_threshold": 0.40,  # CV > 0.40 = unstable
}

# ── Fraud & Risk Engine Config ─────────────────────────────────
FRAUD_RISK_CONFIG = {
    "cmr_high_risk_threshold": 7,       # CMR 7-10 = high risk
    "cmr_safe_threshold": 3,            # CMR 1-3 = low risk
    "cmr_ntc_value": -1,                # NTC marker
    "epfo_min_compliance_pct": 75,       # Below 75% = compliance risk
    "cash_withdrawal_alert_pct": 40,     # >40% cash withdrawals = suspicious
}

# ── Grade Thresholds ───────────────────────────────────────────
# Composite score → letter grade mapping
GRADE_THRESHOLDS = [
    (85, "A+"),
    (75, "A"),
    (65, "B+"),
    (55, "B"),
    (45, "C"),
    (0,  "D"),
]

# ── CMR Equivalent Mapping ─────────────────────────────────────
# Maps composite score ranges to CMR-equivalent grades (1-10 scale, lower=better)
CMR_EQUIVALENT_MAP = [
    (90, 1),
    (80, 2),
    (70, 3),
    (60, 4),
    (50, 5),
    (40, 6),
    (30, 7),
    (20, 8),
    (10, 9),
    (0,  10),
]

# ── Credit Multipliers ─────────────────────────────────────────
# Grade → (min_revenue_multiplier, max_revenue_multiplier)
CREDIT_MULTIPLIERS = {
    "A+": {"min": 0.25, "max": 0.40, "confidence": "high",   "tenure_months": 36, "interest": "competitive"},
    "A":  {"min": 0.18, "max": 0.30, "confidence": "high",   "tenure_months": 24, "interest": "competitive"},
    "B+": {"min": 0.12, "max": 0.20, "confidence": "medium", "tenure_months": 18, "interest": "standard"},
    "B":  {"min": 0.08, "max": 0.15, "confidence": "medium", "tenure_months": 12, "interest": "standard"},
    "C":  {"min": 0.04, "max": 0.08, "confidence": "low",    "tenure_months": 12, "interest": "elevated"},
    "D":  {"min": 0.00, "max": 0.00, "confidence": "none",   "tenure_months": 0,  "interest": "declined"},
}

# ── Decision Thresholds ────────────────────────────────────────
DECISION_THRESHOLDS = {
    "auto_approve_min_score": 65,       # Score >= 65 → APPROVED
    "manual_review_min_score": 45,      # 45-64 → MANUAL_REVIEW
    # Below 45 → REJECTED
}


def get_grade(composite_score: float) -> str:
    """Map composite score to letter grade."""
    for threshold, grade in GRADE_THRESHOLDS:
        if composite_score >= threshold:
            return grade
    return "D"


def get_cmr_equivalent(composite_score: float) -> int:
    """Map composite score to CMR-equivalent rank (1=best, 10=worst)."""
    for threshold, cmr in CMR_EQUIVALENT_MAP:
        if composite_score >= threshold:
            return cmr
    return 10


def get_decision(composite_score: float) -> str:
    """Determine automated decision based on score."""
    if composite_score >= DECISION_THRESHOLDS["auto_approve_min_score"]:
        return "APPROVED"
    elif composite_score >= DECISION_THRESHOLDS["manual_review_min_score"]:
        return "MANUAL_REVIEW"
    return "REJECTED"


def get_credit_recommendation(grade: str, annual_revenue: float) -> dict:
    """Generate credit limit recommendation based on grade and revenue."""
    config = CREDIT_MULTIPLIERS.get(grade, CREDIT_MULTIPLIERS["D"])
    return {
        "min_limit": round(annual_revenue * config["min"]),
        "max_limit": round(annual_revenue * config["max"]),
        "confidence": config["confidence"],
        "tenure_months": config["tenure_months"],
        "interest_indicator": config["interest"],
    }
