"""Synthetic MSME profile data for the Financial Health Card POC.

Contains 5 diverse MSME profiles with realistic financial data spanning
GST returns, UPI transactions, bank account aggregator data, and EPFO records.
All data is generated programmatically with proper seasonal patterns and trends.
"""

import random
import math
from typing import Optional


# ---------------------------------------------------------------------------
# Helper utilities for data generation
# ---------------------------------------------------------------------------

def _month_label(months_ago: int, ref_year: int = 2025, ref_month: int = 3) -> str:
    """Return 'YYYY-MM' string for *months_ago* months before the reference date."""
    total = (ref_year * 12 + ref_month - 1) - months_ago
    y, m = divmod(total, 12)
    return f"{y:04d}-{m + 1:02d}"


def _quarter_label(quarters_ago: int, ref_quarter: str = "Q4-2024") -> str:
    """Return 'QN-YYYY' string for *quarters_ago* quarters before the reference."""
    q_num = int(ref_quarter[1])
    year = int(ref_quarter.split("-")[1])
    total_q = (year * 4 + q_num - 1) - quarters_ago
    y, q = divmod(total_q, 4)
    return f"Q{q + 1}-{y}"


def _seasonal_factor(month_str: str, sector: str) -> float:
    """Return a multiplicative seasonal factor based on sector and calendar month.

    Manufacturing: slight dip in monsoon (Jul-Aug), uptick in Q4.
    Retail/FMCG: big Diwali spike (Oct-Nov), mild summer dip.
    IT Services: relatively flat, mild Q1 (Jan-Mar) budget-flush.
    Food & Beverage: winter wedding season (Nov-Feb) boost, monsoon dip.
    Transport/Logistics: festive + year-end surge, monsoon slowdown.
    """
    m = int(month_str.split("-")[1])
    factors = {
        "Manufacturing":       {1: 1.0, 2: 0.97, 3: 1.02, 4: 1.0, 5: 0.98,
                                6: 0.95, 7: 0.90, 8: 0.92, 9: 1.0, 10: 1.08,
                                11: 1.10, 12: 1.05},
        "Retail/FMCG":         {1: 0.88, 2: 0.85, 3: 0.90, 4: 0.92, 5: 0.88,
                                6: 0.85, 7: 0.90, 8: 0.95, 9: 1.05, 10: 1.30,
                                11: 1.35, 12: 1.10},
        "IT Services":         {1: 1.05, 2: 1.08, 3: 1.10, 4: 1.02, 5: 1.0,
                                6: 0.98, 7: 0.97, 8: 0.98, 9: 1.0, 10: 1.02,
                                11: 1.0, 12: 0.95},
        "Food & Beverage":     {1: 1.10, 2: 1.05, 3: 0.95, 4: 0.90, 5: 0.88,
                                6: 0.85, 7: 0.82, 8: 0.85, 9: 0.95, 10: 1.05,
                                11: 1.15, 12: 1.20},
        "Transport/Logistics": {1: 0.95, 2: 0.92, 3: 1.0, 4: 1.02, 5: 0.98,
                                6: 0.88, 7: 0.85, 8: 0.88, 9: 1.05, 10: 1.15,
                                11: 1.18, 12: 1.10},
    }
    return factors.get(sector, {}).get(m, 1.0)


