"""
Main Streamlit application for the FPL Manager Assistant.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import sys

# Add project root to Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

from src.data.api_client import FPLClient
from config.settings import TEAM_COLORS

# Page config
st.set_page_config(
    page_title="FPL Manager Assistant",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "fpl_client" not in st.session_state:
    st.session_state.fpl_client = FPLClient()

# Add a reset button in the sidebar for debugging
with st.sidebar:
    if st.button("🔄 Reset App", help="Clear cache and reset the application"):
        # Clear all session state
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# Title and description
st.title("⚽ FPL Manager Assistant")
st.markdown("""
A comprehensive tool for Fantasy Premier League managers to make data-driven decisions.
""")

# Sidebar
with st.sidebar:
    st.header("Filters")
    
    # Price range filter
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
    try:
        bootstrap_data = st.session_state.fpl_client.get_bootstrap_static()
        teams_data = bootstrap_data.get("teams", []) if bootstrap_data else []
        team_names = [team["name"] for team in teams_data]
    except Exception as e:
        st.error(f"Error loading team data: {e}")
        team_names = []
    
    selected_teams = st.multiselect("Teams", team_names, default=team_names)

# Main content tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🏠 Home",
    "👤 My Team",
    "📊 Player Analysis", 
    "🏆 Optimal Team",
    "👑 Captain Picks",
    "🔄 Transfer Targets",
    "📈 Form Analysis"
])

# Home Tab
with tab1:
    st.header("🏠 Welcome to FPL Manager Assistant")
    
    st.markdown("""
    ### 🎯 Your Complete Fantasy Premier League Companion
    
    Make data-driven decisions and dominate your mini-leagues with professional-level analysis and AI-powered insights!
    """)
    
    # Feature overview cards
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        #### 👤 **My Team**
        🔐 **Connect Your FPL Account**
        - Analyze your current squad
        - Get transfer recommendations  
        - Captain picks for your team
        - AI-powered team insights
        
        *Click the "👤 My Team" tab to get started!*
        """)
    
    with col2:
        st.markdown("""
        #### 📊 **Player Analysis**
        🔍 **Deep Dive into Players**
        - Interactive player statistics
        - Form trends and history
        - Click-to-view detailed analysis
        - AI performance insights
        
        *Click the "📊 Player Analysis" tab!*
        """)
    
    with col3:
        st.markdown("""
        #### 🏆 **Team Optimization**
        🤖 **AI-Enhanced Team Building**
        - Smart player filtering (top 20-35)
        - Detailed selection logs
        - Formation optimization
        - Budget-aware recommendations
        
        *Click the "🏆 Optimal Team" tab!*
        """)
    
    st.divider()
    
    # Quick start guide
    st.subheader("🚀 Quick Start Guide")
    
    steps_col1, steps_col2 = st.columns(2)
    
    with steps_col1:
        st.markdown("""
        **For New Users:**
        1. 🏆 Try **"Optimal Team"** for AI-enhanced team building
        2. 📊 Explore **"Player Analysis"** for individual player insights  
        3. 🎯 Check the **sidebar** for gameweek recommendations
        4. 👤 Connect your FPL account in **"My Team"** for personalized analysis
        """)
    
    with steps_col2:
        st.markdown("""
        **For FPL Managers:**
        1. 👤 Go to **"My Team"** and connect your FPL account
        2. 📈 Analyze your current squad's performance
        3. 🔄 Get smart transfer recommendations
        4. 🏆 Use **"Optimal Team"** for alternative lineups
        5. 👑 Optimize your captain choice
        """)
    
    st.divider()
    
    # Current features highlight
    st.subheader("✨ Featured Capabilities")
    
    feature_col1, feature_col2, feature_col3, feature_col4 = st.columns(4)
    
    with feature_col1:
        st.metric("🤖 AI Analysis", "Gemini-Powered", help="AI insights for players and teams")
    
    with feature_col2:
        st.metric("📊 Smart Filtering", "Top 20-35 Players", help="Intelligent player selection")
    
    with feature_col3:
        st.metric("🔍 Selection Logs", "Full Transparency", help="See why each player is picked")
    
    with feature_col4:
        st.metric("🎯 Live Data", "Real FPL API", help="Always up-to-date information")
    
    # Recent updates
    with st.expander("🆕 Recent Updates & Features"):
        st.markdown("""
        **Latest Features Added:**
        - ✅ **FPL Account Integration** - Connect your real team for personalized analysis
        - ✅ **Smart Player Filtering** - Top 20-35 players with detailed reasoning
        - ✅ **AI Team Insights** - Gemini AI-powered recommendations  
        - ✅ **Gameweek Recommendations** - Sidebar with captain picks and top players
        - ✅ **Detailed Selection Logs** - See exactly why each player is recommended
        - ✅ **Transfer Cost Analysis** - Free transfers, costs, and priority recommendations
        - ✅ **Problem Player Detection** - Automatic identification of underperforming assets
        
        **Coming Soon:**
        - 🔄 **Live Transfer Planner** - Plan multiple gameweek transfers
        - 📈 **Fixture Difficulty Analysis** - Enhanced fixture-based recommendations  
        - 👥 **Mini-League Comparisons** - Compare with friends and rivals
        - 📱 **Mobile Optimization** - Better mobile experience
        """)

