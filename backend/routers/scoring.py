from fastapi import APIRouter, HTTPException
from data.profiles import get_profile
from scoring.engine import ScoringEngine
from scoring.risk_detector import RiskDetector
from ai.gemini_service import GeminiService
from datetime import datetime

router = APIRouter(prefix="/api", tags=["scoring"])
scoring_engine = ScoringEngine()
risk_detector = RiskDetector()
gemini_service = GeminiService()

@router.get("/score/{profile_id}")
async def score_profile(profile_id: int):
    """Return just the scores for a profile"""
    profile = get_profile(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return scoring_engine.score_profile(profile)

@router.get("/health-card/{profile_id}")
async def health_card(profile_id: int):
    """Return the complete health card (scores, risks, AI insights, etc.)"""
    profile = get_profile(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
        
    scores = scoring_engine.score_profile(profile)
    risks = risk_detector.detect_risks(profile, scores)
    ai_insights = await gemini_service.generate_insights(profile, scores, risks)
    
    # Calculate some summary stats for the UI
    gst_data = profile.get("gst_data", {}).get("monthly_returns", [])
    upi_data = profile.get("upi_data", {}).get("monthly_summary", [])
    aa_data = profile.get("aa_data", {}).get("monthly_summary", [])
    epfo_data = profile.get("epfo_data", {}).get("quarterly_summary", [])
    
    avg_monthly_rev = sum(r.get("gstr1_revenue", 0) for r in gst_data) / max(1, len(gst_data))
    avg_monthly_inward = sum(m.get("inward_amount", 0) for m in upi_data) / max(1, len(upi_data))
    avg_balance = sum(m.get("closing_balance", 0) for m in aa_data) / max(1, len(aa_data))
    
    data_sources = {
        "gst": {
            "months_available": len(gst_data), 
            "last_filed": gst_data[0].get("month") if gst_data else "N/A", 
            "avg_monthly_revenue": avg_monthly_rev
        },
        "upi": {
            "months_available": len(upi_data), 
            "total_transactions": sum(m.get("inward_count", 0) + m.get("outward_count", 0) for m in upi_data), 
            "avg_monthly_inward": avg_monthly_inward
        },
        "aa": {
            "months_available": len(aa_data), 
            "bank_name": profile.get("aa_data", {}).get("bank_name", "Unknown"), 
            "avg_balance": avg_balance
        },
        "epfo": {
            "quarters_available": len(epfo_data), 
            "current_employees": epfo_data[0].get("employee_count", 0) if epfo_data else 0, 
            "compliance_rate": (sum(1 for q in epfo_data if q.get("compliance_status") == "compliant") / max(1, len(epfo_data))) * 100
        }
    }
    
    # Build trends for UI charts
    trends = {
        "revenue": [{"month": r.get("month"), "value": r.get("gstr1_revenue")} for r in reversed(gst_data)],
        "cash_flow": [{"month": m.get("month"), "inflow": m.get("total_credits"), "outflow": m.get("total_debits")} for m in reversed(aa_data)],
        "upi_volume": [{"month": m.get("month"), "count": m.get("inward_count"), "amount": m.get("inward_amount")} for m in reversed(upi_data)],
        "employees": [{"quarter": q.get("quarter"), "count": q.get("employee_count")} for q in reversed(epfo_data)]
    }
    
    # Mock Ecosystem status
    ecosystem_status = {
        "uli": {"status": "connected", "last_sync": datetime.now().strftime("%Y-%m-%d")},
        "ocen": {"status": "ready", "readiness_score": scores.get("composite_score", 0) + 5},
        "aa": {"status": "active", "consent_status": "approved", "consent_expiry": "2026-12-31"}
    }
    
    return {
        "profile": {
            "id": profile.get("id"),
            "business_name": profile.get("business_name"),
            "sector": profile.get("sector"),
            "entity_type": profile.get("entity_type"),
            "gstin": profile.get("gstin"),
            "city": profile.get("city"),
            "state": profile.get("state"),
            "annual_revenue_estimate": profile.get("annual_revenue_estimate"),
            "employee_count": profile.get("employee_count"),
            "credit_history": profile.get("credit_history")
        },
        "scores": scores,
        "risks": risks.get("risks", []),
        "strengths": risks.get("strengths", []),
        "ai_insights": ai_insights,
        "ecosystem_status": ecosystem_status,
        "data_sources": data_sources,
        "trends": trends
    }
