"""
Gameweek Recommendations Component
Provides intelligent player and captain picks for the upcoming gameweek
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Any, Optional
from src.ai.gemini_client import GeminiAIClient
from src.analysis.team_optimizer import TeamOptimizer


def render_gameweek_recommendations_sidebar(fpl_client):
    """
    Render gameweek recommendations in sidebar.
    
    Args:
        fpl_client: FPL API client
    """
    st.sidebar.header("🎯 GW Recommendations")
    
    # Get current gameweek info
    try:
        bootstrap_data = fpl_client.get_bootstrap_static()
        current_gw = None
        
        for event in bootstrap_data.get('events', []):
            if event.get('is_current', False):
                current_gw = event.get('id')
                break
        
        if current_gw:
            st.sidebar.subheader(f"Gameweek {current_gw}")
        else:
            st.sidebar.subheader("Next Gameweek")
            
    except Exception as e:
        st.sidebar.subheader("Gameweek Picks")
    
    # Get players data
    try:
        players_df = fpl_client.get_players_df()
        
        if players_df.empty:
            st.sidebar.error("Unable to load player data")
            return
        
        # Generate recommendations
        with st.sidebar.container():
            recommendations = generate_gameweek_recommendations(fpl_client, players_df)
            
            # Display recommendations
            display_sidebar_recommendations(recommendations)
            
    except Exception as e:
        st.sidebar.error(f"Error loading recommendations: {e}")


def generate_gameweek_recommendations(fpl_client, players_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Generate intelligent gameweek recommendations.
    
    Args:
        fpl_client: FPL API client
        players_df: Players DataFrame
        
    Returns:
        Dictionary with recommendations
    """
    try:
        # Initialize team optimizer for filtering
        optimizer = TeamOptimizer(players_df, fpl_client=fpl_client)
        
        # Get top performing players with detailed logs
        top_players, selection_log = optimizer.get_top_performing_players_with_log(
            min_points_last_gw=2, 
            top_n=25
        )
        
        if top_players.empty:
            return {"error": "No qualifying players found"}
        
        # Get AI-powered insights
        ai_insights = get_ai_gameweek_insights(top_players)
        
        # Generate position-specific recommendations
        position_picks = get_position_recommendations(top_players)
        
        # Generate captain recommendations
        captain_picks = get_captain_recommendations(top_players)
        
        # Get budget recommendations
        budget_picks = get_budget_recommendations(top_players)
        
        return {
            "top_players": top_players,
            "selection_log": selection_log,
            "ai_insights": ai_insights,
            "position_picks": position_picks,
            "captain_picks": captain_picks,
            "budget_picks": budget_picks,
            "total_analyzed": len(players_df),
            "qualified_players": len(top_players)
        }
        
    except Exception as e:
        return {"error": f"Error generating recommendations: {str(e)}"}


def get_ai_gameweek_insights(players_df: pd.DataFrame) -> Dict[str, str]:
    """Get AI insights for gameweek planning."""
    try:
        import os
        api_key = os.getenv('GEMINI_API_KEY')
        
        if not api_key:
            return {"error": "AI insights unavailable - API key not found"}
        
        ai_client = GeminiAIClient(api_key=api_key)
        
        if not ai_client.is_available():
            return {"error": "AI client not available"}
        
        # Prepare data for AI analysis
        top_10 = players_df.head(10)
        
        player_summary = "Top 10 Players for Upcoming Gameweek:\n"
        for _, player in top_10.iterrows():
            player_summary += f"- {player['web_name']} ({player['team_name']}, £{player['now_cost']:.1f}M): {player['total_points']} pts, {player.get('recent_5_avg', 0):.1f} recent avg\n"
        
        prompt = f"""
        Analyze these top FPL players for the upcoming gameweek and provide concise recommendations:
        
        {player_summary}
        
        Please provide:
        1. Key Gameweek Trends (2-3 sentences)
        2. Top 3 Must-Have Players (with brief reasoning)
        3. Captain Recommendation (with reasoning)
        4. Budget Option Highlight
        5. Key Fixture to Watch
        
        Keep it concise and actionable for FPL managers.
        """
        
        response = ai_client.model.generate_content(prompt)
        return {"insights": response.text, "status": "success"}
        
    except Exception as e:
        return {"error": f"AI analysis failed: {str(e)}"}


