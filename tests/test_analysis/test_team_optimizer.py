"""
Tests for team optimizer module.
"""
import pytest
import pandas as pd
import numpy as np
from pulp import *

from src.analysis.team_optimizer import TeamOptimizer

@pytest.fixture
def team_optimizer(sample_players_df):
    """Create TeamOptimizer instance with sample data."""
    return TeamOptimizer(
        players_df=sample_players_df,
        budget=100.0
    )

def test_initialization(team_optimizer, sample_players_df):
    """Test optimizer initialization."""
    assert isinstance(team_optimizer.players_df, pd.DataFrame)
    assert len(team_optimizer.players_df) == len(sample_players_df)
    assert team_optimizer.budget == 100.0
    assert team_optimizer.existing_team == []

def test_optimize_team_basic(team_optimizer):
    """Test basic team optimization."""
    result = team_optimizer.optimize_team()
    
    assert isinstance(result, dict)
    assert "team" in result
    assert "total_cost" in result
    assert "expected_points" in result
    assert "formation" in result
    
    # Check team constraints
    team_df = result["team"]
    assert len(team_df) == 15  # Full team
    assert result["total_cost"] <= team_optimizer.budget

@pytest.mark.parametrize("strategy", [
    "balanced",
    "form",
    "value",
    "fixtures"
])
def test_different_strategies(team_optimizer, strategy):
    """Test different optimization strategies."""
    result = team_optimizer.optimize_team(strategy=strategy)
    
    assert result["strategy"] == strategy
    assert isinstance(result["team"], pd.DataFrame)
    assert len(result["team"]) == 15

def test_formation_constraint(team_optimizer):
    """Test formation constraints."""
    formation = "4-4-2"
    result = team_optimizer.optimize_team(formation=formation)
    
    team_df = result["team"]
    formation_counts = team_df["element_type"].value_counts()
    
    assert formation_counts[2] == 4  # DEF
    assert formation_counts[3] == 4  # MID
    assert formation_counts[4] == 2  # FWD

def test_budget_constraint(team_optimizer):
    """Test budget constraints."""
    budget = 80.0
    optimizer = TeamOptimizer(
        team_optimizer.players_df,
        budget=budget
    )
    
    result = optimizer.optimize_team()
    
    assert result["total_cost"] <= budget

def test_team_constraint(team_optimizer):
    """Test team player limit constraint."""
    result = team_optimizer.optimize_team()
    team_df = result["team"]
    
    # Check max 3 players per team
    team_counts = team_df["team"].value_counts()
    assert all(count <= 3 for count in team_counts)

def test_existing_team_constraint(sample_players_df):
    """Test optimization with existing team."""
    existing_team = [1, 2]  # From sample data
    optimizer = TeamOptimizer(
        sample_players_df,
        existing_team=existing_team
    )
    
    result = optimizer.optimize_team()
    
    # Check existing players are included
    selected_ids = result["team"]["id"].tolist()
    assert all(player_id in selected_ids for player_id in existing_team)

def test_chip_constraints(team_optimizer):
    """Test optimization with chips active."""
    chips = {
        "wildcard": True,
        "free_hit": False
    }
    
    result = team_optimizer.optimize_team(chips_active=chips)
    
    assert isinstance(result["team"], pd.DataFrame)
    assert len(result["team"]) == 15

def test_get_transfer_suggestions(team_optimizer):
    """Test transfer suggestions."""
    suggestions = team_optimizer.get_transfer_suggestions(
        num_transfers=2,
        strategy="balanced"
    )
    
    assert isinstance(suggestions, list)
    if suggestions:  # If there are valid suggestions
        assert all(isinstance(s, dict) for s in suggestions)
        assert all("out" in s and "in" in s for s in suggestions)

def test_expected_points_calculation(team_optimizer):
    """Test expected points calculation."""
    result = team_optimizer.optimize_team()
    team_df = result["team"]
    
    assert "expected_points" in team_df.columns
    assert all(team_df["expected_points"] >= 0)

def test_optimization_with_invalid_data():
    """Test optimization with invalid data."""
    empty_df = pd.DataFrame()
    optimizer = TeamOptimizer(empty_df)
    
    result = optimizer.optimize_team()
    assert isinstance(result, dict)
    assert result.get("team", pd.DataFrame()).empty

def test_transfer_suggestions_with_invalid_data(team_optimizer):
    """Test transfer suggestions with invalid data."""
    suggestions = team_optimizer.get_transfer_suggestions(
        num_transfers=999,  # Invalid number
        strategy="invalid_strategy"
    )
    
    assert isinstance(suggestions, list)
    assert len(suggestions) == 0

@pytest.mark.parametrize("formation,expected_counts", [
    ("4-4-2", {"DEF": 4, "MID": 4, "FWD": 2}),
    ("3-5-2", {"DEF": 3, "MID": 5, "FWD": 2}),
    ("3-4-3", {"DEF": 3, "MID": 4, "FWD": 3})
])
def test_multiple_formations(team_optimizer, formation, expected_counts):
    """Test optimization with different formations."""
    result = team_optimizer.optimize_team(formation=formation)
    team_df = result["team"]
    
    position_counts = team_df["element_type"].value_counts()
    for pos, count in expected_counts.items():
        pos_id = {"DEF": 2, "MID": 3, "FWD": 4}[pos]
        assert position_counts[pos_id] == count
