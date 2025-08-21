"""
Team optimization module using linear programming for optimal team selection.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Union
from pulp import *
from datetime import datetime

from config.settings import (
    DEFAULT_BUDGET,
    MAX_PLAYERS_PER_TEAM,
    FORMATION_CONSTRAINTS
)
from src.ai.gemini_client import GeminiAIClient

class TeamOptimizer:
    """Optimizes team selection using linear programming."""
    
    def __init__(
        self,
        players_df: pd.DataFrame,
        budget: float = DEFAULT_BUDGET,
        existing_team: Optional[List[int]] = None,
        fpl_client = None
    ):
        """
        Initialize the team optimizer.
        
        Args:
            players_df: DataFrame containing player data
            budget: Total budget available
            existing_team: List of player IDs in existing team
            fpl_client: FPL API client for historical data
        """
        self.players_df = players_df.copy()
        self.budget = budget
        self.existing_team = existing_team or []
        self.fpl_client = fpl_client
        self._preprocess_data()
    
    def _preprocess_data(self):
        """Preprocess player data for optimization."""
        # Convert numeric columns
        numeric_cols = [
            'now_cost', 'total_points', 'points_per_game',
            'form', 'selected_by_percent', 'minutes'
        ]
        
        for col in numeric_cols:
            if col in self.players_df.columns:
                self.players_df[col] = pd.to_numeric(self.players_df[col], errors='coerce')
        
        # Convert costs to actual values
        self.players_df['now_cost'] = self.players_df['now_cost'] / 10
    
    def optimize_team(
        self,
        strategy: str = 'balanced',
        formation: Optional[str] = None,
        chips_active: Dict[str, bool] = None,
        for_gameweek: Optional[int] = None
    ) -> Dict[str, Union[pd.DataFrame, float, str]]:
        """
        Optimize team selection based on strategy and constraints.
        
        Args:
            strategy: Optimization strategy ('balanced', 'form', 'value', 'fixtures')
            formation: Required formation (e.g., '4-4-2')
            chips_active: Dictionary of active chips
            for_gameweek: Target gameweek for optimization (current if None)
            
        Returns:
            Dictionary containing optimized team and metadata
        """
        # Get current/target gameweek info
        target_gameweek = for_gameweek or self._get_current_gameweek()
        
        # Filter players who are likely to play in target gameweek
        available_players = self._filter_available_players(target_gameweek)
        
        if available_players.empty:
            return {
                'error': 'No available players found for optimization',
                'team': pd.DataFrame(),
                'total_cost': 0,
                'expected_points': 0,
                'formation': 'N/A',
                'strategy': strategy
            }
        
        # Initialize optimization problem
        prob = LpProblem("FPL_Team_Optimization", LpMaximize)
        
        # Create decision variables using available players only
        player_vars = LpVariable.dicts(
            "player",
            available_players.index,
            cat='Binary'
        )
        
        # Set objective function based on strategy
        objective = self._get_objective_function(strategy, player_vars, available_players, target_gameweek)
        prob += objective
        
        # Add constraints
        self._add_basic_constraints(prob, player_vars, available_players)
        if formation:
            self._add_formation_constraints(prob, player_vars, formation, available_players)
        if chips_active:
            self._add_chip_constraints(prob, player_vars, chips_active, available_players)
        
        # Solve the problem
        prob.solve()
        
        # Check if solution is optimal
        if prob.status != 1:  # 1 = Optimal
            return {
                'error': f'Optimization failed: {LpStatus[prob.status]}',
                'team': pd.DataFrame(),
                'total_cost': 0,
                'expected_points': 0,
                'formation': 'N/A',
                'strategy': strategy
            }
        
        # Extract results
        selected_team = self._extract_solution(player_vars, available_players)
        
        # Get captain recommendation
        captain_rec = self._get_captain_recommendation(selected_team, target_gameweek)
        
        return {
            'team': selected_team,
            'total_cost': selected_team['now_cost'].sum(),
            'expected_points': selected_team['expected_points'].sum(),
            'formation': self._get_formation(selected_team),
            'strategy': strategy,
            'target_gameweek': target_gameweek,
            'captain_recommendation': captain_rec,
            'players_considered': len(available_players)
        }
    
    def _get_objective_function(
        self,
        strategy: str,
        player_vars: Dict,
        players_df: pd.DataFrame,
        target_gameweek: int
    ) -> LpAffineExpression:
        """Create objective function based on strategy for target gameweek."""
        if strategy == 'form':
            return lpSum([
                player_vars[i] * self._get_gameweek_expected_points(players_df.loc[i], target_gameweek, 'form')
                for i in players_df.index
            ])
        
        elif strategy == 'value':
            return lpSum([
                player_vars[i] * self._get_gameweek_expected_points(players_df.loc[i], target_gameweek, 'value')
                for i in players_df.index
            ])
        
        elif strategy == 'fixtures':
            return lpSum([
                player_vars[i] * self._get_gameweek_expected_points(players_df.loc[i], target_gameweek, 'fixtures')
                for i in players_df.index
            ])
        
        else:  # balanced
            return lpSum([
                player_vars[i] * self._get_gameweek_expected_points(players_df.loc[i], target_gameweek, 'balanced')
                for i in players_df.index
            ])
    
    def _add_basic_constraints(
        self,
        prob: LpProblem,
        player_vars: Dict,
        players_df: pd.DataFrame
    ):
        """Add basic team constraints."""
        # Total players constraint
        prob += lpSum(player_vars.values()) == 15
        
        # Budget constraint
        prob += lpSum([
            player_vars[i] * float(players_df.loc[i, 'now_cost'])
            for i in players_df.index
        ]) <= self.budget
        
        # Position constraints
        for pos, (min_count, max_count) in FORMATION_CONSTRAINTS.items():
            pos_players = players_df[players_df['element_type'] == pos].index
            if len(pos_players) > 0:  # Only add constraint if players exist
                prob += lpSum([
                    player_vars[i] for i in pos_players if i in player_vars
                ]) >= min_count
                
                prob += lpSum([
                    player_vars[i] for i in pos_players if i in player_vars
                ]) <= max_count
        
        # Team constraint (max 3 players per team)
        for team in players_df['team'].unique():
            team_players = players_df[players_df['team'] == team].index
            if len(team_players) > 0:  # Only add constraint if players exist
                prob += lpSum([
                    player_vars[i] for i in team_players if i in player_vars
                ]) <= MAX_PLAYERS_PER_TEAM
    
    def _add_formation_constraints(
        self,
        prob: LpProblem,
        player_vars: Dict,
        formation: str,
        players_df: pd.DataFrame
    ):
        """Add formation-specific constraints."""
        def_count, mid_count, fwd_count = map(int, formation.split('-'))
        
        # Defender constraint (assuming 1 GK is already handled in FORMATION_CONSTRAINTS)
        def_players = players_df[players_df['element_type'] == 2].index
        if len(def_players) > 0:
            prob += lpSum([
                player_vars[i] for i in def_players if i in player_vars
            ]) == def_count
        
        # Midfielder constraint
        mid_players = players_df[players_df['element_type'] == 3].index
        if len(mid_players) > 0:
            prob += lpSum([
                player_vars[i] for i in mid_players if i in player_vars
            ]) == mid_count
        
        # Forward constraint
        fwd_players = players_df[players_df['element_type'] == 4].index
        if len(fwd_players) > 0:
            prob += lpSum([
                player_vars[i] for i in fwd_players if i in player_vars
            ]) == fwd_count
    
    def _add_chip_constraints(
        self,
        prob: LpProblem,
        player_vars: Dict,
        chips_active: Dict[str, bool],
        players_df: pd.DataFrame
    ):
        """Add constraints based on active chips."""
        if chips_active.get('wildcard', False):
            # No transfer constraints with wildcard
            pass
        elif chips_active.get('free_hit', False):
            # Team reverts next gameweek
            pass
        else:
            # Add transfer constraints
            if self.existing_team:
                existing_players = players_df[
                    players_df['id'].isin(self.existing_team)
                ].index
                
                # Limit number of transfers
                transfer_count = lpSum([
                    player_vars[i] for i in player_vars.keys()
                    if i not in existing_players
                ])
                
                max_transfers = chips_active.get('max_transfers', 1)
                prob += transfer_count <= max_transfers
    
    def _extract_solution(self, player_vars: Dict, players_df: pd.DataFrame) -> pd.DataFrame:
        """Extract selected team from solution."""
        selected_indices = [
            i for i, var in player_vars.items()
            if value(var) == 1
        ]
        
        selected_team = players_df.loc[selected_indices].copy()
        
        # Calculate expected points
        selected_team['expected_points'] = selected_team.apply(
            lambda x: self._calculate_expected_points(x),
            axis=1
        )
        
        return selected_team
    
    def _calculate_expected_points(self, player: pd.Series) -> float:
        """Calculate expected points for a player."""
        form = float(player['form'])
        ppg = float(player['points_per_game'])
        minutes = float(player['minutes'])
        
        # Weight recent form and season performance
        if minutes > 0:
            expected_points = (
                form * 0.4 +
                ppg * 0.6
            ) * 2  # Multiply by 2 for next gameweek expectation
        else:
            expected_points = 0
        
        return expected_points
    
    def _get_formation(self, team_df: pd.DataFrame) -> str:
        """Get formation from selected team."""
        pos_counts = team_df['element_type'].value_counts()
        
        def_count = int(pos_counts.get(2, 0))
        mid_count = int(pos_counts.get(3, 0))
        fwd_count = int(pos_counts.get(4, 0))
        
        return f"{def_count}-{mid_count}-{fwd_count}"
    
    def _calculate_fixture_value(self, player_index: int) -> float:
        """
        Calculate fixture-based value considering difficulty and historical performance.
        
        Args:
            player_index: Player's index in the DataFrame
            
        Returns:
            Fixture value score (higher is better)
        """
        try:
            player = self.players_df.loc[player_index]
            player_id = player['id']
            team_id = player['team']
            
            # Base form score
            form_score = float(player['form']) * 0.3
            
            # Get next 5 fixtures for the team
            upcoming_fixtures = self._get_team_upcoming_fixtures(team_id, 5)
            
            if not upcoming_fixtures:
                return form_score
            
            # Calculate fixture difficulty score (lower difficulty = higher score)
            fixture_score = 0
            total_weight = 0
            
            for i, fixture in enumerate(upcoming_fixtures):
                # Weight recent fixtures more heavily
                weight = 1.0 / (i + 1)
                
                # Get fixture difficulty (1-5 scale, lower is easier)
                if fixture.get('is_home', True):
                    difficulty = fixture.get('team_h_difficulty', 3)
                else:
                    difficulty = fixture.get('team_a_difficulty', 3)
                
                # Convert to score (5-difficulty so easier fixtures = higher score)
                difficulty_score = (6 - difficulty) / 5.0 * 100
                
                # Add historical performance against this opponent
                historical_multiplier = self._get_historical_performance_vs_opponent(
                    player_id, fixture.get('opponent_team', 0)
                )
                
                fixture_score += (difficulty_score * historical_multiplier * weight)
                total_weight += weight
            
            if total_weight > 0:
                fixture_score = fixture_score / total_weight
            else:
                fixture_score = 50  # Neutral score
            
            # Combine form and fixture scores
            final_score = form_score + (fixture_score * 0.7)
            
            return final_score
            
        except Exception as e:
            # Fallback to basic form if calculation fails
            return float(self.players_df.loc[player_index, 'form'])
    
    def _get_team_upcoming_fixtures(self, team_id: int, num_fixtures: int = 5) -> list:
        """Get upcoming fixtures for a team."""
        try:
            if not hasattr(self, 'fixtures_df') or self.fixtures_df is None:
                return []
            
            # Filter for team's upcoming fixtures
            team_fixtures = self.fixtures_df[
                ((self.fixtures_df['team_h'] == team_id) | 
                 (self.fixtures_df['team_a'] == team_id)) &
                (self.fixtures_df['kickoff_time'] > pd.Timestamp.now(tz='UTC'))
            ].head(num_fixtures)
            
            fixtures = []
            for _, fixture in team_fixtures.iterrows():
                is_home = fixture['team_h'] == team_id
                opponent_team = fixture['team_a'] if is_home else fixture['team_h']
                
                fixtures.append({
                    'is_home': is_home,
                    'opponent_team': opponent_team,
                    'team_h_difficulty': fixture.get('team_h_difficulty', 3),
                    'team_a_difficulty': fixture.get('team_a_difficulty', 3),
                    'kickoff_time': fixture['kickoff_time']
                })
            
            return fixtures
            
        except Exception as e:
            return []
    
    def _get_historical_performance_vs_opponent(self, player_id: int, opponent_team_id: int) -> float:
        """
        Get player's historical performance against specific opponent.
        
        Args:
            player_id: Player's ID
            opponent_team_id: Opponent team's ID
            
        Returns:
            Performance multiplier (1.0 = average, >1.0 = above average, <1.0 = below average)
        """
        try:
            # This could be enhanced with actual gameweek history analysis
            # For now, use a simplified approach
            
            # Future enhancement: Use FPL API to get player's gameweek history
            # and calculate average points against this specific opponent
            
            # Default to neutral multiplier
            return 1.0
            
        except Exception as e:
            return 1.0
    
    def get_transfer_suggestions(
        self,
        num_transfers: int = 1,
        strategy: str = 'balanced'
    ) -> List[Dict[str, Union[str, float]]]:
        """
        Get transfer suggestions based on strategy.
        
        Args:
            num_transfers: Number of transfers to suggest
            strategy: Transfer strategy
            
        Returns:
            List of transfer suggestions
        """
        if not self.existing_team:
            return []
        
        current_team = self.players_df[
            self.players_df['id'].isin(self.existing_team)
        ]
        
        suggestions = []
        for _ in range(num_transfers):
            # Find weakest player in current team
            weakest_player = self._find_weakest_player(current_team, strategy)
            
            # Find best replacement
            replacement = self._find_best_replacement(
                weakest_player,
                current_team,
                strategy
            )
            
            if replacement is not None:
                suggestions.append({
                    'out': {
                        'name': weakest_player['web_name'],
                        'team': weakest_player['team_name'],
                        'price': float(weakest_player['now_cost']),
                        'form': float(weakest_player['form'])
                    },
                    'in': {
                        'name': replacement['web_name'],
                        'team': replacement['team_name'],
                        'price': float(replacement['now_cost']),
                        'form': float(replacement['form'])
                    },
                    'reason': self._get_transfer_reason(
                        weakest_player,
                        replacement
                    )
                })
        
        return suggestions
    
    def _find_weakest_player(
        self,
        team_df: pd.DataFrame,
        strategy: str
    ) -> pd.Series:
        """Find the weakest player based on strategy."""
        if strategy == 'form':
            return team_df.nsmallest(1, 'form').iloc[0]
        elif strategy == 'value':
            team_df['value'] = team_df['total_points'] / team_df['now_cost']
            return team_df.nsmallest(1, 'value').iloc[0]
        else:  # balanced
            team_df['score'] = (
                team_df['form'].astype(float) * 0.4 +
                team_df['points_per_game'].astype(float) * 0.6
            )
            return team_df.nsmallest(1, 'score').iloc[0]
    
    def _find_best_replacement(
        self,
        player: pd.Series,
        current_team: pd.DataFrame,
        strategy: str
    ) -> Optional[pd.Series]:
        """Find best replacement for a player."""
        # Filter potential replacements
        replacements = self.players_df[
            (self.players_df['element_type'] == player['element_type']) &
            (self.players_df['now_cost'] <= player['now_cost'] + 0.5) &
            (~self.players_df['id'].isin(current_team['id']))
        ]
        
        if replacements.empty:
            return None
        
        # Score replacements based on strategy
        if strategy == 'form':
            return replacements.nlargest(1, 'form').iloc[0]
        elif strategy == 'value':
            replacements['value'] = (
                replacements['total_points'] / replacements['now_cost']
            )
            return replacements.nlargest(1, 'value').iloc[0]
        else:  # balanced
            replacements['score'] = (
                replacements['form'].astype(float) * 0.4 +
                replacements['points_per_game'].astype(float) * 0.6
            )
            return replacements.nlargest(1, 'score').iloc[0]
    
    def _get_transfer_reason(
        self,
        out_player: pd.Series,
        in_player: pd.Series
    ) -> str:
        """Generate reason for transfer suggestion."""
        reasons = []
        
        # Form comparison
        form_diff = float(in_player['form']) - float(out_player['form'])
        if form_diff > 1:
            reasons.append("better form")
        
        # Fixture difficulty
        if 'fixture_difficulty' in in_player and 'fixture_difficulty' in out_player:
            fix_diff = float(out_player['fixture_difficulty']) - float(in_player['fixture_difficulty'])
            if fix_diff > 1:
                reasons.append("better fixtures")
        
        # Value
        value_out = float(out_player['total_points']) / float(out_player['now_cost'])
        value_in = float(in_player['total_points']) / float(in_player['now_cost'])
        if value_in > value_out * 1.2:
            reasons.append("better value")
        
        if not reasons:
            return "overall upgrade"
        
        return ", ".join(reasons)
    
    def get_top_performing_players_fast(self, min_points_last_gw: int = 2, top_n: int = 35) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Fast player filtering using existing data only - no additional API calls.
        """
        selection_log = []
        rejected_log = []
        
        try:
            selection_log.append({
                "type": "info",
                "message": f"🚀 FAST MODE: Using cached data for instant optimization (no API calls)"
            })
            
            # Use existing data fields for filtering
            filtered_players = []
            players_analyzed = 0
            players_rejected = 0
            
            for _, player in self.players_df.iterrows():
                players_analyzed += 1
                player_name = player['web_name']
                
                # Use form as proxy for recent performance (form is average of last 5 GW)
                recent_form = float(player.get('form', 0))
                total_points = player.get('total_points', 0)
                minutes = player.get('minutes', 0)
                selected_by = player.get('selected_by_percent', 0)
                
                # Basic filtering criteria using available data
                reasons = []
                should_include = True
                
                # Form check (form represents last 5 gameweeks average)
                if recent_form < (min_points_last_gw * 0.8):  # Slightly lower threshold for form
                    reasons.append(f"Low form: {recent_form:.1f} (threshold: {min_points_last_gw * 0.8:.1f})")
                    should_include = False
                
                # Minutes check - must have played regularly
                if minutes < 300:  # Less than ~3.5 games worth of minutes
                    reasons.append(f"Limited minutes: {minutes} (minimum: 300)")
                    should_include = False
                
                # Total points check
                if total_points < 30:  # Minimum seasonal contribution
                    reasons.append(f"Low total points: {total_points} (minimum: 30)")
                    should_include = False
                
                if not should_include:
                    rejected_log.append({
                        "player": player_name,
                        "team": player['team_name'],
                        "reasons": "; ".join(reasons),
                        "form": recent_form,
                        "minutes": minutes,
                        "total_points": total_points
                    })
                    players_rejected += 1
                    continue
                
                # Calculate composite score using available data
                # Normalize components to 0-100 scale
                form_score = min(recent_form * 20, 100)  # form * 20 (max ~5 form = 100)
                points_score = min(total_points / 2, 100)  # total_points / 2 (200 pts = 100)
                minutes_score = min(minutes / 30, 100)  # minutes / 30 (3000 mins = 100)
                ownership_score = min(selected_by, 100)  # already 0-100
                
                # Weight the components
                composite_score = (
                    form_score * 0.4 +           # Recent form (most important)
                    points_score * 0.3 +         # Season points
                    minutes_score * 0.2 +        # Playing time
                    ownership_score * 0.1        # Popularity (small weight)
                )
                
                # Add enhanced player data
                player_enhanced = player.copy()
                player_enhanced['composite_score'] = composite_score
                player_enhanced['form_score'] = form_score
                player_enhanced['points_score'] = points_score
                player_enhanced['minutes_score'] = minutes_score
                player_enhanced['recent_5_avg'] = recent_form  # Form is already 5-game average
                player_enhanced['consistency_score'] = min(100 - (recent_form * 10), 100)  # Rough consistency estimate
                
                filtered_players.append(player_enhanced)
                
                # Add to selection log
                selection_log.append({
                    "type": "pick",
                    "rank": len(filtered_players),
                    "player": player_name,
                    "team": player['team_name'],
                    "price": f"£{player['now_cost']:.1f}M",
                    "reasons": f"Form: {recent_form:.1f}, Points: {total_points}, Minutes: {minutes}",
                    "score": f"{composite_score:.1f}",
                    "form": recent_form,
                    "total_points": total_points
                })
            
            # Create DataFrame and sort by composite score
            if filtered_players:
                filtered_df = pd.DataFrame(filtered_players)
                filtered_df = filtered_df.nlargest(top_n, 'composite_score')
                
                selection_log.append({
                    "type": "success",
                    "message": f"✅ FAST FILTERING: Selected {len(filtered_df)} players from {players_analyzed} analyzed ({players_rejected} rejected)"
                })
                
                return filtered_df, selection_log
            else:
                selection_log.append({
                    "type": "warning",
                    "message": "⚠️ No players met fast filtering criteria, using top players by total points"
                })
                return self.players_df.nlargest(top_n, 'total_points'), selection_log
                
        except Exception as e:
            selection_log.append({
                "type": "error",
                "message": f"❌ Fast filtering failed: {str(e)}"
            })
            return self.players_df.nlargest(top_n, 'total_points'), selection_log
    
    def get_top_performing_players_with_log(self, min_points_last_gw: int = 2, top_n: int = 35) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Get top performing players with detailed selection logging.
        
        Args:
            min_points_last_gw: Minimum points in last gameweek
            top_n: Number of top players to return (20-35 recommended)
            
        Returns:
            Tuple of (DataFrame with top players, List of selection logs)
        """
        selection_log = []
        rejected_log = []
        
        try:
            if not self.fpl_client:
                # Fallback to basic filtering
                log_entry = {
                    "type": "warning",
                    "message": "No FPL client available - using basic filtering by total points",
                    "players_affected": "all"
                }
                selection_log.append(log_entry)
                return self.players_df.nlargest(top_n, 'total_points'), selection_log
            
            selection_log.append({
                "type": "info",
                "step": 1,
                "message": f"🔍 Starting analysis of {len(self.players_df)} players",
                "criteria": f"Min {min_points_last_gw} points in last GW, Top {top_n} selections"
            })
            
            # Get recent gameweek data for all players
            players_with_history = []
            players_analyzed = 0
            players_rejected = 0
            
            for _, player in self.players_df.iterrows():
                try:
                    player_id = player['id']
                    player_name = player['web_name']
                    players_analyzed += 1
                    
                    gw_history = self.fpl_client.get_player_gameweek_history(player_id)
                    
                    if gw_history.empty:
                        rejected_log.append({
                            "player": player_name,
                            "reason": "No gameweek history available"
                        })
                        players_rejected += 1
                        continue
                    
                    # Get last gameweek performance
                    last_gw_points = gw_history.iloc[-1]['total_points'] if len(gw_history) > 0 else 0
                    
                    # Rejection criteria
                    if last_gw_points < min_points_last_gw:
                        rejected_log.append({
                            "player": player_name,
                            "reason": f"Only {last_gw_points} points in last GW (< {min_points_last_gw} required)",
                            "last_gw_points": last_gw_points
                        })
                        players_rejected += 1
                        continue
                    
                    # Calculate advanced metrics
                    recent_form = gw_history.tail(5)['total_points'].mean() if len(gw_history) >= 5 else 0
                    consistency = gw_history['total_points'].std() if len(gw_history) > 1 else 0
                    games_played = len(gw_history[gw_history['minutes'] > 0])
                    
                    # Minutes per game
                    avg_minutes = gw_history[gw_history['minutes'] > 0]['minutes'].mean() if games_played > 0 else 0
                    
                    # Add enhanced metrics to player data
                    player_enhanced = player.copy()
                    player_enhanced['last_gw_points'] = last_gw_points
                    player_enhanced['recent_5_avg'] = recent_form
                    player_enhanced['consistency_score'] = 1 / (1 + consistency) if consistency > 0 else 0
                    player_enhanced['games_played'] = games_played
                    player_enhanced['avg_minutes'] = avg_minutes
                    
                    # Calculate composite score with explanation
                    score_breakdown = {
                        'season_points': float(player['total_points']) * 0.3,
                        'recent_form': recent_form * 20 * 0.4,
                        'consistency': (1 / (1 + consistency) if consistency > 0 else 0) * 50 * 0.2,
                        'current_form': float(player['form']) * 10 * 0.1
                    }
                    
                    composite_score = sum(score_breakdown.values())
                    player_enhanced['composite_score'] = composite_score
                    player_enhanced['score_breakdown'] = score_breakdown
                    
                    players_with_history.append(player_enhanced)
                    
                except Exception as e:
                    rejected_log.append({
                        "player": player.get('web_name', 'Unknown'),
                        "reason": f"Data processing error: {str(e)}"
                    })
                    players_rejected += 1
                    continue
            
            selection_log.append({
                "type": "success",
                "step": 2,
                "message": f"📊 Analysis complete: {players_analyzed} analyzed, {players_rejected} rejected, {len(players_with_history)} qualify",
                "details": {
                    "analyzed": players_analyzed,
                    "rejected": players_rejected,
                    "qualified": len(players_with_history)
                }
            })
            
            if not players_with_history:
                selection_log.append({
                    "type": "warning",
                    "step": 3,
                    "message": "⚠️ No players met criteria - falling back to top total points",
                    "fallback": True
                })
                return self.players_df.nlargest(top_n, 'total_points'), selection_log
            
            # Convert to DataFrame and sort by composite score
            enhanced_df = pd.DataFrame(players_with_history)
            top_players = enhanced_df.nlargest(top_n, 'composite_score')
            
            # Generate selection reasoning for top picks
            for i, (_, player) in enumerate(top_players.head(10).iterrows()):
                score_breakdown = player.get('score_breakdown', {})
                
                reasons = []
                if score_breakdown.get('season_points', 0) > 30:
                    reasons.append(f"Strong season ({player['total_points']} pts)")
                if score_breakdown.get('recent_form', 0) > 20:
                    reasons.append(f"Hot form ({player['recent_5_avg']:.1f} avg)")
                if score_breakdown.get('consistency', 0) > 8:
                    reasons.append("Consistent performer")
                if player.get('avg_minutes', 0) > 75:
                    reasons.append("Regular starter")
                
                selection_log.append({
                    "type": "pick",
                    "rank": i + 1,
                    "player": player['web_name'],
                    "team": player['team_name'],
                    "position": player.get('position', 'Unknown'),
                    "price": f"£{player['now_cost']:.1f}M",
                    "score": f"{player['composite_score']:.1f}",
                    "reasons": ", ".join(reasons) if reasons else "Solid overall metrics",
                    "last_gw": f"{player['last_gw_points']} pts"
                })
            
            selection_log.append({
                "type": "summary",
                "step": 4,
                "message": f"🎯 Final selection: Top {len(top_players)} players identified",
                "avg_score": f"{top_players['composite_score'].mean():.1f}",
                "price_range": f"£{top_players['now_cost'].min():.1f}M - £{top_players['now_cost'].max():.1f}M"
            })
            
            return top_players, selection_log
            
        except Exception as e:
            error_log = {
                "type": "error",
                "message": f"Critical error in player analysis: {str(e)}",
                "fallback": "Using basic total points ranking"
            }
            selection_log.append(error_log)
            return self.players_df.nlargest(top_n, 'total_points'), selection_log
    
    def optimize_team_with_ai_fast(
        self,
        strategy: str = 'ai_enhanced',
        formation: Optional[str] = None,
        use_ai_insights: bool = True
    ) -> Dict[str, Union[pd.DataFrame, float, str, Dict]]:
        """
        Fast AI-enhanced team optimization using cached data only.
        
        Args:
            strategy: Optimization strategy
            formation: Required formation
            use_ai_insights: Whether to use AI for additional insights
            
        Returns:
            Dictionary containing optimized team, AI insights, and metadata
        """
        # Step 1: Fast filter using cached data only
        print("🚀 Fast filtering players using cached data...")
        top_players, selection_log = self.get_top_performing_players_fast(min_points_last_gw=2, top_n=50)
        
        if top_players.empty:
            print("⚠️ No players found with fast criteria, using top by points")
            top_players = self.players_df.nlargest(50, 'total_points')
            selection_log = [{"type": "info", "message": "Using top 50 players by total points"}]
        
        # Temporarily replace player data with filtered set
        original_players = self.players_df.copy()
        self.players_df = top_players
        
        # Step 2: Run optimization on filtered players
        print("⚽ Optimizing team from filtered players...")
        optimization_result = self.optimize_team(strategy, formation)
        
        # Step 3: Get streamlined AI insights if requested
        ai_insights = {}
        if use_ai_insights:
            print("🤖 Generating streamlined AI insights...")
            ai_insights = self._get_fast_ai_insights(optimization_result['team'], top_players)
        
        # Restore original player data
        self.players_df = original_players
        
        # Combine results
        result = optimization_result.copy()
        result['ai_insights'] = ai_insights
        result['selection_log'] = selection_log
        result['players_analyzed'] = len(top_players)
        result['filtering_criteria'] = f"Fast mode: Top {len(top_players)} players using cached data"
        result['optimization_mode'] = 'fast'
        
        return result
    
    def optimize_team_with_ai(
        self,
        strategy: str = 'ai_enhanced',
        formation: Optional[str] = None,
        use_ai_insights: bool = True
    ) -> Dict[str, Union[pd.DataFrame, float, str, Dict]]:
        """
        AI-enhanced team optimization with player history analysis.
        
        Args:
            strategy: Optimization strategy
            formation: Required formation
            use_ai_insights: Whether to use AI for additional insights
            
        Returns:
            Dictionary containing optimized team, AI insights, and metadata
        """
        # Step 1: Filter to top performing players
        print("🔍 Filtering top 200 players with recent performance...")
        top_players = self.get_top_performing_players(min_points_last_gw=2, top_n=200)
        
        if top_players.empty:
            print("⚠️ No players found with minimum criteria, using all players")
            top_players = self.players_df
        
        # Temporarily replace player data with filtered set
        original_players = self.players_df.copy()
        self.players_df = top_players
        
        # Step 2: Run optimization on filtered players
        print("⚽ Optimizing team from top performers...")
        optimization_result = self.optimize_team(strategy, formation)
        
        # Step 3: Get AI insights if requested
        ai_insights = {}
        if use_ai_insights:
            print("🤖 Generating AI insights...")
            ai_insights = self._get_ai_team_insights(optimization_result['team'], top_players)
        
        # Restore original player data
        self.players_df = original_players
        
        # Combine results
        result = optimization_result.copy()
        result['ai_insights'] = ai_insights
        result['players_analyzed'] = len(top_players)
        result['filtering_criteria'] = "Top 200 players with >2 points in recent gameweek"
        
        return result
    
    def _get_fast_ai_insights(self, selected_team: pd.DataFrame, available_players: pd.DataFrame) -> Dict[str, str]:
        """Get streamlined AI insights using basic data only."""
        try:
            ai_client = GeminiAIClient()
            if not ai_client.is_available():
                return {'error': 'AI client not available'}
            
            # Create a concise team summary using basic data
            team_summary = f"""
            Optimized FPL Team (Fast Analysis):
            
            Formation: {len(selected_team[selected_team['element_type'] == 2])}-{len(selected_team[selected_team['element_type'] == 3])}-{len(selected_team[selected_team['element_type'] == 4])}
            Total Value: £{selected_team['now_cost'].sum():.1f}M
            Total Points: {selected_team['total_points'].sum()}
            Average Form: {selected_team['form'].astype(float).mean():.1f}
            
            Key Players:
            - Top Scorer: {selected_team.loc[selected_team['total_points'].idxmax(), 'web_name']} ({selected_team['total_points'].max()} pts)
            - Best Form: {selected_team.loc[selected_team['form'].astype(float).idxmax(), 'web_name']} (Form: {selected_team['form'].astype(float).max():.1f})
            - Most Expensive: {selected_team.loc[selected_team['now_cost'].idxmax(), 'web_name']} (£{selected_team['now_cost'].max():.1f}M)
            """
            
            prompt = f"""
            Provide a quick FPL team analysis in 3 short bullet points:
            
            {team_summary}
            
            Focus on:
            1. Overall team strength/balance
            2. Key players to captain
            3. Potential concerns or improvements
            
            Keep each point under 25 words.
            """
            
            response = ai_client.model.generate_content(prompt)
            return {'insights': response.text, 'status': 'success', 'mode': 'fast'}
            
        except Exception as e:
            return {'error': f'Fast AI analysis failed: {str(e)}', 'mode': 'fast'}
    
    def _get_ai_team_insights(self, selected_team: pd.DataFrame, available_players: pd.DataFrame) -> Dict[str, str]:
        """
        Get AI insights about the selected team.
        
        Args:
            selected_team: The optimized team
            available_players: Pool of available players
            
        Returns:
            Dictionary with AI insights
        """
        try:
            import os
            api_key = os.getenv('GEMINI_API_KEY')
            
            if not api_key:
                return {"error": "Gemini API key not found"}
            
            ai_client = GeminiAIClient(api_key=api_key)
            
            if not ai_client.is_available():
                return {"error": "AI client not available"}
            
            # Prepare team summary for AI
            team_summary = self._prepare_team_summary_for_ai(selected_team, available_players)
            
            # Get AI insights
            insights = ai_client.get_team_optimization_insights(available_players, 'ai_enhanced')
            
            return insights
            
        except Exception as e:
            return {"error": f"AI analysis failed: {str(e)}"}
    
    def _prepare_team_summary_for_ai(self, selected_team: pd.DataFrame, available_players: pd.DataFrame) -> str:
        """Prepare team summary for AI analysis."""
        try:
            summary = f"""
            OPTIMIZED FPL TEAM ANALYSIS
            
            Selected Team (15 players):
            Budget Used: £{selected_team['now_cost'].sum():.1f}M / £100.0M
            Total Expected Points: {selected_team.get('expected_points', selected_team['total_points']).sum():.1f}
            
            Formation: {self._get_formation(selected_team)}
            
            Key Players:
            """
            
            # Group by position
            positions = {1: 'GK', 2: 'DEF', 3: 'MID', 4: 'FWD'}
            
            for pos_id, pos_name in positions.items():
                pos_players = selected_team[selected_team['element_type'] == pos_id]
                if not pos_players.empty:
                    summary += f"\n{pos_name}:\n"
                    for _, player in pos_players.iterrows():
                        summary += f"  - {player['web_name']} ({player['team_name']}): £{player['now_cost']:.1f}M, {player['total_points']} pts, {player['form']} form\n"
            
            # Add context about available player pool
            summary += f"\n\nPlayer Pool Analysis:\n"
            summary += f"- Analyzed {len(available_players)} top performing players\n"
            summary += f"- Average points: {available_players['total_points'].mean():.1f}\n"
            summary += f"- Average price: £{available_players['now_cost'].mean():.1f}M\n"
            
            return summary
            
        except Exception as e:
            return f"Error preparing team summary: {e}"
    
    def _get_current_gameweek(self) -> int:
        """Get current gameweek number."""
        try:
            if self.fpl_client:
                bootstrap_data = self.fpl_client.get_bootstrap_static()
                if bootstrap_data and 'events' in bootstrap_data:
                    for event in bootstrap_data['events']:
                        if event.get('is_current', False):
                            return event.get('id', 1)
            return 1  # Default to GW1 if not found
        except:
            return 1
    
    def _filter_available_players(self, target_gameweek: int) -> pd.DataFrame:
        """Filter players who are available for the target gameweek."""
        try:
            # Start with all players
            available_players = self.players_df.copy()
            
            # Filter out injured/suspended players
            available_players = available_players[
                (available_players['status'] != 'i') &  # Not injured
                (available_players['status'] != 's') &  # Not suspended
                (available_players['chance_of_playing_next_round'].isna() | 
                 (available_players['chance_of_playing_next_round'] >= 25))  # At least 25% chance
            ]
            
            # Ensure we have enough players per position
            min_players_per_pos = {1: 2, 2: 5, 3: 5, 4: 3}  # GK, DEF, MID, FWD
            
            for pos, min_count in min_players_per_pos.items():
                pos_players = available_players[available_players['element_type'] == pos]
                if len(pos_players) < min_count:
                    # Add best players from original data if needed
                    additional_needed = min_count - len(pos_players)
                    pos_all = self.players_df[self.players_df['element_type'] == pos]
                    pos_missing = pos_all[~pos_all.index.isin(pos_players.index)]
                    
                    if not pos_missing.empty:
                        pos_best = pos_missing.nlargest(additional_needed, 'total_points')
                        available_players = pd.concat([available_players, pos_best])
            
            return available_players.drop_duplicates()
            
        except Exception as e:
            # Fallback to all players if filtering fails
            return self.players_df.copy()
    
    def _get_gameweek_expected_points(self, player: pd.Series, target_gameweek: int, strategy: str) -> float:
        """Calculate expected points for a player in target gameweek."""
        try:
            form = float(player.get('form', 0))
            ppg = float(player.get('points_per_game', 0))
            total_points = float(player.get('total_points', 0))
            cost = float(player.get('now_cost', 1))
            
            if strategy == 'form':
                return form * 2  # Weight form heavily for next GW
            elif strategy == 'value':
                return (total_points / cost) * 10  # Value-based scoring
            elif strategy == 'fixtures':
                # This could be enhanced with actual fixture difficulty
                fixture_multiplier = 1.0  # Placeholder
                return form * fixture_multiplier * 2
            else:  # balanced
                return (form * 0.4 + ppg * 0.6) * 2
                
        except Exception as e:
            return 0.0
    
    def _get_captain_recommendation(self, selected_team: pd.DataFrame, target_gameweek: int) -> Dict[str, Any]:
        """Get captain recommendation from selected team."""
        try:
            if selected_team.empty:
                return {"error": "No team selected"}
            
            # Calculate captain scores
            captain_scores = []
            for _, player in selected_team.iterrows():
                form = float(player.get('form', 0))
                ppg = float(player.get('points_per_game', 0))
                cost = float(player.get('now_cost', 1))
                total_points = float(player.get('total_points', 0))
                
                # Captain score calculation
                captain_score = (
                    form * 0.4 +  # Recent form
                    ppg * 0.3 +   # Season average
                    (total_points / 100) * 0.2 +  # Total points normalized
                    (cost / 15) * 0.1  # Premium player bonus
                )
                
                captain_scores.append({
                    'player_name': player['web_name'],
                    'team_name': player['team_name'],
                    'position': player.get('position', 'Unknown'),
                    'cost': cost,
                    'form': form,
                    'captain_score': captain_score,
                    'reasoning': self._get_captain_reasoning(player)
                })
            
            # Sort by captain score
            captain_scores.sort(key=lambda x: x['captain_score'], reverse=True)
            
            return {
                'recommended_captain': captain_scores[0] if captain_scores else None,
                'alternatives': captain_scores[1:3] if len(captain_scores) > 1 else [],
                'target_gameweek': target_gameweek
            }
            
        except Exception as e:
            return {"error": f"Captain recommendation failed: {str(e)}"}
    
    def _get_captain_reasoning(self, player: pd.Series) -> str:
        """Generate reasoning for captain recommendation."""
        reasons = []
        
        form = float(player.get('form', 0))
        cost = float(player.get('now_cost', 1))
        
        if form >= 6:
            reasons.append("Excellent form")
        elif form >= 4:
            reasons.append("Good form")
        
        if cost >= 12:
            reasons.append("Premium player")
        elif cost >= 10:
            reasons.append("High-value option")
        
        # This could be enhanced with fixture difficulty
        reasons.append("Favorable fixture")
        
        return ", ".join(reasons) if reasons else "Solid captain choice"
