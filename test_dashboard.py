#!/usr/bin/env python3
"""
Simple test script to diagnose dashboard issues
"""

print("🔍 Testing NFL Dashboard Components...")

try:
    print("1. Testing basic imports...")
    import sys
    import os
    from pathlib import Path
    print("   ✅ Basic imports successful")
    
    print("2. Testing Flask import...")
    from flask import Flask
    print("   ✅ Flask import successful")
    
    print("3. Testing nfl_data_py import...")
    import nfl_data_py as nfl
    print("   ✅ nfl_data_py import successful")
    
    print("4. Testing our modules...")
    sys.path.append(str(Path(__file__).parent / 'src'))
    
    try:
        from nflfastr_analytics import NFLFastRAnalytics
        print("   ✅ nflfastr_analytics import successful")
    except Exception as e:
        print(f"   ❌ nflfastr_analytics import failed: {e}")
    
    print("5. Testing dashboard API...")
    try:
        from nfl_dashboard_api import NFLDashboardAPI
        print("   ✅ NFLDashboardAPI import successful")
        
        print("6. Testing API initialization...")
        api = NFLDashboardAPI()
        print("   ✅ NFLDashboardAPI initialized successfully")
        
    except Exception as e:
        print(f"   ❌ NFLDashboardAPI failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n7. Testing simple scenario generation...")
    try:
        scenario = {
            "offensive_team": "KC",
            "defensive_team": "BUF", 
            "down": 3,
            "distance": 8
        }
        
        result = api.generate_dynamic_scenario(
            scenario["offensive_team"],
            scenario["defensive_team"], 
            scenario["down"],
            scenario["distance"],
            "KC 45",
            4,
            "2:47",
            21,
            24
        )
        
        print("   ✅ Dynamic scenario generation successful")
        print(f"   📊 Generated prediction: {result['offensive_prediction']['primary_play']}")
        
    except Exception as e:
        print(f"   ❌ Scenario generation failed: {e}")
        import traceback
        traceback.print_exc()

except Exception as e:
    print(f"❌ Critical error: {e}")
    import traceback
    traceback.print_exc()

print("\n🏁 Test completed!")