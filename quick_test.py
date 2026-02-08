"""
Quick test script to verify all dependencies are working
"""

print("🔍 Testing VF Healthcare Agent Dependencies...")
print("=" * 50)

# Test 1: Core imports
print("\n1. Testing core imports...")
try:
    import pandas as pd
    import numpy as np
    print("   ✅ pandas, numpy")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 2: Streamlit
print("\n2. Testing Streamlit...")
try:
    import streamlit as st
    print("   ✅ streamlit")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 3: Plotly
print("\n3. Testing Plotly...")
try:
    import plotly.express as px
    import plotly.graph_objects as go
    print("   ✅ plotly")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 4: Folium (for maps)
print("\n4. Testing Folium...")
try:
    import folium
    from streamlit_folium import st_folium
    print("   ✅ folium, streamlit-folium")
except Exception as e:
    print(f"   ❌ Error: {e}")
    print("   Fix: pip install folium streamlit-folium")

# Test 5: VF Agent System
print("\n5. Testing VF Agent System...")
try:
    from vf_agent_system import VFAgentSystem
    print("   ✅ vf_agent_system")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 6: Enhanced Features
print("\n6. Testing Enhanced Features...")
try:
    from enhanced_vf_features import GHANA_REGIONS
    print("   ✅ enhanced_vf_features")
    print(f"   📍 Loaded {len(GHANA_REGIONS)} Ghana regions")
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "=" * 50)
print("\n✅ If all tests pass, run: streamlit run streamlit_app.py")