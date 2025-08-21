"""
My FPL Team Page - User's personal team analysis and management
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import sys
from datetime import datetime
import pytz

# Add project root to Python path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(project_root))

from src.auth.fpl_auth import FPLAuthenticator
from src.analysis.team_analyzer import UserTeamAnalyzer
from src.ai.gemini_client import GeminiAIClient
import os

# Add custom CSS for better visual design
def add_custom_css():
    """Add custom CSS for improved visual design."""
    st.markdown("""
    <style>
    /* Main container styling */
    .main-container {
        padding: 1rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    
    /* Card styling */
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
        border-left: 4px solid #00ff87;
    }
    
    .player-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        margin: 0.3rem 0;
        border-left: 3px solid #4CAF50;
        transition: transform 0.2s;
    }
    
    .player-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.15);
    }
    
    .problem-card {
        background: #fff5f5;
        border-left: 4px solid #ff6b6b;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    .success-card {
        background: #f0fff4;
        border-left: 4px solid #00ff87;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    .warning-card {
        background: #fffbf0;
        border-left: 4px solid #ffb347;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    /* Status indicators */
    .status-excellent { color: #00ff87; font-weight: bold; }
    .status-good { color: #4CAF50; font-weight: bold; }
    .status-average { color: #ffb347; font-weight: bold; }
    .status-poor { color: #ff6b6b; font-weight: bold; }
    
    /* Progress bars */
    .progress-bar {
        background: #e0e0e0;
        border-radius: 10px;
        overflow: hidden;
        height: 8px;
        margin: 0.5rem 0;
    }
    
    .progress-fill {
        height: 100%;
        border-radius: 10px;
        transition: width 0.3s ease;
    }
    
    .progress-excellent { background: linear-gradient(90deg, #00ff87, #60efff); }
    .progress-good { background: linear-gradient(90deg, #4CAF50, #81C784); }
    .progress-average { background: linear-gradient(90deg, #ffb347, #FFD54F); }
    .progress-poor { background: linear-gradient(90deg, #ff6b6b, #E57373); }
    
    /* Team formation visual */
    .formation-pitch {
        background: linear-gradient(90deg, #4CAF50, #45a049);
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        position: relative;
        min-height: 300px;
    }
    
    .position-group {
        display: flex;
        justify-content: space-around;
        margin: 1rem 0;
    }
    
    .player-position {
        background: white;
        border-radius: 50%;
        width: 60px;
        height: 60px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.8rem;
        font-weight: bold;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        margin: 0.2rem;
    }
    
    .captain-player {
        border: 3px solid #FFD700;
        background: linear-gradient(135deg, #FFD700, #FFA000);
        color: white;
    }
    
    /* Header improvements */
    .team-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
    }
    
    .gameweek-badge {
        background: rgba(255,255,255,0.2);
        padding: 0.5rem 1rem;
        border-radius: 25px;
        display: inline-block;
        margin: 0.5rem;
        backdrop-filter: blur(10px);
    }
    
    /* Button improvements */
    .stButton > button {
        border-radius: 25px;
        border: none;
        padding: 0.5rem 2rem;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
    }
    
    /* Tab improvements */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding: 0px 20px;
        background-color: #f0f2f6;
        border-radius: 10px 10px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #ffffff;
        color: #667eea;
    }
    </style>
    """, unsafe_allow_html=True)


def get_current_gameweek():
    """Get the current active gameweek using fixtures API for accuracy."""
    try:
        if 'fpl_client' not in st.session_state:
            from src.data.api_client import FPLClient
            st.session_state.fpl_client = FPLClient()
        
        fpl_client = st.session_state.fpl_client
        bootstrap_data = fpl_client.get_bootstrap_static()
        
        # Get upcoming fixtures to determine current gameweek
        import requests
        fixtures_url = "https://fantasy.premierleague.com/api/fixtures/?future=1"
        fixtures_response = requests.get(fixtures_url, timeout=10)
        
        if fixtures_response.status_code == 200:
            upcoming_fixtures = fixtures_response.json()
            
            if upcoming_fixtures:
                # Get the event ID from the first upcoming fixture
                next_event_id = upcoming_fixtures[0].get('event')
                
                if next_event_id:
                    # Check if this event has started (has some finished fixtures)
                    event_fixtures_url = f"https://fantasy.premierleague.com/api/fixtures/?event={next_event_id}"
                    event_response = requests.get(event_fixtures_url, timeout=10)
                    
                    if event_response.status_code == 200:
                        event_fixtures = event_response.json()
                        
                        # Check if any fixtures in this gameweek are finished or started
                        has_started = any(fixture.get('started') or fixture.get('finished') for fixture in event_fixtures)
                        has_upcoming = any(not fixture.get('finished') for fixture in event_fixtures)
                        
                        if has_started and has_upcoming:
                            # Current gameweek is active (some matches played, some upcoming)
                            current_gw = next_event_id
                        elif has_upcoming and not has_started:
                            # Next gameweek hasn't started yet, current might be previous
                            current_gw = max(1, next_event_id - 1)
                        else:
                            current_gw = next_event_id
                        
                        # Get event info from bootstrap data
                        for event in bootstrap_data.get('events', []):
                            if event['id'] == current_gw:
                                return current_gw, event
        
        # Fallback to bootstrap data method
        # First, try the simple approach - check for is_current flag
        for event in bootstrap_data.get('events', []):
            if event.get('is_current'):
                return event['id'], event
        
        # If no current event, check for finished events (get the latest one)
        finished_events = []
        for event in bootstrap_data.get('events', []):
            if event.get('finished'):
                finished_events.append(event)
        
        if finished_events:
            # Get the most recent finished event and return the next one
            latest_finished = max(finished_events, key=lambda x: x['id'])
            next_gw_id = latest_finished['id'] + 1
            
            # Find the next gameweek
            for event in bootstrap_data.get('events', []):
                if event['id'] == next_gw_id:
                    return event['id'], event
        
        # Fallback: find by is_next flag  
        for event in bootstrap_data.get('events', []):
            if event.get('is_next'):
                return event['id'], event
                
        # Ultimate fallback
        return 1, {'id': 1, 'name': 'Gameweek 1'}
        
    except Exception as e:
        return 1, {'id': 1, 'name': 'Gameweek 1'}


def get_fixtures_for_gameweek(gameweek: int):
    """Get fixtures for a specific gameweek using the fixtures API."""
    try:
        import requests
        fixtures_url = f"https://fantasy.premierleague.com/api/fixtures/?event={gameweek}"
        response = requests.get(fixtures_url, timeout=10)
        
        if response.status_code == 200:
            return response.json()
        return []
        
    except Exception:
        return []


def get_upcoming_fixtures():
    """Get all upcoming fixtures using the fixtures API."""
    try:
        import requests
        fixtures_url = "https://fantasy.premierleague.com/api/fixtures/?future=1"
        response = requests.get(fixtures_url, timeout=10)
        
        if response.status_code == 200:
            return response.json()
        return []
        
    except Exception:
        return []


def get_team_fixture_difficulty(team_id: int, gameweek: int) -> tuple:
    """Get fixture difficulty for a team in a specific gameweek using official FDR."""
    try:
        fixtures = get_fixtures_for_gameweek(gameweek)
        
        for fixture in fixtures:
            if fixture.get('team_h') == team_id:
                # Team is playing at home
                return fixture.get('team_h_difficulty', 3), 'H', fixture.get('team_a', 0)
            elif fixture.get('team_a') == team_id:
                # Team is playing away
                return fixture.get('team_a_difficulty', 3), 'A', fixture.get('team_h', 0)
        
        return 3, 'N', 0  # Default: moderate difficulty, no venue, no opponent
        
    except Exception:
        return 3, 'N', 0


def render_fixture_info_card(team_id: int, gameweek: int, team_name: str = ""):
    """Render a visual card showing fixture information for a team."""
    try:
        difficulty, venue, opponent_id = get_team_fixture_difficulty(team_id, gameweek)
        
        # Get opponent name
        if 'fpl_client' in st.session_state:
            bootstrap_data = st.session_state.fpl_client.get_bootstrap_static()
            teams_data = bootstrap_data.get('teams', [])
            team_id_to_name = {team['id']: team['name'] for team in teams_data}
            opponent_name = team_id_to_name.get(opponent_id, "Unknown")
        else:
            opponent_name = "Unknown"
        
        # Determine colors and status
        if difficulty <= 2:
            status = "excellent"
            difficulty_text = "Easy"
            color = "#00ff87"
        elif difficulty == 3:
            status = "average" 
            difficulty_text = "Moderate"
            color = "#ffb347"
        else:
            status = "poor"
            difficulty_text = "Hard"
            color = "#ff6b6b"
        
        venue_text = "🏠 Home" if venue == 'H' else "✈️ Away" if venue == 'A' else "🔄 TBD"
        
        st.markdown(f"""
        <div style="background: white; padding: 1rem; border-radius: 10px; 
                    box-shadow: 0 2px 10px rgba(0,0,0,0.08); margin: 0.3rem 0;
                    border-left: 4px solid {color};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h4 style="margin: 0; color: #333;">vs {opponent_name}</h4>
                    <p style="margin: 0.2rem 0; color: #666; font-size: 0.9rem;">{venue_text}</p>
                </div>
                <div style="text-align: right;">
                    <div class="status-{status}" style="font-size: 0.9rem; font-weight: bold;">
                        FDR: {difficulty} ({difficulty_text})
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    except Exception:
        st.caption("Fixture info unavailable")


def render_visual_metric_card(title: str, value: str, subtitle: str = "", status: str = "good"):
    """Render a visual metric card with status indication."""
    status_class = f"status-{status}"
    progress_class = f"progress-{status}"
    
    # Determine progress width based on status
    progress_widths = {"excellent": 95, "good": 75, "average": 50, "poor": 25}
    width = progress_widths.get(status, 50)
    
    st.markdown(f"""
    <div class="metric-card">
        <h3 style="margin: 0; color: #333;">{title}</h3>
        <div style="display: flex; align-items: center; gap: 1rem; margin: 0.5rem 0;">
            <h2 style="margin: 0;" class="{status_class}">{value}</h2>
        </div>
        <div class="progress-bar">
            <div class="progress-fill {progress_class}" style="width: {width}%;"></div>
        </div>
        {f'<p style="margin: 0.5rem 0 0 0; color: #666; font-size: 0.9rem;">{subtitle}</p>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)


def render_player_visual_card(player_data: dict, is_captain: bool = False, is_bench: bool = False):
    """Render a visual player card with status indicators."""
    form_score = float(player_data.get('form', 0))
    
    # Determine status based on form
    if form_score >= 4:
        status = "excellent"
        form_status = "🔥 Hot"
    elif form_score >= 3:
        status = "good" 
        form_status = "✅ Good"
    elif form_score >= 2:
        status = "average"
        form_status = "⚠️ Average"
    else:
        status = "poor"
        form_status = "❌ Poor"
    
    card_class = "player-card"
    if is_captain:
        card_class += " captain-player"
    
    prefix = "👑 " if is_captain else "🪑 " if is_bench else "⚽ "
    
    st.markdown(f"""
    <div class="{card_class}">
        <div style="display: flex; justify-content: between; align-items: center;">
            <div style="flex: 1;">
                <h4 style="margin: 0; color: #333;">{prefix}{player_data['web_name']}</h4>
                <p style="margin: 0.2rem 0; color: #666; font-size: 0.9rem;">{player_data['team_name']} • £{player_data['now_cost']:.1f}M</p>
            </div>
            <div style="text-align: right;">
                <div class="status-{status}" style="font-size: 0.85rem;">{form_status}</div>
                <div style="color: #666; font-size: 0.8rem;">{player_data['total_points']} pts</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_visual_team_header(current_gw: int, event_info: dict):
    """Render a visual team header with gameweek information."""
    st.markdown(f"""
    <div class="team-header">
        <h1 style="margin: 0;">🏠 My FPL Team</h1>
        <div class="gameweek-badge">
            <strong>🎯 {event_info.get('name', f'Gameweek {current_gw}')} - ACTIVE</strong>
        </div>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            Analyze your team and get gameweek-specific recommendations
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_login_section():
    """Render FPL login section."""
    st.header("🔐 Connect Your FPL Account")
    
    if 'fpl_auth' not in st.session_state:
        st.session_state.fpl_auth = FPLAuthenticator()
    
    auth = st.session_state.fpl_auth
    
    if not auth.is_logged_in():
        st.info("""
        **Connect your Fantasy Premier League account to get personalized analysis:**
        
        ✅ **Your Current Team Analysis**  
        ✅ **Transfer Recommendations**  
        ✅ **Captain Picks for Your Squad**  
        ✅ **Chip Strategy Planning**  
        ✅ **AI-Powered Team Insights**
        
        *Your login details are only used to fetch your team data and are not stored.*
        """)
        
        with st.form("fpl_login_form"):
            email = st.text_input("📧 FPL Email", placeholder="your.email@example.com")
            password = st.text_input("🔒 Password", type="password", placeholder="Your FPL password")
            
            col1, col2 = st.columns([1, 3])
            with col1:
                login_button = st.form_submit_button("🚀 Connect Account", type="primary")
            
            if login_button:
                if email and password:
                    with st.spinner("🔐 Connecting to your FPL account..."):
                        success, message = auth.login(email, password)
                        
                        if success:
                            st.success(f"✅ {message}")
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
                            
                            # Enhanced troubleshooting based on error type
                            with st.expander("🔧 Troubleshooting Login Issues", expanded=True):
                                if "Invalid email or password" in message:
                                    st.error("""
                                    **❌ Credentials Issue:**
                                    - Double-check your email and password (copy-paste to avoid typos)
                                    - Make sure you're using your FPL login, not your club/membership login
                                    - Try logging into https://fantasy.premierleague.com first to verify
                                    """)
                                elif "timeout" in message.lower() or "connection" in message.lower():
                                    st.warning("""
                                    **🌐 Connection Issue:**
                                    - Check your internet connection
                                    - FPL servers may be experiencing high traffic
                                    - Try again in a few minutes
                                    """)
                                elif "too many" in message.lower():
                                    st.warning("""
                                    **⏰ Rate Limit:**
                                    - You've made too many login attempts
                                    - Wait 5-10 minutes before trying again
                                    - FPL has strict rate limiting to prevent abuse
                                    """)
                                else:
                                    st.info("""
                                    **🔍 General Troubleshooting:**
                                    1. **Verify Credentials**: Log into the official FPL website first
                                    2. **Check Account Status**: Ensure your FPL account is active for this season
                                    3. **Browser vs App**: Some users need to log out of FPL website/app first
                                    4. **New Accounts**: Very new accounts may have restrictions
                                    5. **Special Characters**: Avoid special characters in passwords when possible
                                    6. **VPN/Proxy**: Disable VPN if using one
                                    """)
                                
                                st.divider()
                                
                                # Alternative login method suggestion
                                st.markdown("### 🔄 Alternative: Manual Team ID Entry")
                                st.info("""
                                **Can't log in? Try this workaround:**
                                1. Go to https://fantasy.premierleague.com
                                2. Log in normally on the website
                                3. Look at your URL - it will be like: `.../entry/1234567/event/...`
                                4. Copy that 7-digit number (your Team ID)
                                5. Use the manual entry section below the login form
                                """)
                else:
                    st.warning("Please enter both email and password")
        
        st.divider()
        
        # Manual Team ID Entry (outside of login form)
        with st.expander("🔄 Manual Team ID Entry (Alternative Login)", expanded=False):
            st.markdown("### 📊 Analyze Your Team Without Login")
            st.info("""
            **Can't log in? Use this workaround:**
            1. Go to https://fantasy.premierleague.com
            2. Log in normally on the website
            3. Look at your URL - it will be like: `.../entry/1234567/event/...`
            4. Copy that 7-digit number (your Team ID)
            5. Enter it below for read-only team analysis
            """)
            
            with st.form("manual_team_entry"):
                st.markdown("**Manual Team ID Entry:**")
                team_id = st.number_input(
                    "Enter your FPL Team ID (7-digit number):", 
                    min_value=1000000, 
                    max_value=9999999,
                    help="Found in your FPL URL: fantasy.premierleague.com/entry/YOUR_ID/..."
                )
                
                if st.form_submit_button("📊 Analyze Team (Read-Only)", type="primary"):
                    if team_id:
                        st.session_state.manual_team_id = team_id
                        st.success(f"✅ Using Team ID: {team_id} (Read-only mode)")
                        st.info("Note: This mode can view your team but cannot make changes.")
                        st.rerun()
                    else:
                        st.warning("Please enter a valid Team ID")
        
        # Demo mode option
        with st.expander("🎮 Try Demo Mode (No Login Required)"):
            st.info("""
            **Want to explore the features first?**
            
            You can try most features without logging in:
            - 🏆 **Optimal Team**: Build AI-optimized squads
            - 📊 **Player Analysis**: Analyze any Premier League player
            - 🎯 **Sidebar Recommendations**: Get gameweek tips
            
            **To access these features:**
            1. Use the other tabs in the main navigation
            2. All player data and analysis tools work without login
            3. Only "My Team" requires FPL account connection
            """)
            
            if st.button("🚀 Explore Other Features", type="secondary"):
                st.info("👆 Click on the '🏆 Optimal Team' or '📊 Player Analysis' tabs above to get started!")
        
        st.divider()
        
        st.markdown("""
        **🔒 Privacy & Security:**
        - Your credentials are used only to authenticate with the official FPL API
        - No login information is stored locally or on any servers
        - All data is fetched directly from Fantasy Premier League
        - You can disconnect at any time
        
        **⚠️ Note:** FPL login can sometimes be temperamental. If you're having issues:
        - The FPL API occasionally has connectivity issues
        - Try logging into the official FPL website first
        - Some corporate networks may block API access
        - Demo mode is available to explore features without login
        """)
        
    else:
        user = auth.get_user_info()
        
        # User info header
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.markdown(f"### 👋 Welcome back, **{user.first_name}**!")
            st.caption(f"Team: **{user.team_name}** | Overall Rank: **{user.overall_rank:,}**")
        
        with col2:
            st.metric("Total Points", f"{user.overall_points:,}")
        
        with col3:
            if st.button("🚪 Disconnect", type="secondary"):
                auth.logout()
                st.success("✅ Disconnected successfully")
                st.rerun()


def render_team_overview(team_analysis):
    """Render team overview section with visual cards."""
    overview = team_analysis['team_overview']
    balance = team_analysis['team_balance']
    
    st.markdown("## 📊 Team Overview")
    
    # Key metrics with visual cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # Team value status
        value = overview['total_team_value']
        if value >= 99:
            status = "excellent"
        elif value >= 95:
            status = "good"
        elif value >= 90:
            status = "average"
        else:
            status = "poor"
        
        render_visual_metric_card(
            "💰 Team Value",
            f"£{value:.1f}M",
            f"£{overview['money_in_bank']:.1f}M in bank",
            status
        )
    
    with col2:
        # Points status
        points = overview['total_points_season']
        if points >= 100:
            status = "excellent"
        elif points >= 60:
            status = "good"
        elif points >= 30:
            status = "average"
        else:
            status = "poor"
            
        render_visual_metric_card(
            "🎯 Total Points",
            f"{points:,}",
            "Season total",
            status
        )
    
    with col3:
        render_visual_metric_card(
            "⚽ Formation",
            balance['formation'],
            "Current setup",
            "good"
        )
    
    with col4:
        teams_covered = balance['team_coverage']['total_teams']
        if teams_covered >= 15:
            status = "excellent"
        elif teams_covered >= 12:
            status = "good"
        elif teams_covered >= 8:
            status = "average"
        else:
            status = "poor"
            
        render_visual_metric_card(
            "👥 Teams Covered",
            f"{teams_covered}/20",
            "Squad diversity",
            status
        )
    
    st.markdown("---")
    
    # Top performers with visual cards
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🏆 Top Scorer")
        top_scorer = overview['top_scorer']
        top_scorer_data = {
            'web_name': top_scorer['player'],
            'team_name': 'N/A',
            'now_cost': top_scorer['cost'],
            'form': 5.0,  # Assume good form for top scorer
            'total_points': top_scorer['points']
        }
        render_player_visual_card(top_scorer_data, is_captain=True)
    
    with col2:
        st.markdown("### 💎 Most Expensive")
        expensive = overview['most_expensive']
        expensive_data = {
            'web_name': expensive['player'],
            'team_name': 'N/A', 
            'now_cost': expensive['cost'],
            'form': 3.0,  # Average form assumption
            'total_points': expensive['points']
        }
        render_player_visual_card(expensive_data)


def render_player_performance(team_analysis):
    """Render detailed player performance analysis."""
    st.header("👤 Player Performance Analysis")
    
    players = team_analysis['player_performance']['players']
    players_df = pd.DataFrame(players)
    
    if players_df.empty:
        st.warning("No player data available")
        return
    
    # Performance chart
    fig = px.scatter(
        players_df,
        x='cost',
        y='total_points',
        size='value_score',
        color='form',
        hover_name='name',
        title="Player Performance: Points vs Cost",
        labels={
            'cost': 'Cost (£M)',
            'total_points': 'Total Points',
            'form': 'Form',
            'value_score': 'Value Score'
        },
        color_continuous_scale='RdYlGn'
    )
    
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    # Player table
    st.subheader("📋 Complete Squad")
    
    # Prepare display DataFrame
    display_df = players_df[[
        'name', 'team', 'position', 'cost', 'total_points', 'form', 
        'value_score', 'is_captain', 'is_starting'
    ]].copy()
    
    display_df.columns = [
        'Player', 'Team', 'Position', 'Cost (£M)', 'Points', 'Form', 
        'Value Score', 'Captain', 'Starting'
    ]
    
    # Add visual indicators
    display_df['Captain'] = display_df['Captain'].map({True: '🏆', False: ''})
    display_df['Starting'] = display_df['Starting'].map({True: '✅', False: '⚠️'})
    
    # Round numerical columns
    display_df['Value Score'] = display_df['Value Score'].round(1)
    display_df['Form'] = display_df['Form'].round(1)
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)


def render_problem_players(team_analysis):
    """Render problem players section."""
    problems = team_analysis.get('problem_players', [])
    
    if not problems:
        st.success("🎉 No major issues found in your team!")
        return
    
    st.header("⚠️ Players Needing Attention")
    
    for i, problem in enumerate(problems[:5]):  # Show top 5 problems
        severity_color = "🔴" if problem['severity'] >= 3 else "🟡" if problem['severity'] >= 2 else "🟠"
        
        with st.expander(f"{severity_color} {problem['name']} - {len(problem['issues'])} issue(s)"):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.write(f"**{problem['name']}** ({problem['team']})")
                st.caption(f"{problem['position']} | £{problem['cost']:.1f}M")
                
                st.write("**Issues:**")
                for issue in problem['issues']:
                    st.write(f"• {issue}")
            
            with col2:
                status = "🟢 Starting XI" if problem['is_starting'] else "🔶 Bench"
                st.write(f"**Status:** {status}")
                st.write(f"**Priority:** {'High' if problem['severity'] >= 3 else 'Medium' if problem['severity'] >= 2 else 'Low'}")


def render_transfer_suggestions(team_analysis):
    """Render transfer suggestions section."""
    st.header("🔄 Transfer Recommendations")
    
    transfer_data = team_analysis.get('transfer_suggestions', {})
    
    if 'error' in transfer_data:
        st.error(f"Error getting transfer data: {transfer_data['error']}")
        return
    
    transfer_info = transfer_data.get('transfer_info', {})
    
    # Transfer status
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("🆓 Free Transfers", transfer_info.get('free_transfers', 'N/A'))
    
    with col2:
        st.metric("💰 Money in Bank", f"£{transfer_info.get('bank', 0):.1f}M")
    
    with col3:
        st.metric("💸 Transfer Cost", f"£{transfer_info.get('transfer_cost', 0)}M")
    
    # Priority transfers
    problem_players = transfer_data.get('problem_players', [])
    
    if problem_players:
        st.subheader("🎯 Priority Transfers")
        
        for i, player in enumerate(problem_players):
            with st.container():
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.write(f"**{i+1}. {player['name']}** ({player['team']})")
                    st.caption(f"Issues: {', '.join(player['issues'])}")
                
                with col2:
                    urgency = "🔴 High" if player['severity'] >= 3 else "🟡 Medium"
                    st.write(urgency)
                
                st.divider()
    else:
        st.info("✅ No urgent transfers needed!")


def render_captaincy_analysis(team_analysis):
    """Render captaincy analysis section."""
    st.header("🏆 Captaincy Analysis")
    
    captain_data = team_analysis.get('captain_analysis', {})
    current_captain = captain_data.get('current_captain', {})
    recommendations = captain_data.get('recommendations', [])
    
    # Current captain
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("👑 Current Captain")
        if current_captain.get('name'):
            st.write(f"**{current_captain['name']}**")
            st.caption(f"Form: {current_captain['form']:.1f}")
        else:
            st.write("No captain set")
    
    with col2:
        st.subheader("🥈 Vice Captain")
        current_vice = captain_data.get('current_vice', {})
        if current_vice.get('name'):
            st.write(f"**{current_vice['name']}**")
            st.caption(f"Form: {current_vice['form']:.1f}")
        else:
            st.write("No vice captain set")
    
    # Captain recommendations
    if recommendations:
        st.subheader("🎯 Captain Recommendations")
        
        for i, rec in enumerate(recommendations):
            with st.container():
                col1, col2, col3 = st.columns([2, 1, 1])
                
                with col1:
                    captain_badge = "👑" if rec['is_current_captain'] else f"{i+1}."
                    st.write(f"**{captain_badge} {rec['name']}** ({rec['team']})")
                
                with col2:
                    st.metric("Form", f"{rec['form']:.1f}")
                
                with col3:
                    st.metric("Points", rec['total_points'])
                
                st.divider()


def render_ai_insights(team_analysis):
    """Render AI insights section."""
    st.header("🤖 AI Team Insights")
    
    ai_data = team_analysis.get('ai_insights', {})
    
    if 'error' in ai_data:
        st.warning(f"AI insights not available: {ai_data['error']}")
        return
    
    if ai_data.get('status') == 'success':
        st.markdown(ai_data['insights'])
    else:
        st.info("AI insights will be available when you connect your Gemini API key.")


def render_gameweek_assistance(team_df: pd.DataFrame, current_gw: int = None):
    """Render gameweek-specific team assistance."""
    if current_gw is None:
        current_gw, _ = get_current_gameweek()
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                color: white; padding: 1.5rem; border-radius: 15px; margin: 1rem 0;">
        <h2 style="margin: 0;">🎯 Gameweek {current_gw} Team Assistance</h2>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            Optimize your team selection for the current active gameweek
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    try:
        # Initialize FPL client for additional data
        if 'fpl_client' not in st.session_state:
            from src.data.api_client import FPLClient
            st.session_state.fpl_client = FPLClient()
        
        fpl_client = st.session_state.fpl_client
        
        # Get fixtures using the official FPL fixtures API
        current_gw_fixtures = get_fixtures_for_gameweek(current_gw)
        fixtures_df = pd.DataFrame(current_gw_fixtures) if current_gw_fixtures else pd.DataFrame()
        
        # Also get bootstrap data for team mappings
        bootstrap_data = fpl_client.get_bootstrap_static()
        teams_data = bootstrap_data.get('teams', [])
        team_id_to_name = {team['id']: team['name'] for team in teams_data}
        
        # Create tabs for different assistance areas
        tab1, tab2, tab3, tab4 = st.tabs(["🏆 Starting XI", "👑 Captain Pick", "🔄 Transfer Targets", "💡 Quick Tips"])
        
        with tab1:
            render_starting_xi_optimizer(team_df, current_gw, fixtures_df)
        
        with tab2:
            render_captain_recommendations(team_df, current_gw, fixtures_df)
        
        with tab3:
            render_transfer_recommendations(team_df, current_gw, fpl_client)
        
        with tab4:
            render_gameweek_tips(team_df, current_gw, fixtures_df)
            
    except Exception as e:
        st.error(f"Error loading gameweek assistance: {str(e)}")
        st.info("Some features may be limited in read-only mode.")


def render_starting_xi_optimizer(team_df: pd.DataFrame, current_gw: int, fixtures_df: pd.DataFrame):
    """Help optimize starting XI for current gameweek with comprehensive bench analysis."""
    st.markdown("### ⚽ Optimize Your Starting XI & Bench")
    
    # Current starting XI
    starting_xi = team_df[team_df['is_starting']].copy()
    bench = team_df[~team_df['is_starting']].copy()
    
    st.markdown("**Current Starting XI:**")
    
    # Display current formation
    formation_counts = starting_xi['element_type'].value_counts().sort_index()
    formation = f"{formation_counts.get(2, 0)}-{formation_counts.get(3, 0)}-{formation_counts.get(4, 0)}"
    st.info(f"🔸 Current Formation: {formation}")
    
    # Show starting XI with performance metrics
    for pos_id, pos_name in {2: 'Defenders', 3: 'Midfielders', 4: 'Forwards'}.items():
        pos_players = starting_xi[starting_xi['element_type'] == pos_id]
        if not pos_players.empty:
            st.markdown(f"**{pos_name}:**")
            
            for _, player in pos_players.iterrows():
                col1, col2, col3, col4 = st.columns([3, 1, 1, 2])
                
                with col1:
                    st.write(f"**{player['web_name']}** ({player['team_name']})")
                
                with col2:
                    form_score = float(player['form']) if player['form'] else 0
                    if form_score >= 4:
                        st.success(f"Form: {form_score}")
                    elif form_score >= 2:
                        st.warning(f"Form: {form_score}")
                    else:
                        st.error(f"Form: {form_score}")
                
                with col3:
                    st.write(f"£{player['now_cost']:.1f}M")
                
                with col4:
                    # Show detailed fixture information using new API
                    team_id = player.get('team', 0)
                    if team_id:
                        render_fixture_info_card(team_id, current_gw, player.get('team_name', ''))
    
    # Bench analysis and suggestions
    if not bench.empty:
        st.markdown("**Bench Players:**")
        st.info("💡 Consider these bench players if they have better fixtures/form:")
        
        for _, player in bench.iterrows():
            form_score = float(player['form']) if player['form'] else 0
            team_id = player.get('team', 0)
            fixture_diff = get_fixture_difficulty(team_id, current_gw) if team_id else 3
            
            # Suggest if player has good form and easy fixture
            if form_score >= 3 and fixture_diff <= 2:
                col1, col2, col3 = st.columns([2, 1, 2])
                
                with col1:
                    st.write(f"🌟 **{player['web_name']}** ({player['team_name']})")
                
                with col2:
                    st.success(f"Form: {form_score}")
                
                with col3:
                    if team_id:
                        render_fixture_info_card(team_id, current_gw, player.get('team_name', ''))
                    else:
                        st.success(f"Easy fixture ({fixture_diff})")
                
                st.caption(f"Consider starting over a defender/midfielder with poor form or hard fixtures")
    
    # Enhanced Bench Analysis
    if not bench.empty:
        st.markdown("### 🪑 Enhanced Bench Analysis")
        
        bench_recommendations = analyze_bench_vs_starting_xi(starting_xi, bench, current_gw, fixtures_df)
        
        if bench_recommendations:
            st.markdown("**💡 Recommended Bench ↔ Starting XI Changes:**")
            for rec in bench_recommendations:
                with st.expander(f"🔄 Swap: {rec['bench_player']} ↔ {rec['starting_player']}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.error(f"**Bench:** {rec['bench_player']}")
                        st.caption(f"Score: {rec['bench_score']:.1f}")
                    
                    with col2:
                        st.success(f"**Starting:** {rec['starting_player']}")
                        st.caption(f"Score: {rec['starting_score']:.1f}")
                    
                    st.info(f"**Reason:** {rec['reason']}")
        
        # Optimal bench order
        st.markdown("**📋 Optimal Bench Order:**")
        bench_order = optimize_bench_order_simple(bench, current_gw, fixtures_df)
        
        for i, player_info in enumerate(bench_order, 1):
            col1, col2, col3 = st.columns([1, 3, 2])
            
            with col1:
                st.write(f"**{i}.**")
            
            with col2:
                st.write(f"**{player_info['name']}** ({player_info['team']})")
            
            with col3:
                if player_info['priority'] == 'High':
                    st.success("High priority")
                elif player_info['priority'] == 'Medium':
                    st.warning("Medium priority")
                else:
                    st.error("Low priority")
            
            st.caption(player_info['reasoning'])


def analyze_bench_vs_starting_xi(starting_xi: pd.DataFrame, bench: pd.DataFrame, current_gw: int, fixtures_df: pd.DataFrame) -> list:
    """Analyze potential swaps between bench and starting XI."""
    recommendations = []
    
    try:
        # Calculate scores for all players
        starting_scores = {}
        bench_scores = {}
        
        for _, player in starting_xi.iterrows():
            score = calculate_gameweek_player_score(player, current_gw, fixtures_df)
            starting_scores[player['web_name']] = {
                'player': player,
                'score': score,
                'analysis': get_player_gameweek_analysis(player, current_gw, fixtures_df)
            }
        
        for _, player in bench.iterrows():
            score = calculate_gameweek_player_score(player, current_gw, fixtures_df)
            bench_scores[player['web_name']] = {
                'player': player,
                'score': score,
                'analysis': get_player_gameweek_analysis(player, current_gw, fixtures_df)
            }
        
        # Find potential swaps (same position)
        for bench_name, bench_info in bench_scores.items():
            bench_player = bench_info['player']
            bench_score = bench_info['score']
            bench_pos = bench_player['element_type']
            
            for starting_name, starting_info in starting_scores.items():
                starting_player = starting_info['player']
                starting_score = starting_info['score']
                starting_pos = starting_player['element_type']
                
                # Only recommend if same position and significant improvement
                if (bench_pos == starting_pos and 
                    bench_score > starting_score + 10):  # 10 point threshold
                    
                    reason = generate_swap_reason(bench_info['analysis'], starting_info['analysis'])
                    
                    recommendations.append({
                        'bench_player': bench_name,
                        'starting_player': starting_name,
                        'bench_score': bench_score,
                        'starting_score': starting_score,
                        'reason': reason
                    })
        
        # Sort by score difference
        recommendations.sort(key=lambda x: x['bench_score'] - x['starting_score'], reverse=True)
        return recommendations[:3]  # Top 3 recommendations
        
    except Exception:
        return []


def calculate_gameweek_player_score(player: pd.Series, current_gw: int, fixtures_df: pd.DataFrame) -> float:
    """Calculate a player's gameweek score based on form, fixtures, and other factors."""
    
    form_score = float(player.get('form', 0))
    total_points = player.get('total_points', 0)
    minutes = player.get('minutes', 0)
    price = player.get('now_cost', 0)
    
    # Get fixture difficulty
    fixture_diff = get_fixture_difficulty(player['team'], current_gw, fixtures_df)
    
    # Calculate components
    form_component = form_score * 20  # 0-100 (if form is 5)
    fixture_component = (6 - fixture_diff) * 10  # 0-50
    minutes_component = min(minutes / 1000, 1) * 15  # 0-15
    consistency_component = min(total_points / 20, 10)  # 0-10
    price_component = min((price - 40) / 10, 5)  # 0-5 for premium players
    
    total_score = (form_component + fixture_component + 
                  minutes_component + consistency_component + price_component)
    
    return total_score


def get_player_gameweek_analysis(player: pd.Series, current_gw: int, fixtures_df: pd.DataFrame) -> dict:
    """Get detailed gameweek analysis for a player."""
    
    form_score = float(player.get('form', 0))
    minutes = player.get('minutes', 0)
    fixture_diff = get_fixture_difficulty(player['team'], current_gw, fixtures_df)
    
    return {
        'form_score': form_score,
        'fixture_difficulty': fixture_diff,
        'minutes_security': min(minutes / 1000, 1),
        'news': player.get('news', ''),
        'good_form': form_score >= 3,
        'easy_fixture': fixture_diff <= 2,
        'secure_starter': minutes >= 800,
        'has_news': bool(player.get('news', ''))
    }


def generate_swap_reason(bench_analysis: dict, starting_analysis: dict) -> str:
    """Generate reason for recommending a swap."""
    
    reasons = []
    
    if bench_analysis['good_form'] and not starting_analysis['good_form']:
        reasons.append("bench player in better form")
    
    if bench_analysis['easy_fixture'] and not starting_analysis['easy_fixture']:
        reasons.append("bench player has easier fixture")
    
    if bench_analysis['minutes_security'] > starting_analysis['minutes_security'] + 0.2:
        reasons.append("bench player more likely to start")
    
    if starting_analysis['has_news']:
        reasons.append("starting player has injury/rotation concerns")
    
    if not reasons:
        reasons.append("bench player has better gameweek prospects")
    
    return f"Bench player recommended because: {', '.join(reasons)}"


def optimize_bench_order_simple(bench: pd.DataFrame, current_gw: int, fixtures_df: pd.DataFrame) -> list:
    """Optimize bench order for auto-substitutions."""
    
    bench_analysis = []
    
    for _, player in bench.iterrows():
        form_score = float(player.get('form', 0))
        minutes = player.get('minutes', 0)
        position = player.get('element_type', 4)
        fixture_diff = get_fixture_difficulty(player['team'], current_gw, fixtures_df)
        
        # Calculate priority score
        priority_score = 0
        
        # Form factor
        if form_score >= 4:
            priority_score += 3
        elif form_score >= 2:
            priority_score += 1
        
        # Minutes factor
        if minutes >= 1000:
            priority_score += 3
        elif minutes >= 500:
            priority_score += 1
        
        # Position factor (outfield players get priority over GK)
        if position != 1:  # Not goalkeeper
            priority_score += 2
        
        # Fixture factor
        if fixture_diff <= 2:
            priority_score += 1
        
        # Determine priority level
        if priority_score >= 6:
            priority = 'High'
        elif priority_score >= 3:
            priority = 'Medium'
        else:
            priority = 'Low'
        
        # Generate reasoning
        reasoning_parts = []
        if form_score >= 3:
            reasoning_parts.append("good form")
        if minutes >= 800:
            reasoning_parts.append("regular starter")
        if fixture_diff <= 2:
            reasoning_parts.append("easy fixture")
        if position != 1:
            reasoning_parts.append("outfield player")
        
        reasoning = f"Priority due to: {', '.join(reasoning_parts)}" if reasoning_parts else "Emergency bench option"
        
        bench_analysis.append({
            'name': player['web_name'],
            'team': player['team_name'],
            'priority': priority,
            'priority_score': priority_score,
            'reasoning': reasoning
        })
    
    # Sort by priority score
    bench_analysis.sort(key=lambda x: x['priority_score'], reverse=True)
    
    return bench_analysis


def render_captain_recommendations(team_df: pd.DataFrame, current_gw: int, fixtures_df: pd.DataFrame):
    """Recommend captain picks from user's squad."""
    st.markdown("### 👑 Captain Recommendations from Your Squad")
    
    # Calculate captain scores for current squad
    captain_candidates = []
    
    for _, player in team_df[team_df['is_starting']].iterrows():
        form_score = float(player['form']) if player['form'] else 0
        total_points = player['total_points']
        fixture_diff = get_fixture_difficulty(player['team'], current_gw, fixtures_df)
        
        # Captain scoring algorithm
        captain_score = (
            form_score * 25 +                    # Recent form (0-125 points)
            (total_points / 10) +                # Season points scaled
            (6 - fixture_diff) * 10 +            # Fixture difficulty bonus
            (player['now_cost'] / 2)             # Price factor (premium players)
        )
        
        captain_candidates.append({
            'name': player['web_name'],
            'team': player['team_name'],
            'form': form_score,
            'total_points': total_points,
            'price': player['now_cost'],
            'fixture_diff': fixture_diff,
            'captain_score': captain_score,
            'is_current_captain': player['is_captain']
        })
    
    # Sort by captain score
    captain_candidates.sort(key=lambda x: x['captain_score'], reverse=True)
    
    # Display top 3 recommendations
    st.markdown("**Top Captain Picks from Your Squad:**")
    
    for i, candidate in enumerate(captain_candidates[:3]):
        with st.container():
            col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 2])
            
            with col1:
                crown = "👑 " if candidate['is_current_captain'] else f"{i+1}. "
                st.write(f"**{crown}{candidate['name']}**")
                st.caption(f"{candidate['team']}")
            
            with col2:
                if candidate['form'] >= 4:
                    st.success(f"Form: {candidate['form']}")
                else:
                    st.warning(f"Form: {candidate['form']}")
            
            with col3:
                st.write(f"£{candidate['price']:.1f}M")
            
            with col4:
                if candidate['fixture_diff'] <= 2:
                    st.success(f"FDR: {candidate['fixture_diff']}")
                else:
                    st.warning(f"FDR: {candidate['fixture_diff']}")
            
            with col5:
                st.metric("Score", f"{candidate['captain_score']:.0f}")
            
            # Add reasoning
            reasoning = []
            if candidate['form'] >= 4:
                reasoning.append("great recent form")
            if candidate['fixture_diff'] <= 2:
                reasoning.append("easy fixture")
            if candidate['price'] >= 10:
                reasoning.append("premium player")
            if candidate['total_points'] >= 100:
                reasoning.append("consistent scorer")
            
            if reasoning:
                st.caption(f"💡 Good choice because of: {', '.join(reasoning)}")
            
            st.divider()


def render_transfer_recommendations(team_df: pd.DataFrame, current_gw: int, fpl_client):
    """Suggest transfer targets based on current team."""
    st.markdown("### 🔄 Transfer Recommendations")
    
    try:
        # Get all players for comparison
        all_players_df = fpl_client.get_players_df()
        
        # Identify problem players in current team
        problem_players = []
        
        for _, player in team_df.iterrows():
            issues = []
            form_score = float(player['form']) if player['form'] else 0
            
            if form_score < 2:
                issues.append("Poor form")
            if player['minutes'] < 300:
                issues.append("Limited playing time")
            if player.get('news', ''):
                issues.append("Injury/suspension news")
            
            if issues:
                problem_players.append({
                    'player': player,
                    'issues': issues,
                    'severity': len(issues)
                })
        
        # Sort by severity
        problem_players.sort(key=lambda x: x['severity'], reverse=True)
        
        if problem_players:
            st.markdown("**⚠️ Players to Consider Transferring Out:**")
            
            for prob in problem_players[:3]:  # Top 3 problems
                player = prob['player']
                col1, col2, col3 = st.columns([2, 2, 2])
                
                with col1:
                    st.write(f"**{player['web_name']}** ({player['team_name']})")
                    st.caption(f"£{player['now_cost']:.1f}M")
                
                with col2:
                    for issue in prob['issues']:
                        st.error(f"• {issue}")
                
                with col3:
                    # Find replacement suggestions
                    same_position = all_players_df[
                        (all_players_df['element_type'] == player['element_type']) &
                        (all_players_df['now_cost'] <= player['now_cost'] + 1.0) &
                        (all_players_df['now_cost'] >= player['now_cost'] - 1.0)
                    ].nlargest(3, 'form')
                    
                    if not same_position.empty:
                        replacement = same_position.iloc[0]
                        st.success(f"→ Consider: **{replacement['web_name']}**")
                        st.caption(f"{replacement['team_name']} - Form: {replacement['form']}")
                
                st.divider()
        else:
            st.success("✅ No obvious problem players in your squad!")
        
        # Show trending players by position
        st.markdown("**📈 Trending Players by Position:**")
        
        for pos_id, pos_name in {1: 'Goalkeepers', 2: 'Defenders', 3: 'Midfielders', 4: 'Forwards'}.items():
            trending = all_players_df[
                (all_players_df['element_type'] == pos_id) &
                (all_players_df['minutes'] >= 300)
            ].nlargest(2, 'form')
            
            if not trending.empty:
                st.markdown(f"**{pos_name}:**")
                for _, player in trending.iterrows():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**{player['web_name']}** ({player['team_name']})")
                    
                    with col2:
                        st.success(f"Form: {player['form']}")
                    
                    with col3:
                        st.write(f"£{player['now_cost']:.1f}M")
    
    except Exception as e:
        st.error(f"Error loading transfer recommendations: {str(e)}")


def render_gameweek_tips(team_df: pd.DataFrame, current_gw: int, fixtures_df: pd.DataFrame):
    """Provide general gameweek tips and insights."""
    st.markdown("### 💡 Gameweek Strategy Tips")
    
    # Analyze current team composition
    total_value = team_df['now_cost'].sum()
    avg_form = team_df['form'].astype(float).mean()
    starting_xi = team_df[team_df['is_starting']]
    
    # Provide personalized tips
    tips = []
    
    # Budget analysis
    if total_value < 95:
        tips.append({
            'type': 'success',
            'title': 'Budget Management',
            'content': f'You have £{100-total_value:.1f}M available - consider upgrading a key player!'
        })
    elif total_value > 99:
        tips.append({
            'type': 'warning',
            'title': 'Budget Tight',
            'content': 'Your budget is very tight - focus on free transfers and form players.'
        })
    
    # Form analysis
    if avg_form < 2.5:
        tips.append({
            'type': 'error',
            'title': 'Team Form Concern',
            'content': f'Average team form is {avg_form:.1f} - consider multiple transfers to improve.'
        })
    elif avg_form > 4:
        tips.append({
            'type': 'success',
            'title': 'Great Team Form',
            'content': f'Excellent average form of {avg_form:.1f} - your team is in great shape!'
        })
    
    # Formation tips
    formation_counts = starting_xi['element_type'].value_counts().sort_index()
    def_count = formation_counts.get(2, 0)
    mid_count = formation_counts.get(3, 0)
    fwd_count = formation_counts.get(4, 0)
    
    if fwd_count >= 3:
        tips.append({
            'type': 'info',
            'title': 'Attacking Formation',
            'content': 'You\'re playing an attacking formation - great for high ceiling, but risky if forwards blank.'
        })
    elif def_count >= 5:
        tips.append({
            'type': 'info',
            'title': 'Defensive Formation',
            'content': 'Conservative formation - good for clean sheet points but may limit attacking returns.'
        })
    
    # Display tips
    for tip in tips:
        if tip['type'] == 'success':
            st.success(f"✅ **{tip['title']}**: {tip['content']}")
        elif tip['type'] == 'warning':
            st.warning(f"⚠️ **{tip['title']}**: {tip['content']}")
        elif tip['type'] == 'error':
            st.error(f"❌ **{tip['title']}**: {tip['content']}")
        else:
            st.info(f"💡 **{tip['title']}**: {tip['content']}")
    
    # General gameweek strategy
    st.markdown("**🎯 General Strategy Tips:**")
    st.info("""
    **This Gameweek:**
    • Check for player injuries and suspensions before the deadline
    • Consider fixture difficulty when choosing your starting XI
    • Don't captain players with difficult away fixtures
    • Keep an eye on team rotation for cup matches
    • Save transfers if your team is performing well
    """)
    
    st.markdown("**📊 Key Metrics to Watch:**")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Team Value", f"£{total_value:.1f}M", f"Budget: £{100-total_value:.1f}M")
    
    with col2:
        st.metric("Average Form", f"{avg_form:.1f}", "Higher is better")
    
    with col3:
        easy_fixtures = sum(1 for _, player in starting_xi.iterrows() 
                          if get_fixture_difficulty(player['team'], current_gw, fixtures_df) <= 2)
        st.metric("Easy Fixtures", f"{easy_fixtures}/11", "Starting XI")


def get_fixture_difficulty(team_id_or_name, gameweek: int, fixtures_df: pd.DataFrame = None) -> int:
    """Get fixture difficulty for a team in a specific gameweek using official FPL FDR."""
    try:
        # If team_id_or_name is a number, use the new API method
        if isinstance(team_id_or_name, (int, str)) and str(team_id_or_name).isdigit():
            team_id = int(team_id_or_name)
            difficulty, venue, opponent = get_team_fixture_difficulty(team_id, gameweek)
            return difficulty
        
        # Fallback for team names (legacy support)
        if fixtures_df is not None and not fixtures_df.empty:
            team_name = str(team_id_or_name)
            
            # Filter fixtures for the gameweek
            gw_fixtures = fixtures_df[fixtures_df.get('event') == gameweek]
            
            if gw_fixtures.empty:
                return 3
            
            # Find team's fixture (simplified - using team names)
            team_fixture = gw_fixtures[
                (gw_fixtures.get('team_h_name', '').str.contains(team_name[:6], case=False, na=False)) |
                (gw_fixtures.get('team_a_name', '').str.contains(team_name[:6], case=False, na=False))
            ]
            
            if not team_fixture.empty:
                fixture = team_fixture.iloc[0]
                # Return difficulty based on home/away
                if team_name[:6].lower() in str(fixture.get('team_h_name', '')).lower():
                    return fixture.get('team_h_difficulty', 3)
                else:
                    return fixture.get('team_a_difficulty', 3)
        
        return 3  # Default moderate difficulty
        
    except Exception:
        return 3  # Default on any error


def render_manual_team_analysis():
    """Render team analysis using manual team ID (read-only mode)."""
    team_id = st.session_state.get('manual_team_id')
    
    if not team_id:
        st.error("No team ID found. Please go back and enter your team ID.")
        return
    
    st.header(f"📊 Team Analysis (Team ID: {team_id})")
    st.info("🔒 **Read-Only Mode**: Viewing team data without login. Some features may be limited.")
    
    try:
        # Initialize a basic FPL client for public data
        if 'fpl_client' not in st.session_state:
            from src.data.api_client import FPLClient
            st.session_state.fpl_client = FPLClient()
        
        fpl_client = st.session_state.fpl_client
        
        # Try to fetch team data using public API endpoints
        with st.spinner("📊 Fetching your team data..."):
            # Get current gameweek using improved detection
            try:
                current_gw, event_info = get_current_gameweek()
                st.info(f"🎯 Detected Current Gameweek: {current_gw} ({event_info.get('name', 'Unknown')})")
            except Exception as e:
                st.warning(f"Could not detect current gameweek: {str(e)}. Using Gameweek 1.")
                current_gw = 1
                event_info = {'name': 'Gameweek 1'}
            
            # Fetch team picks for current gameweek with fallback logic
            import requests
            team_data = None
            picks = []
            
            # Try current gameweek first
            team_url = f"https://fantasy.premierleague.com/api/entry/{team_id}/event/{current_gw}/picks/"
            st.info(f"🔍 Trying: {team_url}")
            response = requests.get(team_url, timeout=10)
            
            if response.status_code == 200:
                team_data = response.json()
                picks = team_data.get('picks', [])
                st.success(f"✅ Found team data for Gameweek {current_gw}")
            else:
                st.warning(f"⚠️ Gameweek {current_gw} data not available (Status: {response.status_code})")
            
            # If current gameweek fails, try previous gameweeks
            if not picks and current_gw > 1:
                for fallback_gw in range(current_gw - 1, 0, -1):
                    fallback_url = f"https://fantasy.premierleague.com/api/entry/{team_id}/event/{fallback_gw}/picks/"
                    fallback_response = requests.get(fallback_url, timeout=10)
                    
                    if fallback_response.status_code == 200:
                        team_data = fallback_response.json()
                        picks = team_data.get('picks', [])
                        if picks:
                            st.info(f"📋 Showing team data from Gameweek {fallback_gw} (most recent available)")
                            current_gw = fallback_gw  # Update current_gw for display
                            break
            
            if picks:
                # Get player data to match with picks
                players_df = fpl_client.get_players_df()
                
                # Create team DataFrame
                team_players = []
                for pick in picks:
                    player_data = players_df[players_df['id'] == pick['element']]
                    if not player_data.empty:
                        player = player_data.iloc[0].to_dict()
                        player['is_captain'] = pick['is_captain']
                        player['is_vice_captain'] = pick['is_vice_captain']
                        player['multiplier'] = pick['multiplier']
                        player['position_in_team'] = pick['position']
                        player['is_starting'] = pick['position'] <= 11
                        team_players.append(player)
                
                if not team_players:
                    st.error("Could not load player data for your team.")
                    return
                
                team_df = pd.DataFrame(team_players)
                
                # Display team overview
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    total_value = team_df['now_cost'].sum()
                    st.metric("Team Value", f"£{total_value:.1f}M")
                
                with col2:
                    total_points = team_df['total_points'].sum()
                    st.metric("Total Points", f"{total_points:,}")
                
                with col3:
                    avg_form = team_df['form'].astype(float).mean()
                    st.metric("Average Form", f"{avg_form:.1f}")
                
                with col4:
                    starting_xi_value = team_df[team_df['is_starting']]['now_cost'].sum()
                    st.metric("Starting XI Value", f"£{starting_xi_value:.1f}M")
                
                # Success message
                st.success("✅ Team data loaded successfully! This is read-only mode - for full features, try logging in above.")
                
                # Add gameweek assistance
                render_gameweek_assistance(team_df, current_gw)
                
                # Logout option
                if st.button("🔄 Enter Different Team ID"):
                    del st.session_state.manual_team_id
                    st.rerun()
                    
            else:
                st.error("No team data found. Please check your Team ID.")
                st.info("💡 This could be because:")
                st.write("- The current gameweek hasn't started yet")
                st.write("- Your team hasn't been set for recent gameweeks") 
                st.write("- The Team ID is incorrect")
                
                if st.button("🔄 Try Again"):
                    st.rerun()
    
    except Exception as e:
        st.error(f"Error loading team data: {str(e)}")
        st.info("This might be due to:")
        st.write("- Invalid Team ID")
        st.write("- Private team settings") 
        st.write("- FPL server issues")
        
        if st.button("🔄 Try Different Team ID"):
            del st.session_state.manual_team_id
            st.rerun()


def render_page():
    """Main page rendering function with enhanced visual design."""
    # Add custom CSS
    add_custom_css()
    
    # Get current gameweek for proper recommendations
    try:
        current_gw, event_info = get_current_gameweek()
        render_visual_team_header(current_gw, event_info)
    except Exception:
        st.title("🏠 My FPL Team")
        st.markdown("Analyze your current Fantasy Premier League team and get personalized recommendations.")
        current_gw = 1
        event_info = {'name': 'Gameweek 1'}
    
    # Check for manual team ID mode first
    if 'manual_team_id' in st.session_state and st.session_state.manual_team_id:
        render_manual_team_analysis()
        return
    
    # Authentication section
    render_login_section()
    
    # Only show team analysis if logged in
    if 'fpl_auth' in st.session_state and st.session_state.fpl_auth.is_logged_in():
        
        # Get team analysis
        try:
            # Initialize analyzer
            fpl_client = st.session_state.fpl_client
            auth = st.session_state.fpl_auth
            
            # Get AI client if available
            ai_client = None
            try:
                api_key = os.getenv('GEMINI_API_KEY')
                if api_key:
                    ai_client = GeminiAIClient(api_key=api_key)
            except:
                pass
            
            analyzer = UserTeamAnalyzer(fpl_client, auth, ai_client)
            
            with st.spinner("🔍 Analyzing your team..."):
                team_analysis = analyzer.analyze_current_team()
            
            # Create tabs for different sections
            tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
                "📊 Overview",
                "👤 Players", 
                "⚠️ Issues",
                "🔄 Transfers",
                "🏆 Captain",
                "🤖 AI Insights"
            ])
            
            with tab1:
                render_team_overview(team_analysis)
            
            with tab2:
                render_player_performance(team_analysis)
            
            with tab3:
                render_problem_players(team_analysis)
            
            with tab4:
                render_transfer_suggestions(team_analysis)
            
            with tab5:
                render_captaincy_analysis(team_analysis)
            
            with tab6:
                render_ai_insights(team_analysis)
            
            # Add gameweek assistance section
            st.divider()
            
            # Get current gameweek and team data for gameweek assistance
            try:
                current_gw, event_info = get_current_gameweek()
                
                if current_gw:
                    # Create a team DataFrame from user's picks
                    user_team_data = st.session_state.fpl_auth.get_user_team()
                    if user_team_data and 'picks' in user_team_data:
                        players_df = st.session_state.fpl_client.get_players_df()
                        
                        team_players = []
                        for pick in user_team_data['picks']:
                            player_data = players_df[players_df['id'] == pick['element']]
                            if not player_data.empty:
                                player = player_data.iloc[0].to_dict()
                                player['is_captain'] = pick['is_captain']
                                player['is_vice_captain'] = pick['is_vice_captain']
                                player['is_starting'] = pick['position'] <= 11
                                team_players.append(player)
                        
                        if team_players:
                            team_df = pd.DataFrame(team_players)
                            render_gameweek_assistance(team_df, current_gw)
                            
            except Exception as gw_error:
                st.info("Gameweek assistance temporarily unavailable.")
                
        except Exception as e:
            st.error(f"Error analyzing team: {e}")
            st.info("Please try refreshing the page or reconnecting your account.")


if __name__ == "__main__":
    render_page()
