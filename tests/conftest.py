"""
Test configuration and fixtures for FPL Manager Assistant.
"""
import pytest
import pandas as pd
import json
from pathlib import Path

@pytest.fixture
def sample_players_data():
    """Sample player data for testing."""
    return {
        "elements": [
            {
                "id": 1,
                "web_name": "Haaland",
                "team": 1,
                "element_type": 4,
                "now_cost": 140,
                "total_points": 200,
                "form": "8.5",
                "points_per_game": "8.2",
                "selected_by_percent": "60.5",
                "minutes": 1800,
                "goals_scored": 20,
                "assists": 5,
                "clean_sheets": 0,
                "bonus": 25,
                "bps": 500,
                "influence": "1200.0",
                "creativity": "800.0",
                "threat": "1500.0",
                "ict_index": "350.0"
            },
            {
                "id": 2,
                "web_name": "Salah",
                "team": 2,
                "element_type": 3,
                "now_cost": 130,
                "total_points": 180,
                "form": "7.8",
                "points_per_game": "7.5",
                "selected_by_percent": "55.0",
                "minutes": 1750,
                "goals_scored": 15,
                "assists": 10,
                "clean_sheets": 5,
                "bonus": 20,
                "bps": 450,
                "influence": "1100.0",
                "creativity": "1000.0",
                "threat": "1200.0",
                "ict_index": "330.0"
            }
        ],
        "teams": [
            {
                "id": 1,
                "name": "Manchester City",
                "short_name": "MCI",
                "strength": 5,
                "strength_overall_home": 1300,
                "strength_overall_away": 1250,
                "strength_attack_home": 1350,
                "strength_attack_away": 1300,
                "strength_defence_home": 1300,
                "strength_defence_away": 1250
            },
            {
                "id": 2,
                "name": "Liverpool",
                "short_name": "LIV",
                "strength": 4,
                "strength_overall_home": 1250,
                "strength_overall_away": 1200,
                "strength_attack_home": 1300,
                "strength_attack_away": 1250,
                "strength_defence_home": 1250,
                "strength_defence_away": 1200
            }
        ]
    }

@pytest.fixture
def sample_fixtures_data():
    """Sample fixture data for testing."""
    return [
        {
            "id": 1,
            "event": 1,
            "team_h": 1,
            "team_a": 2,
            "team_h_difficulty": 4,
            "team_a_difficulty": 4,
            "kickoff_time": "2024-01-01T15:00:00Z"
        },
        {
            "id": 2,
            "event": 2,
            "team_h": 2,
            "team_a": 1,
            "team_h_difficulty": 4,
            "team_a_difficulty": 4,
            "kickoff_time": "2024-01-08T15:00:00Z"
        }
    ]

@pytest.fixture
def sample_player_history():
    """Sample player history data for testing."""
    return {
        "history": [
            {
                "element": 1,
                "fixture": 1,
                "opponent_team": 2,
                "total_points": 12,
                "was_home": True,
                "kickoff_time": "2024-01-01T15:00:00Z",
                "minutes": 90,
                "goals_scored": 2,
                "assists": 0,
                "clean_sheets": 0,
                "goals_conceded": 1,
                "bonus": 3,
                "bps": 45,
                "influence": "65.0",
                "creativity": "25.0",
                "threat": "85.0",
                "ict_index": "17.5",
                "value": 140,
                "selected": 5000000
            }
        ]
    }

@pytest.fixture
def sample_players_df(sample_players_data):
    """Create sample players DataFrame."""
    return pd.DataFrame(sample_players_data["elements"])

@pytest.fixture
def sample_teams_df(sample_players_data):
    """Create sample teams DataFrame."""
    return pd.DataFrame(sample_players_data["teams"])

@pytest.fixture
def sample_fixtures_df(sample_fixtures_data):
    """Create sample fixtures DataFrame."""
    return pd.DataFrame(sample_fixtures_data)

@pytest.fixture
def mock_api_response(sample_players_data, sample_fixtures_data, sample_player_history):
    """Mock API response data."""
    return {
        "bootstrap_static": sample_players_data,
        "fixtures": sample_fixtures_data,
        "player_history": sample_player_history
    }

@pytest.fixture
def test_data_dir(tmp_path):
    """Create temporary directory for test data."""
    data_dir = tmp_path / "test_data"
    data_dir.mkdir()
    return data_dir
