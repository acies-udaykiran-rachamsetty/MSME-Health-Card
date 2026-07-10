import os
import json

class GeminiService:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = None
        if self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel("gemini-2.0-flash")
            except Exception:
                self.model = None
    
    async def generate_insights(self, profile, scores, risks) -> dict:
        """Generate AI insights. Falls back to rule-based if no API key."""
        if self.model:
            return await self._gemini_insights(profile, scores, risks)
        return self._fallback_insights(profile, scores, risks)
    
    async def _gemini_insights(self, profile, scores, risks) -> dict:
        prompt = f"""
You are an expert MSME credit analyst. Analyze the following business profile, its computed scores, and identified risks/strengths.
Provide your output as a JSON object with EXACTLY these keys:
- summary: A 2-3 sentence overall financial health summary.
- risk_narratives: A list of 2-3 strings explaining the key risks in natural language.
- recommendations: A list of 2-3 strings with actionable recommendations for the business.
- credit_assessment: A 1-2 sentence recommendation for a credit officer.

Business Name: {profile.get('business_name')}
Sector: {profile.get('sector')}
Annual Revenue: INR {profile.get('annual_revenue_estimate')}
Composite Score: {scores.get('composite_score')}/100 (Grade: {scores.get('grade')})

Pillar Scores:
{json.dumps(scores.get('pillar_scores', {}), indent=2)}

Detected Risks:
{json.dumps([r.get('title') for r in risks.get('risks', [])], indent=2)}

Detected Strengths:
{json.dumps([s.get('title') for s in risks.get('strengths', [])], indent=2)}

Output JSON:
"""
        try:
            response = self.model.generate_content(prompt)
            # Try to extract JSON if it's wrapped in markdown blocks
            text = response.text
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]
            
            result = json.loads(text.strip())
            return {
                "summary": result.get("summary", "Analysis complete."),
                "risk_narratives": result.get("risk_narratives", []),
                "recommendations": result.get("recommendations", []),
                "credit_assessment": result.get("credit_assessment", "Proceed with standard underwriting.")
            }
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return self._fallback_insights(profile, scores, risks)

    def _fallback_insights(self, profile, scores, risks) -> dict:
        business_name = profile.get('business_name', 'The business')
        grade = scores.get('grade', 'C')
        
        summary = f"{business_name} shows a '{grade}' grade profile based on our 6-pillar assessment."
        if grade in ['A+', 'A']:
            summary += " This indicates strong financial health and reliable data trails."
        elif grade in ['B+', 'B']:
            summary += " This indicates moderate financial health with some areas for improvement."
        else:
            summary += " This indicates a high-risk profile needing careful evaluation."
            
        risk_narratives = []
        for r in risks.get('risks', [])[:3]:
            risk_narratives.append(f"{r['title']}: {r['description']}. Impact: {r['impact']}")
            
        if not risk_narratives:
            risk_narratives.append("No major risks detected based on the provided alternate data.")
            
        recommendations = [
            "Maintain timely GST filings to ensure tax compliance scores remain high.",
            "Encourage higher volume of digital payments (UPI) to build a stronger digital footprint."
        ]
        
        if scores.get("composite_score", 0) > 75:
            credit_assessment = "Strong candidate for working capital or term loans. Fast-track processing recommended."
        elif scores.get("composite_score", 0) > 50:
            credit_assessment = "Moderate candidate. Proceed with standard underwriting and consider collateral."
        else:
            credit_assessment = "High risk. Recommend strict covenants or smaller initial credit lines."
            
        return {
            "summary": summary,
            "risk_narratives": risk_narratives,
            "recommendations": recommendations,
            "credit_assessment": credit_assessment
        }
