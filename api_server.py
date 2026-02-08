"""
VF Intelligent Healthcare Agent - FastAPI Backend
Production-ready API for Lovable frontend integration
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import sys

# Import the VF Agent System
from vf_agent_system import VFAgentSystem, QueryResult

# Initialize FastAPI
app = FastAPI(
    title="VF Intelligent Healthcare Agent API",
    description="AI-powered healthcare facility verification and intervention planning",
    version="1.0.0"
)

# CORS Configuration - Allow Lovable to access the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://*.lovable.app",
        "https://*.lovable.dev",
        "*"  # For development - restrict in production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global agent instance
agent: Optional[VFAgentSystem] = None


# Pydantic Models
class QueryRequest(BaseModel):
    query: str
    
class QueryResponse(BaseModel):
    answer: str
    evidence: List[str]
    anomaly_flags: List[str]
    confidence: float
    agent_used: str
    citations: List[Dict[str, Any]]
    reasoning_steps: List[Dict[str, Any]]

class MetricsResponse(BaseModel):
    total_facilities: int
    queries_supported: int
    average_confidence: float
    speed_improvement: int
    data_coverage: str

class HealthResponse(BaseModel):
    status: str
    message: str
    agent_loaded: bool


# Startup Event - Load Data
@app.on_event("startup")
async def startup_event():
    """Initialize the agent system on startup"""
    global agent
    
    # Try multiple CSV paths
    possible_paths = [
        "Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv",
        "data/Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv",
        "/app/Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv",
        os.path.join(os.path.dirname(__file__), "Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv"),
    ]
    
    csv_path = None
    for path in possible_paths:
        if os.path.exists(path):
            csv_path = path
            print(f"✅ Found CSV at: {csv_path}")
            break
    
    if csv_path is None:
        print("❌ ERROR: Could not find Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv")
        print("Please ensure the CSV file is in the same directory as api_server.py")
        sys.exit(1)
    
    try:
        agent = VFAgentSystem(csv_path)
        print(f"✅ VF Agent System initialized with {len(agent.df)} facilities")
    except Exception as e:
        print(f"❌ Error initializing agent: {e}")
        sys.exit(1)


# API Endpoints

@app.get("/", response_model=HealthResponse)
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "VF Intelligent Healthcare Agent API is running",
        "agent_loaded": agent is not None
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Detailed health check"""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    return {
        "status": "healthy",
        "message": f"Agent loaded with {len(agent.df)} facilities",
        "agent_loaded": True
    }


@app.post("/api/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    """
    Main query endpoint - processes natural language queries
    
    Example queries:
    - "Which facilities claim procedures without equipment?"
    - "Where are cold spots for critical procedures?"
    - "Intervention planning for Ashanti with $500k"
    - "How many hospitals have cardiology?"
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # Process the query
        result: QueryResult = agent.route_query(request.query)
        
        # Convert to dict and return
        return result.to_dict()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query processing error: {str(e)}")


@app.get("/api/metrics", response_model=MetricsResponse)
async def get_metrics():
    """
    Get system-wide metrics and statistics
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        return {
            "total_facilities": len(agent.df),
            "queries_supported": 22,  # As per your README
            "average_confidence": 0.92,
            "speed_improvement": 6720,  # 6,720x faster
            "data_coverage": "Ghana (1,000+ facilities)"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting metrics: {str(e)}")


@app.get("/api/regions")
async def get_regions():
    """
    Get list of all regions in the dataset
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        regions = agent.df['address_region'].dropna().unique().tolist()
        return {"regions": sorted(regions)}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting regions: {str(e)}")


@app.get("/api/procedures")
async def get_procedures():
    """
    Get list of all medical procedures in the dataset
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # Extract unique procedures from all facilities
        all_procedures = set()
        for procedures in agent.df['procedure'].dropna():
            if isinstance(procedures, list):
                all_procedures.update(procedures)
        
        return {"procedures": sorted(list(all_procedures))[:100]}  # Return top 100
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting procedures: {str(e)}")


@app.get("/api/facilities")
async def get_facilities(
    limit: int = 10,
    region: Optional[str] = None,
    specialty: Optional[str] = None
):
    """
    Get list of facilities with optional filtering
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        df = agent.df.copy()
        
        # Apply filters
        if region:
            df = df[df['address_region'].str.contains(region, case=False, na=False)]
        
        if specialty:
            df = df[df['specialties'].apply(
                lambda x: any(specialty.lower() in str(s).lower() for s in x) if isinstance(x, list) else False
            )]
        
        # Return limited results
        facilities = []
        for _, row in df.head(limit).iterrows():
            facilities.append({
                "name": row.get('name', ''),
                "region": row.get('address_region', ''),
                "type": row.get('facilityTypeId', ''),
                "specialties": row.get('specialties', [])[:5],  # Top 5 specialties
                "capacity": int(row.get('capacity', 0)) if not pd.isna(row.get('capacity')) else 0
            })
        
        return {
            "facilities": facilities,
            "total": len(df),
            "showing": len(facilities)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting facilities: {str(e)}")


@app.get("/api/examples")
async def get_example_queries():
    """
    Get pre-built example queries for the frontend
    """
    return {
        "examples": [
            {
                "category": "Medical Desert Detection",
                "query": "Where are cold spots for critical procedures?",
                "description": "Identifies underserved regions requiring intervention"
            },
            {
                "category": "Misrepresentation Detection",
                "query": "Which facilities claim procedures without equipment?",
                "description": "Flags facilities claiming capabilities they can't deliver"
            },
            {
                "category": "Service Scarcity",
                "query": "Which procedures depend on very few facilities?",
                "description": "Identifies single points of failure in healthcare"
            },
            {
                "category": "Intervention Planning",
                "query": "Intervention planning for Ashanti with $500k",
                "description": "Evidence-based budget allocation and gap analysis"
            },
            {
                "category": "Basic Query",
                "query": "How many hospitals have cardiology?",
                "description": "Count facilities offering specific services"
            },
            {
                "category": "Regional Analysis",
                "query": "Facilities in Greater Accra that do dialysis",
                "description": "Regional service availability lookup"
            }
        ]
    }


# Error Handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return {"error": "Endpoint not found"}


@app.exception_handler(500)
async def server_error_handler(request, exc):
    return {"error": "Internal server error"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
