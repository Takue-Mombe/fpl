"""
Captain picks analysis page for FPL Manager Assistant.
"""
import streamlit as st
import pandas as pd
import numpy as np
from typing import Dict, List, Optional

from src.data.api_client import FPLClient
from src.analysis.player_analyzer import PlayerAnalyzer
from src.analysis.form_analyzer import FormAnalyzer
from src.analysis.fixture_analyzer import FixtureAnalyzer
from src.visualization.charts import FPLCharts
from app.components.metrics import render_player_metrics


def render_formation_display_captain(team_df: pd.DataFrame, captain_name: str = None):
    """Render team in formation layout with captain highlighting."""
    
    # Group players by position
    goalkeepers = team_df[team_df['element_type'] == 1]
    defenders = team_df[team_df['element_type'] == 2]
    midfielders = team_df[team_df['element_type'] == 3]
    forwards = team_df[team_df['element_type'] == 4]
    
    # Create formation display
    st.markdown("### ⚽ Your Starting XI")
    
    # Add custom CSS for formation styling
    st.markdown("""
    <style>
    .captain-formation-container {
        background: linear-gradient(45deg, #1e3c72, #2a5298);
        border-radius: 15px;
        padding: 20px;
        margin: 10px 0;
        position: relative;
        min-height: 400px;
    }
    .captain-player-card {
        background: white;
        border-radius: 10px;
        padding: 8px;
        margin: 5px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border: 2px solid #ddd;
        min-height: 70px;
        cursor: pointer;
        transition: all 0.3s ease;
    }
    .captain-player-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    .captain-highlight {
        background: linear-gradient(145deg, #FFD700, #FFA500);
        border: 3px solid #FF6B35;
        box-shadow: 0 6px 12px rgba(255,107,53,0.4);
        font-weight: bold;
        animation: captain-glow 2s ease-in-out infinite alternate;
    }
    @keyframes captain-glow {
        from { box-shadow: 0 6px 12px rgba(255,107,53,0.4); }
        to { box-shadow: 0 8px 16px rgba(255,107,53,0.7); }
    }
    .captain-candidate {
        background: linear-gradient(145deg, #e8f5e8, #c8e6c9);
        border: 2px solid #4caf50;
        box-shadow: 0 3px 6px rgba(76,175,80,0.2);
    }
    .formation-header-captain {
        text-align: center;
        color: white;
        font-weight: bold;
        margin-bottom: 15px;
        font-size: 1.3em;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.7);
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Calculate formation
    formation = f"{len(defenders)}-{len(midfielders)}-{len(forwards)}"
    
    with st.container():
        st.markdown(f'<div class="captain-formation-container">', unsafe_allow_html=True)
        st.markdown(f'<div class="formation-header-captain">👑 Formation: {formation} 👑</div>', unsafe_allow_html=True)
        
        # Display forwards (top)
        if not forwards.empty:
            st.markdown("**🎯 FORWARDS**")
            cols = st.columns(max(len(forwards), 1))
            for i, (_, player) in enumerate(forwards.iterrows()):
                if i < len(cols):
                    with cols[i]:
                        render_captain_player_card(player, captain_name)
        
        # Display midfielders
        if not midfielders.empty:
            st.markdown("**⚽ MIDFIELDERS**")
            cols = st.columns(max(len(midfielders), 1))
            for i, (_, player) in enumerate(midfielders.iterrows()):
                if i < len(cols):
                    with cols[i]:
                        render_captain_player_card(player, captain_name)
        
        # Display defenders
        if not defenders.empty:
            st.markdown("**🛡️ DEFENDERS**")
            cols = st.columns(max(len(defenders), 1))
            for i, (_, player) in enumerate(defenders.iterrows()):
                if i < len(cols):
                    with cols[i]:
                        render_captain_player_card(player, captain_name)
        
        # Display goalkeeper (bottom)
        if not goalkeepers.empty:
            st.markdown("**🥅 GOALKEEPER**")
            cols = st.columns([1, 2, 1])  # Center the goalkeeper
            with cols[1]:
                for _, player in goalkeepers.iterrows():
                    render_captain_player_card(player, captain_name)
        
        st.markdown('</div>', unsafe_allow_html=True)


def render_captain_player_card(player: pd.Series, captain_name: str = None):
    """Render individual player card with captain highlighting."""
    is_captain = player['web_name'] == captain_name
    is_captain_candidate = player.get('captain_score', 0) > 50  # High captain score
    
    captain_icon = "👑 " if is_captain else "⭐ " if is_captain_candidate else ""
    
    # Get player details
    player_name = player['web_name']
    team_name = player['team_name']
    price = player['now_cost']
    form = player.get('form', 0)
    captain_score = player.get('captain_score', 0)
    
    # Truncate long names for display
    display_name = player_name if len(player_name) <= 10 else player_name[:8] + "..."
    display_team = team_name if len(team_name) <= 8 else team_name[:6] + "..."
    
    # Choose card style
    if is_captain:
        st.markdown(f"""
        <div class="captain-highlight" style="
            background: linear-gradient(145deg, #FFD700, #FFA500);
            border: 3px solid #FF6B35;
            border-radius: 10px;
            padding: 10px;
            text-align: center;
            margin: 5px;
            box-shadow: 0 6px 12px rgba(255,107,53,0.4);
        ">
            <div style="font-weight: bold; color: #8B0000; font-size: 1.0em;">
                {captain_icon}{display_name}
            </div>
            <div style="font-size: 0.7em; color: #654321;">
                {display_team}
            </div>
            <div style="font-size: 0.7em; color: #654321;">
                £{price:.1f}M | Form: {form}
            </div>
            <div style="font-size: 0.6em; color: #654321; font-weight: bold;">
                Captain Score: {captain_score:.0f}
            </div>
        </div>
        """, unsafe_allow_html=True)
    elif is_captain_candidate:
        st.markdown(f"""
        <div style="
            background: linear-gradient(145deg, #e8f5e8, #c8e6c9);
            border: 2px solid #4caf50;
            border-radius: 10px;
            padding: 10px;
            text-align: center;
            margin: 5px;
            box-shadow: 0 3px 6px rgba(76,175,80,0.2);
        ">
            <div style="font-weight: bold; color: #2e7d32; font-size: 0.9em;">
                {captain_icon}{display_name}
            </div>
            <div style="font-size: 0.7em; color: #4caf50;">
                {display_team}
            </div>
            <div style="font-size: 0.7em; color: #4caf50;">
                £{price:.1f}M | Form: {form}
            </div>
            <div style="font-size: 0.6em; color: #2e7d32; font-weight: bold;">
                Captain Score: {captain_score:.0f}
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="
            background: white;
            border: 2px solid #ddd;
            border-radius: 10px;
            padding: 10px;
            text-align: center;
            margin: 5px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        ">
            <div style="font-weight: bold; color: #333; font-size: 0.9em;">
                {display_name}
            </div>
            <div style="font-size: 0.7em; color: #666;">
                {display_team}
            </div>
            <div style="font-size: 0.7em; color: #666;">
                £{price:.1f}M | Form: {form}
            </div>
            <div style="font-size: 0.6em; color: #888;">
                Score: {captain_score:.0f}
            </div>
        </div>
        """, unsafe_allow_html=True)


def create_sample_formation_with_captain(filtered_df: pd.DataFrame) -> pd.DataFrame:
    """Create a sample formation (3-4-3) with top players by position."""
    
    try:
        # Get top players by position based on captain score
        top_gk = filtered_df[filtered_df['element_type'] == 1].nlargest(1, 'captain_score')
        top_def = filtered_df[filtered_df['element_type'] == 2].nlargest(3, 'captain_score')
        top_mid = filtered_df[filtered_df['element_type'] == 3].nlargest(4, 'captain_score')
        top_fwd = filtered_df[filtered_df['element_type'] == 4].nlargest(3, 'captain_score')
        
        # Combine into formation
        formation_team = pd.concat([top_gk, top_def, top_mid, top_fwd], ignore_index=True)
        
        # If we don't have enough players in any position, fill with available players
        if len(formation_team) < 11:
            # Get remaining players to fill formation
            existing_ids = formation_team['id'].tolist() if 'id' in formation_team.columns else []
            remaining_players = filtered_df[~filtered_df['id'].isin(existing_ids)] if 'id' in filtered_df.columns else filtered_df
            
            # Fill remaining spots
            needed = 11 - len(formation_team)
            if needed > 0 and not remaining_players.empty:
                additional = remaining_players.nlargest(needed, 'captain_score')
                formation_team = pd.concat([formation_team, additional], ignore_index=True)
        
        # Ensure we have exactly 11 players (or as close as possible)
        formation_team = formation_team.head(11)
        
        return formation_team
        
    except Exception as e:
        # Return empty DataFrame if creation fails
        return pd.DataFrame()


def render_page():
    """Render captain picks page."""
    st.title("👑 Captain Picks")
    
    # Initialize components
    if 'fpl_client' not in st.session_state:
        st.session_state.fpl_client = FPLClient()
    
    charts = FPLCharts()
    
    # Get data
    try:
        players_df = st.session_state.fpl_client.get_players_df()
        if not players_df.empty and 'position' not in players_df.columns:
            players_df['position'] = players_df['element_type'].map({1: 'GKP', 2: 'DEF', 3: 'MID', 4: 'FWD'})
    except Exception as e:
        st.error(f"Error loading player data: {e}")
        players_df = pd.DataFrame()
    
    try:
        fixtures = st.session_state.fpl_client.get_fixtures()
        fixtures_df = pd.DataFrame(fixtures) if isinstance(fixtures, list) else fixtures
    except Exception as e:
        st.error(f"Error loading fixtures data: {e}")
        fixtures_df = pd.DataFrame()
    
    if players_df.empty:
        st.error("Unable to fetch player data. Please try again.")
        return
    
    # Captain analysis settings
    st.subheader("Captain Analysis Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        analysis_type = st.selectbox(
            "Analysis Type",
            [
                "Form Based",
                "Fixture Based",
                "Combined Analysis",
                "Premium Players Only"
            ]
        )
        
        if analysis_type == "Premium Players Only":
            min_price = 8.0
        else:
            min_price = st.number_input(
                "Minimum Price (£M)",
                min_value=4.0,
                max_value=14.0,
                value=6.0,
                step=0.5
            )
    
    with col2:
        min_minutes = st.number_input(
            "Minimum Minutes Played",
            min_value=0,
            max_value=900,
            value=270,
            step=90,
            help="Minutes played in last 3 games"
        )
        
        exclude_teams = st.multiselect(
            "Exclude Teams",
            players_df['team_name'].unique().tolist()
        )
    
    # Filter players
    filtered_df = players_df[
        (players_df['now_cost'] >= min_price * 10) &
        (players_df['minutes'] >= min_minutes) &
        (~players_df['team_name'].isin(exclude_teams))
    ].copy()
    
    # Calculate captain scores
    filtered_df['captain_score'] = _calculate_captain_scores(
        filtered_df,
        fixtures_df,
        analysis_type
    )
    
    # Display top captain picks
    st.subheader("Top Captain Picks")
    
    top_picks = filtered_df.nlargest(5, 'captain_score')
    
    for idx, (_, player) in enumerate(top_picks.iterrows(), 1):
        st.markdown(f"### {idx}. {player['web_name']} ({player['team_name']})")
        
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            render_player_metrics(player.to_dict())
        
        with col2:
            st.metric(
                "Captain Score",
                f"{player['captain_score']:.1f}",
                help="Overall captaincy rating out of 100"
            )
        
        with col3:
            next_fixture = _get_next_fixture(
                player['team'],
                fixtures_df
            )
            if next_fixture:
                st.write("Next Fixture:")
                st.write(next_fixture)
        
        # Player form trend
        history = st.session_state.fpl_client.get_player_summary(
            player['id']
        ).get('history', [])
        
        if history:
            st.plotly_chart(
                charts.player_form_trend(
                    history,
                    f"{player['web_name']} Form Trend"
                ),
                use_container_width=True
            )
            
            # Form analysis
            form_analyzer = FormAnalyzer(history)
            form_summary = form_analyzer.get_form_summary()
            
            st.info(
                f"**Form Analysis:** {form_summary['form_recommendation']}\n\n"
                f"- Recent performance shows a {form_summary['points_trend']} trend\n"
                f"- Averaging {form_summary['average_points']:.1f} points per game\n"
                f"- {'Good' if form_summary['bonus_magnet'] else 'Limited'} bonus point potential"
            )
    
    # Formation Display with Captain Highlighted
    st.subheader("👑 Captain Selection on Formation")
    
    # Create a sample formation with top players
    sample_team = create_sample_formation_with_captain(filtered_df)
    
    if not sample_team.empty:
        # Get the best captain choice
        best_captain = top_picks.iloc[0]['web_name'] if not top_picks.empty else None
        
        # Display formation with captain highlighted
        render_formation_display_captain(sample_team, best_captain)
        
        # Captain selection controls
        st.markdown("### 🎯 Choose Your Captain")
        
        captain_options = sample_team['web_name'].tolist()
        selected_captain = st.selectbox(
            "Select Captain from Formation:",
            captain_options,
            index=captain_options.index(best_captain) if best_captain in captain_options else 0
        )
        
        if st.button("🔄 Update Formation with New Captain"):
            render_formation_display_captain(sample_team, selected_captain)
            
            # Show captain stats
            captain_stats = sample_team[sample_team['web_name'] == selected_captain].iloc[0]
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Captain", selected_captain)
            with col2:
                st.metric("Price", f"£{captain_stats['now_cost']:.1f}M")
            with col3:
                st.metric("Form", f"{captain_stats.get('form', 0)}")
            with col4:
                st.metric("Captain Score", f"{captain_stats.get('captain_score', 0):.0f}")
    else:
        st.warning("Unable to create formation display - insufficient player data")
    
    # Historical captain performance
    st.subheader("Historical Captain Performance")
    
    if st.session_state.get('is_authenticated'):
        st.info("Login to view your historical captain performance")
    else:
        # TODO: Add historical captain performance analysis
        pass
    
    # Captain picks insights
    with st.expander("Captain Selection Tips", expanded=False):
        st.markdown("""
        ### Tips for Captain Selection
        
        1. **Form Consideration**
            - Look for players in good goal-scoring form
            - Consider recent bonus point accumulation
            - Check minutes played and rotation risk
        
        2. **Fixture Analysis**
            - Home games generally preferred
            - Check opponent's defensive record
            - Consider team's attacking potential
        
        3. **Historical Performance**
            - Review performance against similar opponents
            - Check home/away split
            - Consider seasonal patterns
        
        4. **Team Context**
            - Set-piece takers are valuable
            - Central attacking players preferred
            - Team's attacking form matters
        """)

def _calculate_captain_scores(
    df: pd.DataFrame,
    fixtures_df: pd.DataFrame,
    analysis_type: str
) -> pd.Series:
    """Calculate captain scores based on analysis type."""
    
    # Base weights
    weights = {
        "form": 0.3,
        "fixture": 0.2,
        "points_per_game": 0.2,
        "bonus": 0.1,
        "ict": 0.1,
        "ownership": 0.1
    }
    
    # Adjust weights based on analysis type
    if analysis_type == "Form Based":
        weights = {
            "form": 0.4,
            "points_per_game": 0.3,
            "bonus": 0.2,
            "ict": 0.1
        }
    elif analysis_type == "Fixture Based":
        weights = {
            "fixture": 0.4,
            "form": 0.2,
            "points_per_game": 0.2,
            "bonus": 0.1,
            "ownership": 0.1
        }
    
    # Calculate components
    scores = pd.Series(index=df.index, dtype=float)
    
    # Form score
    max_form = df['form'].astype(float).max()
    form_score = df['form'].astype(float) / max_form * 100
    
    # Points per game score
    max_ppg = df['points_per_game'].astype(float).max()
    ppg_score = df['points_per_game'].astype(float) / max_ppg * 100
    
    # Bonus score
    max_bonus = df['bonus'].astype(float).max()
    bonus_score = df['bonus'].astype(float) / max_bonus * 100
    
    # ICT score
    max_ict = df['ict_index'].astype(float).max()
    ict_score = df['ict_index'].astype(float) / max_ict * 100
    
    # Ownership score
    max_ownership = df['selected_by_percent'].astype(float).max()
    ownership_score = df['selected_by_percent'].astype(float) / max_ownership * 100
    
    # Fixture score
    fixture_scores = pd.Series(index=df.index, data=50.0)  # Default neutral score
    if fixtures_df is not None:
        # Build minimal teams_df with id/name for fixture analyzer
        teams_df = df[['team', 'team_name']].drop_duplicates().rename(columns={'team': 'id', 'team_name': 'name'})
        fixture_analyzer = FixtureAnalyzer(fixtures_df, teams_df)
        for idx, player in df.iterrows():
            difficulty = fixture_analyzer.calculate_fixture_difficulty_score(player['team'])
            fixture_scores[idx] = (5 - difficulty) / 4 * 100  # Convert to 0-100 scale
    
    # Calculate weighted score
    for component, weight in weights.items():
        if component == "form":
            scores = scores.add(form_score * weight, fill_value=0)
        elif component == "fixture":
            scores = scores.add(fixture_scores * weight, fill_value=0)
        elif component == "points_per_game":
            scores = scores.add(ppg_score * weight, fill_value=0)
        elif component == "bonus":
            scores = scores.add(bonus_score * weight, fill_value=0)
        elif component == "ict":
            scores = scores.add(ict_score * weight, fill_value=0)
        elif component == "ownership":
            scores = scores.add(ownership_score * weight, fill_value=0)
    
    return scores

def _get_next_fixture(
    team_id: int,
    fixtures_df: pd.DataFrame
) -> Optional[str]:
    """Get next fixture for a team."""
    if fixtures_df is None:
        return None
        
    next_fixtures = fixtures_df[
        ((fixtures_df['team_h'] == team_id) |
         (fixtures_df['team_a'] == team_id)) &
        (pd.to_datetime(fixtures_df['kickoff_time']) > pd.Timestamp.now(tz='UTC'))
    ]
    
    if next_fixtures.empty:
        return None
        
    next_fixture = next_fixtures.iloc[0]
    
    if next_fixture['team_h'] == team_id:
        opponent = next_fixture['team_a_name']
        location = 'H'
        difficulty = next_fixture['team_h_difficulty']
    else:
        opponent = next_fixture['team_h_name']
        location = 'A'
        difficulty = next_fixture['team_a_difficulty']
    
    return f"{opponent} ({location}) [FDR: {difficulty}]"

# Render the page
render_page()
