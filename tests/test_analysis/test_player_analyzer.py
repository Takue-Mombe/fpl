"""
Tests for player analyzer module.
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime

from src.analysis.player_analyzer import PlayerAnalyzer

@pytest.fixture
def player_analyzer(sample_players_df, sample_fixtures_df):
    """Create PlayerAnalyzer instance with sample data."""
    return PlayerAnalyzer(sample_players_df, sample_fixtures_df)

def test_initialization(player_analyzer, sample_players_df):
    """Test analyzer initialization."""
    assert isinstance(player_analyzer.players_df, pd.DataFrame)
    assert len(player_analyzer.players_df) == len(sample_players_df)
    assert "points_per_million" in player_analyzer.players_df.columns

def test_calculate_value_metrics(player_analyzer):
    """Test value metrics calculation."""
    df = player_analyzer.players_df
    
    assert "points_per_million" in df.columns
    assert "form_per_million" in df.columns
    assert "minutes_per_point" in df.columns
    
    # Check calculations
    expected_ppm = df["total_points"] / (df["now_cost"] / 10)
    pd.testing.assert_series_equal(
        df["points_per_million"],
        expected_ppm,
        check_names=False
    )

def test_get_player_rankings(player_analyzer):
    """Test player rankings functionality."""
    rankings = player_analyzer.get_player_rankings(metric="total_points")
    
    assert isinstance(rankings, pd.DataFrame)
    assert len(rankings) == len(player_analyzer.players_df)
    assert rankings.iloc[0]["total_points"] >= rankings.iloc[-1]["total_points"]

@pytest.mark.parametrize("metric", [
    "total_points",
    "form",
    "points_per_million",
    "form_per_million",
    "points_per_game"
])
def test_rankings_with_different_metrics(player_analyzer, metric):
    """Test rankings with different metrics."""
    rankings = player_analyzer.get_player_rankings(metric=metric)
    
    assert isinstance(rankings, pd.DataFrame)
    assert metric in rankings.columns

def test_analyze_player_form(player_analyzer, sample_player_history):
    """Test player form analysis."""
    analysis = player_analyzer.analyze_player_form(
        player_id=1,
        history=sample_player_history["history"]
    )
    
    assert isinstance(analysis, dict)
    assert "recent_points_mean" in analysis
    assert "minutes_played_avg" in analysis
    assert "goals" in analysis
    assert "assists" in analysis

def test_get_differential_picks(player_analyzer):
    """Test differential picks functionality."""
    differentials = player_analyzer.get_differential_picks(max_ownership=10.0)
    
    assert isinstance(differentials, pd.DataFrame)
    assert all(diff <= 10.0 for diff in differentials["selected_by_percent"])

def test_get_player_comparison(player_analyzer):
    """Test player comparison functionality."""
    player_ids = [1, 2]  # From sample data
    comparison = player_analyzer.get_player_comparison(player_ids)
    
    assert isinstance(comparison, pd.DataFrame)
    assert len(comparison) == len(player_ids)
    assert all(col in comparison.columns for col in [
        "total_points",
        "form",
        "points_per_game"
    ])

def test_get_fixture_difficulty_score(player_analyzer):
    """Test fixture difficulty calculation."""
    score = player_analyzer.get_fixture_difficulty_score(player_id=1)
    
    assert isinstance(score, float)
    assert 0 <= score <= 5  # FPL difficulty range

def test_get_rotation_pairs(player_analyzer):
    """Test rotation pairs functionality."""
    pairs = player_analyzer.get_rotation_pairs(
        position="GKP",
        max_cost=9.0
    )
    
    assert isinstance(pairs, pd.DataFrame)
    assert all(col in pairs.columns for col in [
        "player1",
        "player2",
        "combined_cost",
        "combined_form"
    ])

def test_error_handling(player_analyzer):
    """Test error handling in analysis functions."""
    # Test with invalid player ID
    analysis = player_analyzer.analyze_player_form(
        player_id=999,
        history=[]
    )
    assert analysis == {}
    
    # Test with invalid metric
    with pytest.raises(ValueError):
        player_analyzer.get_player_rankings(metric="invalid_metric")

def test_data_preprocessing(sample_players_df, sample_fixtures_df):
    """Test data preprocessing."""
    analyzer = PlayerAnalyzer(sample_players_df, sample_fixtures_df)
    
    # Check numeric conversion
    numeric_cols = [
        "minutes",
        "goals_scored",
        "assists",
        "clean_sheets",
        "form",
        "points_per_game"
    ]
    
    for col in numeric_cols:
        assert pd.api.types.is_numeric_dtype(analyzer.players_df[col])

def test_empty_data_handling():
    """Test handling of empty data."""
    empty_df = pd.DataFrame()
    analyzer = PlayerAnalyzer(empty_df)
    
    assert analyzer.get_player_rankings().empty
    assert analyzer.get_differential_picks().empty
    assert analyzer.get_rotation_pairs("GKP", 10.0).empty
