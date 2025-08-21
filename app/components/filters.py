"""
Filter components for FPL data filtering.
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Optional, Tuple

def render_player_filters(
    container: Optional[st.container] = None
) -> Dict[str, any]:
    """
    Render player filter controls.
    
    Args:
        container: Optional Streamlit container
    
    Returns:
        Dictionary containing filter values
    """
    col1, col2 = st.columns(2)
    
    with col1:
        sort_by = st.selectbox(
            "Sort By",
            [
                "Total Points",
                "Form",
                "Price",
                "Selected By",
                "Points Per Game",
                "Value (Points/Price)",
                "ICT Index"
            ]
        )
        
        sort_order = st.radio(
            "Order",
            ["Descending", "Ascending"],
            horizontal=True
        )
    
    with col2:
        display_count = st.slider(
            "Display Count",
            min_value=10,
            max_value=50,
            value=20,
            step=10
        )
        
        min_minutes = st.number_input(
            "Minimum Minutes",
            min_value=0,
            max_value=3420,  # 38 games * 90 minutes
            value=0,
            step=90
        )
    
    return {
        "sort": {
            "column": _get_sort_column(sort_by),
            "ascending": sort_order == "Ascending"
        },
        "display_count": display_count,
        "min_minutes": min_minutes
    }

def render_team_filters() -> Dict[str, any]:
    """
    Render team filter controls.
    
    Returns:
        Dictionary containing filter values
    """
    col1, col2 = st.columns(2)
    
    with col1:
        formation = st.selectbox(
            "Formation",
            [
                "All",
                "4-4-2",
                "4-3-3",
                "3-5-2",
                "3-4-3",
                "5-4-1",
                "5-3-2"
            ]
        )
        
        max_price = st.slider(
            "Maximum Team Value",
            min_value=80.0,
            max_value=120.0,
            value=100.0,
            step=0.5
        )
    
    with col2:
        strategy = st.selectbox(
            "Optimization Strategy",
            [
                "Balanced",
                "Form Based",
                "Fixture Based",
                "Value Based"
            ]
        )
        
        include_differentials = st.checkbox(
            "Include Differentials",
            help="Include players with low ownership"
        )
    
    return {
        "formation": formation if formation != "All" else None,
        "max_price": max_price,
        "strategy": strategy.lower().replace(" ", "_"),
        "include_differentials": include_differentials
    }

def render_fixture_filters() -> Dict[str, any]:
    """
    Render fixture filter controls.
    
    Returns:
        Dictionary containing filter values
    """
    col1, col2 = st.columns(2)
    
    with col1:
        gameweeks = st.slider(
            "Number of Gameweeks",
            min_value=1,
            max_value=10,
            value=5,
            step=1
        )
        
        difficulty_range = st.slider(
            "Difficulty Range",
            min_value=1,
            max_value=5,
            value=(1, 5)
        )
    
    with col2:
        home_only = st.checkbox(
            "Home Games Only",
            help="Show only home fixtures"
        )
        
        include_blanks = st.checkbox(
            "Include Blank Gameweeks",
            help="Show teams with no fixtures"
        )
    
    return {
        "gameweeks": gameweeks,
        "difficulty": {
            "min": difficulty_range[0],
            "max": difficulty_range[1]
        },
        "home_only": home_only,
        "include_blanks": include_blanks
    }

def render_transfer_filters() -> Dict[str, any]:
    """
    Render transfer filter controls.
    
    Returns:
        Dictionary containing filter values
    """
    col1, col2 = st.columns(2)
    
    with col1:
        transfer_count = st.number_input(
            "Number of Transfers",
            min_value=1,
            max_value=15,
            value=1
        )
        
        price_range = st.slider(
            "Price Difference",
            min_value=-2.0,
            max_value=2.0,
            value=(-0.5, 0.5),
            step=0.1,
            help="Maximum price difference for transfers"
        )
    
    with col2:
        transfer_strategy = st.selectbox(
            "Transfer Strategy",
            [
                "Form Based",
                "Fixture Based",
                "Value Based",
                "Balanced"
            ]
        )
        
        consider_hits = st.checkbox(
            "Consider Point Hits",
            help="Allow transfers with point penalties"
        )
    
    return {
        "count": transfer_count,
        "price_range": price_range,
        "strategy": transfer_strategy.lower().replace(" ", "_"),
        "consider_hits": consider_hits
    }

def apply_filters(
    df: pd.DataFrame,
    filters: Dict[str, any]
) -> pd.DataFrame:
    """
    Apply filters to DataFrame.
    
    Args:
        df: DataFrame to filter
        filters: Dictionary of filter values
        
    Returns:
        Filtered DataFrame
    """
    filtered_df = df.copy()
    
    # Apply sort
    if "sort" in filters:
        filtered_df = filtered_df.sort_values(
            by=filters["sort"]["column"],
            ascending=filters["sort"]["ascending"]
        )
    
    # Apply display count
    if "display_count" in filters:
        filtered_df = filtered_df.head(filters["display_count"])
    
    # Apply minimum minutes
    if "min_minutes" in filters:
        filtered_df = filtered_df[
            filtered_df["minutes"] >= filters["min_minutes"]
        ]
    
    return filtered_df

def _get_sort_column(sort_by: str) -> str:
    """Map display name to column name."""
    mapping = {
        "Total Points": "total_points",
        "Form": "form",
        "Price": "now_cost",
        "Selected By": "selected_by_percent",
        "Points Per Game": "points_per_game",
        "Value (Points/Price)": "value",
        "ICT Index": "ict_index"
    }
    return mapping.get(sort_by, "total_points")
