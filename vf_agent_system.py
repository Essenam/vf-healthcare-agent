"""
VF Intelligent Document Parsing Agent System
Databricks-inspired architecture for healthcare facility verification

FINAL VERSION with OpenAI-powered query interpretation
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import json
import re
import os
from dataclasses import dataclass, field
from enum import Enum
from collections import Counter

# OpenAI integration (optional)
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️  OpenAI not available. Install with: pip install openai --break-system-packages")


class AgentType(Enum):
    """Agent types in the system"""
    SUPERVISOR = "supervisor"
    STRUCTURED_QUERY = "structured_query"
    VECTOR_SEARCH = "vector_search"
    MEDICAL_REASONING = "medical_reasoning"
    GEOSPATIAL = "geospatial"
    PLANNING = "planning_system"


@dataclass
class Citation:
    """Citation tracking for agent reasoning"""
    facility_name: str
    data_field: str
    value: str
    row_index: int


@dataclass
class ReasoningStep:
    """Track agentic step-level reasoning"""
    step_number: int
    action: str
    data_used: List[Citation]
    result: str


@dataclass
class QueryResult:
    """Standardized query result with citations and reasoning trace"""
    answer: str
    evidence: List[str]
    anomaly_flags: List[str]
    confidence: float
    agent_used: str
    citations: List[Citation] = field(default_factory=list)
    reasoning_steps: List[ReasoningStep] = field(default_factory=list)
    
    def to_dict(self):
        return {
            "answer": self.answer,
            "evidence": self.evidence,
            "anomaly_flags": self.anomaly_flags,
            "confidence": self.confidence,
            "agent_used": self.agent_used,
            "citations": [
                {
                    "facility": c.facility_name,
                    "field": c.data_field,
                    "value": c.value,
                    "row": c.row_index
                } for c in self.citations
            ],
            "reasoning_steps": [
                {
                    "step": r.step_number,
                    "action": r.action,
                    "data_points": len(r.data_used),
                    "result": r.result
                } for r in self.reasoning_steps
            ]
        }


class MedicalValidationRules:
    """
    Rule-guided medical reasoning (not hallucination)
    Hardcoded clinical logic for validation
    """
    
    # Equipment required for specific procedures
    PROCEDURE_EQUIPMENT_REQUIREMENTS = {
        "cataract surgery": ["operating microscope", "surgical microscope", "phacoemulsification"],
        "cesarean section": ["operating room", "anesthesia", "surgical equipment"],
        "dialysis": ["dialysis machine", "hemodialysis", "water treatment"],
        "ct scan": ["ct scanner", "computed tomography"],
        "mri": ["mri scanner", "magnetic resonance"],
        "ultrasound": ["ultrasound machine", "sonography"],
        "x-ray": ["x-ray machine", "radiography"],
        "endoscopy": ["endoscope", "endoscopy equipment"],
        "laparoscopy": ["laparoscope", "laparoscopic equipment"],
        "icu": ["ventilator", "cardiac monitor", "intensive care"],
    }
    
    # Specialty-equipment correlations
    SPECIALTY_EQUIPMENT_EXPECTED = {
        "cardiology": ["ecg", "echo", "cardiac monitor"],
        "ophthalmology": ["slit lamp", "ophthalmoscope", "surgical microscope"],
        "orthopedicSurgery": ["x-ray", "c-arm", "orthopedic instruments"],
        "gynecologyAndObstetrics": ["ultrasound", "fetal monitor", "delivery bed"],
    }
    
    @staticmethod
    def validate_procedure_equipment(procedures: List[str], equipment: List[str]) -> List[str]:
        """Validate if facility has required equipment for claimed procedures"""
        inconsistencies = []
        
        for procedure in procedures:
            proc_lower = procedure.lower()
            
            for required_proc, required_equip in MedicalValidationRules.PROCEDURE_EQUIPMENT_REQUIREMENTS.items():
                if required_proc in proc_lower:
                    has_equipment = any(
                        any(req.lower() in equip.lower() for req in required_equip)
                        for equip in equipment
                    )
                    
                    if not has_equipment:
                        inconsistencies.append(
                            f"Claims '{procedure}' but missing required equipment: {', '.join(required_equip)}"
                        )
        
        return inconsistencies
    
    @staticmethod
    def detect_unrealistic_breadth(procedures: List[str], equipment: List[str], 
                                   facility_type: str, capacity: Optional[int]) -> List[str]:
        """Detect facilities claiming unrealistic breadth of services"""
        flags = []
        
        num_procedures = len(procedures)
        num_equipment = len(equipment)
        
        if num_procedures > 20 and num_equipment < 5:
            flags.append(
                f"High breadth inconsistency: Claims {num_procedures} procedures but only {num_equipment} equipment items"
            )
        
        if facility_type == "clinic" and capacity and capacity < 10:
            advanced_procedures = ["surgery", "icu", "transplant", "cardiac"]
            claimed_advanced = [p for p in procedures if any(adv in p.lower() for adv in advanced_procedures)]
            
            if len(claimed_advanced) > 3:
                flags.append(
                    f"Small clinic ({capacity} beds) claims {len(claimed_advanced)} advanced procedures"
                )
        
        return flags
    
    @staticmethod
    def detect_correlated_mismatches(specialties: List[str], equipment: List[str]) -> List[str]:
        """Detect mismatches between claimed specialties and expected equipment"""
        flags = []
        
        for specialty in specialties:
            if specialty in MedicalValidationRules.SPECIALTY_EQUIPMENT_EXPECTED:
                expected_equipment = MedicalValidationRules.SPECIALTY_EQUIPMENT_EXPECTED[specialty]
                
                has_any_expected = any(
                    any(exp.lower() in equip.lower() for exp in expected_equipment)
                    for equip in equipment
                )
                
                if not has_any_expected:
                    flags.append(
                        f"Specialty '{specialty}' claimed without typical equipment: {', '.join(expected_equipment)}"
                    )
        
        return flags


class VFAgentSystem:
    """
    Main VF Agent System
    Supervisor + Sub-agents for intelligent healthcare facility queries
    WITH OpenAI-POWERED QUERY INTERPRETATION
    """
    
    def __init__(self, data_path: str):
        """Initialize the agent system with data"""
        self.df = pd.read_csv(data_path, low_memory=False)
        self._preprocess_data()
        self.validation_rules = MedicalValidationRules()
        
    def _preprocess_data(self):
        """Preprocess and clean data"""
        json_fields = ['specialties', 'procedure', 'equipment', 'capability', 
                      'phone_numbers', 'websites', 'affiliationTypeIds']
        
        for field in json_fields:
            if field in self.df.columns:
                self.df[field] = self.df[field].apply(self._safe_parse_json)
        
        self.df['name'] = self.df['name'].fillna('')
        self.df['description'] = self.df['description'].fillna('')
        
        if 'capacity' in self.df.columns:
            self.df['capacity'] = pd.to_numeric(self.df['capacity'], errors='coerce')
    
    @staticmethod
    def _safe_parse_json(value):
        """Safely parse JSON strings"""
        if pd.isna(value) or value == '' or value == 'null':
            return []
        try:
            if isinstance(value, str):
                parsed = json.loads(value.replace("'", '"'))
                return parsed if isinstance(parsed, list) else []
            return value if isinstance(value, list) else []
        except:
            return []
    
    def _ai_query_interpreter(self, query: str) -> QueryResult:
        """
        NEW: Use OpenAI to interpret unclear queries
        Falls back gracefully if OpenAI unavailable
        """
        if not OPENAI_AVAILABLE:
            return QueryResult(
                answer="Could not understand query. Try: 'How many facilities offer [service]?' or 'Which facilities claim [procedure] but lack equipment?'",
                evidence=["OpenAI not available for advanced query interpretation"],
                anomaly_flags=[],
                confidence=0.3,
                agent_used="supervisor"
            )
        
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            return QueryResult(
                answer="Could not understand query. Set OPENAI_API_KEY environment variable for AI-powered query interpretation.",
                evidence=["Try: 'How many facilities offer [service]?'"],
                anomaly_flags=[],
                confidence=0.3,
                agent_used="supervisor"
            )
        
        try:
            client = OpenAI(api_key=api_key)
            
            # Ask OpenAI to classify and extract info
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "system",
                    "content": """You are a query classifier for a healthcare facility database in Ghana.
