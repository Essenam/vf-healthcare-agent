"""
Enhanced VF Healthcare Agent Features
Geospatial Analysis, Trust Scoring, Compliance Auditing
"""

import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2
from typing import Dict, List, Tuple
from dataclasses import dataclass

# Ghana Region Coordinates and Population Data
GHANA_REGIONS = {
    'Greater Accra': {'lat': 5.6037, 'lon': -0.1870, 'population': 5455692},
    'Ashanti': {'lat': 6.7500, 'lon': -1.6167, 'population': 5792187},
    'Western': {'lat': 5.5333, 'lon': -2.3000, 'population': 2060585},
    'Eastern': {'lat': 6.1667, 'lon': -0.8667, 'population': 2916207},
    'Northern': {'lat': 9.4000, 'lon': -0.8400, 'population': 2479461},
    'Central': {'lat': 5.1500, 'lon': -1.2500, 'population': 2859821},
    'Volta': {'lat': 6.5833, 'lon': 0.4500, 'population': 2589297},
    'Upper East': {'lat': 10.7167, 'lon': -0.9833, 'population': 1301491},
    'Upper West': {'lat': 10.3167, 'lon': -2.3167, 'population': 897741},
    'Brong Ahafo': {'lat': 7.7667, 'lon': -1.8667, 'population': 2596187},
    'Bono': {'lat': 7.7500, 'lon': -2.5000, 'population': 1208649},
    'Ahafo': {'lat': 7.0667, 'lon': -2.3000, 'population': 563893},
    'Savannah': {'lat': 9.0833, 'lon': -1.8167, 'population': 500000},
    'North East': {'lat': 10.5000, 'lon': -0.3667, 'population': 500000},
    'Oti': {'lat': 7.9167, 'lon': 0.0333, 'population': 500000},
    'Western North': {'lat': 6.2000, 'lon': -2.7500, 'population': 500000}
}

@dataclass
class TrustScore:
    """Trust score for a facility"""
    score: int
    level: str
    inconsistencies: int
    evidence: List[str]

@dataclass
class CatchmentAnalysis:
    """Catchment area analysis results"""
    total_population: int
    covered_population: int
    uncovered_population: int
    coverage_percentage: float
    facilities_in_range: int
    critical_gaps: List[str]

@dataclass
class ComplianceFlag:
    """Compliance audit flag"""
    category: str
    severity: str
    issue: str
    recommendation: str