def _generate_gst_data(
    months: int,
    base_revenue: float,
    yoy_growth: float,
    sector: str,
    tax_rate: float = 0.18,
    itc_ratio: float = 0.55,
    late_filing_prob: float = 0.0,
    not_filed_prob: float = 0.0,
    noise: float = 0.05,
    seed: int = 42,
) -> list:
    """Generate monthly GST return data.

    Args:
        months: Number of months of data (newest first).
        base_revenue: Monthly base revenue at the oldest month.
        yoy_growth: Year-over-year growth rate (e.g. 0.15 for 15%).
        sector: Business sector for seasonal adjustments.
        tax_rate: GST rate applied to revenue.
        itc_ratio: Input Tax Credit as a fraction of tax paid.
        late_filing_prob: Probability a filing is late.
        not_filed_prob: Probability a filing is missing.
        noise: Random noise magnitude (fraction of base).
        seed: Random seed for reproducibility.
    """
    rng = random.Random(seed)
    monthly_growth = (1 + yoy_growth) ** (1 / 12) - 1
    returns = []

    for i in range(months):
        # i=0 is newest month, so the growth index is (months - 1 - i)
        growth_idx = months - 1 - i
        month_str = _month_label(i)
        grown_rev = base_revenue * ((1 + monthly_growth) ** growth_idx)
        seasonal = _seasonal_factor(month_str, sector)
        jitter = 1 + rng.uniform(-noise, noise)
        revenue = round(grown_rev * seasonal * jitter)

        tax_paid = round(revenue * tax_rate)
        itc = round(tax_paid * itc_ratio * (1 + rng.uniform(-0.05, 0.05)))

        # Filing status
        roll = rng.random()
        if roll < not_filed_prob:
            status = "not_filed"
            filing_date = None
        elif roll < not_filed_prob + late_filing_prob:
            status = "late"
            m_int = int(month_str.split("-")[1])
            y_int = int(month_str.split("-")[0])
            next_m = m_int + 1 if m_int < 12 else 1
            next_y = y_int if m_int < 12 else y_int + 1
            day = rng.randint(15, 28)
            filing_date = f"{next_y:04d}-{next_m:02d}-{day:02d}"
        else:
            status = "on_time"
            m_int = int(month_str.split("-")[1])
            y_int = int(month_str.split("-")[0])
            next_m = m_int + 1 if m_int < 12 else 1
            next_y = y_int if m_int < 12 else y_int + 1
            day = rng.randint(8, 11)
            filing_date = f"{next_y:04d}-{next_m:02d}-{day:02d}"

        returns.append({
            "month": month_str,
            "gstr1_revenue": revenue,
            "gstr3b_tax_paid": tax_paid,
            "itc_claimed": itc,
            "filing_date": filing_date,
            "filing_status": status,
        })

    return returns


