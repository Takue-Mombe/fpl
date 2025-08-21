"""
Sidebar component for FPL Manager Assistant.
"""
import streamlit as st
from typing import Dict, List, Tuple

def render_sidebar() -> Dict:
    """
    Render sidebar filters and controls.
    
    Returns:
        Dictionary containing filter values
    """
    st.sidebar.title("FPL Manager")
    
    # Authentication section
    auth_expander = st.sidebar.expander("🔐 FPL Account")
    with auth_expander:
        if 'is_authenticated' not in st.session_state:
            st.session_state.is_authenticated = False
            
        if not st.session_state.is_authenticated:
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            
            if st.button("Login"):
                # TODO: Implement authentication
                pass
        else:
            st.success("✅ Logged in")
            if st.button("Logout"):
                st.session_state.is_authenticated = False
                st.rerun()
    
    # Filters section
    filter_expander = st.sidebar.expander("🔍 Filters", expanded=True)
    with filter_expander:
        # Price range
        price_range = st.slider(
            "Price Range",
            min_value=4.0,
            max_value=14.0,
            value=(4.0, 14.0),
            step=0.1
        )
        
        # Position filter
        positions = st.multiselect(
            "Positions",
            ["GKP", "DEF", "MID", "FWD"],
            default=["GKP", "DEF", "MID", "FWD"]
        )
        
        # Team filter
        teams = st.multiselect(
            "Teams",
            _get_team_list(),
            default=_get_team_list()
        )
        
        # Form threshold
        form_threshold = st.slider(
            "Minimum Form",
            min_value=0.0,
            max_value=10.0,
            value=0.0,
            step=0.5
        )
        
        # Minutes threshold
        minutes_threshold = st.slider(
            "Minimum Minutes",
            min_value=0,
            max_value=900,
            value=0,
            step=90
        )
    
    # Analysis Options
    analysis_expander = st.sidebar.expander("📊 Analysis Options")
    with analysis_expander:
        analysis_period = st.selectbox(
            "Analysis Period",
            ["Last 3 GWs", "Last 5 GWs", "Last 10 GWs", "Full Season"]
        )
        
        metrics = st.multiselect(
            "Performance Metrics",
            [
                "Total Points",
                "Form",
                "Points Per Game",
                "Value (Points/Cost)",
                "Expected Points",
                "ICT Index"
            ],
            default=["Total Points", "Form"]
        )
    
    # Optimization Options
    if st.session_state.is_authenticated:
        optim_expander = st.sidebar.expander("🎯 Optimization")
        with optim_expander:
            optimization_strategy = st.selectbox(
                "Strategy",
                ["Balanced", "Form Based", "Fixture Based", "Value Based"]
            )
            
            chips_active = {
                "wildcard": st.checkbox("Wildcard Active"),
                "free_hit": st.checkbox("Free Hit Active"),
                "bench_boost": st.checkbox("Bench Boost Active"),
                "triple_captain": st.checkbox("Triple Captain Active")
            }
    else:
        optimization_strategy = "Balanced"
        chips_active = {}
    
    return {
        "filters": {
            "price_range": price_range,
            "positions": positions,
            "teams": teams,
            "form_threshold": form_threshold,
            "minutes_threshold": minutes_threshold
        },
        "analysis": {
            "period": analysis_period,
            "metrics": metrics
        },
        "optimization": {
            "strategy": optimization_strategy,
            "chips_active": chips_active
        }
    }

def _get_team_list() -> List[str]:
    """Get list of Premier League teams."""
    # TODO: Get from API
    return [
        "Arsenal",
        "Aston Villa",
        "Bournemouth",
        "Brentford",
        "Brighton",
        "Burnley",
        "Chelsea",
        "Crystal Palace",
        "Everton",
        "Fulham",
        "Liverpool",
        "Luton",
        "Manchester City",
        "Manchester United",
        "Newcastle",
        "Nottingham Forest",
        "Sheffield United",
        "Tottenham",
        "West Ham",
        "Wolves"
    ]