def geocode_facility(facility_row: pd.Series) -> Tuple[float, float]:
    """
    Assign coordinates to facility based on region
    Adds small random offset for visualization
    """
    import random
    
    region = facility_row.get('address_stateOrRegion', '')
    
    # Normalize region name
    region = str(region).strip()
    
    if region in GHANA_REGIONS:
        base_coords = GHANA_REGIONS[region]
        # Add small random offset (±0.1 degrees ≈ 11km)
        lat = base_coords['lat'] + random.uniform(-0.1, 0.1)
        lon = base_coords['lon'] + random.uniform(-0.1, 0.1)
        return lat, lon
    
    # Try partial matching
    for known_region, coords in GHANA_REGIONS.items():
        if known_region.lower() in region.lower():
            lat = coords['lat'] + random.uniform(-0.1, 0.1)
            lon = coords['lon'] + random.uniform(-0.1, 0.1)
            return lat, lon
    
    return None, None


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two points in kilometers
    Using Haversine formula
    """
    R = 6371  # Earth radius in km
    
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    
    return R * c


def calculate_trust_score(facility: pd.Series, validation_rules) -> TrustScore:
    """
    Calculate trust score for a facility based on claim-evidence consistency
    
    Trust Score = 100 - (inconsistencies * 10)
    """
    procedures = facility.get('procedure', [])
    equipment = facility.get('equipment', [])
    
    if not procedures:
        return TrustScore(
            score=50,
            level="UNKNOWN",
            inconsistencies=0,
            evidence=["No procedures listed"]
        )
    
    # Validate procedure-equipment consistency
    inconsistencies = validation_rules.validate_procedure_equipment(procedures, equipment)
    
    # Calculate score
    score = max(0, min(100, 100 - (len(inconsistencies) * 10)))
    
    # Determine level
    if score >= 80:
        level = "HIGH"
    elif score >= 50:
        level = "MEDIUM"
    else:
        level = "LOW"
    
    evidence = []
    if len(inconsistencies) == 0:
        evidence.append("All claimed procedures have supporting equipment")
    else:
        evidence.extend(inconsistencies[:3])  # Top 3 issues
    
    return TrustScore(
        score=score,
        level=level,
        inconsistencies=len(inconsistencies),
        evidence=evidence
    )


def simulate_catchment_coverage(facility_df: pd.DataFrame, radius_km: float = 5) -> Dict[str, CatchmentAnalysis]:
    """
    Simulate catchment area coverage for facilities
    Identifies populations outside service zones
    """
    coverage_map = {}
    
    for region, region_data in GHANA_REGIONS.items():
        # Get facilities in this region
        region_facilities = facility_df[
            facility_df['address_stateOrRegion'].str.contains(region, case=False, na=False)
        ]
        
        # Count facilities within radius of region center
        facilities_in_range = 0
        
        for idx, facility in region_facilities.iterrows():
            if pd.notna(facility.get('latitude')) and pd.notna(facility.get('longitude')):
                dist = haversine_distance(
                    region_data['lat'], region_data['lon'],
                    facility['latitude'], facility['longitude']
                )
                
                if dist <= radius_km:
                    facilities_in_range += 1
        
        # Calculate coverage (assume need 5 facilities per region for full coverage)
        target_facilities = 5
        coverage_ratio = min(1.0, facilities_in_range / target_facilities)
        covered_population = int(region_data['population'] * coverage_ratio)
        uncovered_population = region_data['population'] - covered_population
        
        # Identify critical gaps
        critical_gaps = []
        if uncovered_population > 10000:
            critical_gaps.append(f"{uncovered_population:,} people outside service zones")
        if facilities_in_range == 0:
            critical_gaps.append("Zero facilities within radius")
        elif facilities_in_range < 3:
            critical_gaps.append(f"Only {facilities_in_range} facilities (need {target_facilities})")
        
        coverage_map[region] = CatchmentAnalysis(
            total_population=region_data['population'],
            covered_population=covered_population,
            uncovered_population=uncovered_population,
            coverage_percentage=coverage_ratio * 100,
            facilities_in_range=facilities_in_range,
            critical_gaps=critical_gaps
        )
    
    return coverage_map


def audit_infrastructure_compliance(facility_df: pd.DataFrame) -> List[Dict]:
    """
    Audit facilities for infrastructure compliance
    Based on 2024 National Healthcare Standards
    """
    # Define critical infrastructure requirements
    CRITICAL_EQUIPMENT = {
        'backup_power': ['generator', 'backup power', 'ups', 'uninterruptible power', 'standby power'],
        'water_supply': ['water tank', 'water supply', 'borehole', 'water system', 'water treatment'],
        'waste_management': ['incinerator', 'waste disposal', 'autoclave', 'waste management'],
        'emergency_equipment': ['defibrillator', 'ventilator', 'oxygen', 'emergency kit']
    }
    
    CRITICAL_PROCEDURES = ['surgery', 'icu', 'intensive care', 'emergency', 'dialysis', 
                          'cardiac', 'neurosurgery', 'operating', 'theatre']
    
    audit_results = []
    
    for idx, facility in facility_df.iterrows():
        equipment = facility.get('equipment', [])
        equipment_str = ' '.join([str(e).lower() for e in equipment]) if equipment else ''
        
        procedures = facility.get('procedure', [])
        procedures_str = ' '.join([str(p).lower() for p in procedures]) if procedures else ''
        
        facility_audit = {
            'name': facility['name'],
            'region': facility.get('address_stateOrRegion', 'Unknown'),
            'type': facility.get('facilityTypeId', 'Unknown'),
            'flags': []
        }
        
        # Check if facility has critical procedures
        has_critical_procedures = any(
            proc in procedures_str for proc in CRITICAL_PROCEDURES
        )
        
        # 1. Backup Power Check (CRITICAL if has critical procedures)
        has_backup_power = any(kw in equipment_str for kw in CRITICAL_EQUIPMENT['backup_power'])
        
        if has_critical_procedures and not has_backup_power:
            facility_audit['flags'].append(ComplianceFlag(
                category='Backup Power Generation',
                severity='CRITICAL',
                issue='Claims critical procedures without backup power infrastructure',
                recommendation='Install backup generator system (minimum 100kW for critical services)'
            ))
        
        # 2. Water Supply Check
        has_water = any(kw in equipment_str for kw in CRITICAL_EQUIPMENT['water_supply'])
        
        if not has_water and len(procedures) > 0:
            severity = 'CRITICAL' if has_critical_procedures else 'HIGH'
            facility_audit['flags'].append(ComplianceFlag(
                category='Water Supply',
                severity=severity,
                issue='No water supply infrastructure documented',
                recommendation='Install water storage system with minimum 5000L capacity'
            ))
        
        # 3. Waste Management Check
        has_waste_mgmt = any(kw in equipment_str for kw in CRITICAL_EQUIPMENT['waste_management'])
        
        if has_critical_procedures and not has_waste_mgmt:
            facility_audit['flags'].append(ComplianceFlag(
                category='Waste Management',
                severity='HIGH',
                issue='Critical procedures without proper waste management system',
                recommendation='Install medical waste incinerator and disposal protocols'
            ))
        
        # 4. Emergency Equipment Check
        has_emergency = any(kw in equipment_str for kw in CRITICAL_EQUIPMENT['emergency_equipment'])
        
        if 'emergency' in procedures_str and not has_emergency:
            facility_audit['flags'].append(ComplianceFlag(
                category='Emergency Equipment',
                severity='CRITICAL',
                issue='Claims emergency services without emergency equipment',
                recommendation='Equip emergency department with defibrillator, ventilator, oxygen supply'
            ))
        
        # Add to results if flagged
        if facility_audit['flags']:
            audit_results.append(facility_audit)
    
    return audit_results


def calculate_impact_metrics(current_facilities: int, investment: int, 
                            cost_per_facility: int = 200000) -> Dict:
    """
    Calculate projected impact of infrastructure investment
    """
    new_facilities = investment // cost_per_facility
    projected_facilities = current_facilities + new_facilities
    
    # Assume each facility serves 10,000 people on average
    current_coverage = current_facilities * 10000
    projected_coverage = projected_facilities * 10000
    
    # Estimate lives impacted (conservative: 1% of served population per year)
    lives_impacted = int((projected_coverage - current_coverage) * 0.01)
    
    return {
        'current_facilities': current_facilities,
        'new_facilities': new_facilities,
        'projected_facilities': projected_facilities,
        'current_coverage': current_coverage,
        'projected_coverage': projected_coverage,
        'coverage_increase_pct': ((projected_facilities - current_facilities) / max(current_facilities, 1)) * 100,
        'lives_impacted': lives_impacted,
        'cost_per_life': investment / max(lives_impacted, 1)
    }


def generate_regional_comparison(df: pd.DataFrame, region1: str, region2: str) -> pd.DataFrame:
    """
    Generate head-to-head comparison between two regions
    """
    r1_facilities = df[df['address_stateOrRegion'].str.contains(region1, case=False, na=False)]
    r2_facilities = df[df['address_stateOrRegion'].str.contains(region2, case=False, na=False)]
    
    def count_procedure(facilities_df, procedure_keyword):
        return len(facilities_df[
            facilities_df['procedure'].apply(
                lambda x: any(procedure_keyword in str(p).lower() for p in x) if x else False
            )
        ])
    
    comparison = {
        'Metric': ['Total Facilities', 'ICU Facilities', 'Dialysis Centers', 
                  'Surgery Capable', 'Average Procedures'],
        region1: [
            len(r1_facilities),
            count_procedure(r1_facilities, 'icu'),
            count_procedure(r1_facilities, 'dialysis'),
            count_procedure(r1_facilities, 'surgery'),
            r1_facilities['procedure'].apply(lambda x: len(x) if x else 0).mean()
        ],
        region2: [
            len(r2_facilities),
            count_procedure(r2_facilities, 'icu'),
            count_procedure(r2_facilities, 'dialysis'),
            count_procedure(r2_facilities, 'surgery'),
            r2_facilities['procedure'].apply(lambda x: len(x) if x else 0).mean()
        ]
    }
    
    return pd.DataFrame(comparison)


if __name__ == "__main__":
    print("Enhanced VF Healthcare Agent Features Module")
    print("Features: Geospatial Analysis, Trust Scoring, Compliance Auditing")
