"""
Player analysis page for FPL Manager Assistant.
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Optional

from src.data.api_client import FPLClient
from src.analysis.player_analyzer import PlayerAnalyzer
from src.analysis.form_analyzer import FormAnalyzer
from src.visualization.charts import FPLCharts
from app.components.metrics import render_player_metrics
from app.components.filters import render_player_filters, apply_filters
from app.components.player_history import render_player_history_section

def render_page():
    """Render player analysis page."""
    st.title("📊 Player Analysis")
    
    # Initialize components
    if 'fpl_client' not in st.session_state:
        st.session_state.fpl_client = FPLClient()
    
    charts = FPLCharts()
    
    # Get player data
    try:
        players_df = st.session_state.fpl_client.get_players_df()
        if not players_df.empty and 'position' not in players_df.columns:
            players_df['position'] = players_df['element_type'].map({1: 'GKP', 2: 'DEF', 3: 'MID', 4: 'FWD'})
    except Exception as e:
        st.error(f"Error loading player data: {e}")
        players_df = pd.DataFrame()
    
    if players_df.empty:
        st.error("Unable to fetch player data. Please try again.")
        return
    
    # Player search and filters
    col1, col2 = st.columns([2, 1])
    
    with col1:
        search_term = st.text_input(
            "Search Players",
            help="Search by name or team"
        )
    
    with col2:
        position_filter = st.selectbox(
            "Position",
            ["All", "GKP", "DEF", "MID", "FWD"]
        )
    
    # Apply search and position filters
    if search_term:
        players_df = players_df[
            players_df['web_name'].str.contains(search_term, case=False) |
            players_df['team_name'].str.contains(search_term, case=False)
        ]
    
    if position_filter != "All":
        players_df = players_df[players_df['position'] == position_filter]
    
    # Render filters
    with st.expander("Advanced Filters", expanded=False):
        filters = render_player_filters()
    
    # Apply filters
    filtered_df = apply_filters(players_df, filters)
    
    # Player list
    st.subheader("Player List")
    
    if filtered_df.empty:
        st.warning("No players found matching the criteria.")
        return
    
    # Display player table
    player_table = filtered_df[[
        'web_name',
        'team_name',
        'position',
        'now_cost',
        'total_points',
        'form',
        'points_per_game',
        'selected_by_percent'
    ]].copy()
    
    player_table.columns = [
        'Name',
        'Team',
        'Pos',
        'Price',
        'Points',
        'Form',
        'PPG',
        'Selected'
    ]
    
    st.dataframe(
        player_table.style.format({
            'Price': lambda v: f"£{v/10:.1f}m",
            'Form': '{:.1f}',
            'PPG': '{:.1f}',
            'Selected': '{:.1f}%'
        }),
        height=400
    )
    
    # Detailed player analysis
    st.subheader("Detailed Analysis")
    
    selected_player = st.selectbox(
        "Select Player for Analysis",
        filtered_df['web_name'].tolist()
    )
    
    if selected_player:
        player_data = filtered_df[
            filtered_df['web_name'] == selected_player
        ].iloc[0]
        
        # Player metrics
        render_player_metrics(player_data.to_dict())
        
        # Performance charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Form trend
            history = st.session_state.fpl_client.get_player_summary(
                player_data['id']
            ).get('history', [])
            
            if history:
                st.plotly_chart(
                    charts.player_form_trend(
                        history,
                        f"{selected_player} Form Trend"
                    ),
                    use_container_width=True
                )
        
        with col2:
            # Value trend
            if history:
                st.plotly_chart(
                    charts.value_trend_chart(history),
                    use_container_width=True
                )
        
        # Form analysis
        if history:
            form_analyzer = FormAnalyzer(history)
            form_metrics = form_analyzer.calculate_form_metrics()
            
            st.subheader("Form Analysis")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "Form Score",
                    f"{form_analyzer.get_form_score():.1f}",
                    help="Overall form rating out of 100"
                )
            
            with col2:
                st.metric(
                    "Consistency",
                    f"{form_metrics['points_consistency']:.2f}",
                    help="Performance consistency (0-1)"
                )
            
            with col3:
                st.metric(
                    "Minutes Security",
                    f"{form_metrics['minutes_consistency']:.2f}",
                    help="Playing time security (0-1)"
                )
            
            # Form summary
            form_summary = form_analyzer.get_form_summary()
            
            st.info(
                f"**Form Analysis:** {form_summary['form_recommendation']}\n\n"
                f"- Recent performance shows a {form_summary['points_trend']} trend\n"
                f"- Averaging {form_summary['average_points']:.1f} points per game\n"
                f"- {'Good' if form_summary['bonus_magnet'] else 'Limited'} bonus point potential"
            )
        
        # Similar players
        st.subheader("Similar Players")
        
        similar_players = filtered_df[
            (filtered_df['position'] == player_data['position']) &
            (filtered_df['now_cost'].between(
                player_data['now_cost'] - 1,
                player_data['now_cost'] + 1
            )) &
            (filtered_df['web_name'] != selected_player)
        ].head(5)
        
        if not similar_players.empty:
            similar_table = similar_players[[
                'web_name',
                'team_name',
                'now_cost',
                'total_points',
                'form',
                'selected_by_percent'
            ]].copy()
            
            similar_table.columns = [
                'Name',
                'Team',
                'Price',
                'Points',
                'Form',
                'Selected'
            ]
            
            st.dataframe(
                similar_table.style.format({
                    'Price': '£{:.1f}m',
                    'Form': '{:.1f}',
                    'Selected': '{:.1f}%'
                })
            )
    
    # Price vs Points Analysis
    st.subheader("Price vs Points Analysis")
    
    st.plotly_chart(
        charts.price_vs_points_scatter(
            filtered_df,
            position_filter if position_filter != "All" else None,
            filters.get('min_minutes', 0)
        ),
        use_container_width=True
    )
    
    # Form distribution
    st.subheader("Form Distribution")
    
    st.plotly_chart(
        charts.form_distribution(
            filtered_df,
            position_filter if position_filter != "All" else None
        ),
        use_container_width=True
    )
    
    # Player History Deep Dive
    st.header("🔍 Individual Player Deep Dive")
    
    # Create interactive player table with clickable rows
    st.subheader("🎯 Click on any player to view detailed analysis")
    
    # Display top players table with click functionality
    display_df = filtered_df[['web_name', 'team_name', 'position', 'now_cost', 'total_points', 'form', 'selected_by_percent']].copy()
    display_df['Price'] = display_df['now_cost'] / 10
    display_df = display_df[['web_name', 'team_name', 'position', 'Price', 'total_points', 'form', 'selected_by_percent']]
    display_df.columns = ['Player', 'Team', 'Position', 'Price (£M)', 'Points', 'Form', 'Ownership %']
    
    # Show top 20 players by default
    top_players = display_df.head(20)
    
    # Create clickable dataframe
    event = st.dataframe(
        top_players,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row"
    )
    
    # Handle row selection
    selected_rows = event.selection.rows if hasattr(event.selection, 'rows') else []
    
    if selected_rows:
        selected_idx = selected_rows[0]
        if selected_idx < len(filtered_df):
            selected_player_data = filtered_df.iloc[selected_idx]
            selected_player_id = selected_player_data['id']
            selected_player_name = selected_player_data['web_name']
            
            st.success(f"📊 Analyzing {selected_player_name} ({selected_player_data['team_name']})")
            
            # Auto-display player history
            render_player_history_section(
                st.session_state.fpl_client, 
                selected_player_id, 
                selected_player_name
            )
    else:
        st.info("👆 Click on any player row above to see their detailed analysis, history, and trends!")
    
    # Keep the search functionality as an alternative
    st.subheader("🔍 Or search for a specific player")
    
    player_options = filtered_df[['id', 'web_name', 'team_name', 'position', 'now_cost']].copy()
    player_options['display_name'] = (
        player_options['web_name'] + 
        ' (' + player_options['team_name'] + ', £' + 
        (player_options['now_cost'] / 10).astype(str) + 'm)'
    )
    
    search_player = st.selectbox(
        "Search for any player:",
        options=[None] + player_options['id'].tolist(),
        format_func=lambda x: "Select a player..." if x is None else player_options[player_options['id'] == x]['display_name'].iloc[0] if len(player_options[player_options['id'] == x]) > 0 else "Unknown",
        help="Search and select any player to see their detailed analysis"
    )
    
    if search_player:
        player_info = player_options[player_options['id'] == search_player].iloc[0]
        st.success(f"📊 Analyzing {player_info['web_name']} ({player_info['team_name']})")
        render_player_history_section(
            st.session_state.fpl_client, 
            search_player, 
            player_info['web_name']
        )

# Ensure page renders when executed by Streamlit multipage runner
render_page()
