"""
Metrics components for displaying FPL statistics.
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Optional, Union

def render_player_metrics(
    player_data: Dict[str, Union[str, float, int]],
    comparison_data: Optional[Dict[str, Union[str, float, int]]] = None
):
    """
    Render player performance metrics.
    
    Args:
        player_data: Dictionary containing player statistics
        comparison_data: Optional comparison player data
    """
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        _metric_card(
            "Total Points",
            player_data.get('total_points', 0),
            comparison_data.get('total_points', None) if comparison_data else None,
            "Higher is better"
        )
        
    with col2:
        _metric_card(
            "Form",
            player_data.get('form', 0.0),
            comparison_data.get('form', None) if comparison_data else None,
            "Current form rating"
        )
        
    with col3:
        _metric_card(
            "Price",
            f"£{player_data.get('now_cost', 0.0)}m",
            f"£{comparison_data.get('now_cost', 0.0)}m" if comparison_data else None,
            "Current price"
        )
        
    with col4:
        _metric_card(
            "Selected By",
            f"{player_data.get('selected_by_percent', 0.0)}%",
            f"{comparison_data.get('selected_by_percent', 0.0)}%" if comparison_data else None,
            "Ownership percentage"
        )
    
    # Detailed stats
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        _metric_card(
            "Minutes",
            player_data.get('minutes', 0),
            comparison_data.get('minutes', None) if comparison_data else None,
            "Minutes played"
        )
        
    with col2:
        _metric_card(
            "Goals",
            player_data.get('goals_scored', 0),
            comparison_data.get('goals_scored', None) if comparison_data else None,
            "Goals scored"
        )
        
    with col3:
        _metric_card(
            "Assists",
            player_data.get('assists', 0),
            comparison_data.get('assists', None) if comparison_data else None,
            "Assists provided"
        )
        
    with col4:
        _metric_card(
            "Clean Sheets",
            player_data.get('clean_sheets', 0),
            comparison_data.get('clean_sheets', None) if comparison_data else None,
            "Clean sheets kept"
        )
    
    # Form metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        _metric_card(
            "Bonus",
            player_data.get('bonus', 0),
            comparison_data.get('bonus', None) if comparison_data else None,
            "Bonus points"
        )
        
    with col2:
        _metric_card(
            "BPS",
            player_data.get('bps', 0),
            comparison_data.get('bps', None) if comparison_data else None,
            "Bonus points system"
        )
        
    with col3:
        _metric_card(
            "Influence",
            f"{float(player_data.get('influence', 0)):.1f}",
            f"{float(comparison_data.get('influence', 0)):.1f}" if comparison_data else None,
            "Influence rating"
        )
        
    with col4:
        _metric_card(
            "ICT Index",
            f"{float(player_data.get('ict_index', 0)):.1f}",
            f"{float(comparison_data.get('ict_index', 0)):.1f}" if comparison_data else None,
            "ICT index score"
        )

def render_team_metrics(team_data: Dict[str, Union[float, int, str]]):
    """
    Render team performance metrics.
    
    Args:
        team_data: Dictionary containing team statistics
    """
    col1, col2, col3 = st.columns(3)
    
    with col1:
        _metric_card(
            "Team Value",
            f"£{team_data.get('team_value', 0.0)}m",
            None,
            "Total team value"
        )
        
    with col2:
        _metric_card(
            "Points",
            team_data.get('total_points', 0),
            None,
            "Total points"
        )
        
    with col3:
        _metric_card(
            "Rank",
            f"{team_data.get('overall_rank', 0):,}",
            None,
            "Overall rank"
        )
    
    # Team stats
    col1, col2, col3 = st.columns(3)
    
    with col1:
        _metric_card(
            "Transfer Value",
            f"£{team_data.get('transfer_value', 0.0)}m",
            None,
            "Value gained from transfers"
        )
        
    with col2:
        _metric_card(
            "Bank",
            f"£{team_data.get('bank', 0.0)}m",
            None,
            "Money in the bank"
        )
        
    with col3:
        _metric_card(
            "Transfers",
            team_data.get('transfers', 0),
            None,
            "Transfers made"
        )

def render_optimization_metrics(optimization_results: Dict[str, Union[float, str, List]]):
    """
    Render optimization suggestion metrics.
    
    Args:
        optimization_results: Dictionary containing optimization results
    """
    col1, col2, col3 = st.columns(3)
    
    with col1:
        _metric_card(
            "Expected Points",
            f"{optimization_results.get('expected_points', 0.0):.1f}",
            None,
            "Projected points"
        )
        
    with col2:
        _metric_card(
            "Team Value",
            f"£{optimization_results.get('team_value', 0.0)}m",
            None,
            "Total value"
        )
        
    with col3:
        _metric_card(
            "Formation",
            optimization_results.get('formation', '4-4-2'),
            None,
            "Suggested formation"
        )

def _metric_card(
    title: str,
    value: Union[str, float, int],
    comparison_value: Optional[Union[str, float, int]] = None,
    help_text: Optional[str] = None
):
    """
    Render a metric card with optional comparison.
    
    Args:
        title: Metric title
        value: Current value
        comparison_value: Optional comparison value
        help_text: Optional help text
    """
    st.metric(
        label=title,
        value=value,
        delta=_calculate_delta(value, comparison_value) if comparison_value else None,
        help=help_text
    )

def _calculate_delta(
    current: Union[str, float, int],
    previous: Union[str, float, int]
) -> Optional[Union[float, str]]:
    """Calculate delta between current and previous values."""
    try:
        # Handle percentage values
        if isinstance(current, str) and '%' in current:
            current_val = float(current.strip('%'))
            previous_val = float(previous.strip('%'))
            return f"{current_val - previous_val:+.1f}%"
        
        # Handle monetary values
        elif isinstance(current, str) and '£' in current:
            current_val = float(current.strip('£m'))
            previous_val = float(previous.strip('£m'))
            return f"£{current_val - previous_val:+.1f}m"
        
        # Handle numeric values
        else:
            current_val = float(current)
            previous_val = float(previous)
            return current_val - previous_val
            
    except (ValueError, TypeError):
        return None