def _generate_upi_data(
    months: int,
    base_inward: float,
    base_inward_count: int,
    base_outward: float,
    base_outward_count: int,
    base_counterparties: int,
    growth: float = 0.10,
    noise: float = 0.08,
    sector: str = "Manufacturing",
    seed: int = 100,
) -> list:
    """Generate monthly UPI transaction summaries."""
    rng = random.Random(seed)
    monthly_growth = (1 + growth) ** (1 / 12) - 1
    summaries = []

    for i in range(months):
        idx = months - 1 - i
        month_str = _month_label(i)
        seasonal = _seasonal_factor(month_str, sector)
        g = (1 + monthly_growth) ** idx
        jitter = 1 + rng.uniform(-noise, noise)

        inward_amt = round(base_inward * g * seasonal * jitter)
        inward_cnt = max(10, round(base_inward_count * g * seasonal * (1 + rng.uniform(-noise, noise))))
        outward_amt = round(base_outward * g * seasonal * (1 + rng.uniform(-noise, noise)))
        outward_cnt = max(5, round(base_outward_count * g * (1 + rng.uniform(-noise, noise))))
        counterparties = max(5, round(base_counterparties * g * (1 + rng.uniform(-0.1, 0.1))))
        avg_ticket = round(inward_amt / max(inward_cnt, 1))
        peak_hour = rng.choice([10, 11, 12, 13, 14, 15, 16])
        refund_cnt = rng.randint(0, max(1, inward_cnt // 50))

        summaries.append({
            "month": month_str,
            "inward_count": inward_cnt,
            "inward_amount": inward_amt,
            "outward_count": outward_cnt,
            "outward_amount": outward_amt,
            "unique_counterparties": counterparties,
            "avg_ticket_size": avg_ticket,
            "peak_hour": peak_hour,
            "refund_count": refund_cnt,
        })

    return summaries


def _generate_aa_data(
    months: int,
    base_opening: float,
    base_credits: float,
    base_debits: float,
    emi_outflow: float = 0,
    bounce_prob: float = 0.0,
    growth: float = 0.10,
    noise: float = 0.08,
    seed: int = 200,
) -> list:
    """Generate monthly bank Account Aggregator summaries."""
    rng = random.Random(seed)
    monthly_growth = (1 + growth) ** (1 / 12) - 1
    summaries = []
    prev_closing = base_opening

    for i in range(months):
        idx = months - 1 - i
        g = (1 + monthly_growth) ** idx
        jitter_c = 1 + rng.uniform(-noise, noise)
        jitter_d = 1 + rng.uniform(-noise, noise)

        opening = round(prev_closing)
        credits = round(base_credits * g * jitter_c)
        debits = round(base_debits * g * jitter_d)
        emi = round(emi_outflow * (1 + rng.uniform(-0.02, 0.02))) if emi_outflow else 0
        bounces = 1 if rng.random() < bounce_prob else 0
        if rng.random() < bounce_prob * 0.3:  # occasional double bounce
            bounces += 1

        closing = opening + credits - debits
        min_bal = round(min(opening, closing) * rng.uniform(0.35, 0.65))
        max_bal = round(max(opening, closing) * rng.uniform(1.1, 1.4))

        summaries.append({
            "month": _month_label(i),
            "opening_balance": opening,
            "closing_balance": closing,
            "total_credits": credits,
            "total_debits": debits,
            "emi_outflow": emi,
            "cheque_bounces": bounces,
            "min_balance": max(min_bal, 0),
            "max_balance": max_bal,
        })
        prev_closing = closing

    return summaries


def _generate_epfo_data(
    quarters: int,
    base_employees: int,
    base_contribution: float,
    growth_rate: float = 0.10,
    attrition_rate: float = 0.08,
    delayed_prob: float = 0.0,
    non_compliant_prob: float = 0.0,
    seed: int = 300,
) -> list:
    """Generate quarterly EPFO compliance summaries."""
    rng = random.Random(seed)
    quarterly_growth = (1 + growth_rate) ** (1 / 4) - 1
    summaries = []

    for i in range(quarters):
        idx = quarters - 1 - i
        g = (1 + quarterly_growth) ** idx
        emp_count = max(1, round(base_employees * g * (1 + rng.uniform(-0.03, 0.03))))
        contribution = round(base_contribution * g * (1 + rng.uniform(-0.04, 0.04)))
        employer_share = round(contribution / 2)
        employee_share = contribution - employer_share

        # New members and exits
        quarterly_attrition = attrition_rate / 4
        exits = max(0, round(emp_count * quarterly_attrition * (1 + rng.uniform(-0.3, 0.3))))
        new_members = exits + max(0, round(emp_count * quarterly_growth * (1 + rng.uniform(-0.5, 0.5))))

        roll = rng.random()
        if roll < non_compliant_prob:
            compliance = "non_compliant"
        elif roll < non_compliant_prob + delayed_prob:
            compliance = "delayed"
        else:
            compliance = "compliant"

        summaries.append({
            "quarter": _quarter_label(i),
            "employee_count": emp_count,
            "total_contribution": contribution,
            "employer_share": employer_share,
            "employee_share": employee_share,
            "new_members": new_members,
            "exits": exits,
            "compliance_status": compliance,
        })

    return summaries


# ---------------------------------------------------------------------------
# Profile definitions
# ---------------------------------------------------------------------------

def _build_sharma_steel() -> dict:
    """Profile 1: Sharma Steel Works — STRONG manufacturing profile."""
    return {
        "id": 1,
        "business_name": "Sharma Steel Works",
        "sector": "Manufacturing",
        "entity_type": "Partnership Firm",
        "gstin": "27AABCS1234F1Z5",
        "incorporation_year": 2015,
        "city": "Pune",
        "state": "Maharashtra",
        "annual_revenue_estimate": 24000000,
        "employee_count": 45,
        "credit_history": "Existing",
        "gst_data": {
            "monthly_returns": _generate_gst_data(
                months=24,
                base_revenue=1700000,
                yoy_growth=0.17,
                sector="Manufacturing",
                tax_rate=0.18,
                itc_ratio=0.55,
                late_filing_prob=0.0,
                not_filed_prob=0.0,
                noise=0.04,
                seed=101,
            ),
            "hsn_summary": [
                {"hsn": "7208", "description": "Flat-rolled steel products", "percentage": 65},
                {"hsn": "7210", "description": "Coated steel sheets", "percentage": 20},
                {"hsn": "7306", "description": "Steel tubes and pipes", "percentage": 10},
                {"hsn": "7318", "description": "Fasteners and bolts", "percentage": 5},
            ],
        },
        "upi_data": {
            "monthly_summary": _generate_upi_data(
                months=12,
                base_inward=1500000,
                base_inward_count=280,
                base_outward=850000,
                base_outward_count=130,
                base_counterparties=75,
                growth=0.15,
                sector="Manufacturing",
                seed=111,
            ),
        },
        "aa_data": {
            "bank_name": "State Bank of India",
            "account_type": "Current",
            "monthly_summary": _generate_aa_data(
                months=12,
                base_opening=450000,
                base_credits=1900000,
                base_debits=1800000,
                emi_outflow=85000,
                bounce_prob=0.0,
                growth=0.15,
                seed=121,
            ),
        },
        "epfo_data": {
            "establishment_id": "MHPUN0012345",
            "quarterly_summary": _generate_epfo_data(
                quarters=8,
                base_employees=38,
                base_contribution=220000,
                growth_rate=0.12,
                attrition_rate=0.06,
                delayed_prob=0.0,
                non_compliant_prob=0.0,
                seed=131,
            ),
        },
    }


def _build_quickmart_retail() -> dict:
    """Profile 2: QuickMart Retail — MODERATE retail profile with seasonal peaks."""
    return {
        "id": 2,
        "business_name": "QuickMart Retail",
        "sector": "Retail/FMCG",
        "entity_type": "Private Limited",
        "gstin": "07AABCQ5678R1Z2",
        "incorporation_year": 2018,
        "city": "Delhi",
        "state": "Delhi",
        "annual_revenue_estimate": 8500000,
        "employee_count": 12,
        "credit_history": "Existing",
        "gst_data": {
            "monthly_returns": _generate_gst_data(
                months=24,
                base_revenue=580000,
                yoy_growth=0.10,
                sector="Retail/FMCG",
                tax_rate=0.12,
                itc_ratio=0.45,
                late_filing_prob=0.10,
                not_filed_prob=0.0,
                noise=0.08,
                seed=201,
            ),
            "hsn_summary": [
                {"hsn": "3304", "description": "Beauty & personal care products", "percentage": 30},
                {"hsn": "2106", "description": "Food preparations & supplements", "percentage": 25},
                {"hsn": "3401", "description": "Soaps & cleaning products", "percentage": 20},
                {"hsn": "4819", "description": "Paper packaging materials", "percentage": 15},
                {"hsn": "8528", "description": "Consumer electronics accessories", "percentage": 10},
            ],
        },
        "upi_data": {
            "monthly_summary": _generate_upi_data(
                months=12,
                base_inward=550000,
                base_inward_count=420,
                base_outward=280000,
                base_outward_count=85,
                base_counterparties=180,
                growth=0.12,
                sector="Retail/FMCG",
                seed=211,
            ),
        },
        "aa_data": {
            "bank_name": "HDFC Bank",
            "account_type": "Current",
            "monthly_summary": _generate_aa_data(
                months=12,
                base_opening=180000,
                base_credits=720000,
                base_debits=700000,
                emi_outflow=35000,
                bounce_prob=0.05,
                growth=0.08,
                seed=221,
            ),
        },
        "epfo_data": {
            "establishment_id": "DLNEW0023456",
            "quarterly_summary": _generate_epfo_data(
                quarters=8,
                base_employees=10,
                base_contribution=55000,
                growth_rate=0.08,
                attrition_rate=0.15,
                delayed_prob=0.10,
                non_compliant_prob=0.0,
                seed=231,
            ),
        },
    }


def _build_cloudnine_it() -> dict:
    """Profile 3: CloudNine IT Solutions — HIGH DIGITAL IT services profile."""
    return {
        "id": 3,
        "business_name": "CloudNine IT Solutions",
        "sector": "IT Services",
        "entity_type": "Private Limited",
        "gstin": "29AABCC9012T1Z8",
        "incorporation_year": 2019,
        "city": "Bangalore",
        "state": "Karnataka",
        "annual_revenue_estimate": 18000000,
        "employee_count": 28,
        "credit_history": "Existing",
        "gst_data": {
            "monthly_returns": _generate_gst_data(
                months=24,
                base_revenue=1250000,
                yoy_growth=0.22,
                sector="IT Services",
                tax_rate=0.18,
                itc_ratio=0.30,
                late_filing_prob=0.0,
                not_filed_prob=0.0,
                noise=0.06,
                seed=301,
            ),
            "hsn_summary": [
                {"hsn": "998314", "description": "IT consulting & software dev", "percentage": 55},
                {"hsn": "998315", "description": "Hosting & infrastructure services", "percentage": 25},
                {"hsn": "998316", "description": "IT support & maintenance", "percentage": 15},
                {"hsn": "998313", "description": "Software licensing", "percentage": 5},
            ],
        },
        "upi_data": {
            "monthly_summary": _generate_upi_data(
                months=12,
                base_inward=1400000,
                base_inward_count=85,
                base_outward=900000,
                base_outward_count=120,
                base_counterparties=22,
                growth=0.20,
                sector="IT Services",
                seed=311,
            ),
        },
        "aa_data": {
            "bank_name": "ICICI Bank",
            "account_type": "Current",
            "monthly_summary": _generate_aa_data(
                months=12,
                base_opening=650000,
                base_credits=1500000,
                base_debits=1350000,
                emi_outflow=0,
                bounce_prob=0.0,
                growth=0.20,
                seed=321,
            ),
        },
        "epfo_data": {
            "establishment_id": "KABLR0034567",
            "quarterly_summary": _generate_epfo_data(
                quarters=8,
                base_employees=20,
                base_contribution=180000,
                growth_rate=0.20,
                attrition_rate=0.10,
                delayed_prob=0.0,
                non_compliant_prob=0.0,
                seed=331,
            ),
        },
    }


def _build_annapurna_foods() -> dict:
    """Profile 4: Annapurna Foods — NTC (New-to-Credit) small F&B business."""
    return {
        "id": 4,
        "business_name": "Annapurna Foods",
        "sector": "Food & Beverage",
        "entity_type": "Proprietorship",
        "gstin": "08AABCA3456P1Z1",
        "incorporation_year": 2023,
        "city": "Jaipur",
        "state": "Rajasthan",
        "annual_revenue_estimate": 4500000,
        "employee_count": 8,
        "credit_history": "New-to-Credit",
        "gst_data": {
            "monthly_returns": _generate_gst_data(
                months=12,
                base_revenue=300000,
                yoy_growth=0.25,
                sector="Food & Beverage",
                tax_rate=0.05,
                itc_ratio=0.40,
                late_filing_prob=0.20,
                not_filed_prob=0.05,
                noise=0.12,
                seed=401,
            ),
            "hsn_summary": [
                {"hsn": "2106", "description": "Ready-to-eat food preparations", "percentage": 40},
                {"hsn": "1905", "description": "Bakery & snack products", "percentage": 30},
                {"hsn": "0902", "description": "Tea & spice blends", "percentage": 20},
                {"hsn": "2202", "description": "Packaged beverages", "percentage": 10},
            ],
        },
        "upi_data": {
            "monthly_summary": _generate_upi_data(
                months=12,
                base_inward=280000,
                base_inward_count=350,
                base_outward=120000,
                base_outward_count=60,
                base_counterparties=140,
                growth=0.30,
                sector="Food & Beverage",
                seed=411,
            ),
        },
        "aa_data": {
            "bank_name": "Bank of Baroda",
            "account_type": "Current",
            "monthly_summary": _generate_aa_data(
                months=12,
                base_opening=80000,
                base_credits=350000,
                base_debits=340000,
                emi_outflow=0,
                bounce_prob=0.03,
                growth=0.25,
                seed=421,
            ),
        },
        "epfo_data": {
            "establishment_id": "RJJAI0045678",
            "quarterly_summary": _generate_epfo_data(
                quarters=8,
                base_employees=5,
                base_contribution=25000,
                growth_rate=0.30,
                attrition_rate=0.12,
                delayed_prob=0.15,
                non_compliant_prob=0.05,
                seed=431,
            ),
        },
    }


def _build_speedex_logistics() -> dict:
    """Profile 5: SpeedEx Logistics — MIXED profile with cash flow issues."""
    return {
        "id": 5,
        "business_name": "SpeedEx Logistics",
        "sector": "Transport/Logistics",
        "entity_type": "Private Limited",
        "gstin": "27AABCS7890L1Z3",
        "incorporation_year": 2016,
        "city": "Mumbai",
        "state": "Maharashtra",
        "annual_revenue_estimate": 32000000,
        "employee_count": 65,
        "credit_history": "Existing",
        "gst_data": {
            "monthly_returns": _generate_gst_data(
                months=24,
                base_revenue=2200000,
                yoy_growth=0.08,
                sector="Transport/Logistics",
                tax_rate=0.18,
                itc_ratio=0.50,
                late_filing_prob=0.15,
                not_filed_prob=0.04,
                noise=0.10,
                seed=501,
            ),
            "hsn_summary": [
                {"hsn": "996511", "description": "Road freight transport", "percentage": 50},
                {"hsn": "996512", "description": "Warehousing & storage", "percentage": 25},
                {"hsn": "996521", "description": "Last-mile delivery services", "percentage": 15},
                {"hsn": "996531", "description": "Customs & freight forwarding", "percentage": 10},
            ],
        },
        "upi_data": {
            "monthly_summary": _generate_upi_data(
                months=12,
                base_inward=2200000,
                base_inward_count=180,
                base_outward=1800000,
                base_outward_count=250,
                base_counterparties=45,
                growth=0.05,
                sector="Transport/Logistics",
                seed=511,
            ),
        },
        "aa_data": {
            "bank_name": "Axis Bank",
            "account_type": "Current",
            "monthly_summary": _generate_aa_data(
                months=12,
                base_opening=350000,
                base_credits=2800000,
                base_debits=2850000,
                emi_outflow=180000,
                bounce_prob=0.15,
                growth=0.05,
                seed=521,
            ),
        },
        "epfo_data": {
            "establishment_id": "MHMUM0056789",
            "quarterly_summary": _generate_epfo_data(
                quarters=8,
                base_employees=55,
                base_contribution=350000,
                growth_rate=0.05,
                attrition_rate=0.30,
                delayed_prob=0.20,
                non_compliant_prob=0.10,
                seed=531,
            ),
        },
    }


# ---------------------------------------------------------------------------
# Module-level profile list and accessor functions
# ---------------------------------------------------------------------------

MSME_PROFILES: list[dict] = [
    _build_sharma_steel(),
    _build_quickmart_retail(),
    _build_cloudnine_it(),
    _build_annapurna_foods(),
    _build_speedex_logistics(),
]


def get_profile(profile_id: int) -> Optional[dict]:
    """Retrieve a single MSME profile by its ID.

    Args:
        profile_id: Integer ID of the profile (1-based).

    Returns:
        The full profile dict if found, else ``None``.
    """
    for p in MSME_PROFILES:
        if p["id"] == profile_id:
            return p
    return None


def get_all_profiles_summary() -> list[dict]:
    """Return a lightweight summary list of all MSME profiles.

    Each summary contains only top-level identification and sizing fields,
    omitting detailed GST, UPI, AA, and EPFO data.
    """
    summary_fields = [
        "id", "business_name", "sector", "entity_type",
        "city", "state", "annual_revenue_estimate",
        "employee_count", "credit_history",
    ]
    return [{k: p[k] for k in summary_fields} for p in MSME_PROFILES]