# My Team Tab
with tab2:
    try:
        from app.pages.my_team import render_page as render_my_team
        render_my_team()
    except Exception as e:
        st.error(f"Error loading My Team page: {e}")

# Player Analysis Tab  
with tab3:
    st.header("Player Analysis")
    
    # Get player data
    try:
        players_df = st.session_state.fpl_client.get_players_df()
    except Exception as e:
        st.error(f"Error loading player data: {e}")
        players_df = pd.DataFrame()
    
    if not players_df.empty:
        # Apply filters
        filtered_df = players_df[
            (players_df["now_cost"] / 10 >= price_range[0]) &
            (players_df["now_cost"] / 10 <= price_range[1]) &
            (players_df["element_type"].map({1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}).isin(positions)) &
            (players_df["team_name"].isin(selected_teams))
        ]
        
        # Top performers
        st.subheader("Top Performers")
        col1, col2 = st.columns(2)
        
        with col1:
            # Points vs Price scatter plot
            fig = px.scatter(
                filtered_df,
                x="now_cost",
                y="total_points",
                color="team_name",
                size="selected_by_percent",
                hover_name="web_name",
                title="Points vs Price",
                labels={
                    "now_cost": "Price",
                    "total_points": "Total Points",
                    "team_name": "Team"
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Form trend
            top_form = filtered_df.nlargest(10, "form")[
                ["web_name", "team_name", "form", "total_points", "now_cost"]
            ]
            st.write("Players in Form")
            st.dataframe(
                top_form.style.format({
                    "form": "{:.1f}",
                    "now_cost": "£{:.1f}M".format
                })
            )
        
        # Detailed player stats
        st.subheader("Player Statistics")
        stats_df = filtered_df[[
            "web_name",
            "team_name",
            "total_points",
            "points_per_game",
            "form",
            "now_cost",
            "selected_by_percent",
            "minutes",
            "goals_scored",
            "assists",
            "clean_sheets",
            "bonus"
        ]].sort_values("total_points", ascending=False)
        
        st.dataframe(
            stats_df.style.format({
                "now_cost": "£{:.1f}M".format,
                "form": "{:.1f}",
                "points_per_game": "{:.1f}",
                "selected_by_percent": "{:.1f}%"
            }),
            height=400
        )
    else:
        st.error("Unable to fetch player data. Please try again later.")

# Optimal Team Tab
with tab4:
    try:
        from app.pages.optimal_team import render_page as render_optimal_team
        render_optimal_team()
    except Exception as e:
        st.error(f"Error loading Optimal Team page: {e}")

# Captain Picks Tab
with tab5:
    try:
        from app.pages.captain_picks import render_page as render_captain_picks
        render_captain_picks()
    except Exception as e:
        st.error(f"Error loading Captain Picks page: {e}")

# Transfer Targets Tab
with tab6:
    try:
        from app.pages.transfer_targets import render_page as render_transfer_targets
        render_transfer_targets()
    except Exception as e:
        st.error(f"Error loading Transfer Targets page: {e}")

# Form Analysis Tab
with tab7:
    st.header("Form Analysis")
    st.info("Form analysis feature coming soon!")

# Add gameweek recommendations to sidebar
try:
    from app.components.gameweek_recommendations import render_gameweek_recommendations_sidebar
    render_gameweek_recommendations_sidebar(st.session_state.fpl_client)
except Exception as e:
    st.sidebar.error(f"Error loading recommendations: {e}")
