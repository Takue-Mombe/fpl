"""
Optimal team selection page for FPL Manager Assistant.
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Optional

from src.data.api_client import FPLClient
from src.analysis.team_optimizer import TeamOptimizer
from src.analysis.fixture_analyzer import FixtureAnalyzer
from src.visualization.charts import FPLCharts
import plotly.graph_objects as go
from app.components.metrics import render_team_metrics, render_optimization_metrics
from app.components.filters import render_team_filters


def render_formation_display(team_df: pd.DataFrame, captain_name: str = None):
    """Render team in formation layout like a football pitch."""
    
    # Group players by position
    goalkeepers = team_df[team_df['element_type'] == 1]
    defenders = team_df[team_df['element_type'] == 2]
    midfielders = team_df[team_df['element_type'] == 3]
    forwards = team_df[team_df['element_type'] == 4]
    
    # Create formation display
    st.markdown("### ⚽ Formation View")
    
    # Add custom CSS for formation styling
    st.markdown("""
    <style>
    .formation-container {
        background: linear-gradient(45deg, #2E8B57, #228B22);
        border-radius: 15px;
        padding: 20px;
        margin: 10px 0;
        position: relative;
        min-height: 400px;
    }
    .player-card {
        background: white;
        border-radius: 10px;
        padding: 8px;
        margin: 5px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border: 2px solid #ddd;
        min-height: 60px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .captain-card {
        background: linear-gradient(145deg, #FFD700, #FFA500);
        border: 3px solid #FF6B35;
        box-shadow: 0 4px 8px rgba(255,107,53,0.3);
        font-weight: bold;
        animation: glow 2s ease-in-out infinite alternate;
    }
    @keyframes glow {
        from { box-shadow: 0 4px 8px rgba(255,107,53,0.3); }
        to { box-shadow: 0 6px 12px rgba(255,107,53,0.6); }
    }
    .player-name {
        font-weight: bold;
        font-size: 0.9em;
        color: #333;
        margin-bottom: 2px;
    }
    .player-details {
        font-size: 0.7em;
        color: #666;
    }
    .position-line {
        display: flex;
        justify-content: center;
        align-items: center;
        margin: 15px 0;
        gap: 10px;
        flex-wrap: wrap;
    }
    .formation-header {
        text-align: center;
        color: white;
        font-weight: bold;
        margin-bottom: 15px;
        font-size: 1.2em;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Calculate formation
    formation = f"{len(defenders)}-{len(midfielders)}-{len(forwards)}"
    
    with st.container():
        st.markdown(f'<div class="formation-container">', unsafe_allow_html=True)
        st.markdown(f'<div class="formation-header">⚽ Formation: {formation} ⚽</div>', unsafe_allow_html=True)
        
        # Display forwards (top)
        if not forwards.empty:
            st.markdown("**🎯 FORWARDS**")
            cols = st.columns(max(len(forwards), 1))
            for i, (_, player) in enumerate(forwards.iterrows()):
                if i < len(cols):
                    with cols[i]:
                        render_player_card(player, captain_name)
        
        # Display midfielders
        if not midfielders.empty:
            st.markdown("**⚽ MIDFIELDERS**")
            cols = st.columns(max(len(midfielders), 1))
            for i, (_, player) in enumerate(midfielders.iterrows()):
                if i < len(cols):
                    with cols[i]:
                        render_player_card(player, captain_name)
        
        # Display defenders
        if not defenders.empty:
            st.markdown("**🛡️ DEFENDERS**")
            cols = st.columns(max(len(defenders), 1))
            for i, (_, player) in enumerate(defenders.iterrows()):
                if i < len(cols):
                    with cols[i]:
                        render_player_card(player, captain_name)
        
        # Display goalkeeper (bottom)
        if not goalkeepers.empty:
            st.markdown("**🥅 GOALKEEPER**")
            cols = st.columns([1, 2, 1])  # Center the goalkeeper
            with cols[1]:
                for _, player in goalkeepers.iterrows():
                    render_player_card(player, captain_name)
        
        st.markdown('</div>', unsafe_allow_html=True)


def render_player_card(player: pd.Series, captain_name: str = None):
    """Render individual player card."""
    is_captain = player['web_name'] == captain_name
    
    captain_icon = "👑 " if is_captain else ""
    
    # Get player details
    player_name = player['web_name']
    team_name = player['team_name']
    price = player['now_cost']
    form = player.get('form', 0)
    
    # Truncate long names for display
    display_name = player_name if len(player_name) <= 10 else player_name[:8] + "..."
    display_team = team_name if len(team_name) <= 8 else team_name[:6] + "..."
    
    # Choose card style
    if is_captain:
        st.markdown(f"""
        <div style="
            background: linear-gradient(145deg, #FFD700, #FFA500);
            border: 3px solid #FF6B35;
            border-radius: 10px;
            padding: 10px;
            text-align: center;
            margin: 5px;
            box-shadow: 0 4px 8px rgba(255,107,53,0.4);
            animation: pulse 2s infinite;
        ">
            <div style="font-weight: bold; color: #8B0000; font-size: 0.9em;">
                {captain_icon}{display_name}
            </div>
            <div style="font-size: 0.7em; color: #654321;">
                {display_team}
            </div>
            <div style="font-size: 0.7em; color: #654321;">
                £{price:.1f}M | Form: {form}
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
        </div>
        """, unsafe_allow_html=True)

def render_page():
    """Render optimal team page."""
    st.title("🏆 Optimal Team")
    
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
    
    # Team optimization controls
    st.subheader("Optimization Settings")
    
    # Optimization mode info
    with st.expander("ℹ️ Optimization Modes Explained", expanded=False):
        st.markdown("""
        ### 🚀 Fast AI Optimization (Recommended)
        - **Speed**: ⚡ Instant (1-3 seconds)
        - **Data**: Uses cached player stats (form, total points, minutes)
        - **AI**: Quick 3-bullet insights
        - **Best for**: Quick decisions, regular use
        
        ### 🤖 Deep AI Analysis
        - **Speed**: 🐌 Slow (30-60 seconds)
        - **Data**: Fetches individual player history from API
        - **AI**: Detailed analysis with historical trends
        - **Best for**: Thorough analysis, wildcard planning
        
        ### ⚡ Basic Optimization
        - **Speed**: ⚡ Fast (2-5 seconds)
        - **Data**: Basic player stats only
        - **AI**: None
        - **Best for**: Simple team building without AI
        """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        budget = st.number_input(
            "Budget (£M)",
            min_value=80.0,
            max_value=120.0,
            value=100.0,
            step=0.1
        )
        
        chips = {
            "wildcard": st.checkbox("Use Wildcard"),
            "free_hit": st.checkbox("Use Free Hit")
        }
    
    with col2:
        existing_team = None
        if st.session_state.get('is_authenticated'):
            use_existing = st.checkbox(
                "Optimize Current Team",
                help="Use your current team as a base"
            )
            if use_existing:
                # TODO: Get user's current team
                pass
    
    # Advanced filters
    with st.expander("Advanced Settings", expanded=False):
        filters = render_team_filters()
    
    # Add optimization options with speed choices
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🚀 Fast AI Optimization", type="primary"):
            with st.spinner("🚀 Fast AI optimization using cached data..."):
                optimizer = TeamOptimizer(
                    players_df=players_df,
                    budget=budget,
                    existing_team=existing_team,
                    fpl_client=st.session_state.fpl_client
                )
                
                # Use the new fast AI optimization
                result = optimizer.optimize_team_with_ai_fast(
                    strategy=filters['strategy'],
                    formation=filters['formation']
                )
                
                st.session_state.optimization_result = result
                st.session_state.optimization_type = "Fast AI"
    
    with col2:
        if st.button("🤖 Deep AI Analysis"):
            with st.spinner("🔍 Deep analysis with player history (slower)..."):
                optimizer = TeamOptimizer(
                    players_df=players_df,
                    budget=budget,
                    existing_team=existing_team,
                    fpl_client=st.session_state.fpl_client
                )
                
                # Get filtered players with detailed logs
                top_players, selection_log = optimizer.get_top_performing_players_with_log(
                    min_points_last_gw=2, 
                    top_n=35
                )
                
                # Store logs for display
                st.session_state.selection_log = selection_log
                
                # Run optimization on filtered players
                if not top_players.empty:
                    # Temporarily replace player data
                    original_players = optimizer.players_df.copy()
                    optimizer.players_df = top_players
                    
                    result = optimizer.optimize_team(
                        strategy=filters['strategy'],
                        formation=filters['formation']
                    )
                    
                    # Restore original data
                    optimizer.players_df = original_players
                    
                    # Add filtering info to result
                    result['selection_log'] = selection_log
                    result['players_analyzed'] = len(top_players)
                    result['filtering_criteria'] = f"Deep analysis: Top {len(top_players)} players with history"
                    
                    st.session_state.optimization_result = result
                    st.session_state.optimization_type = "Deep AI"
                else:
                    st.error("No players met the filtering criteria")
    
    with col3:
        if st.button("⚡ Basic Optimization"):
            with st.spinner("Optimizing team selection..."):
                optimizer = TeamOptimizer(
                    players_df=players_df,
                    budget=budget,
                    existing_team=existing_team
                )
                
                result = optimizer.optimize_team(
                    strategy=filters['strategy'],
                    formation=filters['formation'],
                    chips_active=chips
                )
                
                st.session_state.optimization_result = result
                st.session_state.optimization_type = "Basic"
            
    # Display results if available
    if hasattr(st.session_state, 'optimization_result'):
        result = st.session_state.optimization_result
        optimization_type = st.session_state.get('optimization_type', 'Standard')
        
        st.success(f"✅ {optimization_type} Team Optimization Completed!")
        
        # Show filtering info for AI optimization
        if optimization_type in ["Fast AI", "Deep AI"]:
            filter_info = result.get('filtering_criteria', 'Standard filtering')
            target_gw = result.get('target_gameweek', 'Current')
            players_analyzed = result.get('players_analyzed', 'N/A')
            
            if optimization_type == "Fast AI":
                st.info(f"🚀 Fast Mode: Analyzed {players_analyzed} players using cached data | Target GW: {target_gw}")
            else:
                st.info(f"🔍 Deep Mode: Analyzed {players_analyzed} players | Filter: {filter_info} | Target GW: {target_gw}")
            
            # Display selection log
            if hasattr(st.session_state, 'selection_log') or 'selection_log' in result:
                selection_log = getattr(st.session_state, 'selection_log', result.get('selection_log', []))
                
                if selection_log:
                    with st.expander("🔍 View Selection Process Log", expanded=False):
                        for log_entry in selection_log:
                            if log_entry.get("type") == "info":
                                st.info(log_entry["message"])
                            elif log_entry.get("type") == "success":
                                st.success(log_entry["message"])
                            elif log_entry.get("type") == "warning":
                                st.warning(log_entry["message"])
                            elif log_entry.get("type") == "error":
                                st.error(log_entry["message"])
                            elif log_entry.get("type") == "pick":
                                col1, col2, col3 = st.columns([1, 2, 3])
                                with col1:
                                    st.write(f"**#{log_entry['rank']}**")
                                with col2:
                                    st.write(f"**{log_entry['player']}**")
                                    st.caption(f"{log_entry['team']} | {log_entry['price']}")
                                with col3:
                                    st.write(log_entry['reasons'])
                                    if 'last_gw' in log_entry:
                                        st.caption(f"Last GW: {log_entry['last_gw']} | Score: {log_entry['score']}")
                                    else:
                                        st.caption(f"Score: {log_entry['score']}")
                            elif log_entry.get("type") == "summary":
                                st.success(log_entry["message"])
        
        # Display team metrics
        team = result['team']
        total_cost = result['total_cost']
        expected_points = result['expected_points']
        formation = result['formation']
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Cost", f"£{total_cost:.1f}M")
        with col2:
            st.metric("Budget Remaining", f"£{100 - total_cost:.1f}M")
        with col3:
            st.metric("Expected Points", f"{expected_points:.1f}")
        with col4:
            st.metric("Formation", formation)
        
        # AI Insights Section
        if optimization_type in ["Fast AI", "Deep AI"] and 'ai_insights' in result:
            ai_insights = result['ai_insights']
            
            if 'insights' in ai_insights and ai_insights['insights']:
                ai_mode = ai_insights.get('mode', 'standard')
                if ai_mode == 'fast':
                    st.markdown("### 🚀 Fast AI Analysis")
                else:
                    st.markdown("### 🤖 AI Team Analysis")
                
                with st.expander("AI Insights & Recommendations", expanded=True):
                    st.markdown(ai_insights['insights'])
                    
                    if ai_mode == 'fast':
                        st.caption("⚡ Fast mode analysis - for detailed insights, use Deep AI Analysis")
            
            elif 'error' in ai_insights:
                st.warning(f"AI analysis unavailable: {ai_insights['error']}")
        
        # Display captain recommendation if available
        if 'captain_recommendation' in result:
            captain_rec = result['captain_recommendation']
            if captain_rec and not captain_rec.get('error'):
                st.subheader("🏆 Captain Recommendation")
                
                recommended = captain_rec.get('recommended_captain')
                if recommended:
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("👑 Captain Pick", recommended['player_name'])
                        st.caption(f"{recommended['team_name']} | £{recommended['cost']:.1f}M")
                    
                    with col2:
                        st.metric("Form", f"{recommended['form']:.1f}")
                        st.caption(f"Score: {recommended['captain_score']:.2f}")
                    
                    with col3:
                        st.write("**Reasoning:**")
                        st.caption(recommended['reasoning'])
                
                # Show alternatives
                alternatives = captain_rec.get('alternatives', [])
                if alternatives:
                    with st.expander("🥈 Alternative Captain Options"):
                        for i, alt in enumerate(alternatives):
                            st.write(f"**{i+2}. {alt['player_name']}** ({alt['team_name']}) - {alt['reasoning']}")
        
        # Team display
        st.subheader(f"🏆 Your Optimized Team ({optimization_type})")
        
        # Get captain info
        captain_name = None
        if 'captain_recommendation' in result:
            captain_rec = result['captain_recommendation']
            if captain_rec and not captain_rec.get('error'):
                recommended = captain_rec.get('recommended_captain')
                if recommended:
                    captain_name = recommended['player_name']
        
        # Display formation view
        render_formation_display(team, captain_name)
        
        # Display detailed team table
        st.subheader("📋 Detailed Squad Information")
        
        # Prepare detailed display DataFrame
        display_columns = ['web_name', 'team_name', 'now_cost', 'total_points', 'form', 'selected_by_percent']
        
        # Add enhanced metrics if available
        if 'recent_5_avg' in team.columns:
            display_columns.append('recent_5_avg')
        if 'consistency_score' in team.columns:
            display_columns.append('consistency_score')
        if 'expected_points' in team.columns:
            display_columns.append('expected_points')
        
        team_display = team[display_columns].copy()
        
        # Add position names
        position_map = {1: 'GK', 2: 'DEF', 3: 'MID', 4: 'FWD'}
        team_display['Position'] = team['element_type'].map(position_map)
        
        # Add captain indicator
        team_display['Captain'] = team_display['web_name'].apply(
            lambda x: '👑' if x == captain_name else ''
        )
        
        # Reorder columns
        base_columns = ['Captain', 'web_name', 'Position', 'team_name', 'now_cost', 'total_points', 'form', 'selected_by_percent']
        extra_columns = []
        
        if 'recent_5_avg' in team.columns:
            extra_columns.append('recent_5_avg')
        if 'consistency_score' in team.columns:
            extra_columns.append('consistency_score')
        if 'expected_points' in team.columns:
            extra_columns.append('expected_points')
        
        final_columns = base_columns + extra_columns
        team_display = team_display[final_columns]
        
        # Rename columns for display
        column_names = ['', 'Player', 'Pos', 'Team', 'Price (£M)', 'Total Pts', 'Form', 'Own %']
        
        if 'recent_5_avg' in team.columns:
            column_names.append('Recent 5')
        if 'consistency_score' in team.columns:
            column_names.append('Consistency')
        if 'expected_points' in team.columns:
            column_names.append('Expected')
        
        team_display.columns = column_names
        
        # Sort by position for display
        position_order = {'GK': 1, 'DEF': 2, 'MID': 3, 'FWD': 4}
        team_display['sort_order'] = team_display['Pos'].map(position_order)
        team_display = team_display.sort_values('sort_order').drop('sort_order', axis=1)
        
        st.dataframe(team_display, use_container_width=True, hide_index=True)
    
    # Display results
    if 'optimal_team' in st.session_state:
        result = st.session_state.optimal_team
        selected_team = result['team']
        
        # Team summary
        st.subheader("Team Summary")
        render_optimization_metrics(result)
        
        # Display team by position
        positions = ['GKP', 'DEF', 'MID', 'FWD']
        
        for pos in positions:
            pos_players = selected_team[selected_team['position'] == pos]
            if not pos_players.empty:
                st.subheader(f"{pos}")
                
                for _, player in pos_players.iterrows():
                    col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
                    
                    with col1:
                        st.write(f"**{player['web_name']}** ({player['team_name']})")
                    
                    with col2:
                        st.write(f"£{player['now_cost']}m")
                    
                    with col3:
                        st.write(f"Form: {player['form']}")
                    
                    with col4:
                        st.write(f"xP: {player['expected_points']:.1f}")
        
        # Team analysis
        st.subheader("Team Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Price distribution
            price_data = selected_team.groupby('position')['now_cost'].sum()
            
            st.plotly_chart(
                go.Figure(data=[
                    go.Pie(
                        labels=price_data.index,
                        values=price_data.values,
                        hole=.3,
                        title="Budget Distribution"
                    )
                ]),
                use_container_width=True
            )
        
        with col2:
            # Expected points distribution
            points_data = selected_team.groupby('position')['expected_points'].sum()
            
            st.plotly_chart(
                go.Figure(data=[
                    go.Pie(
                        labels=points_data.index,
                        values=points_data.values,
                        hole=.3,
                        title="Expected Points Distribution"
                    )
                ]),
                use_container_width=True
            )
        
        # Fixture analysis
        if fixtures_df is not None:
            st.subheader("Upcoming Fixtures")
            
            # Build minimal teams_df with id/name for fixture analyzer
            teams_df = players_df[['team', 'team_name']].drop_duplicates().rename(columns={'team': 'id', 'team_name': 'name'})
            fixture_analyzer = FixtureAnalyzer(fixtures_df, teams_df)
            team_fixtures = pd.DataFrame()
            
            for _, player in selected_team.iterrows():
                team_id = player['team']
                fixtures = fixture_analyzer.get_team_fixtures(team_id)
                if not fixtures.empty:
                    team_fixtures = pd.concat([team_fixtures, fixtures])
            
            if not team_fixtures.empty:
                st.plotly_chart(
                    charts.fixture_difficulty_heatmap(team_fixtures),
                    use_container_width=True
                )
        
        # Transfer suggestions
        if existing_team:
            st.subheader("Suggested Transfers")
            
            transfers = optimizer.get_transfer_suggestions(
                num_transfers=2,
                strategy=filters['strategy']
            )
            
            for transfer in transfers:
                col1, col2, col3 = st.columns([2, 1, 2])
                
                with col1:
                    st.write(
                        f"**OUT:** {transfer['out']['name']} "
                        f"({transfer['out']['team']}) - "
                        f"£{transfer['out']['price']}m"
                    )
                
                with col2:
                    st.write("➡️")
                
                with col3:
                    st.write(
                        f"**IN:** {transfer['in']['name']} "
                        f"({transfer['in']['team']}) - "
                        f"£{transfer['in']['price']}m"
                    )
                
                st.info(f"Reason: {transfer['reason']}")
        
        # Save team
        if st.session_state.get('is_authenticated'):
            if st.button("Save Team"):
                # TODO: Implement team saving
                st.success("Team saved successfully!")
    
    # Tips and explanations
    with st.expander("Optimization Tips", expanded=False):
        st.markdown("""
        ### Tips for Team Optimization
        
        1. **Budget Allocation**
            - Premium players (£9.0m+) should be consistent captaincy options
            - Mid-priced players (£6.5m-£8.9m) should offer good value
            - Budget players (£4.5m-£6.4m) should be regular starters
        
        2. **Formation Considerations**
            - 3-4-3 and 3-5-2 are popular attacking formations
            - 4-4-2 and 4-3-3 offer defensive stability
            - 5-at-the-back can be effective with attacking fullbacks
        
        3. **Team Selection**
            - Consider fixture difficulty
            - Look for players with set-piece duties
            - Balance form and fixtures
            - Consider team attacking potential
        """)

# Ensure page renders when executed by Streamlit multipage runner
render_page()
