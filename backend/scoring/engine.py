"""Six-pillar MSME Financial Health Scoring Engine.

Scores MSME profiles across six pillars — revenue stability, cash flow health,
tax compliance, digital footprint, workforce stability, and growth trajectory —
then produces a weighted composite score, letter grade, and credit recommendation.
"""

import math
from typing import Any


class ScoringEngine:
    """Evaluate MSME profiles and produce financial health scores.

    The engine analyses data from four sources (GST, UPI, Account Aggregator,
    EPFO) and produces scores on a 0-100 scale for each of six pillars. A
    weighted composite score determines the overall grade and credit
    recommendation.
    """

    PILLAR_WEIGHTS: dict[str, float] = {
        "revenue_stability": 0.20,
        "cash_flow_health": 0.25,
        "tax_compliance": 0.15,
        "digital_footprint": 0.15,
        "workforce_stability": 0.10,
        "growth_trajectory": 0.15,
    }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def score_profile(self, profile: dict) -> dict:
        """Score an MSME profile across all six pillars.

        Args:
            profile: Full MSME profile dict (see ``data.profiles``).

        Returns:
            A dict containing:
            - ``pillar_scores``: Mapping of pillar name → 0-100 score.
            - ``composite_score``: Weighted aggregate (0-100).
            - ``grade``: Letter grade (A+ through D).
            - ``credit_recommendation``: Dict with limit, confidence, tenure.
        """
        gst = profile.get("gst_data", {})
        upi = profile.get("upi_data", {})
        aa = profile.get("aa_data", {})
        epfo = profile.get("epfo_data", {})

        pillar_scores = {
            "revenue_stability": self._score_revenue_stability(gst),
            "cash_flow_health": self._score_cash_flow_health(aa),
            "tax_compliance": self._score_tax_compliance(gst),
            "digital_footprint": self._score_digital_footprint(upi),
            "workforce_stability": self._score_workforce_stability(epfo),
            "growth_trajectory": self._score_growth_trajectory(gst, upi, epfo),
        }

        composite = sum(
            pillar_scores[p] * w for p, w in self.PILLAR_WEIGHTS.items()
        )
        composite = round(composite, 1)

        grade = self._calculate_grade(composite)
        annual_rev = profile.get("annual_revenue_estimate", 0)
        credit_rec = self._credit_recommendation(composite, annual_rev)

        return {
            "pillar_scores": {k: round(v, 1) for k, v in pillar_scores.items()},
            "composite_score": composite,
            "grade": grade,
            "credit_recommendation": credit_rec,
        }

    # ------------------------------------------------------------------
    # Pillar 1: Revenue Stability (0-100)
    # ------------------------------------------------------------------

    def _score_revenue_stability(self, gst_data: dict) -> float:
        """Evaluate consistency and reliability of revenue streams.

        Methodology:
        - Coefficient of Variation (CV) of monthly revenue penalises volatility.
        - Month-over-month drop severity is penalised separately.
        - Bonus for having ≥18 months of continuous data.
        """
        returns = gst_data.get("monthly_returns", [])
        if not returns:
            return 30.0  # No data → low default

        revenues = [r["gstr1_revenue"] for r in returns]
        n = len(revenues)

        # CV-based score component (lower CV = better)
        mean_rev = sum(revenues) / n
        if mean_rev == 0:
            return 20.0
        variance = sum((r - mean_rev) ** 2 for r in revenues) / n
        std_dev = math.sqrt(variance)
        cv = std_dev / mean_rev

        # CV < 0.10 → perfect (40 pts), CV > 0.50 → 0 pts
        cv_score = max(0, min(40, 40 * (1 - (cv - 0.10) / 0.40)))

        # Month-over-month drop penalty (revenues are newest-first)
        # Reverse to chronological for natural reading
        rev_chrono = list(reversed(revenues))
        drops = []
        for i in range(1, len(rev_chrono)):
            if rev_chrono[i - 1] > 0:
                change = (rev_chrono[i] - rev_chrono[i - 1]) / rev_chrono[i - 1]
                if change < -0.15:  # >15% drop
                    drops.append(abs(change))

        # Max 30 pts; lose 10 pts per significant drop (capped)
        drop_penalty = min(30, len(drops) * 10)
        drop_score = 30 - drop_penalty

        # Data depth bonus: 30 pts for 24 months, prorated
        depth_score = min(30, (n / 24) * 30)

        return max(0, min(100, cv_score + drop_score + depth_score))

    # ------------------------------------------------------------------
    # Pillar 2: Cash Flow Health (0-100)
    # ------------------------------------------------------------------

    def _score_cash_flow_health(self, aa_data: dict) -> float:
        """Evaluate cash flow patterns from bank Account Aggregator data.

        Methodology:
        - Credit-to-debit ratio (healthy > 1.0).
        - Balance volatility (std dev of closing balances / mean).
        - Cheque bounce rate penalty.
        - Minimum balance maintenance quality.
        """
        summaries = aa_data.get("monthly_summary", [])
        if not summaries:
            return 30.0

        n = len(summaries)
        total_credits = sum(s["total_credits"] for s in summaries)
        total_debits = sum(s["total_debits"] for s in summaries)
        total_bounces = sum(s["cheque_bounces"] for s in summaries)

        # --- Inflow / Outflow ratio (25 pts) ---
        if total_debits == 0:
            ratio_score = 25.0
        else:
            ratio = total_credits / total_debits
            # ratio >= 1.15 → 25 pts, ratio <= 0.85 → 0 pts
            ratio_score = max(0, min(25, 25 * (ratio - 0.85) / 0.30))

        # --- Balance volatility (25 pts) ---
        closings = [s["closing_balance"] for s in summaries]
        mean_bal = sum(closings) / n
        if mean_bal > 0:
            bal_var = sum((c - mean_bal) ** 2 for c in closings) / n
            bal_cv = math.sqrt(bal_var) / mean_bal
            # CV < 0.15 → 25 pts, CV > 0.60 → 0 pts
            vol_score = max(0, min(25, 25 * (1 - (bal_cv - 0.15) / 0.45)))
        else:
            vol_score = 5.0

        # --- Bounce rate penalty (25 pts) ---
        # Count cheque transactions heuristically from debit volume
        total_txns = n * 10  # rough estimate
        bounce_rate = total_bounces / max(total_txns, 1)
        # 0% → 25 pts, >= 5% → 0 pts
        bounce_score = max(0, min(25, 25 * (1 - bounce_rate / 0.05)))

        # --- Minimum balance quality (25 pts) ---
        min_bals = [s["min_balance"] for s in summaries]
        mean_min = sum(min_bals) / n
        if mean_bal > 0:
            min_ratio = mean_min / mean_bal
            # ratio >= 0.30 → 25 pts, ratio <= 0.05 → 0 pts
            min_bal_score = max(0, min(25, 25 * (min_ratio - 0.05) / 0.25))
        else:
            min_bal_score = 5.0

        return max(0, min(100, ratio_score + vol_score + bounce_score + min_bal_score))

    # ------------------------------------------------------------------
    # Pillar 3: Tax Compliance (0-100)
    # ------------------------------------------------------------------

    def _score_tax_compliance(self, gst_data: dict) -> float:
        """Evaluate GST filing discipline and consistency.

        Methodology:
        - On-time filing percentage (50 pts).
        - ITC utilisation ratio sanity check (25 pts).
        - Revenue consistency between GSTR-1 and GSTR-3B (25 pts).
        """
        returns = gst_data.get("monthly_returns", [])
        if not returns:
            return 30.0

        n = len(returns)

        # --- Filing timeliness (50 pts) ---
        on_time = sum(1 for r in returns if r["filing_status"] == "on_time")
        filed = sum(1 for r in returns if r["filing_status"] != "not_filed")
        not_filed = n - filed

        if n > 0:
            on_time_pct = on_time / n
        else:
            on_time_pct = 0

        filing_score = on_time_pct * 45  # up to 45 pts
        # Extra penalty for not-filed months
        filing_score -= not_filed * 5
        filing_score = max(0, min(50, filing_score))

        # --- ITC utilisation ratio (25 pts) ---
        total_tax = sum(r["gstr3b_tax_paid"] for r in returns)
        total_itc = sum(r["itc_claimed"] for r in returns)
        if total_tax > 0:
            itc_ratio = total_itc / total_tax
            # Healthy ITC ratio is 0.30-0.70; penalise extremes
            if 0.30 <= itc_ratio <= 0.70:
                itc_score = 25.0
            elif itc_ratio < 0.30:
                itc_score = max(10, 25 * (itc_ratio / 0.30))
            else:  # > 0.70 — potentially aggressive claiming
                itc_score = max(5, 25 * (1 - (itc_ratio - 0.70) / 0.30))
        else:
            itc_score = 10.0

        # --- Revenue consistency GSTR-1 vs 3B (25 pts) ---
        # For this synthetic data, GSTR-1 revenue * tax_rate ≈ GSTR-3B tax
        # We check if the implied rate is consistent
        implied_rates = []
        for r in returns:
            if r["gstr1_revenue"] > 0:
                implied_rates.append(r["gstr3b_tax_paid"] / r["gstr1_revenue"])

        if implied_rates:
            mean_rate = sum(implied_rates) / len(implied_rates)
            deviations = [abs(ir - mean_rate) / mean_rate for ir in implied_rates if mean_rate > 0]
            avg_dev = sum(deviations) / len(deviations) if deviations else 0
            # avg_dev < 0.02 → 25 pts, > 0.15 → 0 pts
            consistency_score = max(0, min(25, 25 * (1 - avg_dev / 0.15)))
        else:
            consistency_score = 10.0

        return max(0, min(100, filing_score + itc_score + consistency_score))

    # ------------------------------------------------------------------
    # Pillar 4: Digital Footprint (0-100)
    # ------------------------------------------------------------------

    def _score_digital_footprint(self, upi_data: dict) -> float:
        """Evaluate digital payment adoption and transaction maturity.

        Methodology:
        - Transaction volume level (30 pts).
        - Volume growth trend (30 pts).
        - Counterparty diversity (25 pts).
        - Refund rate quality (15 pts).
        """
        summaries = upi_data.get("monthly_summary", [])
        if not summaries:
            return 20.0

        n = len(summaries)

        # --- Volume level (30 pts) ---
        avg_count = sum(s["inward_count"] for s in summaries) / n
        # >500 txns/mo → 30 pts, <50 → 5 pts
        if avg_count >= 500:
            vol_score = 30.0
        elif avg_count >= 50:
            vol_score = 5 + 25 * (avg_count - 50) / 450
        else:
            vol_score = max(2, avg_count / 50 * 5)

        # --- Volume growth (30 pts) ---
        # Compare newest 3 months average vs oldest 3 months
        if n >= 6:
            newest_avg = sum(s["inward_count"] for s in summaries[:3]) / 3
            oldest_avg = sum(s["inward_count"] for s in summaries[-3:]) / 3
            if oldest_avg > 0:
                growth = (newest_avg - oldest_avg) / oldest_avg
                # >30% growth → 30 pts, negative → 5 pts
                growth_score = max(5, min(30, 5 + 25 * (growth / 0.30)))
            else:
                growth_score = 15.0
        else:
            growth_score = 15.0

        # --- Counterparty diversity (25 pts) ---
        avg_counterparties = sum(s["unique_counterparties"] for s in summaries) / n
        # >100 → 25 pts, <10 → 5 pts
        if avg_counterparties >= 100:
            diversity_score = 25.0
        elif avg_counterparties >= 10:
            diversity_score = 5 + 20 * (avg_counterparties - 10) / 90
        else:
            diversity_score = max(2, avg_counterparties / 10 * 5)

        # --- Refund rate (15 pts) ---
        total_inward = sum(s["inward_count"] for s in summaries)
        total_refunds = sum(s["refund_count"] for s in summaries)
        if total_inward > 0:
            refund_rate = total_refunds / total_inward
            # <1% → 15 pts, >5% → 0 pts
            refund_score = max(0, min(15, 15 * (1 - refund_rate / 0.05)))
        else:
            refund_score = 10.0

        return max(0, min(100, vol_score + growth_score + diversity_score + refund_score))

    # ------------------------------------------------------------------
    # Pillar 5: Workforce Stability (0-100)
    # ------------------------------------------------------------------

    def _score_workforce_stability(self, epfo_data: dict) -> float:
        """Evaluate employee retention, growth, and EPFO compliance.

        Methodology:
        - Headcount trend (35 pts): growing workforce is positive.
        - Attrition rate (30 pts): low turnover is positive.
        - EPFO compliance regularity (35 pts): on-time deposits.
        """
        summaries = epfo_data.get("quarterly_summary", [])
        if not summaries:
            return 30.0

        n = len(summaries)

        # --- Headcount trend (35 pts) ---
        counts = [s["employee_count"] for s in summaries]
        if n >= 4:
            newest_avg = sum(counts[:2]) / 2
            oldest_avg = sum(counts[-2:]) / 2
            if oldest_avg > 0:
                hc_growth = (newest_avg - oldest_avg) / oldest_avg
                # >15% growth → 35 pts, shrinkage → 10 pts min
                hc_score = max(10, min(35, 10 + 25 * (hc_growth / 0.15)))
            else:
                hc_score = 20.0
        else:
            hc_score = 20.0

        # --- Attrition rate (30 pts) ---
        total_exits = sum(s["exits"] for s in summaries)
        avg_hc = sum(counts) / n
        if avg_hc > 0:
            annual_attrition = (total_exits / (n / 4)) / avg_hc  # annualised
            # <10% → 30 pts, >30% → 5 pts
            if annual_attrition <= 0.10:
                attrition_score = 30.0
            elif annual_attrition >= 0.30:
                attrition_score = 5.0
            else:
                attrition_score = 30 - 25 * (annual_attrition - 0.10) / 0.20
        else:
            attrition_score = 15.0

        # --- EPFO compliance (35 pts) ---
        compliant = sum(1 for s in summaries if s["compliance_status"] == "compliant")
        delayed = sum(1 for s in summaries if s["compliance_status"] == "delayed")
        non_comp = sum(1 for s in summaries if s["compliance_status"] == "non_compliant")

        compliance_score = 35 * (compliant / n) + 15 * (delayed / n)
        compliance_score -= non_comp * 5  # additional penalty
        compliance_score = max(0, min(35, compliance_score))

        return max(0, min(100, hc_score + attrition_score + compliance_score))

    # ------------------------------------------------------------------
    # Pillar 6: Growth Trajectory (0-100)
    # ------------------------------------------------------------------

    def _score_growth_trajectory(self, gst_data: dict, upi_data: dict, epfo_data: dict) -> float:
        """Evaluate business growth signals across multiple data sources.

        Methodology:
        - Revenue CAGR from GST data (40 pts).
        - Customer base expansion via UPI counterparties (30 pts).
        - Workforce growth alignment with revenue (30 pts).
        """
        cagr = 0.0  # default for alignment calculation

        # --- Revenue CAGR (40 pts) ---
        returns = gst_data.get("monthly_returns", [])
        oldest_6 = 0
        if len(returns) >= 12:
            newest_6 = sum(r["gstr1_revenue"] for r in returns[:6])
            oldest_6 = sum(r["gstr1_revenue"] for r in returns[-6:])
            if oldest_6 > 0:
                periods = len(returns) / 12
                cagr = (newest_6 / oldest_6) ** (1 / max(periods, 0.5)) - 1
                # CAGR >= 20% → 40 pts, CAGR <= -5% → 5 pts
                if cagr >= 0.20:
                    rev_score = 40.0
                elif cagr <= -0.05:
                    rev_score = 5.0
                else:
                    rev_score = 5 + 35 * (cagr + 0.05) / 0.25
            else:
                rev_score = 15.0
        else:
            # Limited data — use simpler comparison
            if len(returns) >= 6:
                first_half = sum(r["gstr1_revenue"] for r in returns[len(returns) // 2:])
                second_half = sum(r["gstr1_revenue"] for r in returns[:len(returns) // 2])
                if first_half > 0:
                    growth = (second_half - first_half) / first_half
                    cagr = growth  # approximate
                    rev_score = max(5, min(40, 5 + 35 * (growth + 0.05) / 0.25))
                else:
                    rev_score = 15.0
            else:
                rev_score = 15.0

        # --- Customer base expansion (30 pts) ---
        upi_summaries = upi_data.get("monthly_summary", [])
        if len(upi_summaries) >= 6:
            newest_cp = sum(s["unique_counterparties"] for s in upi_summaries[:3]) / 3
            oldest_cp = sum(s["unique_counterparties"] for s in upi_summaries[-3:]) / 3
            if oldest_cp > 0:
                cp_growth = (newest_cp - oldest_cp) / oldest_cp
                # >20% growth → 30 pts, negative → 5 pts
                cust_score = max(5, min(30, 5 + 25 * (cp_growth / 0.20)))
            else:
                cust_score = 15.0
        else:
            cust_score = 15.0

        # --- Workforce-revenue alignment (30 pts) ---
        epfo_summaries = epfo_data.get("quarterly_summary", [])
        if len(epfo_summaries) >= 4 and len(returns) >= 12:
            emp_newest = sum(s["employee_count"] for s in epfo_summaries[:2]) / 2
            emp_oldest = sum(s["employee_count"] for s in epfo_summaries[-2:]) / 2

            if emp_oldest > 0 and oldest_6 > 0:
                emp_growth = (emp_newest - emp_oldest) / emp_oldest
                rev_growth_pct = cagr
                # Both growing → great; divergence → moderate
                if emp_growth > 0 and rev_growth_pct > 0:
                    alignment_score = 25.0
                    # Bonus if growth rates are similar (within 10pp)
                    if abs(emp_growth - rev_growth_pct) < 0.10:
                        alignment_score = 30.0
                elif emp_growth >= 0:
                    alignment_score = 18.0
                else:
                    alignment_score = max(5, 18 + emp_growth * 50)  # penalise shrinkage
            else:
                alignment_score = 15.0
        else:
            alignment_score = 15.0

        return max(0, min(100, rev_score + cust_score + alignment_score))

    # ------------------------------------------------------------------
    # Grade & Credit Recommendation
    # ------------------------------------------------------------------

    def _calculate_grade(self, score: float) -> str:
        """Map composite score to letter grade.

        Scale:
            A+ : >= 90
            A  : 80 – 89
            B+ : 70 – 79
            B  : 60 – 69
            C  : 50 – 59
            D  : < 50
        """
        if score >= 90:
            return "A+"
        if score >= 80:
            return "A"
        if score >= 70:
            return "B+"
        if score >= 60:
            return "B"
        if score >= 50:
            return "C"
        return "D"

    def _credit_recommendation(self, score: float, annual_revenue: float) -> dict:
        """Produce a credit limit recommendation based on score and revenue.

        The recommendation uses revenue multiples that scale with the
        composite score, producing a min–max range and confidence level.

        Args:
            score: Composite score (0-100).
            annual_revenue: Estimated annual revenue in INR.

        Returns:
            Dict with ``min_limit``, ``max_limit``, ``confidence``,
            ``tenure_months``, and ``interest_indicator``.
        """
        if score >= 90:
            multiplier_range = (0.20, 0.30)
            confidence = "high"
            tenure = 36
            interest = "competitive"
        elif score >= 80:
            multiplier_range = (0.15, 0.25)
            confidence = "high"
            tenure = 24
            interest = "competitive"
        elif score >= 70:
            multiplier_range = (0.10, 0.20)
            confidence = "medium"
            tenure = 18
            interest = "standard"
        elif score >= 60:
            multiplier_range = (0.08, 0.15)
            confidence = "medium"
            tenure = 12
            interest = "standard"
        elif score >= 50:
            multiplier_range = (0.05, 0.10)
            confidence = "low"
            tenure = 12
            interest = "elevated"
        else:
            multiplier_range = (0.02, 0.05)
            confidence = "low"
            tenure = 6
            interest = "elevated"

        return {
            "min_limit": round(annual_revenue * multiplier_range[0]),
            "max_limit": round(annual_revenue * multiplier_range[1]),
            "confidence": confidence,
            "tenure_months": tenure,
            "interest_indicator": interest,
        }
