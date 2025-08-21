"""
Gemini AI Client for FPL Manager Assistant
Provides intelligent analysis and recommendations using Google's Gemini AI
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logger.warning("Google Generative AI not installed. AI features will be disabled.")


class GeminiAIClient:
    """Client for interacting with Google's Gemini AI API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Gemini AI client.
        
        Args:
            api_key: Gemini API key
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        self.model = None
        
        if not GEMINI_AVAILABLE:
            logger.error("Gemini AI not available. Install google-generativeai package.")
            return
            
        if not self.api_key:
            logger.warning("No Gemini API key provided. AI features will be disabled.")
            return
            
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            logger.info("Gemini AI client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini AI client: {e}")
    
    def is_available(self) -> bool:
        """Check if AI client is available and ready."""
        return GEMINI_AVAILABLE and self.model is not None
    
    def analyze_player_performance(self, player_data: Dict, gameweek_history: pd.DataFrame) -> Dict[str, Any]:
        """
        Use AI to analyze player performance and provide insights.
        
        Args:
            player_data: Player's current season data
            gameweek_history: Player's gameweek-by-gameweek performance
            
        Returns:
            AI-generated analysis and insights
        """
        if not self.is_available():
            return {"error": "AI analysis not available"}
            
        try:
            # Prepare data summary for AI
            summary = self._prepare_player_summary(player_data, gameweek_history)
            
            prompt = f"""
            Analyze this Fantasy Premier League player's performance and provide insights:
            
            {summary}
            
            Please provide:
            1. Performance Analysis: Key strengths and weaknesses
            2. Form Trend: Is the player improving, declining, or stable?
            3. Value Assessment: Is the player good value for money?
            4. Injury/Rotation Risk: Any concerns about playing time?
            5. Recommendation: Should fantasy managers consider this player?
            6. Key Stats to Watch: What metrics indicate future performance?
            
            Format the response as a structured analysis with clear sections.
            """
            
            response = self.model.generate_content(prompt)
            
            return {
                "analysis": response.text,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in AI player analysis: {e}")
            return {"error": f"Analysis failed: {str(e)}"}
    
    def get_team_optimization_insights(self, players_data: pd.DataFrame, strategy: str) -> Dict[str, Any]:
        """
        Get AI insights for team optimization.
        
        Args:
            players_data: Available players data
            strategy: Optimization strategy (form, value, fixtures, etc.)
            
        Returns:
            AI-generated team building insights
        """
        if not self.is_available():
            return {"error": "AI analysis not available"}
            
        try:
            # Prepare team data summary
            team_summary = self._prepare_team_summary(players_data, strategy)
            
            prompt = f"""
            Provide Fantasy Premier League team optimization insights based on this data:
            
            {team_summary}
            
            Strategy: {strategy}
            
            Please provide:
            1. Key Players to Target: Top recommendations for each position
            2. Value Picks: Best budget options that offer great value
            3. Premium vs Budget: How to balance expensive and cheap players
            4. Formation Advice: Best formation for current player pool
            5. Differential Picks: Low-owned players with high potential
            6. Risk Assessment: Players to avoid and why
            7. Captain Recommendations: Best captaincy options
            
            Focus on actionable advice for the {strategy} strategy.
            """
            
            response = self.model.generate_content(prompt)
            
            return {
                "insights": response.text,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in AI team optimization: {e}")
            return {"error": f"Team analysis failed: {str(e)}"}
    
    def get_transfer_recommendations(self, current_team: List[Dict], available_players: pd.DataFrame) -> Dict[str, Any]:
        """
        Get AI-powered transfer recommendations.
        
        Args:
            current_team: Current team players
            available_players: All available players
            
        Returns:
            AI transfer recommendations
        """
        if not self.is_available():
            return {"error": "AI analysis not available"}
            
        try:
            # Prepare transfer context
            transfer_context = self._prepare_transfer_context(current_team, available_players)
            
            prompt = f"""
            Analyze this Fantasy Premier League team and suggest transfers:
            
            {transfer_context}
            
            Please provide:
            1. Priority Transfers: Most urgent players to transfer out
            2. Target Players: Best replacements for each position
            3. Transfer Strategy: Single vs multiple transfers
            4. Budget Analysis: How to best use available budget
            5. Timing Advice: Best gameweeks to make transfers
            6. Risk vs Reward: Conservative vs differential options
            
            Prioritize transfers that will improve team performance.
            """
            
            response = self.model.generate_content(prompt)
            
            return {
                "recommendations": response.text,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in AI transfer analysis: {e}")
            return {"error": f"Transfer analysis failed: {str(e)}"}
    
    def analyze_captain_choice(self, candidates: pd.DataFrame, fixtures_data: Dict) -> Dict[str, Any]:
        """
        AI analysis for captain selection.
        
        Args:
            candidates: Top captain candidates
            fixtures_data: Upcoming fixtures information
            
        Returns:
            AI captain recommendations
        """
        if not self.is_available():
            return {"error": "AI analysis not available"}
            
        try:
            captain_summary = self._prepare_captain_summary(candidates, fixtures_data)
            
            prompt = f"""
            Analyze these Fantasy Premier League captain candidates:
            
            {captain_summary}
            
            Please provide:
            1. Top Captain Pick: Best overall choice with reasoning
            2. Safe Option: Reliable choice with high floor
            3. Differential Captain: Risky but high-reward option
            4. Fixture Analysis: How fixtures impact each candidate
            5. Form vs Fixtures: Balance between current form and upcoming games
            6. Captaincy Strategy: Conservative vs aggressive approach
            
            Recommend the best captain for this gameweek.
            """
            
            response = self.model.generate_content(prompt)
            
            return {
                "captain_analysis": response.text,
                "status": "success"
            }
            
        except Exception as e:
            logger.error(f"Error in AI captain analysis: {e}")
            return {"error": f"Captain analysis failed: {str(e)}"}
    
    def _prepare_player_summary(self, player_data: Dict, gameweek_history: pd.DataFrame) -> str:
        """Prepare player data summary for AI analysis."""
        try:
            recent_form = gameweek_history.tail(5) if not gameweek_history.empty else pd.DataFrame()
            
            summary = f"""
            Player: {player_data.get('web_name', 'Unknown')}
            Team: {player_data.get('team_name', 'Unknown')}
            Position: {player_data.get('position', 'Unknown')}
            Price: £{player_data.get('now_cost', 0)/10:.1f}m
            Total Points: {player_data.get('total_points', 0)}
            Form: {player_data.get('form', 0)}
            Selected by: {player_data.get('selected_by_percent', 0)}%
            
            Recent Performance (Last 5 games):
            """
            
            if not recent_form.empty:
                summary += f"""
                Average Points: {recent_form['total_points'].mean():.1f}
                Goals: {recent_form['goals_scored'].sum() if 'goals_scored' in recent_form.columns else 0}
                Assists: {recent_form['assists'].sum() if 'assists' in recent_form.columns else 0}
                Minutes: {recent_form['minutes'].sum() if 'minutes' in recent_form.columns else 0}
                """
            
            return summary
            
        except Exception as e:
            return f"Error preparing player summary: {e}"
    
    def _prepare_team_summary(self, players_data: pd.DataFrame, strategy: str) -> str:
        """Prepare team data summary for AI analysis."""
        try:
            top_players = players_data.nlargest(20, 'total_points')
            
            summary = f"""
            Top 20 Players by Points:
            
            """
            
            for _, player in top_players.iterrows():
                summary += f"- {player.get('web_name', 'Unknown')} ({player.get('position', '?')}): £{player.get('now_cost', 0)/10:.1f}m, {player.get('total_points', 0)} pts, {player.get('form', 0)} form\n"
            
            return summary
            
        except Exception as e:
            return f"Error preparing team summary: {e}"
    
    def _prepare_transfer_context(self, current_team: List[Dict], available_players: pd.DataFrame) -> str:
        """Prepare transfer context for AI analysis."""
        try:
            summary = "Current Team:\n"
            
            for player in current_team:
                summary += f"- {player.get('name', 'Unknown')} ({player.get('position', '?')}): £{player.get('price', 0):.1f}m\n"
            
            summary += "\nTop Available Players:\n"
            
            top_available = available_players.nlargest(15, 'total_points')
            for _, player in top_available.iterrows():
                summary += f"- {player.get('web_name', 'Unknown')} ({player.get('position', '?')}): £{player.get('now_cost', 0)/10:.1f}m, {player.get('total_points', 0)} pts\n"
            
            return summary
            
        except Exception as e:
            return f"Error preparing transfer context: {e}"
    
    def _prepare_captain_summary(self, candidates: pd.DataFrame, fixtures_data: Dict) -> str:
        """Prepare captain candidates summary for AI analysis."""
        try:
            summary = "Captain Candidates:\n"
            
            for _, player in candidates.iterrows():
                summary += f"""
                - {player.get('web_name', 'Unknown')} ({player.get('team_name', 'Unknown')}):
                  Price: £{player.get('now_cost', 0)/10:.1f}m
                  Points: {player.get('total_points', 0)}
                  Form: {player.get('form', 0)}
                  Ownership: {player.get('selected_by_percent', 0)}%
                """
            
            return summary
            
        except Exception as e:
            return f"Error preparing captain summary: {e}"
