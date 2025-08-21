"""
Tests for FPL API client.
"""
import pytest
import pandas as pd
from unittest.mock import Mock, patch
from datetime import datetime

from src.data.api_client import FPLClient

@pytest.fixture
def mock_session():
    """Create mock session."""
    session = Mock()
    session.get.return_value.status_code = 200
    return session

@pytest.fixture
def api_client(mock_session):
    """Create API client with mock session."""
    client = FPLClient()
    client.session = mock_session
    return client

def test_get_bootstrap_static(api_client, mock_api_response, mock_session):
    """Test fetching bootstrap static data."""
    mock_session.get.return_value.json.return_value = mock_api_response["bootstrap_static"]
    
    result = api_client.get_bootstrap_static()
    
    assert result == mock_api_response["bootstrap_static"]
    mock_session.get.assert_called_once()

def test_get_fixtures(api_client, mock_api_response, mock_session):
    """Test fetching fixtures data."""
    mock_session.get.return_value.json.return_value = mock_api_response["fixtures"]
    
    result = api_client.get_fixtures()
    
    assert result == mock_api_response["fixtures"]
    mock_session.get.assert_called_once()

def test_get_player_summary(api_client, mock_api_response, mock_session):
    """Test fetching player summary."""
    mock_session.get.return_value.json.return_value = mock_api_response["player_history"]
    
    result = api_client.get_player_summary(1)
    
    assert result == mock_api_response["player_history"]
    mock_session.get.assert_called_once()

def test_get_players_df(api_client, mock_api_response, mock_session):
    """Test getting players DataFrame."""
    mock_session.get.return_value.json.return_value = mock_api_response["bootstrap_static"]
    
    result = api_client.get_players_df()
    
    assert isinstance(result, pd.DataFrame)
    assert not result.empty
    assert "team_name" in result.columns
    assert "value" in result.columns

def test_get_fixture_difficulty(api_client, mock_api_response, mock_session):
    """Test getting fixture difficulty."""
    mock_session.get.return_value.json.return_value = mock_api_response["fixtures"]
    
    result = api_client.get_fixture_difficulty(team_id=1)
    
    assert isinstance(result, pd.DataFrame)
    assert not result.empty
    assert "team_h_name" in result.columns
    assert "team_a_name" in result.columns

def test_get_player_form_analysis(api_client, mock_api_response, mock_session):
    """Test getting player form analysis."""
    mock_session.get.return_value.json.return_value = mock_api_response["player_history"]
    
    result = api_client.get_player_form_analysis(1)
    
    assert isinstance(result, dict)
    assert "recent_points_mean" in result
    assert "goals" in result
    assert "assists" in result

def test_api_error_handling(api_client, mock_session):
    """Test API error handling."""
    mock_session.get.return_value.status_code = 404
    
    result = api_client.get_bootstrap_static()
    
    assert result == {}

def test_rate_limiting(api_client, mock_session):
    """Test rate limiting functionality."""
    mock_session.get.return_value.json.return_value = {"test": "data"}
    
    # Make multiple calls
    for _ in range(3):
        api_client.get_bootstrap_static()
    
    assert mock_session.get.call_count == 3

@pytest.mark.parametrize("status_code,expected", [
    (200, True),
    (404, False),
    (500, False)
])
def test_different_status_codes(api_client, mock_session, status_code, expected):
    """Test handling of different status codes."""
    mock_session.get.return_value.status_code = status_code
    mock_session.get.return_value.json.return_value = {"test": "data"}
    
    result = api_client.get_bootstrap_static()
    
    assert bool(result) == expected

def test_cache_functionality(api_client, mock_session, mock_api_response):
    """Test caching functionality."""
    mock_session.get.return_value.json.return_value = mock_api_response["bootstrap_static"]
    
    # First call
    first_result = api_client.get_bootstrap_static()
    # Second call (should use cache)
    second_result = api_client.get_bootstrap_static()
    
    assert first_result == second_result
    assert mock_session.get.call_count == 1  # Only called once due to caching
