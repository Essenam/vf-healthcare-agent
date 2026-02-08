"""
Enhanced Features for VF Agent System
Special capabilities powered by GPT-4o-mini
"""

from openai import OpenAI
from typing import List, Dict, Optional
import json

client = OpenAI()  # Uses OPENAI_API_KEY from environment

class EnhancedFeatures:
    """
    Optional LLM-powered enhancements for better UX
    """
    
    def __init__(self):
        self.model = "gpt-4o-mini"  # Cheap and fast!
    
    # ========================================
    # FEATURE 1: Free-Text Interpretation
    # ========================================
    
    def normalize_messy_query(self, messy_query: str) -> str:
        """
        Convert casual language to structured query
        Example: "hospitals that sort of do heart stuff near Accra"
              → "How many hospitals offer cardiology in Greater Accra?"
        """
        
        prompt = f"""You are a medical query normalizer for Ghana healthcare data.

User said (casual language):
"{messy_query}"

Convert this to a clear, structured query using these guidelines:
- "heart stuff" → "cardiology"
- "baby delivery" → "obstetrics" or "gynecology"
- "near Accra" → "in Greater Accra"
- "dialysis machines" → "dialysis"
- Keep the intent: counting, lookup, or anomaly detection

Return ONLY the normalized query, nothing else.

Normalized query:"""

        response = client.chat.completions.create(
            model=self.model,
            temperature=0,
            messages=[{"role": "user", "content": prompt}]
        )
        
        normalized = response.choices[0].message.content.strip()
        return normalized
    
    # ========================================
    # FEATURE 2: Cross-Document Reasoning
    # ========================================
    
    def detect_inconsistencies(self, 
                               facility_name: str,
                               website_text: Optional[str] = None,
                               procedure_list: Optional[List[str]] = None,
                               equipment_list: Optional[List[str]] = None) -> Dict:
        """
        Compare different data sources and find inconsistencies
        Example: Website claims "state-of-the-art cardiac care"
                 but equipment list has no ECG machine
        """
        
        prompt = f"""You are a medical facility auditor analyzing data consistency.

Facility: {facility_name}

Data Sources:
1. Website/Description: {website_text or "Not available"}
2. Listed Procedures: {', '.join(procedure_list) if procedure_list else "None"}
3. Listed Equipment: {', '.join(equipment_list) if equipment_list else "None"}

Task: Identify inconsistencies between claims and capabilities.

Return JSON:
{{
  "inconsistencies_found": true/false,
  "issues": ["issue 1", "issue 2"],
  "severity": "low/medium/high",
  "recommendation": "brief suggestion"
}}

JSON:"""

        response = client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}]
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
    
    # ========================================
    # FEATURE 3: Multi-Language Support
    # ========================================
    
    def translate_query(self, query: str, source_language: str = "auto") -> Dict:
        """
        Translate queries from French, Twi, Ewe, etc. to English
        Returns both translation and detected language
        """
        
        prompt = f"""Translate this healthcare query to English.

Common Ghana languages:
- Twi: "Ayaresabea wɔ he?" = "Where are hospitals?"
- Ewe: "Kɔdɔwo le afi ka?" = "Where are clinics?"
- French: "Où sont les hôpitaux?" = "Where are hospitals?"

User query:
"{query}"

Return JSON:
{{
  "detected_language": "language name",
  "is_english": true/false,
  "english_translation": "translated query",
  "confidence": 0.0-1.0
}}

JSON:"""

        response = client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}]
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
    
    # ========================================
    # FEATURE 4: Explanation Polishing
    # ========================================
    
    def generate_narrative_report(self,
                                   query: str,
                                   answer: str,
                                   evidence: List[str],
                                   citations: int,
                                   target_audience: str = "NGO planner") -> str:
        """
        Convert technical results into a human-friendly narrative
        Perfect for non-technical NGO staff
        """
        
        prompt = f"""You are a medical report writer explaining AI findings to {target_audience}.

Query: "{query}"
Technical Answer: "{answer}"
Evidence Points: {len(evidence)}
Data Citations: {citations}

Evidence:
{chr(10).join(f"- {e}" for e in evidence[:5])}

Create a 2-3 paragraph narrative explanation that:
1. Starts with the key finding
2. Explains what it means practically
3. Suggests next steps or implications

Write in clear, professional language for non-technical readers.

Narrative:"""

        response = client.chat.completions.create(
            model=self.model,
            temperature=0.7,  # Slightly creative for better writing
            messages=[{"role": "user", "content": prompt}]
        )
        
        narrative = response.choices[0].message.content.strip()
        return narrative
    
    # ========================================
    # BONUS: Smart Query Suggestions
    # ========================================
    
    def suggest_related_queries(self, original_query: str, 
                                current_result: str) -> List[str]:
        """
        Suggest follow-up questions based on current result
        Helps users explore the data deeper
        """
        
        prompt = f"""Based on this healthcare query and result, suggest 3 relevant follow-up queries.

Original Query: "{original_query}"
Result: "{current_result}"

Suggest queries that would help the user dig deeper, such as:
- Regional breakdowns
- Comparing capabilities
- Identifying gaps

Return JSON array of 3 suggestions:
["Query 1", "Query 2", "Query 3"]

JSON:"""

        response = client.chat.completions.create(
            model=self.model,
            temperature=0.8,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}]
        )
        
        result = json.loads(response.choices[0].message.content)
        return result.get("suggestions", [])


# ========================================
# QUICK TEST FUNCTION
# ========================================

def demo_features():
    """Quick demo of all features"""
    
    enhancer = EnhancedFeatures()
    
    print("=" * 70)
    print("FEATURE 1: Free-Text Interpretation")
    print("=" * 70)
    
    messy = "hospitals that sort of do heart stuff near Accra"
    clean = enhancer.normalize_messy_query(messy)
    print(f"Input:  {messy}")
    print(f"Output: {clean}\n")
    
    print("=" * 70)
    print("FEATURE 2: Cross-Document Reasoning")
    print("=" * 70)
    
    inconsistencies = enhancer.detect_inconsistencies(
        facility_name="Example Heart Hospital",
        website_text="We offer comprehensive cardiac surgery with state-of-the-art equipment",
        procedure_list=["general consultation", "blood pressure monitoring"],
        equipment_list=["stethoscope", "blood pressure cuff"]
    )
    print(json.dumps(inconsistencies, indent=2))
    print()
    
    print("=" * 70)
    print("FEATURE 3: Multi-Language Support")
    print("=" * 70)
    
    translation = enhancer.translate_query("Où sont les hôpitaux avec dialyse?")
    print(json.dumps(translation, indent=2))
    print()
    
    print("=" * 70)
    print("FEATURE 4: Narrative Report")
    print("=" * 70)
    
    narrative = enhancer.generate_narrative_report(
        query="How many hospitals in Greater Accra can perform dialysis?",
        answer="4 facilities offer dialysis in Greater Accra",
        evidence=[
            "FAB Mercy Dialysis Center (Accra)",
            "Greater Accra Regional Hospital (Accra)",
            "HealthLink Hospital (Accra)"
        ],
        citations=4
    )
    print(narrative)
    print()


if __name__ == "__main__":
    demo_features()