"""
User Team Analysis Module
Analyzes user's current FPL team and provides personalized recommendations
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class UserTeamAnalyzer:
    """Analyzes user's FPL team and provides recommendations"""
    
    def __init__(self, fpl_client, fpl_auth, ai_client=None):
        self.fpl_client = fpl_client
        self.fpl_auth = fpl_auth
        self.ai_client = ai_client
        
    def analyze_current_team(self) -> Dict[str, Any]:
        """
        Comprehensive analysis of user's current team.
        
        Returns:
            Dictionary with team analysis results
        """
        if not self.fpl_auth.is_logged_in():
            raise ValueError("User must be logged in to analyze team")
        
        try:
            # Get user's current team
            team_data = self.fpl_auth.get_user_team()
            picks = team_data['picks']
            
            # Get all players data for reference
            players_df = self.fpl_client.get_players_df()
            
            # Create user team DataFrame
            user_team = self._create_user_team_df(picks, players_df)
            
            # Perform various analyses
            analysis = {
                'team_overview': self._analyze_team_overview(user_team, team_data),
                'player_performance': self._analyze_player_performance(user_team),
                'team_balance': self._analyze_team_balance(user_team),
                'form_analysis': self._analyze_team_form(user_team),
                'problem_players': self._identify_problem_players(user_team),
                'captain_analysis': self._analyze_captaincy_options(user_team),
                'transfer_suggestions': self._generate_transfer_suggestions(user_team),
                'chip_recommendations': self._analyze_chip_strategy(team_data)
            }
            
            # Add AI insights if available
            if self.ai_client:
                analysis['ai_insights'] = self._get_ai_team_insights(user_team, analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing team: {e}")
            raise
    
    def _create_user_team_df(self, picks: List[Dict], players_df: pd.DataFrame) -> pd.DataFrame:
        """Create DataFrame with user's team players."""
        user_players = []
        
        for pick in picks:
            player_id = pick['element']
            player_data = players_df[players_df['id'] == player_id].iloc[0]
            
            # Add pick-specific data
            player_dict = player_data.to_dict()
            player_dict['is_captain'] = pick['is_captain']
            player_dict['is_vice_captain'] = pick['is_vice_captain']
            player_dict['multiplier'] = pick['multiplier']
            player_dict['position_in_team'] = pick['position']
            player_dict['is_starting'] = pick['position'] <= 11
            
            user_players.append(player_dict)
        
        return pd.DataFrame(user_players)
    
    def _analyze_team_overview(self, team_df: pd.DataFrame, team_data: Dict) -> Dict[str, Any]:
        """Basic team overview analysis."""
        total_value = team_df['now_cost'].sum()
        total_points = team_df['total_points'].sum()
        
        # Starting XI analysis
        starting_xi = team_df[team_df['is_starting'] == True]
        
        return {
            'total_team_value': total_value,
            'money_in_bank': team_data.get('entry_history', {}).get('bank', 0) / 10,
            'total_points_season': total_points,
            'average_player_value': total_value / 15,
            'starting_xi_value': starting_xi['now_cost'].sum(),
            'bench_value': team_df[team_df['is_starting'] == False]['now_cost'].sum(),
            'most_expensive': {
                'player': team_df.loc[team_df['now_cost'].idxmax(), 'web_name'],
                'cost': team_df['now_cost'].max(),
                'points': team_df.loc[team_df['now_cost'].idxmax(), 'total_points']
            },
            'top_scorer': {
                'player': team_df.loc[team_df['total_points'].idxmax(), 'web_name'],
                'points': team_df['total_points'].max(),
                'cost': team_df.loc[team_df['total_points'].idxmax(), 'now_cost']
            }
        }
    
    def _analyze_player_performance(self, team_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze individual player performances."""
        players_analysis = []
        
        for _, player in team_df.iterrows():
            # Calculate value for money
            value_score = player['total_points'] / player['now_cost'] if player['now_cost'] > 0 else 0
            
            players_analysis.append({
                'name': player['web_name'],
                'team': player['team_name'],
                'position': player.get('position', 'Unknown'),
                'cost': player['now_cost'],
                'total_points': player['total_points'],
                'value_score': value_score,
                'minutes': player['minutes'],
                'is_captain': player['is_captain'],
                'is_starting': player['is_starting'],
                'selected_by_percent': player['selected_by_percent'],
                'form': float(player['form']) if player['form'] else 0
            })
        
        return {'players': players_analysis}
    
    def _analyze_team_balance(self, team_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze team balance and structure."""
        position_counts = team_df['element_type'].value_counts()
        
        # Position distribution
        gk_count = position_counts.get(1, 0)
        def_count = position_counts.get(2, 0)
        mid_count = position_counts.get(3, 0)
        fwd_count = position_counts.get(4, 0)
        
        # Starting XI formation
        starting_xi = team_df[team_df['is_starting'] == True]
        starting_formation = starting_xi['element_type'].value_counts()
        
        formation_str = f"{starting_formation.get(2, 0)}-{starting_formation.get(3, 0)}-{starting_formation.get(4, 0)}"
        
        # Team coverage (different teams)
        team_distribution = team_df['team'].value_counts()
        
        return {
            'total_players': {
                'goalkeepers': gk_count,
                'defenders': def_count,
                'midfielders': mid_count,
                'forwards': fwd_count
            },
            'formation': formation_str,
            'team_coverage': {
                'total_teams': len(team_distribution),
                'max_from_one_team': team_distribution.max(),
                'team_distribution': team_distribution.to_dict()
            },
            'premium_players': len(team_df[team_df['now_cost'] >= 10.0]),
            'budget_players': len(team_df[team_df['now_cost'] <= 5.0])
        }
    
    def _analyze_team_form(self, team_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze team's recent form."""
        total_form = 0
        players_with_form = 0
        
        hot_players = []
        cold_players = []
        
        for _, player in team_df.iterrows():
            form_score = float(player['form']) if player['form'] else 0
            total_form += form_score
            players_with_form += 1
            
            if form_score >= 5.0:
                hot_players.append({
                    'name': player['web_name'],
                    'form': form_score,
                    'is_starting': player['is_starting']
                })
            elif form_score <= 2.0:
                cold_players.append({
                    'name': player['web_name'],
                    'form': form_score,
                    'is_starting': player['is_starting']
                })
        
        avg_form = total_form / players_with_form if players_with_form > 0 else 0
        
        return {
            'average_team_form': avg_form,
            'hot_players': hot_players,
            'cold_players': cold_players,
            'starting_xi_form': team_df[team_df['is_starting'] == True]['form'].astype(float).mean()
        }
    
    def _identify_problem_players(self, team_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Identify players who might need transferring out."""
        problems = []
        
        for _, player in team_df.iterrows():
            issues = []
            
            # Low form
            form = float(player['form']) if player['form'] else 0
            if form < 2.0:
                issues.append("Poor form")
            
            # Not playing
            if player['minutes'] < 500:  # Less than ~5.5 games worth
                issues.append("Limited playing time")
            
            # Poor value
            value_score = player['total_points'] / player['now_cost'] if player['now_cost'] > 0 else 0
            if value_score < 8.0 and player['now_cost'] >= 8.0:  # Expensive players with poor returns
                issues.append("Poor value for money")
            
            # Injury or suspension
            if player.get('news', ''):
                issues.append("Has news/injury concerns")
            
            if issues:
                problems.append({
                    'name': player['web_name'],
                    'team': player['team_name'],
                    'cost': player['now_cost'],
                    'position': player.get('position', 'Unknown'),
                    'issues': issues,
                    'is_starting': player['is_starting'],
                    'severity': len(issues)  # More issues = higher severity
                })
        
        # Sort by severity (most problematic first)
        problems.sort(key=lambda x: x['severity'], reverse=True)
        
        return problems
    
    def _analyze_captaincy_options(self, team_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze captaincy options in the team."""
        current_captain = team_df[team_df['is_captain'] == True].iloc[0] if len(team_df[team_df['is_captain'] == True]) > 0 else None
        current_vice = team_df[team_df['is_vice_captain'] == True].iloc[0] if len(team_df[team_df['is_vice_captain'] == True]) > 0 else None
        
        # Find best captaincy options
        captain_candidates = team_df[
            (team_df['is_starting'] == True) & 
            (team_df['now_cost'] >= 8.0)  # Premium players
        ].copy()
        
        captain_candidates['captain_score'] = (
            captain_candidates['total_points'] * 0.4 +
            captain_candidates['form'].astype(float) * 20 * 0.6
        )
        
        top_captain_options = captain_candidates.nlargest(3, 'captain_score')
        
        recommendations = []
        for _, player in top_captain_options.iterrows():
            recommendations.append({
                'name': player['web_name'],
                'team': player['team_name'],
                'cost': player['now_cost'],
                'total_points': player['total_points'],
                'form': float(player['form']),
                'is_current_captain': player['is_captain'],
                'captain_score': player['captain_score']
            })
        
        return {
            'current_captain': {
                'name': current_captain['web_name'] if current_captain is not None else None,
                'form': float(current_captain['form']) if current_captain is not None else 0
            },
            'current_vice': {
                'name': current_vice['web_name'] if current_vice is not None else None,
                'form': float(current_vice['form']) if current_vice is not None else 0
            },
            'recommendations': recommendations
        }
    
    def _generate_transfer_suggestions(self, team_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate intelligent transfer suggestions."""
        try:
            # Get transfer status
            transfer_info = self.fpl_auth.get_available_transfers()
            
            # Get problem players
            problem_players = self._identify_problem_players(team_df)
            
            return {
                'transfer_info': transfer_info,
                'problem_players': problem_players[:3],  # Top 3 problems
                'free_transfers_available': transfer_info['free_transfers']
            }
            
        except Exception as e:
            logger.error(f"Error generating transfer suggestions: {e}")
            return {'error': str(e)}
    
    def _analyze_chip_strategy(self, team_data: Dict) -> Dict[str, Any]:
        """Analyze when to play chips (Wildcard, Bench Boost, etc.)."""
        recommendations = []
        
        recommendations.append({
            'chip': 'Wildcard',
            'recommendation': 'Consider using during international break or before double gameweeks',
            'urgency': 'Low'
        })
        
        recommendations.append({
            'chip': 'Bench Boost',
            'recommendation': 'Use during double gameweek when bench players have good fixtures',
            'urgency': 'Medium'
        })
        
        return {
            'active_chip': team_data.get('active_chip'),
            'recommendations': recommendations
        }
    
    def _get_ai_team_insights(self, team_df: pd.DataFrame, analysis: Dict) -> Dict[str, str]:
        """Get AI insights for the user's team."""
        if not self.ai_client or not self.ai_client.is_available():
            return {'error': 'AI insights not available'}
        
        try:
            # Prepare team summary for AI
            team_summary = f"""
            User's FPL Team Analysis:
            
            Team Value: £{analysis['team_overview']['total_team_value']:.1f}M
            Total Points: {analysis['team_overview']['total_points_season']}
            Formation: {analysis['team_balance']['formation']}
            Average Form: {analysis['team_form']['average_team_form']:.1f}
            
            Top Performer: {analysis['team_overview']['top_scorer']['player']} ({analysis['team_overview']['top_scorer']['points']} points)
            Problem Players: {len(analysis['problem_players'])}
            Hot Form Players: {len(analysis['team_form']['hot_players'])}
            Cold Form Players: {len(analysis['team_form']['cold_players'])}
            """
            
            prompt = f"""
            Analyze this FPL team and provide personalized advice:
            
            {team_summary}
            
            Please provide:
            1. Overall Team Assessment (strengths/weaknesses)
            2. Priority Transfer Recommendations  
            3. Captaincy Advice for upcoming gameweek
            4. Formation/Strategy Suggestions
            5. Short-term Planning Tips
            
            Keep advice concise and actionable.
            """
            
            response = self.ai_client.model.generate_content(prompt)
            return {'insights': response.text, 'status': 'success'}
            
        except Exception as e:
            logger.error(f"Error getting AI insights: {e}")
            return {'error': f'AI analysis failed: {str(e)}'}