def get_position_recommendations(players_df: pd.DataFrame) -> Dict[str, List[Dict]]:
    """Get top recommendations by position."""
    position_picks = {}
    
    # Position mapping
    positions = {
        1: "Goalkeeper",
        2: "Defender", 
        3: "Midfielder",
        4: "Forward"
    }
    
    for pos_id, pos_name in positions.items():
        pos_players = players_df[players_df['element_type'] == pos_id].head(3)
        
        picks = []
        for _, player in pos_players.iterrows():
            picks.append({
                "name": player['web_name'],
                "team": player['team_name'],
                "price": player['now_cost'],
                "points": player['total_points'],
                "form": player.get('recent_5_avg', 0),
                "last_gw": player.get('last_gw_points', 0),
                "reason": get_pick_reason(player)
            })
        
        position_picks[pos_name] = picks
    
    return position_picks


def get_captain_recommendations(players_df: pd.DataFrame) -> List[Dict]:
    """Get top captain recommendations."""
    # Filter for premium players and sort by composite score
    captain_candidates = players_df[
        (players_df['now_cost'] >= 8.0) |  # Premium players
        (players_df.get('recent_5_avg', 0) >= 6.0)  # High form players
    ].head(5)
    
    captains = []
    for i, (_, player) in enumerate(captain_candidates.iterrows()):
        captains.append({
            "rank": i + 1,
            "name": player['web_name'],
            "team": player['team_name'],
            "price": player['now_cost'],
            "recent_avg": player.get('recent_5_avg', 0),
            "last_gw": player.get('last_gw_points', 0),
            "ownership": player.get('selected_by_percent', 0),
            "reason": get_captain_reason(player),
            "differential": player.get('selected_by_percent', 0) < 15
        })
    
    return captains


def get_budget_recommendations(players_df: pd.DataFrame) -> List[Dict]:
    """Get budget-friendly recommendations."""
    # Filter for budget players (under £6M) with good recent form
    budget_players = players_df[
        (players_df['now_cost'] <= 6.0) & 
        (players_df.get('recent_5_avg', 0) >= 3.0)
    ].head(5)
    
    budget_picks = []
    for _, player in budget_players.iterrows():
        budget_picks.append({
            "name": player['web_name'],
            "team": player['team_name'],
            "price": player['now_cost'],
            "value_score": player.get('recent_5_avg', 0) / player['now_cost'] * 10,
            "recent_form": player.get('recent_5_avg', 0),
            "reason": f"Great value at £{player['now_cost']:.1f}M"
        })
    
    return budget_picks


def get_pick_reason(player: pd.Series) -> str:
    """Generate reasoning for player selection."""
    reasons = []
    
    if player.get('recent_5_avg', 0) > 6:
        reasons.append("Hot form")
    elif player.get('recent_5_avg', 0) > 4:
        reasons.append("Good form")
    
    if player.get('last_gw_points', 0) >= 8:
        reasons.append("Big haul last GW")
    elif player.get('last_gw_points', 0) >= 5:
        reasons.append("Solid last GW")
    
    if player.get('avg_minutes', 0) > 80:
        reasons.append("Nailed starter")
    
    if player['total_points'] > 100:
        reasons.append("Season performer")
    
    return ", ".join(reasons[:2]) if reasons else "Consistent option"


def get_captain_reason(player: pd.Series) -> str:
    """Generate reasoning for captaincy."""
    reasons = []
    
    if player.get('recent_5_avg', 0) > 8:
        reasons.append("Exceptional form")
    elif player.get('recent_5_avg', 0) > 6:
        reasons.append("Great form")
    
    if player.get('last_gw_points', 0) >= 10:
        reasons.append("Big points last GW")
    
    if player['now_cost'] >= 12:
        reasons.append("Premium pick")
    
    if player.get('selected_by_percent', 0) < 15:
        reasons.append("Differential option")
    elif player.get('selected_by_percent', 0) > 30:
        reasons.append("Popular choice")
    
    return ", ".join(reasons[:2]) if reasons else "Solid captain option"