Classify queries into ONE category and extract key information:

Categories:
- counting: "How many facilities offer X?" or "Number of hospitals with Y"
- oversupply_scarcity: "Where is oversupply vs scarcity?" or "concentration vs scarcity"
- equipment_percentage: "% of facilities with required equipment" or "percentage with equipment"
- rare_procedures: "Which procedures depend on few facilities?" or "procedures at <5 facilities"
- medical_desert: "Where are cold spots?" or "underserved regions"
- equipment_mismatch: "Which facilities lack equipment?" or "claim X without Y"
- unrealistic_breadth: "Unrealistic breadth of procedures"
- facility_lookup: "What services does [Facility] offer?"
- things_shouldnt_move: "Things that shouldn't move together" or "suspicious correlations"

Respond ONLY with valid JSON: {"category": "...", "extracted_info": "..."}
The extracted_info should contain the specific service, procedure, or facility mentioned."""
                }, {
                    "role": "user",
                    "content": query
                }],
                temperature=0,
                max_tokens=150
            )
            
            result = json.loads(response.choices[0].message.content)
            category = result.get('category', 'unknown')
            extracted = result.get('extracted_info', '')
            
            # Route based on AI classification
            if category == 'counting':
                return self._handle_counting_query(extracted or query)
            elif category == 'oversupply_scarcity':
                return self._handle_oversupply_scarcity_query(query)
            elif category == 'equipment_percentage':
                return self._handle_equipment_percentage_query(query)
            elif category == 'rare_procedures':
                return self._handle_rare_procedure_query(query)
            elif category == 'medical_desert':
                return self._handle_medical_desert_query(query)
            elif category == 'equipment_mismatch':
                return self._detect_procedure_equipment_mismatch()
            elif category == 'unrealistic_breadth':
                return self._detect_unrealistic_breadth()
            elif category == 'facility_lookup':
                return self._handle_facility_lookup_query(query)
            elif category == 'things_shouldnt_move':
                return self._detect_correlated_mismatches()
            else:
                # Default to counting
                return self._handle_counting_query(query)
        
        except Exception as e:
            return QueryResult(
                answer=f"AI interpretation error. Try: 'How many facilities offer [service]?'",
                evidence=[f"Error: {str(e)[:100]}"],
                anomaly_flags=[],
                confidence=0.3,
                agent_used="supervisor"
            )
    
    def route_query(self, query: str) -> QueryResult:
        """
        ENHANCED Supervisor Agent with OpenAI fallback
        Routes queries to appropriate sub-agents
        """
        query_lower = query.lower()
        
        # Priority 0: Intervention Planning - CHECK THIS FIRST!
        if 'intervention planning' in query_lower or \
           ('intervention' in query_lower and 'plan' in query_lower) or \
           'generate intervention' in query_lower or \
           'budget allocation' in query_lower or \
           'investment plan' in query_lower or \
           'allocate budget' in query_lower:
            
            # Extract budget from query
            budget = 1000000  # default $1M
            budget_match = re.search(r'\$?([\d,]+)(?:k|m|000|million)?', query_lower)
            if budget_match:
                amount = int(budget_match.group(1).replace(',', ''))
                # Handle k (thousands) and m/million
                if 'k' in query_lower and amount < 10000:
                    amount *= 1000
                elif 'm' in query_lower or 'million' in query_lower:
                    amount *= 1000000
                budget = amount
            
            # Extract region from query
            regions_list = ['Greater Accra', 'Ashanti', 'Western', 'Eastern', 'Northern', 
                           'Central', 'Volta', 'Upper East', 'Upper West', 'Brong Ahafo',
                           'Bono', 'Ahafo', 'Savannah', 'North East', 'Oti', 'Western North']
            region = None
            for r in regions_list:
                if r.lower() in query_lower:
                    region = r
                    break
            
            # Generate the plan
            result = self.generate_intervention_plan(region=region, budget=budget)
            
            # Add helpful note if using defaults
            if region is None and budget == 1000000:
                result.evidence.insert(0, "💡 Using defaults: All Ghana, $1,000,000 budget. Specify region/budget in query for custom plans (e.g., 'intervention planning for Ashanti with $500k').")
            elif region is None:
                result.evidence.insert(0, f"💡 Planning for All Ghana with ${budget:,} budget")
            elif budget == 1000000:
                result.evidence.insert(0, f"💡 Planning for {region} with $1,000,000 budget")
            else:
                result.evidence.insert(0, f"📍 Planning for {region} with ${budget:,} budget")
            
            return result
        
        # Priority 1: Oversupply vs scarcity
        if any(phrase in query_lower for phrase in ['oversupply', 'scarcity', 'oversuppl', 
                                                      'concentration', 'vs scarcity', 
                                                      'low-complexity', 'high-complexity']):
            return self._handle_oversupply_scarcity_query(query)
        
        # Priority 2: Medical Desert / Geographic cold spots
        if any(keyword in query_lower for keyword in ['cold spot', 'medical desert', 'underserved', 
                                                       'critical service gap', 'service gap']):
            return self._handle_medical_desert_query(query)
        
        # Priority 3: "Things that shouldn't move together"
        if any(phrase in query_lower for phrase in ["shouldn't move together", "shouldn't correlate", 
                                                     "things that shouldn", "suspicious pattern", 
                                                     "abnormal pattern", "shouldn't match"]):
            return self._detect_correlated_mismatches()
        
        # Priority 4: Equipment-procedure mismatch
        if ('equipment' in query_lower or 'microscope' in query_lower or 'lack' in query_lower or 'without' in query_lower) and \
           ('procedure' in query_lower or 'claim' in query_lower or 'surgery' in query_lower or 'cataract' in query_lower):
            return self._detect_procedure_equipment_mismatch()
        
        # Priority 5: Unrealistic breadth
        if 'unrealistic' in query_lower or 'breadth' in query_lower:
            return self._detect_unrealistic_breadth()
        
        # Priority 6: Percentage/equipment validation
        if '%' in query_lower or 'percent' in query_lower or 'percentage' in query_lower:
            if 'equipment' in query_lower or 'required' in query_lower:
                return self._handle_equipment_percentage_query(query)
        
        # Priority 7: Rare procedures / "depend on very few"
        if any(phrase in query_lower for phrase in ['depend on very few', 'depend on few', 
                                                      'only 1-2 facilities', 'few facilities', 
                                                      'rare procedure', 'single facility']):
            return self._handle_rare_procedure_query(query)
        
        # Priority 8: General anomaly
        if 'mismatch' in query_lower or 'inconsistent' in query_lower or 'anomal' in query_lower:
            return self._handle_anomaly_detection_query(query)
        
        # Priority 9: Counting queries
        if any(keyword in query_lower for keyword in ['how many', 'count', 'number of']):
            return self._handle_counting_query(query)
        
        # Priority 10: Geospatial
        if any(keyword in query_lower for keyword in ['within', 'km', 'distance', 'near']):
            return self._handle_geospatial_query(query)
        
        # Priority 11: Facility lookup
        if any(keyword in query_lower for keyword in ['what services', 'does', 'offer']):
            return self._handle_facility_lookup_query(query)
        
        # Priority 12: Regional comparison
        if any(keyword in query_lower for keyword in ['which facilities', 'which region']):
            return self._handle_comparative_query(query)
        
        # Default: Use OpenAI to interpret (NEW!)
        if OPENAI_AVAILABLE and os.getenv('OPENAI_API_KEY'):
            return self._ai_query_interpreter(query)
        
        # Fallback if no OpenAI
        return QueryResult(
            answer="Could not understand query. Try: 'How many facilities offer [service]?' or 'Which facilities claim [procedure] but lack equipment?'",
            evidence=["Supported queries: counting, anomaly detection, facility lookup, medical deserts"],
            anomaly_flags=[],
            confidence=0.3,
            agent_used="supervisor"
        )
    
    def _handle_oversupply_scarcity_query(self, query: str) -> QueryResult:
        """Handle oversupply vs scarcity analysis (Query 7.6)"""
        reasoning_steps = []
        
        reasoning_steps.append(ReasoningStep(
            step_number=1,
            action="Categorize procedures by complexity",
            data_used=[],
            result="Analyzing procedure distribution patterns"
        ))
        
        # Define complexity categories
        low_complexity = ['consultation', 'checkup', 'vaccination', 'blood test', 'vital signs', 
                         'prescription', 'wound dressing', 'injection']
        high_complexity = ['surgery', 'transplant', 'cardiac', 'neurosurgery', 'dialysis', 
                          'chemotherapy', 'radiotherapy', 'icu', 'intensive care']
        
        # Count procedure occurrences
        all_procedures = []
        for procedures in self.df['procedure']:
            if procedures:
                all_procedures.extend([str(p).lower().strip() for p in procedures])
        
        procedure_counts = Counter(all_procedures)
        
        # Categorize
        oversupplied = []
        scarce = []
        
        for proc, count in procedure_counts.items():
            if len(proc) < 10:
                continue
            
            if any(simple in proc for simple in low_complexity) and count > 50:
                oversupplied.append((proc, count))
            elif any(complex_proc in proc for complex_proc in high_complexity) and count < 5:
                scarce.append((proc, count))
        
        reasoning_steps.append(ReasoningStep(
            step_number=2,
            action="Identify oversupply and scarcity patterns",
            data_used=[],
            result=f"Found {len(oversupplied)} oversupplied and {len(scarce)} scarce procedures"
        ))
        
        evidence = []
        if oversupplied:
            evidence.append("**OVERSUPPLIED (Low-complexity):**")
            for proc, count in sorted(oversupplied, key=lambda x: x[1], reverse=True)[:5]:
                evidence.append(f"  • {proc.title()}: {count} facilities")
        
        if scarce:
            evidence.append("**SCARCE (High-complexity):**")
            for proc, count in sorted(scarce, key=lambda x: x[1])[:5]:
                evidence.append(f"  • {proc.title()}: Only {count} facilities - CRITICAL")
        
        return QueryResult(
            answer=f"Found {len(oversupplied)} oversupplied low-complexity procedures vs {len(scarce)} scarce high-complexity procedures",
            evidence=evidence,
            anomaly_flags=[
                f"{len(scarce)} critical procedures with severe scarcity",
                f"Market saturated with {len(oversupplied)} common services"
            ],
            confidence=0.88,
            agent_used="medical_reasoning",
            reasoning_steps=reasoning_steps
        )
    
    def _handle_equipment_percentage_query(self, query: str) -> QueryResult:
        """Handle % of facilities with required equipment (Query 3.4)"""
        reasoning_steps = []
        citations = []
        
        query_lower = query.lower()
        procedure_mentioned = None
        
        procedures_list = ['cataract', 'dialysis', 'cesarean', 'c-section', 'ultrasound', 
                          'x-ray', 'mri', 'ct scan', 'icu', 'surgery']
        
        for proc in procedures_list:
            if proc in query_lower:
                procedure_mentioned = proc
                break
        
        if not procedure_mentioned:
            return QueryResult(
                answer="Please specify a procedure (e.g., 'cataract surgery', 'dialysis')",
                evidence=["Supported: cataract, dialysis, cesarean, ultrasound, x-ray, MRI, CT, ICU"],
                anomaly_flags=[],
                confidence=0.3,
                agent_used="medical_reasoning"
            )
        
        facilities_with_procedure = self.df[
            self.df['procedure'].apply(
                lambda x: any(procedure_mentioned in str(p).lower() for p in x) if x else False
            )
        ]
        
        total_claiming = len(facilities_with_procedure)
        facilities_with_equipment = 0
        
        for idx, row in facilities_with_procedure.iterrows():
            equipment = row.get('equipment', [])
            procedures = row.get('procedure', [])
            
            inconsistencies = self.validation_rules.validate_procedure_equipment(procedures, equipment)
            has_equipment = not any(procedure_mentioned in incon.lower() for incon in inconsistencies)
            
            if has_equipment:
                facilities_with_equipment += 1
        
        percentage = (facilities_with_equipment / total_claiming * 100) if total_claiming > 0 else 0
        
        return QueryResult(
            answer=f"{percentage:.1f}% of facilities claiming {procedure_mentioned} have required equipment ({facilities_with_equipment}/{total_claiming})",
            evidence=[
                f"Total claiming {procedure_mentioned}: {total_claiming}",
                f"With proper equipment: {facilities_with_equipment}",
                f"WITHOUT equipment: {total_claiming - facilities_with_equipment}"
            ],
            anomaly_flags=[f"{total_claiming - facilities_with_equipment} facilities may be misrepresenting"],
            confidence=0.88,
            agent_used="medical_reasoning"
        )
    
    def _handle_rare_procedure_query(self, query: str) -> QueryResult:
        """Handle rare procedure queries (Query 7.5)"""
        reasoning_steps = []
        
        all_procedures = []
        for procedures in self.df['procedure']:
            if procedures:
                all_procedures.extend([str(p).lower().strip() for p in procedures])
        
        procedure_counts = Counter(all_procedures)
        rare_procedures = {proc: count for proc, count in procedure_counts.items() 
                          if count < 5 and count > 0 and len(proc) > 10}
        
        sorted_rare = sorted(rare_procedures.items(), key=lambda x: x[1])[:20]
        
        evidence = []
        for proc, count in sorted_rare:
            evidence.append(f"{proc.title()}: Only {count} facility/facilities")
        
        return QueryResult(
            answer=f"Identified {len(rare_procedures)} procedures at fewer than 5 facilities",
            evidence=evidence[:15],
            anomaly_flags=[
                f"{sum(1 for c in rare_procedures.values() if c == 1)} procedures at single facility",
                f"{len(rare_procedures)} procedures with critical scarcity"
            ],
            confidence=0.90,
            agent_used="medical_reasoning"
        )
    
    def _handle_medical_desert_query(self, query: str) -> QueryResult:
        """Handle medical desert / cold spot queries"""
        reasoning_steps = []
        
        critical_procedures = {
            'ICU': ['icu', 'intensive care'],
            'Dialysis': ['dialysis', 'hemodialysis'],
            'Cardiac Surgery': ['cardiac surgery', 'heart surgery'],
            'Neurosurgery': ['neurosurgery', 'brain surgery'],
        }
        
        findings = []
        total_critical = 0
        
        for proc_name, keywords in critical_procedures.items():
            matching = self.df[
                self.df['procedure'].apply(
                    lambda x: any(
                        any(kw in str(p).lower() for kw in keywords)
                        for p in x
                    ) if x else False
                )
            ]
            
            if len(matching) < 5:
                status = "CRITICAL" if len(matching) < 3 else "LIMITED"
                findings.append(f"{proc_name}: Only {len(matching)} facilities - {status} MEDICAL DESERT")
                if len(matching) < 3:
                    total_critical += 1
        
        return QueryResult(
            answer=f"Identified {total_critical} critical medical desert areas in Ghana",
            evidence=findings,
            anomaly_flags=[f"{len(findings)} procedures with <5 facilities nationwide"],
            confidence=0.92,
            agent_used="medical_reasoning",
            reasoning_steps=reasoning_steps
        )
    
    def _handle_counting_query(self, query: str) -> QueryResult:
        """Handle counting queries with citation tracking"""
        query_lower = query.lower()
        
        reasoning_steps = []
        citations = []
        
        specialties_list = ['cardiology', 'ophthalmology', 'orthopedic', 'gynecology', 
                           'pediatrics', 'neurology', 'dermatology', 'psychiatry']
        
        procedures_list = ['dialysis', 'hemodialysis', 'surgery', 'ultrasound', 'x-ray', 
                          'mri', 'ct scan', 'cataract', 'icu', 'intensive care',
                          'cesarean', 'c-section', 'chemotherapy', 'radiotherapy']
        
        # Check for specialty
        specialty_mentioned = None
        for specialty in specialties_list:
            if specialty in query_lower:
                specialty_mentioned = specialty
                break
        
        if specialty_mentioned:
            matching = self.df[
                self.df['specialties'].apply(
                    lambda x: any(specialty_mentioned in str(s).lower() for s in x) if x else False
                )
            ]
            
            count = len(matching)
            evidence = matching.head(5)['name'].tolist()
            
            for idx, row in matching.head(5).iterrows():
                citations.append(Citation(
                    facility_name=row['name'],
                    data_field='specialties',
                    value=str(row.get('specialties', [])),
                    row_index=idx
                ))
            
            return QueryResult(
                answer=f"{count} facilities offer {specialty_mentioned} services in Ghana",
                evidence=[f"Examples: {', '.join(evidence[:3])}" if evidence else "No examples"],
                anomaly_flags=[],
                confidence=0.95,
                agent_used="structured_query",
                citations=citations,
                reasoning_steps=reasoning_steps
            )
        
        # Check for procedure
        procedure_mentioned = None
        for procedure in procedures_list:
            if procedure in query_lower:
                procedure_mentioned = procedure
                break
        
        if procedure_mentioned:
            matching = self.df[
                self.df['procedure'].apply(
                    lambda x: any(procedure_mentioned in str(p).lower() for p in x) if x else False
                )
            ]
            
            count = len(matching)
            evidence = matching.head(5)['name'].tolist()
            
            return QueryResult(
                answer=f"{count} facilities offer {procedure_mentioned} in Ghana",
                evidence=[f"Examples: {', '.join(evidence[:3])}" if evidence else "No examples"],
                anomaly_flags=[],
                confidence=0.92,
                agent_used="structured_query",
                citations=citations
            )
        
        return QueryResult(
            answer="Could not determine counting target. Please specify a specialty or procedure.",
            evidence=[],
            anomaly_flags=[],
            confidence=0.3,
            agent_used="structured_query"
        )
    
    def _handle_anomaly_detection_query(self, query: str) -> QueryResult:
        """Handle anomaly detection queries"""
        query_lower = query.lower()
        
        if 'unrealistic' in query_lower or 'breadth' in query_lower:
            return self._detect_unrealistic_breadth()
        elif 'equipment' in query_lower:
            return self._detect_procedure_equipment_mismatch()
        elif 'mismatch' in query_lower:
            return self._detect_correlated_mismatches()
        
        return QueryResult(
            answer="Anomaly query not specified",
            evidence=[],
            anomaly_flags=[],
            confidence=0.3,
            agent_used="medical_reasoning"
        )
    
    def _detect_procedure_equipment_mismatch(self) -> QueryResult:
        """Demo 2: Equipment-procedure mismatch detection"""
        reasoning_steps = []
        citations = []
        
        flagged_facilities = []
        
        for idx, row in self.df.iterrows():
            procedures = row.get('procedure', [])
            equipment = row.get('equipment', [])
            
            if not procedures:
                continue
            
            inconsistencies = self.validation_rules.validate_procedure_equipment(procedures, equipment)
            
            if inconsistencies:
                citations.append(Citation(
                    facility_name=row['name'],
                    data_field='procedure + equipment',
                    value=f"{len(procedures)} procedures, {len(equipment)} equipment",
                    row_index=idx
                ))
                
                flagged_facilities.append({
                    'name': row['name'],
                    'city': row.get('address_city', 'Unknown'),
                    'issues': inconsistencies
                })
        
        evidence = [
            f"Facility: {f['name']} | City: {f['city']} | Issue: {f['issues'][0]}"
            for f in sorted(flagged_facilities, key=lambda x: len(x['issues']), reverse=True)[:5]
        ]
        
        return QueryResult(
            answer=f"Found {len(flagged_facilities)} facilities with procedure-equipment inconsistencies",
            evidence=evidence,
            anomaly_flags=[f"{len(flagged_facilities)} facilities flagged"],
            confidence=0.92,
            agent_used="medical_reasoning",
            citations=citations[:10]
        )
    
    def _detect_unrealistic_breadth(self) -> QueryResult:
        """Detect unrealistic breadth of procedures"""
        reasoning_steps = []
        citations = []
        
        flagged_facilities = []
        
        for idx, row in self.df.iterrows():
            procedures = row.get('procedure', [])
            equipment = row.get('equipment', [])
            facility_type = row.get('facilityTypeId', '')
            capacity = row.get('capacity')
            
            flags = self.validation_rules.detect_unrealistic_breadth(
                procedures, equipment, facility_type, capacity
            )
            
            if flags:
                flagged_facilities.append({
                    'name': row['name'],
                    'type': facility_type,
                    'procedures_count': len(procedures),
                    'equipment_count': len(equipment)
                })
        
        evidence = [
            f"{f['name']} ({f['type']}): {f['procedures_count']} procedures, {f['equipment_count']} equipment"
            for f in flagged_facilities[:5]
        ]
        
        return QueryResult(
            answer=f"Identified {len(flagged_facilities)} facilities with unrealistic breadth",
            evidence=evidence,
            anomaly_flags=[],
            confidence=0.88,
            agent_used="medical_reasoning"
        )
    
    def _detect_correlated_mismatches(self) -> QueryResult:
        """Detect specialty-equipment mismatches"""
        flagged_facilities = []
        
        for idx, row in self.df.iterrows():
            specialties = row.get('specialties', [])
            equipment = row.get('equipment', [])
            
            if not specialties:
                continue
            
            flags = self.validation_rules.detect_correlated_mismatches(specialties, equipment)
            
            if flags:
                flagged_facilities.append({
                    'name': row['name'],
                    'flags': flags
                })
        
        evidence = [f"{f['name']}: {f['flags'][0]}" for f in flagged_facilities[:5]]
        
        return QueryResult(
            answer=f"Found {len(flagged_facilities)} specialty-equipment mismatches (things that shouldn't move together)",
            evidence=evidence,
            anomaly_flags=[f"{len(flagged_facilities)} potential misrepresentations"],
            confidence=0.85,
            agent_used="medical_reasoning"
        )
    
    def generate_intervention_plan(self, region: str = None, budget: int = 1000000) -> QueryResult:
        """Planning system: Generate intervention recommendations"""
        reasoning_steps = []
        citations = []
        
        gaps = []
        critical_procedures = ['icu', 'dialysis', 'cardiac surgery', 'neurosurgery']
        
        for proc in critical_procedures:
            facilities_with_proc = self.df[
                self.df['procedure'].apply(
                    lambda x: any(proc in str(p).lower() for p in x) if x else False
                )
            ]
            
            if region:
                facilities_with_proc = facilities_with_proc[
                    facilities_with_proc['address_stateOrRegion'] == region
                ]
            
            if len(facilities_with_proc) < 3:
                gaps.append({
                    'procedure': proc,
                    'current_facilities': len(facilities_with_proc),
                    'estimated_cost': 500000 if 'surgery' in proc else 200000
                })
        
        recommendations = []
        remaining_budget = budget
        
        for gap in sorted(gaps, key=lambda x: x['estimated_cost']):
            if remaining_budget >= gap['estimated_cost']:
                recommendations.append(
                    f"Priority {len(recommendations)+1}: Establish {gap['procedure']} capability "
                    f"(${gap['estimated_cost']:,}) - Currently only {gap['current_facilities']} facilities"
                )
                remaining_budget -= gap['estimated_cost']
        
        return QueryResult(
            answer=f"Generated intervention plan for {region or 'Ghana'} with ${budget:,} budget",
            evidence=recommendations if recommendations else ["All critical procedures adequately covered"],
            anomaly_flags=[f"${remaining_budget:,} remaining budget"],
            confidence=0.85,
            agent_used="planning_system"
        )
    
    def _handle_facility_lookup_query(self, query: str) -> QueryResult:
        """Handle facility-specific queries"""
        quoted = re.findall(r'"([^"]*)"', query)
        if quoted:
            search_term = quoted[0]
        else:
            skip_words = {'what', 'does', 'which', 'where', 'how', 'the', 'a', 'an', 'is', 'are', 'offer', 'provide', 'have', 'services'}
            words = query.split()
            facility_name_candidates = [w for w in words if w[0].isupper() and w.lower() not in skip_words and len(w) > 2]
            
            if not facility_name_candidates:
                return QueryResult(
                    answer="Could not identify facility name. Try using quotes.",
                    evidence=[],
                    anomaly_flags=[],
                    confidence=0.3,
                    agent_used="vector_search"
                )
            
            search_term = ' '.join(facility_name_candidates)
        
        matching = self.df[self.df['name'].str.contains(search_term, case=False, na=False, regex=False)]
        
        if matching.empty:
            return QueryResult(
                answer=f"No facilities found matching '{search_term}'",
                evidence=[],
                anomaly_flags=[],
                confidence=0.5,
                agent_used="vector_search"
            )
        
        facility = matching.iloc[0]
        specialties = facility.get('specialties', [])
        procedures = facility.get('procedure', [])
        
        return QueryResult(
            answer=f"{facility['name']} offers {len(specialties)} specialties and {len(procedures)} procedures",
            evidence=[
                f"Specialties: {', '.join(specialties[:5])}" if specialties else "No specialty data",
                f"Sample procedures: {', '.join([str(p)[:50] for p in procedures[:3]])}" if procedures else "No procedure data"
            ],
            anomaly_flags=[],
            confidence=0.9,
            agent_used="vector_search"
        )
    
    def _handle_comparative_query(self, query: str) -> QueryResult:
        """Handle regional comparison"""
        return QueryResult(
            answer="Comparative query - implementation in progress",
            evidence=[],
            anomaly_flags=[],
            confidence=0.5,
            agent_used="structured_query"
        )
    
    def _handle_geospatial_query(self, query: str) -> QueryResult:
        """Handle distance-based queries"""
        return QueryResult(
            answer="Geospatial query - requires coordinate data",
            evidence=[],
            anomaly_flags=["Lat/long data not available"],
            confidence=0.4,
            agent_used="geospatial"
        )


if __name__ == "__main__":
    print("🏥 VF Agent System - OpenAI Enhanced")
    print("="*60)
    
    if OPENAI_AVAILABLE:
        print("✅ OpenAI integration available")
        if os.getenv('OPENAI_API_KEY'):
            print("✅ API key detected")
        else:
            print("⚠️  Set OPENAI_API_KEY for AI-powered queries")
    else:
        print("⚠️  OpenAI not available (pip install openai)")
    
    print()
    
    possible_paths = [
        "Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv",
        "data/Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv",
        "../Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv",
    ]
    
    csv_path = None
    for path in possible_paths:
        if os.path.exists(path):
            csv_path = path
            break
    
    if csv_path is None:
        print("❌ CSV file not found")
        exit(1)
    
    print(f"📂 Using: {csv_path}")
    agent = VFAgentSystem(csv_path)
    print(f"✅ Loaded {len(agent.df):,} facilities\n")
    
    # Test queries
    test_queries = [
        "How many hospitals have cardiology?",
        "Where are cold spots for critical procedures?",
    ]
    
    for query in test_queries:
        print(f"Q: {query}")
        result = agent.route_query(query)
        print(f"A: {result.answer}")
        print(f"Agent: {result.agent_used} | Confidence: {result.confidence:.0%}\n")