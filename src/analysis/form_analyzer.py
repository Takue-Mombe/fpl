"""
Form analysis module for analyzing player and team form trends.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Union
from datetime import datetime, timedelta
from scipy import stats

class FormAnalyzer:
    """Analyzes form trends and patterns for players and teams."""
    
    def __init__(self, history_data: List[Dict], recent_gameweeks: int = 6):
        """
        Initialize the form analyzer.
        
        Args:
            history_data: List of historical performance data
            recent_gameweeks: Number of recent gameweeks to consider for form
        """
        self.history_df = pd.DataFrame(history_data)
        self.recent_gameweeks = recent_gameweeks
        self._preprocess_data()
    
    def _preprocess_data(self):
        """Preprocess historical data."""
        if not self.history_df.empty:
            # Convert date columns
            date_cols = ['kickoff_time']
            for col in date_cols:
                if col in self.history_df.columns:
                    self.history_df[col] = pd.to_datetime(self.history_df[col])
            
            # Sort by date
            self.history_df.sort_values('kickoff_time', inplace=True)
    
    def calculate_form_metrics(self) -> Dict[str, float]:
        """
        Calculate comprehensive form metrics.
        
        Returns:
            Dictionary containing form metrics
        """
        if self.history_df.empty:
            return {}
        
        # Ensure numeric conversion for all relevant columns
        numeric_cols = [
            'total_points', 'minutes', 'goals_scored', 'assists', 'clean_sheets',
            'bonus', 'bps', 'influence', 'creativity', 'threat', 'ict_index'
        ]
        
        for col in numeric_cols:
            if col in self.history_df.columns:
                self.history_df[col] = pd.to_numeric(self.history_df[col], errors='coerce')
        
        recent_matches = self.history_df.tail(self.recent_gameweeks)
        
        metrics = {
            'points_mean': recent_matches['total_points'].mean(),
            'points_std': recent_matches['total_points'].std(),
            'minutes_mean': recent_matches['minutes'].mean(),
            'goals_per_game': recent_matches['goals_scored'].mean(),
            'assists_per_game': recent_matches['assists'].mean(),
            'clean_sheets_ratio': recent_matches['clean_sheets'].mean(),
            'bonus_points_mean': recent_matches['bonus'].mean(),
            'bps_mean': recent_matches['bps'].mean(),
            'influence_mean': float(recent_matches['influence'].mean()),
            'creativity_mean': float(recent_matches['creativity'].mean()),
            'threat_mean': float(recent_matches['threat'].mean()),
            'ict_index_mean': float(recent_matches['ict_index'].mean()),
            
            # Consistency metrics
            'minutes_consistency': self._calculate_consistency(recent_matches['minutes']),
            'points_consistency': self._calculate_consistency(recent_matches['total_points']),
            'involvement_consistency': self._calculate_consistency(
                recent_matches['goals_scored'] + recent_matches['assists']
            ),
            
            # Historical averages (full season vs recent form)
            'season_avg_points': self.history_df['total_points'].mean(),
            'season_avg_minutes': self.history_df['minutes'].mean(),
            'season_games_played': len(self.history_df[self.history_df['minutes'] > 0]),
            'recent_vs_season_points': recent_matches['total_points'].mean() - self.history_df['total_points'].mean(),
            'recent_vs_season_minutes': recent_matches['minutes'].mean() - self.history_df['minutes'].mean(),
            'form_trend': self._calculate_form_trend(recent_matches),
            'last_5_total_points': recent_matches['total_points'].sum(),
            'last_5_avg_points': recent_matches['total_points'].mean()
        }
        
        # Add trend indicators
        metrics.update(self._calculate_trend_indicators(recent_matches))
        
        return metrics
    
    def _calculate_consistency(self, series: pd.Series) -> float:
        """
        Calculate consistency score (0-1) based on coefficient of variation.
        
        Args:
            series: Series of values to analyze
            
        Returns:
            Consistency score between 0 and 1
        """
        if len(series) < 2:
            return 0.0
            
        mean = series.mean()
        std = series.std()
        
        if mean == 0:
            return 0.0
            
        cv = std / mean  # Coefficient of variation
        consistency = 1 / (1 + cv)  # Transform to 0-1 scale
        
        return float(consistency)
    
    def _calculate_form_trend(self, recent_matches: pd.DataFrame) -> str:
        """Calculate whether player's form is improving, declining, or stable."""
        if len(recent_matches) < 3:
            return "insufficient_data"
        
        points = recent_matches['total_points'].values
        first_half = points[:len(points)//2].mean()
        second_half = points[len(points)//2:].mean()
        
        if second_half > first_half * 1.2:
            return "improving"
        elif second_half < first_half * 0.8:
            return "declining"
        else:
            return "stable"
    
    def _calculate_trend_indicators(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Calculate trend indicators for various metrics.
        
        Args:
            df: DataFrame containing recent matches
            
        Returns:
            Dictionary with trend indicators
        """
        trends = {}
        metrics_to_analyze = [
            'total_points', 'minutes', 'influence',
            'creativity', 'threat', 'ict_index'
        ]
        
        for metric in metrics_to_analyze:
            if metric in df.columns:
                trends[f'{metric}_trend'] = self._get_trend_direction(df[metric])
        
        return trends
    
    def _get_trend_direction(self, series: pd.Series) -> str:
        """
        Determine trend direction using linear regression.
        
        Args:
            series: Series of values to analyze
            
        Returns:
            Trend direction ('rising', 'falling', or 'stable')
        """
        if len(series) < 3:
            return 'stable'
            
        x = np.arange(len(series))
        y = series.values
        
        slope, _, r_value, _, _ = stats.linregress(x, y)
        r_squared = r_value ** 2
        
        # Only consider strong trends (R² > 0.5)
        if r_squared < 0.5:
            return 'stable'
            
        if slope > 0:
            return 'rising'
        elif slope < 0:
            return 'falling'
        return 'stable'
    
    def get_form_score(self) -> float:
        """
        Calculate overall form score (0-100).
        
        Returns:
            Form score between 0 and 100
        """
        if self.history_df.empty:
            return 0.0
            
        metrics = self.calculate_form_metrics()
        
        # Weights for different components
        weights = {
            'points_mean': 0.3,
            'points_consistency': 0.2,
            'minutes_consistency': 0.15,
            'involvement_consistency': 0.15,
            'bonus_points_mean': 0.1,
            'ict_index_mean': 0.1
        }
        
        # Normalize and weight each component
        score = 0.0
        for metric, weight in weights.items():
            if metric in metrics:
                normalized_value = self._normalize_metric(metric, metrics[metric])
                score += normalized_value * weight
        
        return min(100.0, max(0.0, score * 100))
    
    def _normalize_metric(self, metric: str, value: float) -> float:
        """
        Normalize metric value to 0-1 scale.
        
        Args:
            metric: Name of the metric
            value: Value to normalize
            
        Returns:
            Normalized value between 0 and 1
        """
        # Metric-specific normalization ranges
        ranges = {
            'points_mean': (0, 10),
            'points_consistency': (0, 1),
            'minutes_consistency': (0, 1),
            'involvement_consistency': (0, 1),
            'bonus_points_mean': (0, 3),
            'ict_index_mean': (0, 100)
        }
        
        if metric not in ranges:
            return 0.0
            
        min_val, max_val = ranges[metric]
        normalized = (value - min_val) / (max_val - min_val)
        
        return min(1.0, max(0.0, normalized))
    
    def get_form_summary(self) -> Dict[str, Union[float, str, List[float]]]:
        """
        Get comprehensive form summary.
        
        Returns:
            Dictionary containing form summary
        """
        metrics = self.calculate_form_metrics()
        form_score = self.get_form_score()
        
        recent_points = (
            self.history_df['total_points']
            .tail(self.recent_gameweeks)
            .tolist()
        )
        
        summary = {
            'form_score': form_score,
            'recent_points': recent_points,
            'average_points': metrics.get('points_mean', 0.0),
            'points_trend': metrics.get('total_points_trend', 'stable'),
            'consistency_score': metrics.get('points_consistency', 0.0),
            'minutes_security': metrics.get('minutes_consistency', 0.0),
            'attacking_threat': metrics.get('threat_mean', 0.0),
            'creativity_level': metrics.get('creativity_mean', 0.0),
            'bonus_magnet': metrics.get('bonus_points_mean', 0.0) > 1.5,
            'form_recommendation': self._get_form_recommendation(form_score)
        }
        
        return summary
    
    def _get_form_recommendation(self, form_score: float) -> str:
        """
        Get recommendation based on form score.
        
        Args:
            form_score: Overall form score
            
        Returns:
            Recommendation string
        """
        if form_score >= 80:
            return "Must-have player in exceptional form"
        elif form_score >= 70:
            return "Strong performer, consider buying"
        elif form_score >= 60:
            return "Good form, hold if owned"
        elif form_score >= 50:
            return "Average form, monitor situation"
        elif form_score >= 40:
            return "Below average form, consider selling"
        else:
            return "Poor form, look for alternatives"
