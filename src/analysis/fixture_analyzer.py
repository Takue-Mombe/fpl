"""
Fixture analysis module for analyzing fixture difficulty and planning transfers.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta

class FixtureAnalyzer:
    """Analyzes fixture difficulty and schedules."""
    
    def __init__(self, fixtures_df: pd.DataFrame, teams_df: pd.DataFrame):
        """
        Initialize the fixture analyzer.
        
        Args:
            fixtures_df: DataFrame containing fixture data
            teams_df: DataFrame containing team data
        """
        self.fixtures_df = fixtures_df.copy()
        self.teams_df = teams_df.copy()
        self._preprocess_data()
    
    def _preprocess_data(self):
        """Preprocess fixture and team data."""
        # Convert dates
        if 'kickoff_time' in self.fixtures_df.columns:
            self.fixtures_df['kickoff_time'] = pd.to_datetime(self.fixtures_df['kickoff_time'])
        
        # Sort fixtures by date
        self.fixtures_df.sort_values('kickoff_time', inplace=True)
        
        # Add team names
        team_names = self.teams_df.set_index('id')['name'].to_dict()
        self.fixtures_df['team_h_name'] = self.fixtures_df['team_h'].map(team_names)
        self.fixtures_df['team_a_name'] = self.fixtures_df['team_a'].map(team_names)
    
    def get_team_fixtures(self, team_id: int, num_gameweeks: int = 5) -> pd.DataFrame:
        """
        Get upcoming fixtures for a specific team.
        
        Args:
            team_id: Team ID
            num_gameweeks: Number of gameweeks to look ahead
            
        Returns:
            DataFrame with team's fixtures
        """
        # Use timezone-aware datetime for comparison
        now = pd.Timestamp.now(tz='UTC')
        future_fixtures = self.fixtures_df[
            (self.fixtures_df['kickoff_time'] > now) &
            ((self.fixtures_df['team_h'] == team_id) |
             (self.fixtures_df['team_a'] == team_id))
        ].head(num_gameweeks)
        
        fixtures_list = []
        for _, fixture in future_fixtures.iterrows():
            is_home = fixture['team_h'] == team_id
            opponent_id = fixture['team_a'] if is_home else fixture['team_h']
            difficulty = fixture['team_h_difficulty'] if is_home else fixture['team_a_difficulty']
            
            fixtures_list.append({
                'gameweek': fixture['event'],
                'kickoff_time': fixture['kickoff_time'],
                'opponent': fixture['team_a_name'] if is_home else fixture['team_h_name'],
                'is_home': is_home,
                'difficulty': difficulty
            })
        
        return pd.DataFrame(fixtures_list)
    
    def calculate_fixture_difficulty_score(self, team_id: int, num_gameweeks: int = 5) -> float:
        """
        Calculate overall fixture difficulty score.
        
        Args:
            team_id: Team ID
            num_gameweeks: Number of gameweeks to consider
            
        Returns:
            Fixture difficulty score (lower is better)
        """
        fixtures = self.get_team_fixtures(team_id, num_gameweeks)
        if fixtures.empty:
            return 5.0  # Default difficulty
        
        # Weight home/away difficulty
        difficulties = []
        for _, fixture in fixtures.iterrows():
            difficulty = fixture['difficulty']
            # Slightly reduce difficulty for home games
            if fixture['is_home']:
                difficulty *= 0.9
            difficulties.append(difficulty)
        
        # Calculate weighted average (more weight to immediate fixtures)
        weights = np.linspace(1.0, 0.6, len(difficulties))
        weighted_difficulty = np.average(difficulties, weights=weights)
        
        return weighted_difficulty
    
    def get_fixture_difficulty_matrix(self, num_gameweeks: int = 5) -> pd.DataFrame:
        """
        Create fixture difficulty matrix for all teams.
        
        Args:
            num_gameweeks: Number of gameweeks to analyze
            
        Returns:
            DataFrame with fixture difficulty matrix
        """
        matrix_data = []
        
        for _, team in self.teams_df.iterrows():
            team_fixtures = self.get_team_fixtures(team['id'], num_gameweeks)
            
            row = {
                'team_name': team['name'],
                'avg_difficulty': self.calculate_fixture_difficulty_score(team['id'], num_gameweeks)
            }
            
            # Add individual gameweek difficulties
            for gw in range(num_gameweeks):
                if gw < len(team_fixtures):
                    fixture = team_fixtures.iloc[gw]
                    difficulty = fixture['difficulty']
                    opponent = fixture['opponent']
                    is_home = fixture['is_home']
                    
                    row[f'GW{gw+1}'] = f"{opponent} ({'H' if is_home else 'A'}) [{difficulty}]"
                else:
                    row[f'GW{gw+1}'] = "N/A"
            
            matrix_data.append(row)
        
        return pd.DataFrame(matrix_data).sort_values('avg_difficulty')
    
    def find_fixture_swings(self, num_gameweeks: int = 5) -> Dict[str, List[str]]:
        """
        Find teams with significant fixture difficulty changes.
        
        Args:
            num_gameweeks: Number of gameweeks to analyze
            
        Returns:
            Dictionary with teams experiencing fixture swings
        """
        swings = {
            'improving': [],
            'worsening': []
        }
        
        for _, team in self.teams_df.iterrows():
            fixtures = self.get_team_fixtures(team['id'], num_gameweeks)
            if len(fixtures) < 3:
                continue
            
            # Calculate difficulty for first and second half of fixtures
            mid_point = len(fixtures) // 2
            first_half = fixtures['difficulty'].head(mid_point).mean()
            second_half = fixtures['difficulty'].tail(mid_point).mean()
            
            # Check for significant swings
            if first_half - second_half >= 0.75:
                swings['improving'].append(team['name'])
            elif second_half - first_half >= 0.75:
                swings['worsening'].append(team['name'])
        
        return swings
    
    def get_rotation_pairs(self, num_gameweeks: int = 5) -> pd.DataFrame:
        """
        Find teams that rotate well for defensive coverage.
        
        Args:
            num_gameweeks: Number of gameweeks to analyze
            
        Returns:
            DataFrame with rotation pairs
        """
        rotation_pairs = []
        teams = self.teams_df['id'].tolist()
        
        for i, team1_id in enumerate(teams):
            for team2_id in teams[i+1:]:
                team1_fixtures = self.get_team_fixtures(team1_id, num_gameweeks)
                team2_fixtures = self.get_team_fixtures(team2_id, num_gameweeks)
                
                if team1_fixtures.empty or team2_fixtures.empty:
                    continue
                
                # Calculate rotation score
                home_matches = 0
                easy_matches = 0
                
                for gw in range(num_gameweeks):
                    if gw < len(team1_fixtures) and gw < len(team2_fixtures):
                        fix1 = team1_fixtures.iloc[gw]
                        fix2 = team2_fixtures.iloc[gw]
                        
                        # Count home games
                        if fix1['is_home'] or fix2['is_home']:
                            home_matches += 1
                        
                        # Count easy fixtures (difficulty <= 3)
                        if min(fix1['difficulty'], fix2['difficulty']) <= 3:
                            easy_matches += 1
                
                # Calculate rotation score
                rotation_score = (home_matches / num_gameweeks * 0.4 +
                                easy_matches / num_gameweeks * 0.6) * 100
                
                rotation_pairs.append({
                    'team1': self.teams_df[self.teams_df['id'] == team1_id]['name'].iloc[0],
                    'team2': self.teams_df[self.teams_df['id'] == team2_id]['name'].iloc[0],
                    'rotation_score': rotation_score,
                    'home_match_ratio': home_matches / num_gameweeks * 100,
                    'easy_match_ratio': easy_matches / num_gameweeks * 100
                })
        
        return pd.DataFrame(rotation_pairs).sort_values('rotation_score', ascending=False)
    
    def get_dgw_teams(self) -> List[str]:
        """
        Find teams with double gameweeks.
        
        Returns:
            List of team names with upcoming double gameweeks
        """
        future_fixtures = self.fixtures_df[
            self.fixtures_df['kickoff_time'] > pd.Timestamp.now(tz='UTC')
        ]
        
        dgw_teams = []
        for event in future_fixtures['event'].unique():
            gw_fixtures = future_fixtures[future_fixtures['event'] == event]
            
            # Count matches per team in the gameweek
            team_counts = pd.concat([
                gw_fixtures['team_h_name'],
                gw_fixtures['team_a_name']
            ]).value_counts()
            
            # Add teams with multiple matches
            dgw_teams.extend(
                team_counts[team_counts > 1].index.tolist()
            )
        
        return list(set(dgw_teams))  # Remove duplicates
    
    def get_blank_gameweeks(self) -> Dict[int, List[str]]:
        """
        Find teams with blank gameweeks.
        
        Returns:
            Dictionary mapping gameweeks to teams with no fixtures
        """
        future_fixtures = self.fixtures_df[
            self.fixtures_df['kickoff_time'] > pd.Timestamp.now(tz='UTC')
        ]
        
        blank_gws = {}
        all_teams = set(self.teams_df['name'])
        
        for event in future_fixtures['event'].unique():
            gw_fixtures = future_fixtures[future_fixtures['event'] == event]
            
            # Get teams playing in the gameweek
            playing_teams = set(pd.concat([
                gw_fixtures['team_h_name'],
                gw_fixtures['team_a_name']
            ]))
            
            # Find teams not playing
            blank_teams = all_teams - playing_teams
            if blank_teams:
                blank_gws[event] = list(blank_teams)
        
        return blank_gws