def display_sidebar_recommendations(recommendations: Dict[str, Any]):
    """Display recommendations in sidebar."""
    if "error" in recommendations:
        st.sidebar.error(recommendations["error"])
        return
    
    # Quick stats
    with st.sidebar.container():
        col1, col2 = st.sidebar.columns(2)
        with col1:
            st.metric("Players Analyzed", recommendations.get("total_analyzed", "N/A"))
        with col2:
            st.metric("Top Picks", recommendations.get("qualified_players", "N/A"))
    
    # AI Insights
    ai_insights = recommendations.get("ai_insights", {})
    if ai_insights.get("insights"):
        with st.sidebar.expander("🤖 AI Insights", expanded=True):
            st.markdown(ai_insights["insights"])
    
    # Captain Picks
    captain_picks = recommendations.get("captain_picks", [])
    if captain_picks:
        st.sidebar.subheader("🏆 Captain Picks")
        for captain in captain_picks[:3]:
            with st.sidebar.container():
                st.write(f"**{captain['rank']}. {captain['name']}** ({captain['team']})")
                st.caption(f"£{captain['price']:.1f}M | {captain['recent_avg']:.1f} avg | {captain['reason']}")
                if captain.get('differential'):
                    st.caption("🔥 Differential pick!")
    
    # Top Picks by Position
    position_picks = recommendations.get("position_picks", {})
    if position_picks:
        st.sidebar.subheader("⭐ Top Picks")
        
        for position, picks in position_picks.items():
            if picks:
                st.sidebar.write(f"**{position}:**")
                for pick in picks[:2]:  # Show top 2 per position
                    st.sidebar.caption(f"• {pick['name']} (£{pick['price']:.1f}M) - {pick['reason']}")
    
    # Budget Options
    budget_picks = recommendations.get("budget_picks", [])
    if budget_picks:
        st.sidebar.subheader("💰 Budget Gems")
        for pick in budget_picks[:3]:
            st.sidebar.caption(f"• {pick['name']} (£{pick['price']:.1f}M) - {pick['reason']}")
    
    # View detailed analysis button
    if st.sidebar.button("📊 View Full Analysis"):
        st.session_state.show_detailed_analysis = True


def render_detailed_recommendations_page(recommendations: Dict[str, Any]):
    """Render detailed recommendations page."""
    st.header("🎯 Detailed Gameweek Recommendations")
    
    if "error" in recommendations:
        st.error(recommendations["error"])
        return
    
    # Selection log
    selection_log = recommendations.get("selection_log", [])
    if selection_log:
        st.subheader("🔍 Selection Process Log")
        
        with st.expander("View Selection Logic", expanded=False):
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
                    st.write(f"**{log_entry['rank']}. {log_entry['player']}** ({log_entry['team']}) - {log_entry['reasons']}")
                elif log_entry.get("type") == "summary":
                    st.success(log_entry["message"])
    
    # Top players table
    top_players = recommendations.get("top_players")
    if top_players is not None and not top_players.empty:
        st.subheader("📋 Top 25 Players Analysis")
        
        # Prepare display DataFrame
        display_df = top_players[
            ['web_name', 'team_name', 'now_cost', 'total_points', 'recent_5_avg', 'last_gw_points', 'composite_score']
        ].copy()
        
        display_df.columns = [
            'Player', 'Team', 'Price (£M)', 'Total Pts', 'Recent 5 Avg', 'Last GW', 'Score'
        ]
        
        display_df['Score'] = display_df['Score'].round(1)
        display_df['Recent 5 Avg'] = display_df['Recent 5 Avg'].round(1)
        
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # Captain analysis
    captain_picks = recommendations.get("captain_picks", [])
    if captain_picks:
        st.subheader("🏆 Captain Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Top Captain Picks:**")
            for captain in captain_picks:
                differential_badge = "🔥 " if captain.get('differential') else ""
                st.write(f"{differential_badge}**{captain['name']}** ({captain['team']})")
                st.caption(f"£{captain['price']:.1f}M | {captain['recent_avg']:.1f} avg | {captain['ownership']:.1f}% owned")
                st.caption(f"Reason: {captain['reason']}")
                st.divider()
        
        with col2:
            # Captain ownership chart
            if len(captain_picks) > 0:
                captain_df = pd.DataFrame(captain_picks)
                
                fig = px.bar(
                    captain_df,
                    x='name',
                    y='ownership',
                    title="Captain Ownership %",
                    color='ownership',
                    color_continuous_scale='viridis'
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
