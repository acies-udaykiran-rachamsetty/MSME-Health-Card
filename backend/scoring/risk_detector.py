class RiskDetector:
    def detect_risks(self, profile: dict, scores: dict) -> dict:
        """Returns {risks: [...], strengths: [...]}"""
        risks = []
        strengths = []
        
        # Risk: Revenue Cliff
        gst_data = profile.get("gst_data", {}).get("monthly_returns", [])
        if len(gst_data) >= 2:
            revenues = [r.get("gstr1_revenue", 0) for r in gst_data]
            for i in range(len(revenues) - 1):
                if revenues[i+1] > 0 and (revenues[i+1] - revenues[i]) / revenues[i+1] > 0.3:
                    risks.append({
                        "id": f"r_rev_cliff_{i}",
                        "category": "revenue",
                        "severity": "high",
                        "title": "Revenue Cliff",
                        "description": "Revenue dropped by >30% in a single month",
                        "impact": "Indicates business volatility or loss of a major client"
                    })
                    break
        
        # Strength: Consistent Revenue Growth
        if len(gst_data) >= 12:
            revenues_12m = [r.get("gstr1_revenue", 0) for r in gst_data[:12]]
            if all(revenues_12m[i] >= revenues_12m[i+1] * 0.95 for i in range(len(revenues_12m)-1)):
                strengths.append({
                    "id": "s_rev_growth",
                    "category": "revenue",
                    "severity": "high",
                    "title": "Consistent Revenue Growth",
                    "description": "Consistent or growing revenue over the last 12 months",
                    "impact": "Shows strong business stability and growth potential"
                })
        
        # Risk: High Cheque Bounce Rate
        aa_data = profile.get("aa_data", {}).get("monthly_summary", [])
        total_bounces = sum(m.get("cheque_bounces", 0) for m in aa_data)
        total_transactions = sum(m.get("total_credits", 0) // 50000 + m.get("total_debits", 0) // 50000 for m in aa_data) # proxy
        if total_transactions > 0 and (total_bounces / max(1, len(aa_data))) > 1: # simplified
             risks.append({
                "id": "r_bounce",
                "category": "cash_flow",
                "severity": "high",
                "title": "High Cheque Bounce Rate",
                "description": f"Detected {total_bounces} cheque bounces in recent history",
                "impact": "Severe red flag for liquidity and financial discipline"
            })
        
        # Strength: Zero Cheque Bounces
        if total_bounces == 0 and len(aa_data) > 0:
            strengths.append({
                "id": "s_zero_bounce",
                "category": "cash_flow",
                "severity": "medium",
                "title": "Zero Cheque Bounces",
                "description": "No cheque bounces recorded in AA data",
                "impact": "Indicates good cash management"
            })
        
        # Risk: Cash flow squeeze
        squeeze_months = 0
        for m in aa_data:
            if m.get("total_debits", 0) > m.get("total_credits", 0):
                squeeze_months += 1
        if squeeze_months >= 3:
            risks.append({
                "id": "r_cf_squeeze",
                "category": "cash_flow",
                "severity": "medium",
                "title": "Cash Flow Squeeze",
                "description": f"Outflows exceeded inflows for {squeeze_months} months",
                "impact": "May face short-term liquidity issues"
            })

        # Strength: Perfect GST compliance
        late_filings = sum(1 for r in gst_data if r.get("filing_status") != "on_time")
        if late_filings == 0 and len(gst_data) > 0:
            strengths.append({
                "id": "s_gst_compliance",
                "category": "compliance",
                "severity": "high",
                "title": "Perfect GST Compliance",
                "description": "100% on-time filing for all available months",
                "impact": "Indicates strong financial discipline"
            })
        elif late_filings >= 3:
            risks.append({
                "id": "r_gst_late",
                "category": "compliance",
                "severity": "medium",
                "title": "Late GST Filings",
                "description": f"Detected {late_filings} late GST filings",
                "impact": "Potential compliance risk or administrative inefficiency"
            })
            
        # Strength: High digital adoption
        if scores.get("pillar_scores", {}).get("digital_footprint", 0) > 80:
             strengths.append({
                "id": "s_digital_adoption",
                "category": "digital",
                "severity": "medium",
                "title": "High Digital Adoption",
                "description": "Strong UPI transaction volume and diversity",
                "impact": "Provides reliable, real-time data on business activity"
            })
             
        # Risk: EPFO non-compliance
        epfo_data = profile.get("epfo_data", {}).get("quarterly_summary", [])
        epfo_non_compliant = sum(1 for q in epfo_data if q.get("compliance_status") != "compliant")
        if epfo_non_compliant > 0:
             risks.append({
                "id": "r_epfo_noncompliant",
                "category": "compliance",
                "severity": "medium",
                "title": "EPFO Non-Compliance",
                "description": "Detected delayed or non-compliant EPFO contributions",
                "impact": "Regulatory risk and potential workforce instability"
            })
             
        # Strength: Growing workforce
        if len(epfo_data) >= 4:
            if epfo_data[0].get("employee_count", 0) > epfo_data[3].get("employee_count", 0):
                strengths.append({
                    "id": "s_workforce_growth",
                    "category": "growth",
                    "severity": "medium",
                    "title": "Growing Workforce",
                    "description": "Employee count has increased over the last year",
                    "impact": "Positive signal of business expansion"
                })

        return {"risks": risks, "strengths": strengths}
