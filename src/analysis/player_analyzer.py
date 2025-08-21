"""
Player analysis module for calculating advanced metrics and performance indicators.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta

from config.settings import MIN_MINUTES_PLAYED, FORM_WEEKS

class PlayerAnalyzer:
    """Analyzes player performance and calculates advanced metrics."""
    
    def __init__(self, players_df: pd.DataFrame, fixtures_df: Optional[pd.DataFrame] = None):
        """
        Initialize the analyzer with player data.
        
        Args:
            players_df: DataFrame containing player data
            fixtures_df: Optional DataFrame containing fixture data
        """
        self.players_df = players_df.copy()
        self.fixtures_df = fixtures_df
        self._preprocess_data()
    
    def _preprocess_data(self):
        """Preprocess player data and calculate basic metrics."""
        # Convert numeric columns
        numeric_cols = [
            'minutes', 'goals_scored', 'assists', 'clean_sheets',
            'goals_conceded', 'own_goals', 'penalties_saved',
            'penalties_missed', 'yellow_cards', 'red_cards',
            'saves', 'bonus', 'bps', 'influence', 'creativity',
            'threat', 'ict_index', 'form', 'points_per_game',
            'selected_by_percent', 'now_cost', 'total_points'
        ]
        
        for col in numeric_cols:
            if col in self.players_df.columns:
                self.players_df[col] = pd.to_numeric(self.players_df[col], errors='coerce')
        
        # Calculate basic metrics
        self._calculate_value_metrics()
    
    def _calculate_value_metrics(self):
        """Calculate value-related metrics."""
        # Points per million
        self.players_df['points_per_million'] = (
            self.players_df['total_points'] / (self.players_df['now_cost'] / 10)
        )
        
        # Form per million
        self.players_df['form_per_million'] = (
            pd.to_numeric(self.players_df['form']) / (self.players_df['now_cost'] / 10)
        )
        
        # Minutes per point
        self.players_df['minutes_per_point'] = (
            self.players_df['minutes'] / self.players_df['total_points']
        ).replace([np.inf, -np.inf], np.nan)
    
    def get_player_rankings(self, metric: str = 'total_points') -> pd.DataFrame:
        """
        Get player rankings based on specified metric.
        
        Args:
            metric: Metric to rank by (e.g., 'total_points', 'form', 'points_per_million')
            
        Returns:
            DataFrame with player rankings
        """
        valid_metrics = [
            'total_points', 'form', 'points_per_million',
            'form_per_million', 'points_per_game', 'value',
            'bonus', 'bps', 'influence', 'creativity', 'threat'
        ]
        
        if metric not in valid_metrics:
            raise ValueError(f"Invalid metric. Choose from: {valid_metrics}")
        
        return (
            self.players_df
            .sort_values(metric, ascending=False)
            [[
                'web_name', 'team_name', metric, 'now_cost',
                'selected_by_percent', 'minutes', 'form'
            ]]
        )
    
    def analyze_player_form(self, player_id: int, history: List[Dict]) -> Dict[str, Union[float, List]]:
        """
        Analyze player's form and performance trends.
        
        Args:
            player_id: Player ID
            history: List of player's match history
            
        Returns:
            Dictionary containing form analysis
        """
        if not history:
            return {}
        
        # Convert history to DataFrame
        history_df = pd.DataFrame(history)
        
        # Get recent matches
        recent_matches = history_df.tail(FORM_WEEKS)
        
        # Calculate form metrics
        form_analysis = {
            'recent_points_mean': recent_matches['total_points'].mean(),
            'recent_points_trend': recent_matches['total_points'].tolist(),
            'minutes_played_avg': recent_matches['minutes'].mean(),
            'goals': recent_matches['goals_scored'].sum(),
            'assists': recent_matches['assists'].sum(),
            'clean_sheets': recent_matches['clean_sheets'].sum(),
            'bonus_points': recent_matches['bonus'].sum(),
            'bps_avg': recent_matches['bps'].mean(),
            'influence_avg': float(recent_matches['influence'].mean()),
            'creativity_avg': float(recent_matches['creativity'].mean()),
            'threat_avg': float(recent_matches['threat'].mean()),
            'ict_index_avg': float(recent_matches['ict_index'].mean()),
            
            # Trend indicators
            'minutes_trend': self._calculate_trend(recent_matches['minutes']),
            'points_trend': self._calculate_trend(recent_matches['total_points']),
            'influence_trend': self._calculate_trend(recent_matches['influence']),
            'involvement_trend': self._calculate_trend(
                recent_matches['goals_scored'] + recent_matches['assists']
            )
        }
        
        return form_analysis
    
    def _calculate_trend(self, series: pd.Series) -> str:
        """Calculate trend direction based on recent values."""
        if len(series) < 2:
            return 'stable'
            
        # Calculate moving average
        ma = series.rolling(window=2).mean()
        
        # Compare recent values
        if ma.iloc[-1] > ma.iloc[-2] * 1.1:
            return 'rising'
        elif ma.iloc[-1] < ma.iloc[-2] * 0.9:
            return 'falling'
        return 'stable'
    
    def get_differential_picks(self, max_ownership: float = 10.0) -> pd.DataFrame:
        """
        Get differential picks (good performers with low ownership).
        
        Args:
            max_ownership: Maximum ownership percentage to consider
            
        Returns:
            DataFrame with differential picks
        """
        return (
            self.players_df[
                (self.players_df['selected_by_percent'] <= max_ownership) &
                (self.players_df['minutes'] >= MIN_MINUTES_PLAYED)
            ]
            .sort_values('form', ascending=False)
            [[
                'web_name', 'team_name', 'form', 'total_points',
                'now_cost', 'selected_by_percent', 'points_per_million'
            ]]
            .head(10)
        )
    
    def get_player_comparison(self, player_ids: List[int]) -> pd.DataFrame:
        """
        Compare multiple players across key metrics.
        
        Args:
            player_ids: List of player IDs to compare
            
        Returns:
            DataFrame with player comparisons
        """
        comparison_metrics = [
            'web_name', 'team_name', 'total_points', 'form',
            'points_per_game', 'now_cost', 'selected_by_percent',
            'minutes', 'goals_scored', 'assists', 'clean_sheets',
            'bonus', 'bps', 'influence', 'creativity', 'threat',
            'points_per_million', 'form_per_million'
        ]
        
        return (
            self.players_df[
                self.players_df['id'].isin(player_ids)
            ][comparison_metrics]
            .set_index('web_name')
        )
    
    def get_fixture_difficulty_score(self, player_id: int) -> float:
        """
        Calculate fixture difficulty score for a player.
        
        Args:
            player_id: Player ID
            
        Returns:
            Fixture difficulty score (lower is better)
        """
        if self.fixtures_df is None:
            return 0.0
            
        player = self.players_df[self.players_df['id'] == player_id].iloc[0]
        team_id = player['team']
        
        # Get next 5 fixtures
        team_fixtures = self.fixtures_df[
            ((self.fixtures_df['team_h'] == team_id) |
             (self.fixtures_df['team_a'] == team_id)) &
            (self.fixtures_df['kickoff_time'] > pd.Timestamp.now(tz='UTC'))
        ].head(5)
        
        if team_fixtures.empty:
            return 0.0
        
        # Calculate average difficulty
        difficulties = []
        for _, fixture in team_fixtures.iterrows():
            if fixture['team_h'] == team_id:
                difficulties.append(fixture['team_h_difficulty'])
            else:
                difficulties.append(fixture['team_a_difficulty'])
        
        return np.mean(difficulties)
    
    def get_rotation_pairs(self, position: str, max_cost: float) -> pd.DataFrame:
        """
        Find good rotation pairs of players.
        
        Args:
            position: Player position
            max_cost: Maximum combined cost
            
        Returns:
            DataFrame with rotation pairs
        """
        # Filter players by position
        pos_players = self.players_df[
            (self.players_df['position'] == position) &
            (self.players_df['minutes'] >= MIN_MINUTES_PLAYED)
        ]
        
        pairs = []
        for i, p1 in pos_players.iterrows():
            for j, p2 in pos_players.iterrows():
                if i >= j:
                    continue
                    
                combined_cost = (p1['now_cost'] + p2['now_cost']) / 10
                if combined_cost > max_cost:
                    continue
                
                # Calculate fixture difficulty complementarity
                p1_diff = self.get_fixture_difficulty_score(p1['id'])
                p2_diff = self.get_fixture_difficulty_score(p2['id'])
                
                pairs.append({
                    'player1': p1['web_name'],
                    'player2': p2['web_name'],
                    'team1': p1['team_name'],
                    'team2': p2['team_name'],
                    'combined_cost': combined_cost,
                    'combined_form': p1['form'] + p2['form'],
                    'combined_points': p1['total_points'] + p2['total_points'],
                    'fixture_score': (p1_diff + p2_diff) / 2
                })
        
        return pd.DataFrame(pairs).sort_values('combined_form', ascending=False)
