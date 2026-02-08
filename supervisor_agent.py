import json
from dataclasses import dataclass
from typing import Optional, Dict

# Disable OpenAI for hackathon - use fast keyword matching
OPENAI_AVAILABLE = False
client = None

@dataclass
class SupervisorDecision:
    intent: str
    subtype: Optional[str]
    normalized_query: str
    confidence: float
    reason: str


class SupervisorAgent:
    """
    Smart keyword-based intent classifier.
    Fast, reliable, and free - perfect for hackathon demos!
    """

    def classify(self, user_query: str) -> SupervisorDecision:
        """Classify query using intelligent keyword matching"""
        return self._fallback_classify(user_query)
    
    def _fallback_classify(self, user_query: str) -> SupervisorDecision:
        """
        Smart keyword-based classification.
        IMPORTANT: Check SPECIFIC patterns first, GENERIC patterns last!
        """
        query_lower = user_query.lower()
        
        # ============================================
        # PRIORITY 1: ANOMALY DETECTION (Most specific)
        # ============================================
        
        # Anomaly: Unrealistic breadth
        if 'unrealistic' in query_lower or 'breadth' in query_lower:
            return SupervisorDecision(
                intent="anomaly_detection",
                subtype="unrealistic_breadth",
                normalized_query=user_query,
                confidence=0.95,
                reason="Unrealistic breadth detection"
            )
        
        # Anomaly: Equipment-procedure mismatch
        if ('equipment' in query_lower or 'microscope' in query_lower or 'lack' in query_lower or 'without' in query_lower) and \
           ('procedure' in query_lower or 'claim' in query_lower or 'surgery' in query_lower or 'cataract' in query_lower):
            return SupervisorDecision(
                intent="anomaly_detection",
                subtype="procedure_equipment_mismatch",
                normalized_query=user_query,
                confidence=0.95,
                reason="Equipment-procedure mismatch detection"
            )
        
        # Anomaly: Correlated mismatch
        if 'mismatch' in query_lower or 'inconsistent' in query_lower or 'correlated' in query_lower:
            return SupervisorDecision(
                intent="anomaly_detection",
                subtype="correlated_mismatch",
                normalized_query=user_query,
                confidence=0.95,
                reason="Correlated mismatch detection"
            )
        
        # ============================================
        # PRIORITY 2: GEOSPATIAL (Specific)
        # ============================================
        
        if any(word in query_lower for word in ['nearest', 'closest', 'near me', 'within', 'distance', 'km from', 'miles from']):
            return SupervisorDecision(
                intent="geospatial",
                subtype=None,
                normalized_query=user_query,
                confidence=0.9,
                reason="Geospatial query"
            )
        
        # ============================================
        # PRIORITY 3: FACILITY LOOKUP (Specific)
        # ============================================
        
        # Check for specific facility name queries (quoted names or "tell me about")
        if any(word in query_lower for word in ['what does', 'what services does', 'tell me about', 'show me details']):
            return SupervisorDecision(
                intent="facility_lookup",
                subtype=None,
                normalized_query=user_query,
                confidence=0.9,
                reason="Facility lookup query"
            )
        
        # ============================================
        # PRIORITY 4: COUNTING (Generic - catch most things)
        # ============================================
        
        # Counting queries (most common in healthcare)
        if any(word in query_lower for word in ['how many', 'count', 'number of', 'which hospitals', 'which facilities', 'hospitals in', 'facilities in']):
            return SupervisorDecision(
                intent="counting",
                subtype=None,
                normalized_query=user_query,
                confidence=0.9,
                reason="Counting query detected"
            )
        
        # ============================================
        # DEFAULT: Assume counting (safest for healthcare)
        # ============================================
        
        return SupervisorDecision(
            intent="counting",
            subtype=None,
            normalized_query=user_query,
            confidence=0.7,
            reason="Default: counting query"
        )