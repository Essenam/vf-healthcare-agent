"""
VF Agent System - Interactive Demo
Streamlit interface for NGOs and healthcare coordinators
WITH CITATION TRACKING AND REASONING TRANSPARENCY
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from vf_agent_system import VFAgentSystem, QueryResult
import json

# Page config
st.set_page_config(
    page_title="VF Intelligent Healthcare Agent",
    page_icon="🏥",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .anomaly-flag {
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 0.75rem;
        margin: 0.5rem 0;
    }
    .evidence-item {
        background-color: #e7f3ff;
        border-left: 4px solid #2196F3;
        padding: 0.75rem;
        margin: 0.5rem 0;
    }
    .citation-box {
        background-color: #f0f7ff;
        border-left: 4px solid #4CAF50;
        padding: 0.5rem;
        margin: 0.3rem 0;
        font-size: 0.9rem;
    }
    .reasoning-step {
        background-color: #fff8e1;
        border-left: 4px solid #FF9800;
        padding: 0.5rem;
        margin: 0.3rem 0;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'agent' not in st.session_state:
    with st.spinner('Loading healthcare facility data...'):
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
            st.error("❌ Could not find Virtue_Foundation_Ghana_v0_3_-_Sheet1.csv")
            st.error("Please ensure the CSV file is in the same directory as this script")
            st.stop()
        
        st.session_state.agent = VFAgentSystem(csv_path)
        st.session_state.query_history = []

# Initialize current_query in session state
if 'current_query' not in st.session_state:
    st.session_state.current_query = ''

agent = st.session_state.agent

# Header
st.markdown('<div class="main-header">🏥 VF Intelligent Healthcare Agent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Reduce time to lifesaving treatment by 100× through intelligent document parsing and medical reasoning</div>',
    unsafe_allow_html=True
)

# Sidebar
with st.sidebar:
    st.header("About This System")
    st.markdown("""
    **Architecture:**
    - 🧠 Supervisor Agent (routing)
    - 📊 Structured Query Tool (SQL-like)
    - 🔍 Vector Search (semantic lookup)
    - ⚕️ Medical Reasoning Agent (validation)
    - 📋 Planning System (interventions)
    
    **Features:**
    - 📌 Citation tracking
    - 🔬 Step-by-step reasoning
    - 📊 Transparent decision-making
    
    **Built for:**
    - Virtue Foundation
    - Global healthcare coordination
    - Medical desert identification
    - Facility verification
    """)
    
    st.divider()
    
    st.header("Quick Stats")
    total_facilities = len(agent.df)
    facilities_with_equipment = len(agent.df[agent.df['equipment'].apply(lambda x: len(x) > 0 if x else False)])
    facilities_with_procedures = len(agent.df[agent.df['procedure'].apply(lambda x: len(x) > 0 if x else False)])
    
    st.metric("Total Facilities", f"{total_facilities:,}")
    st.metric("With Equipment Data", f"{facilities_with_equipment:,}")
    st.metric("With Procedure Data", f"{facilities_with_procedures:,}")

# Main content tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "🔍 Ask Questions",
    "🎯 Pre-Built Demos",
    "📊 Data Explorer",
    "🏆 Impact Metrics"
])

with tab1:
    st.header("Natural Language Query Interface")
    st.markdown("Ask questions about healthcare facilities in Ghana. The agent will route your query to the appropriate sub-agent.")
    
    # Example queries
    st.markdown("**Example queries:**")
    example_queries = [
        "How many hospitals have cardiology?",
        "Which facilities claim cataract surgery but lack required equipment?",
        "Which facilities have unrealistic breadth of procedures?",
        "How many facilities offer dialysis?"
    ]
    
    # Callback function to update query
    def set_example_query(query_text):
        st.session_state.current_query = query_text
    
    # Display example buttons with callbacks
    cols = st.columns(2)
    for i, example in enumerate(example_queries):
        with cols[i % 2]:
            st.button(
                example, 
                key=f"example_{i}",
                on_click=set_example_query,
                args=(example,)
            )
    
    # Query input
    query = st.text_area(
        "Enter your question:",
        value=st.session_state.current_query,
        placeholder="e.g., How many facilities offer ophthalmology services?",
        height=100
    )
    
    if st.button("🚀 Ask Agent", type="primary"):
        if query:
            # Update session state
            st.session_state.current_query = query
            
            with st.spinner('Agent processing query...'):
                result = agent.route_query(query)
                
                # Display results
                st.success("✅ Query Complete")
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown("### Answer")
                    st.markdown(f"**{result.answer}**")
                    
                    if result.evidence:
                        st.markdown("### Evidence")
                        for evidence in result.evidence:
                            st.markdown(f'<div class="evidence-item">📌 {evidence}</div>', unsafe_allow_html=True)
                    
                    if result.anomaly_flags:
                        st.markdown("### ⚠️ Anomaly Flags")
                        for flag in result.anomaly_flags:
                            st.markdown(f'<div class="anomaly-flag">🚩 {flag}</div>', unsafe_allow_html=True)
                    
                    # Show citations
                    if hasattr(result, 'citations') and result.citations:
                        st.markdown("### 📚 Citations (Data Points Used)")
                        with st.expander(f"View {len(result.citations)} citations", expanded=False):
                            for i, citation in enumerate(result.citations[:10], 1):
                                st.markdown(
                                    f'<div class="citation-box">'
                                    f'<strong>Citation {i}:</strong> {citation.facility_name}<br/>'
                                    f'<strong>Field:</strong> {citation.data_field}<br/>'
                                    f'<strong>Value:</strong> {str(citation.value)[:100]}...<br/>'
                                    f'<strong>Row:</strong> {citation.row_index}'
                                    f'</div>',
                                    unsafe_allow_html=True
                                )
                    
                    # Show reasoning steps
                    if hasattr(result, 'reasoning_steps') and result.reasoning_steps:
                        st.markdown("### 🔬 Reasoning Process")
                        with st.expander(f"View {len(result.reasoning_steps)} reasoning steps", expanded=False):
                            for step in result.reasoning_steps:
                                st.markdown(
                                    f'<div class="reasoning-step">'
                                    f'<strong>Step {step.step_number}:</strong> {step.action}<br/>'
                                    f'<strong>Data Used:</strong> {len(step.data_used)} data points<br/>'
                                    f'<strong>Result:</strong> {step.result}'
                                    f'</div>',
                                    unsafe_allow_html=True
                                )
                
                with col2:
                    st.markdown("### Metadata")
                    st.markdown(f'<div class="metric-card"><strong>Agent Used:</strong><br/>{result.agent_used}</div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="metric-card"><strong>Confidence:</strong><br/>{result.confidence:.1%}</div>', unsafe_allow_html=True)
                    
                    if hasattr(result, 'citations'):
                        st.markdown(f'<div class="metric-card"><strong>Citations:</strong><br/>{len(result.citations)} data points</div>', unsafe_allow_html=True)
                    if hasattr(result, 'reasoning_steps'):
                        st.markdown(f'<div class="metric-card"><strong>Reasoning Steps:</strong><br/>{len(result.reasoning_steps)} steps</div>', unsafe_allow_html=True)
                
                # Add to history
                st.session_state.query_history.append({
                    'query': query,
                    'result': result.to_dict()
                })
        else:
            st.warning("⚠️ Please enter a question!")

with tab2:
    st.header("Pre-Built Demos: High-Impact Use Cases")
    
    demo_option = st.selectbox(
        "Select a demo to run automatically:",
        [
            "Demo 1: Medical Desert Detection",
            "Demo 2: Equipment-Procedure Mismatch",
            "Demo 3: Critical Service Scarcity",
            "Demo 4: Intervention Planning"
        ]
    )
    
    # Auto-run based on selection (no "Run Demo" button needed)
    if demo_option == "Demo 2: Equipment-Procedure Mismatch":
        st.markdown("## 🔍 Equipment-Procedure Validation Results")
        
        with st.spinner('Analyzing procedure-equipment consistency...'):
            result = agent._detect_procedure_equipment_mismatch()
            
            st.markdown(f"**{result.answer}**")
            
            st.markdown("### Top Inconsistencies Found:")
            for i, evidence in enumerate(result.evidence, 1):
                st.markdown(f"{i}. {evidence}")
            
            if hasattr(result, 'citations') and result.citations:
                st.markdown(f"### 📚 {len(result.citations)} Facilities Analyzed")
                with st.expander("View data sources"):
                    for citation in result.citations[:5]:
                        st.info(f"**{citation.facility_name}**: {citation.value}")
            
            if hasattr(result, 'reasoning_steps') and result.reasoning_steps:
                st.markdown("### 🔬 Analysis Process")
                for step in result.reasoning_steps:
                    st.markdown(f"**Step {step.step_number}:** {step.action} → {step.result}")
            
            st.markdown("### Impact")
            st.info("""
            **Why this matters:**
            - Prevents patients from traveling to facilities that can't perform needed procedures
            - Identifies facilities needing equipment donations
            - Helps NGOs prioritize resource allocation
            - Reduces wasted time in medical emergencies by 100×
            """)
    
    elif demo_option == "Demo 3: Critical Service Scarcity":
        st.markdown("## 🏥 Critical Service Scarcity Analysis")
        
        critical_procedures = [
            'icu', 'intensive care', 'dialysis', 'cardiac surgery', 
            'neurosurgery', 'transplant', 'cataract'
        ]
        
        scarcity_data = []
        for proc in critical_procedures:
            matching = agent.df[
                agent.df['procedure'].apply(
                    lambda x: any(proc.lower() in str(p).lower() for p in x) if x else False
                )
            ]
            scarcity_data.append({
                'Procedure': proc.title(),
                'Facilities': len(matching),
                'Coverage': 'Critical' if len(matching) < 5 else 'Limited' if len(matching) < 20 else 'Adequate'
            })
        
        scarcity_df = pd.DataFrame(scarcity_data)
        
        fig = px.bar(
            scarcity_df,
            x='Procedure',
            y='Facilities',
            color='Coverage',
            title='Critical Procedure Availability in Ghana',
            color_discrete_map={'Critical': '#d32f2f', 'Limited': '#ffa726', 'Adequate': '#66bb6a'}
        )
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("### Critical Findings:")
        critical_items = scarcity_df[scarcity_df['Coverage'] == 'Critical']
        if len(critical_items) > 0:
            for _, row in critical_items.iterrows():
                st.error(f"⚠️ **{row['Procedure']}**: Only {row['Facilities']} facilities in entire country")
    
    elif demo_option == "Demo 4: Intervention Planning":
        st.markdown("## 📋 Healthcare Intervention Planning")
        st.info("Generate evidence-based intervention recommendations")
        
        # Input controls
        col1, col2 = st.columns(2)
        with col1:
            valid_regions = [r for r in agent.df['address_stateOrRegion'].dropna().unique() 
                            if str(r).lower() not in ['nan', 'null', 'none', '']]
            regions = ["All Ghana"] + sorted(valid_regions)
            selected_region = st.selectbox("Region", regions)
        
        with col2:
            budget = st.number_input("Budget ($)", min_value=100000, value=1000000, step=100000)
        
        # Auto-run the plan
        region = None if selected_region == "All Ghana" else selected_region
        
        try:
            with st.spinner("🔄 Generating plan..."):
                result = agent.generate_intervention_plan(region, budget)
                
                st.success(result.answer)
                
                st.markdown("### 📋 Recommended Interventions:")
                if result.evidence:
                    for i, rec in enumerate(result.evidence, 1):
                        st.info(f"{i}. {rec}")
                else:
                    st.success("✅ All critical procedures adequately covered!")
                
                if result.anomaly_flags:
                    st.warning(f"💰 {result.anomaly_flags[0]}")
                
                if hasattr(result, 'citations') and result.citations:
                    with st.expander(f"📚 {len(result.citations)} facility data sources"):
                        for citation in result.citations[:10]:
                            st.text(f"• {citation.facility_name}: {citation.value}")
                
                if hasattr(result, 'reasoning_steps') and result.reasoning_steps:
                    with st.expander("🔬 Planning Process"):
                        for step in result.reasoning_steps:
                            st.markdown(f"**Step {step.step_number}:** {step.action}")
                            st.caption(f"→ {step.result}")
        
        except Exception as e:
            st.error(f"❌ Error: {type(e).__name__}")
            st.code(str(e))
    
    elif demo_option == "Demo 1: Medical Desert Detection":
        st.markdown("## 🌍 Medical Desert Detection")
        st.info("Identifying underserved regions")
        
        regional_counts = agent.df.groupby('address_stateOrRegion').size().reset_index(name='count')
        regional_counts = regional_counts.sort_values('count', ascending=False).head(10)
        
        fig = px.bar(
            regional_counts,
            x='address_stateOrRegion',
            y='count',
            title='Facility Distribution by Region',
            labels={'address_stateOrRegion': 'Region', 'count': 'Number of Facilities'}
        )
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.header("Data Explorer")
    
    with st.expander("🔍 Filter Options", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            facility_type = st.multiselect(
                "Facility Type",
                options=agent.df['facilityTypeId'].dropna().unique().tolist(),
                default=[]
            )
        
        with col2:
            regions = st.multiselect(
                "Region",
                options=sorted(agent.df['address_stateOrRegion'].dropna().unique().tolist()),
                default=[]
            )
        
        with col3:
            cities = st.multiselect(
                "City",
                options=sorted(agent.df['address_city'].dropna().unique().tolist()),
                default=[]
            )
        
        with col4:
            operator_type = st.multiselect(
                "Operator Type",
                options=agent.df['operatorTypeId'].dropna().unique().tolist(),
                default=[]
            )
        
        col5, col6, col7, col8 = st.columns(4)
        
        with col5:
            min_capacity = st.number_input("Min Capacity", min_value=0, value=0)
        
        with col6:
            max_capacity = st.number_input("Max Capacity", min_value=0, value=1000)
        
        with col7:
            has_equipment = st.selectbox("Has Equipment?", ["All", "Yes", "No"])
        
        with col8:
            has_procedures = st.selectbox("Has Procedures?", ["All", "Yes", "No"])
    
    # Apply filters
    filtered_df = agent.df.copy()
    
    if facility_type:
        filtered_df = filtered_df[filtered_df['facilityTypeId'].isin(facility_type)]
    
    if regions:
        filtered_df = filtered_df[filtered_df['address_stateOrRegion'].isin(regions)]
    
    if cities:
        filtered_df = filtered_df[filtered_df['address_city'].isin(cities)]
    
    if operator_type:
        filtered_df = filtered_df[filtered_df['operatorTypeId'].isin(operator_type)]
    
    if min_capacity > 0:
        filtered_df = filtered_df[filtered_df['capacity'] >= min_capacity]
    
    if max_capacity < 1000:
        filtered_df = filtered_df[filtered_df['capacity'] <= max_capacity]
    
    if has_equipment == "Yes":
        filtered_df = filtered_df[filtered_df['equipment'].apply(lambda x: len(x) > 0 if x else False)]
    elif has_equipment == "No":
        filtered_df = filtered_df[filtered_df['equipment'].apply(lambda x: len(x) == 0 if isinstance(x, list) else True)]
    
    if has_procedures == "Yes":
        filtered_df = filtered_df[filtered_df['procedure'].apply(lambda x: len(x) > 0 if x else False)]
    elif has_procedures == "No":
        filtered_df = filtered_df[filtered_df['procedure'].apply(lambda x: len(x) == 0 if isinstance(x, list) else True)]
    
    st.markdown(f"**Showing {len(filtered_df):,} facilities**")
    
    display_cols = ['name', 'facilityTypeId', 'address_city', 'address_stateOrRegion', 
                   'specialties', 'capacity', 'operatorTypeId']
    available_cols = [col for col in display_cols if col in filtered_df.columns]
    
    st.dataframe(
        filtered_df[available_cols].head(100),
        use_container_width=True,
        hide_index=True
    )

with tab4:
    st.header("🏆 Impact Metrics: 100× Speed Improvement")
    
    st.markdown("""
    ### Traditional Manual Process
    To answer "Which facilities claim cataract surgery without microscopes?"
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### ❌ Without Agent System")
        st.markdown("""
        1. **Download** facility listings (30 min)
        2. **Manually review** 1000+ facility websites (40 hours)
        3. **Cross-reference** equipment lists (10 hours)
        4. **Compile** findings in spreadsheet (2 hours)
        5. **Validate** with medical experts (4 hours)
        
        **Total Time: ~56 hours (7 working days)**
        """)
    
    with col2:
        st.markdown("#### ✅ With VF Agent System")
        st.markdown("""
        1. **Query:** "Which facilities claim cataract surgery but lack microscopes?"
        2. **Agent processes** 1000+ facilities
        3. **Medical reasoning** validates claims
        4. **Results returned** with evidence
        5. **Citations tracked** for transparency
        
        **Total Time: ~30 seconds**
        """)
    
    st.markdown("---")
    
    metrics_col1, metrics_col2, metrics_col3, metrics_col4 = st.columns(4)
    
    with metrics_col1:
        st.metric("Time Savings", "99.99%", help="30 seconds vs 56 hours")
    
    with metrics_col2:
        st.metric("Speed Multiplier", "6,720×", help="56 hours / 30 seconds")
    
    with metrics_col3:
        st.metric("Facilities Analyzed", "1,000+", help="In 30 seconds")
    
    with metrics_col4:
        st.metric("Queries Supported", "22+", help="Must-Have queries from VF spec")
    
    st.markdown("---")
    
    st.markdown("### Real-World Impact")
    impact_points = [
        ("⏱️", "Emergency Response", "Identify nearest ICU-capable facility in seconds instead of hours"),
        ("💰", "Resource Optimization", "Direct medical equipment to facilities that need it most"),
        ("🌍", "Medical Desert Detection", "Identify underserved regions automatically"),
        ("✅", "Quality Assurance", "Flag misrepresented capabilities before patients travel"),
        ("🤝", "NGO Coordination", "Prevent duplication of services across organizations"),
        ("📚", "Citation Tracking", "Every answer includes data sources for verification"),
        ("🔬", "Transparent Reasoning", "See the agent's step-by-step decision process"),
    ]
    
    for icon, title, description in impact_points:
        st.markdown(f"**{icon} {title}:** {description}")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; font-size: 0.9rem;">
    <p><strong>VF Intelligent Document Parsing Agent</strong></p>
    <p>Databricks-inspired architecture for healthcare facility verification</p>
    <p>✨ Features: Citation tracking • Step-by-step reasoning • Transparent AI</p>
    <p>Built for: Virtue Foundation | Hack-Nation Global AI Hackathon 2026</p>
</div>
""", unsafe_allow_html=True)