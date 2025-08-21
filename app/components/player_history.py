"""
Player History Components for FPL Manager Assistant
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Optional, Dict, Any
from src.ai.gemini_client import GeminiAIClient


def render_player_history_section(fpl_client, player_id: int, player_name: str):
    """
    Render comprehensive player history section.
    
    Args:
        fpl_client: FPL API client instance
        player_id: Player's element ID
        player_name: Player's display name
    """
    st.header(f"📈 {player_name} - Detailed History")
    
    # Tabs for different views
    history_tab1, history_tab2, history_tab3, ai_tab = st.tabs([
        "🎯 Gameweek Performance", 
        "📊 Season Trends", 
        "🏆 Historical Seasons",
        "🤖 AI Analysis"
    ])
    
    with history_tab1:
        render_gameweek_history(fpl_client, player_id, player_name)
    
    with history_tab2:
        render_season_trends(fpl_client, player_id, player_name)
    
    with history_tab3:
        render_historical_seasons(fpl_client, player_id, player_name)
    
    with ai_tab:
        render_ai_analysis(fpl_client, player_id, player_name)


def render_gameweek_history(fpl_client, player_id: int, player_name: str):
    """Render gameweek-by-gameweek performance."""
    try:
        # Fetch gameweek history
        gw_history = fpl_client.get_player_gameweek_history(player_id)
        
        if gw_history.empty:
            st.warning("No gameweek history available for this player.")
            return
        
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_points = gw_history['total_points'].sum()
            st.metric("Total Points", total_points)
        
        with col2:
            avg_points = gw_history['total_points'].mean()
            st.metric("Average Points", f"{avg_points:.1f}")
        
        with col3:
            appearances = len(gw_history[gw_history['minutes'] > 0])
            st.metric("Appearances", appearances)
        
        with col4:
            total_minutes = gw_history['minutes'].sum()
            st.metric("Total Minutes", total_minutes)
        
        # Performance charts
        st.subheader("📈 Performance Over Time")
        
        # Points and minutes chart
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Points per Gameweek', 'Minutes Played'),
            vertical_spacing=0.1
        )
        
        # Points
        fig.add_trace(
            go.Scatter(
                x=gw_history['round'],
                y=gw_history['total_points'],
                mode='lines+markers',
                name='Points',
                line=dict(color='#00ff85', width=3),
                marker=dict(size=8)
            ),
            row=1, col=1
        )
        
        # Minutes
        fig.add_trace(
            go.Scatter(
                x=gw_history['round'],
                y=gw_history['minutes'],
                mode='lines+markers',
                name='Minutes',
                line=dict(color='#ff6900', width=3),
                marker=dict(size=8)
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            height=500,
            showlegend=False,
            title_text=f"{player_name} - Gameweek Performance"
        )
        
        fig.update_xaxes(title_text="Gameweek", row=2, col=1)
        fig.update_yaxes(title_text="Points", row=1, col=1)
        fig.update_yaxes(title_text="Minutes", row=2, col=1)
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Goals and assists
        if 'goals_scored' in gw_history.columns and 'assists' in gw_history.columns:
            col1, col2 = st.columns(2)
            
            with col1:
                goals_fig = px.bar(
                    gw_history, 
                    x='round', 
                    y='goals_scored',
                    title="Goals by Gameweek",
                    color='goals_scored',
                    color_continuous_scale='Viridis'
                )
                goals_fig.update_layout(height=300)
                st.plotly_chart(goals_fig, use_container_width=True)
            
            with col2:
                assists_fig = px.bar(
                    gw_history, 
                    x='round', 
                    y='assists',
                    title="Assists by Gameweek",
                    color='assists',
                    color_continuous_scale='Plasma'
                )
                assists_fig.update_layout(height=300)
                st.plotly_chart(assists_fig, use_container_width=True)
        
        # Recent form table
        st.subheader("🔥 Recent Gameweeks")
        recent_gws = gw_history.tail(10)[['round', 'total_points', 'minutes', 'goals_scored', 'assists', 'bonus', 'bps']].copy()
        recent_gws.columns = ['GW', 'Points', 'Minutes', 'Goals', 'Assists', 'Bonus', 'BPS']
        st.dataframe(recent_gws, use_container_width=True)
        
    except Exception as e:
        st.error(f"Error loading gameweek history: {e}")


def render_season_trends(fpl_client, player_id: int, player_name: str):
    """Render season trend analysis."""
    try:
        gw_history = fpl_client.get_player_gameweek_history(player_id)
        
        if gw_history.empty:
            st.warning("No data available for trend analysis.")
            return
        
        st.subheader("📊 Season Trends & Analysis")
        
        # Calculate rolling averages
        gw_history['points_ma5'] = gw_history['total_points'].rolling(window=5, min_periods=1).mean()
        gw_history['minutes_ma5'] = gw_history['minutes'].rolling(window=5, min_periods=1).mean()
        
        # Form trends
        col1, col2 = st.columns(2)
        
        with col1:
            # Points trend
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=gw_history['round'],
                y=gw_history['total_points'],
                mode='markers',
                name='Actual Points',
                marker=dict(color='lightblue', size=6)
            ))
            
            fig.add_trace(go.Scatter(
                x=gw_history['round'],
                y=gw_history['points_ma5'],
                mode='lines',
                name='5-Game Average',
                line=dict(color='red', width=3)
            ))
            
            fig.update_layout(
                title="Points Trend (5-Game Moving Average)",
                xaxis_title="Gameweek",
                yaxis_title="Points",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Minutes trend
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=gw_history['round'],
                y=gw_history['minutes'],
                mode='markers',
                name='Actual Minutes',
                marker=dict(color='lightgreen', size=6)
            ))
            
            fig.add_trace(go.Scatter(
                x=gw_history['round'],
                y=gw_history['minutes_ma5'],
                mode='lines',
                name='5-Game Average',
                line=dict(color='darkgreen', width=3)
            ))
            
            fig.update_layout(
                title="Minutes Trend (5-Game Moving Average)",
                xaxis_title="Gameweek",
                yaxis_title="Minutes",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Advanced statistics
        if all(col in gw_history.columns for col in ['influence', 'creativity', 'threat']):
            st.subheader("🎯 ICT Index Breakdown")
            
            ict_fig = make_subplots(
                rows=1, cols=3,
                subplot_titles=('Influence', 'Creativity', 'Threat'),
                specs=[[{"secondary_y": False}, {"secondary_y": False}, {"secondary_y": False}]]
            )
            
            ict_fig.add_trace(
                go.Scatter(x=gw_history['round'], y=gw_history['influence'], 
                          name='Influence', line=dict(color='blue')),
                row=1, col=1
            )
            
            ict_fig.add_trace(
                go.Scatter(x=gw_history['round'], y=gw_history['creativity'], 
                          name='Creativity', line=dict(color='green')),
                row=1, col=2
            )
            
            ict_fig.add_trace(
                go.Scatter(x=gw_history['round'], y=gw_history['threat'], 
                          name='Threat', line=dict(color='red')),
                row=1, col=3
            )
            
            ict_fig.update_layout(height=400, showlegend=False)
            st.plotly_chart(ict_fig, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading season trends: {e}")


def render_historical_seasons(fpl_client, player_id: int, player_name: str):
    """Render historical seasons comparison."""
    try:
        season_history = fpl_client.get_player_season_history(player_id)
        
        if season_history.empty:
            st.warning("No historical season data available for this player.")
            return
        
        st.subheader("🏆 Historical Seasons")
        
        # Key metrics comparison
        col1, col2, col3, col4 = st.columns(4)
        
        if len(season_history) > 0:
            with col1:
                best_season_points = season_history['total_points'].max()
                best_season = season_history.loc[season_history['total_points'].idxmax(), 'season_name']
                st.metric("Best Season", f"{best_season_points} pts", delta=f"{best_season}")
            
            with col2:
                avg_season_points = season_history['total_points'].mean()
                st.metric("Average Season", f"{avg_season_points:.0f} pts")
            
            with col3:
                seasons_played = len(season_history)
                st.metric("Seasons Played", seasons_played)
            
            with col4:
                if 'minutes' in season_history.columns:
                    avg_minutes = season_history['minutes'].mean()
                    st.metric("Avg Minutes/Season", f"{avg_minutes:.0f}")
        
        # Season comparison chart
        if len(season_history) > 1:
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=season_history['season_name'],
                y=season_history['total_points'],
                name='Total Points',
                marker_color='skyblue'
            ))
            
            fig.update_layout(
                title="Points by Season",
                xaxis_title="Season",
                yaxis_title="Total Points",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Detailed season table
        if not season_history.empty:
            st.subheader("📋 Season Details")
            
            display_cols = ['season_name', 'total_points', 'minutes', 'goals_scored', 'assists']
            available_cols = [col for col in display_cols if col in season_history.columns]
            
            if available_cols:
                season_display = season_history[available_cols].copy()
                season_display.columns = [col.replace('_', ' ').title() for col in available_cols]
                st.dataframe(season_display, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading historical seasons: {e}")


def render_player_comparison(fpl_client, player_ids: list, player_names: list):
    """Render comparison between multiple players."""
    st.subheader("⚖️ Player Comparison")
    
    if len(player_ids) < 2:
        st.info("Select at least 2 players to compare.")
        return
    
    comparison_data = []
    
    for player_id, name in zip(player_ids, player_names):
        try:
            gw_history = fpl_client.get_player_gameweek_history(player_id)
            
            if not gw_history.empty:
                comparison_data.append({
                    'Player': name,
                    'Total Points': gw_history['total_points'].sum(),
                    'Average Points': gw_history['total_points'].mean(),
                    'Games Played': len(gw_history[gw_history['minutes'] > 0]),
                    'Total Minutes': gw_history['minutes'].sum(),
                    'Goals': gw_history['goals_scored'].sum() if 'goals_scored' in gw_history.columns else 0,
                    'Assists': gw_history['assists'].sum() if 'assists' in gw_history.columns else 0
                })
        except Exception as e:
            st.error(f"Error loading data for {name}: {e}")
    
    if comparison_data:
        comparison_df = pd.DataFrame(comparison_data)
        st.dataframe(comparison_df, use_container_width=True)
        
        # Comparison chart
        fig = px.bar(
            comparison_df, 
            x='Player', 
            y='Total Points',
            title="Total Points Comparison",
            color='Total Points',
            color_continuous_scale='viridis'
        )
        st.plotly_chart(fig, use_container_width=True)


def render_ai_analysis(fpl_client, player_id: int, player_name: str):
    """Render AI-powered player analysis."""
    st.subheader("🤖 AI-Powered Player Analysis")
    
    # Try to get API key from environment or session state
    import os
    gemini_api_key = os.getenv('GEMINI_API_KEY') or st.session_state.get('gemini_api_key', '')
    
    if not gemini_api_key:
        st.warning("🔑 Gemini AI API Key Required")
        
        with st.expander("Configure AI Features", expanded=True):
            st.info("""
            AI features require a Google Gemini API key. You can either:
            
            **Option 1 (Recommended):** Add GEMINI_API_KEY to your environment variables
            **Option 2:** Enter it manually below (session only)
            
            Get your API key at: https://makersuite.google.com/app/apikey
            """)
            
            api_key_input = st.text_input(
                "Enter your Gemini API Key (optional):",
                type="password",
                help="Your API key will be stored for this session only",
                key=f"ai_api_key_{player_id}"
            )
            
            if st.button("Activate AI Features", key=f"activate_ai_{player_id}"):
                if api_key_input:
                    st.session_state.gemini_api_key = api_key_input
                    st.success("AI features activated! Please refresh the analysis.")
                    st.rerun()
                else:
                    st.error("Please enter a valid API key")
        return
    
    # Initialize AI client
    try:
        ai_client = GeminiAIClient(api_key=gemini_api_key)
        
        if not ai_client.is_available():
            st.error("AI client not available. Please check your API key.")
            return
        
        # Get player data for AI analysis
        try:
            # Get current player data
            players_df = fpl_client.get_players_df()
            player_data = players_df[players_df['id'] == player_id].iloc[0].to_dict()
            
            # Get gameweek history
            gw_history = fpl_client.get_player_gameweek_history(player_id)
            
            # Generate AI analysis
            with st.spinner("🧠 AI is analyzing player performance..."):
                ai_analysis = ai_client.analyze_player_performance(player_data, gw_history)
            
            if ai_analysis.get("status") == "success":
                st.success("✅ AI Analysis Complete")
                
                # Display AI insights
                st.markdown("### 🔍 AI Insights")
                st.markdown(ai_analysis["analysis"])
                
                # Additional AI-powered metrics
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("### 🎯 Key Recommendations")
                    
                    # Simple recommendation logic based on data
                    total_points = player_data.get('total_points', 0)
                    form = float(player_data.get('form', 0))
                    price = player_data.get('now_cost', 0) / 10
                    
                    if total_points > 100 and form > 4:
                        st.success("🟢 **STRONG BUY** - Excellent performance and form")
                    elif total_points > 50 and form > 3:
                        st.info("🟡 **CONSIDER** - Good option with decent form")
                    elif form < 2:
                        st.warning("🟠 **AVOID** - Poor recent form")
                    else:
                        st.info("⚪ **MONITOR** - Average option, watch for changes")
                
                with col2:
                    st.markdown("### 📊 AI Confidence Metrics")
                    
                    # Mock confidence scores based on data quality
                    confidence_score = min(100, max(50, len(gw_history) * 5))
                    st.metric("Analysis Confidence", f"{confidence_score}%")
                    
                    value_score = max(0, min(100, (total_points / (price * 10)) * 10))
                    st.metric("Value Score", f"{value_score:.0f}/100")
                
                # Performance prediction
                st.markdown("### 🔮 Performance Prediction")
                
                if not gw_history.empty:
                    recent_avg = gw_history.tail(5)['total_points'].mean()
                    season_avg = gw_history['total_points'].mean()
                    
                    prediction_text = ""
                    if recent_avg > season_avg * 1.2:
                        prediction_text = "📈 **Trending UP** - Recent form suggests continued strong performance"
                    elif recent_avg < season_avg * 0.8:
                        prediction_text = "📉 **Trending DOWN** - Recent form below season average"
                    else:
                        prediction_text = "➡️ **STABLE** - Consistent with season performance"
                    
                    st.info(prediction_text)
                
            else:
                st.error(f"AI Analysis failed: {ai_analysis.get('error', 'Unknown error')}")
                
        except Exception as e:
            st.error(f"Error getting player data: {e}")
            
    except Exception as e:
        st.error(f"Error initializing AI client: {e}")
    
    # Option to disable AI for this session
    if st.button("🔒 Disable AI Features", key=f"disable_ai_{player_id}"):
        if 'gemini_api_key' in st.session_state:
            del st.session_state.gemini_api_key
        st.success("AI features disabled for this session")
        st.rerun()
