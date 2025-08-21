"""
Chart components for FPL data visualization.
"""
import plotly.express as px
import plotly.graph_objects as go
import plotly.figure_factory as ff
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union

class FPLCharts:
    """Chart generation for FPL data visualization."""
    
    def __init__(self, theme: str = "simple_white"):
        """
        Initialize chart generator.
        
        Args:
            theme: Plotly theme to use
        """
        self.theme = theme
    
    def player_form_trend(
        self,
        history_data: List[Dict],
        title: str = "Player Form Trend"
    ) -> go.Figure:
        """
        Create player form trend chart.
        
        Args:
            history_data: List of player history data
            title: Chart title
            
        Returns:
            Plotly figure object
        """
        df = pd.DataFrame(history_data)
        
        fig = go.Figure()
        
        # Add points line
        fig.add_trace(go.Scatter(
            x=df['round'],
            y=df['total_points'],
            mode='lines+markers',
            name='Points',
            line=dict(color='#1f77b4', width=2),
            marker=dict(size=8)
        ))
        
        # Add moving average
        ma = df['total_points'].rolling(window=3).mean()
        fig.add_trace(go.Scatter(
            x=df['round'],
            y=ma,
            mode='lines',
            name='3-GW Average',
            line=dict(color='#ff7f0e', width=2, dash='dash')
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Gameweek",
            yaxis_title="Points",
            template=self.theme,
            hovermode='x unified'
        )
        
        return fig
    
    def price_vs_points_scatter(
        self,
        players_df: pd.DataFrame,
        position: Optional[str] = None,
        min_minutes: int = 0
    ) -> go.Figure:
        """
        Create price vs points scatter plot.
        
        Args:
            players_df: DataFrame with player data
            position: Optional position filter
            min_minutes: Minimum minutes played filter
            
        Returns:
            Plotly figure object
        """
        df = players_df[players_df['minutes'] >= min_minutes].copy()
        if position:
            df = df[df['position'] == position]
        
        fig = px.scatter(
            df,
            x='now_cost',
            y='total_points',
            color='team_name',
            size='selected_by_percent',
            hover_name='web_name',
            hover_data=['form', 'points_per_game'],
            labels={
                'now_cost': 'Price',
                'total_points': 'Total Points',
                'team_name': 'Team'
            }
        )
        
        fig.update_layout(
            title="Price vs Points Analysis",
            template=self.theme
        )
        
        return fig
    
    def fixture_difficulty_heatmap(
        self,
        fixture_matrix: pd.DataFrame
    ) -> go.Figure:
        """
        Create fixture difficulty heatmap.
        
        Args:
            fixture_matrix: DataFrame with fixture difficulties
            
        Returns:
            Plotly figure object
        """
        # Extract gameweek columns
        gw_cols = [col for col in fixture_matrix.columns if col.startswith('GW')]
        
        # Create heatmap data
        difficulties = fixture_matrix[gw_cols].applymap(
            lambda x: float(str(x).split('[')[-1].split(']')[0])
            if isinstance(x, str) and '[' in x
            else 0
        )
        
        fig = go.Figure(data=go.Heatmap(
            z=difficulties.values,
            x=gw_cols,
            y=fixture_matrix['team_name'],
            colorscale='RdYlGn_r',
            hoverongaps=False
        ))
        
        fig.update_layout(
            title="Fixture Difficulty Heatmap",
            xaxis_title="Gameweek",
            yaxis_title="Team",
            template=self.theme
        )
        
        return fig
    
    def team_radar_chart(
        self,
        team_stats: Dict[str, float],
        comparison_stats: Optional[Dict[str, float]] = None
    ) -> go.Figure:
        """
        Create team performance radar chart.
        
        Args:
            team_stats: Dictionary of team statistics
            comparison_stats: Optional comparison team statistics
            
        Returns:
            Plotly figure object
        """
        categories = list(team_stats.keys())
        
        fig = go.Figure()
        
        # Add team stats
        fig.add_trace(go.Scatterpolar(
            r=[team_stats[cat] for cat in categories],
            theta=categories,
            fill='toself',
            name='Team'
        ))
        
        # Add comparison if provided
        if comparison_stats:
            fig.add_trace(go.Scatterpolar(
                r=[comparison_stats[cat] for cat in categories],
                theta=categories,
                fill='toself',
                name='Comparison'
            ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100]
                )
            ),
            showlegend=True,
            template=self.theme
        )
        
        return fig
    
    def form_distribution(
        self,
        players_df: pd.DataFrame,
        position: Optional[str] = None
    ) -> go.Figure:
        """
        Create form distribution chart.
        
        Args:
            players_df: DataFrame with player data
            position: Optional position filter
            
        Returns:
            Plotly figure object
        """
        df = players_df.copy()
        if position:
            df = df[df['position'] == position]
        
        form_data = df['form'].astype(float)
        
        fig = ff.create_distplot(
            [form_data],
            ['Form Distribution'],
            bin_size=0.5,
            show_rug=False
        )
        
        fig.update_layout(
            title="Player Form Distribution",
            xaxis_title="Form",
            yaxis_title="Density",
            template=self.theme
        )
        
        return fig
    
    def ownership_trends(
        self,
        history_data: List[Dict],
        top_n: int = 10
    ) -> go.Figure:
        """
        Create ownership trends chart.
        
        Args:
            history_data: List of ownership history data
            top_n: Number of top players to show
            
        Returns:
            Plotly figure object
        """
        df = pd.DataFrame(history_data)
        
        fig = go.Figure()
        
        for player in df['web_name'].unique()[:top_n]:
            player_data = df[df['web_name'] == player]
            fig.add_trace(go.Scatter(
                x=player_data['round'],
                y=player_data['selected_by_percent'],
                mode='lines',
                name=player
            ))
        
        fig.update_layout(
            title="Ownership Trends",
            xaxis_title="Gameweek",
            yaxis_title="Selected By %",
            template=self.theme,
            hovermode='x unified'
        )
        
        return fig
    
    def value_trend_chart(
        self,
        history_data: List[Dict]
    ) -> go.Figure:
        """
        Create price value trend chart.
        
        Args:
            history_data: List of price history data
            
        Returns:
            Plotly figure object
        """
        df = pd.DataFrame(history_data)
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df['round'],
            y=df['value'],
            mode='lines+markers',
            name='Value',
            line=dict(color='#2ecc71', width=2),
            marker=dict(size=6)
        ))
        
        # Add price changes
        price_changes = df['value'].diff()
        rises = df[price_changes > 0]
        falls = df[price_changes < 0]
        
        fig.add_trace(go.Scatter(
            x=rises['round'],
            y=rises['value'],
            mode='markers',
            name='Price Rise',
            marker=dict(
                color='green',
                size=10,
                symbol='triangle-up'
            )
        ))
        
        fig.add_trace(go.Scatter(
            x=falls['round'],
            y=falls['value'],
            mode='markers',
            name='Price Fall',
            marker=dict(
                color='red',
                size=10,
                symbol='triangle-down'
            )
        ))
        
        fig.update_layout(
            title="Price Value Trend",
            xaxis_title="Gameweek",
            yaxis_title="Value",
            template=self.theme,
            hovermode='x unified'
        )
        
        return fig
    
    def team_strength_comparison(
        self,
        teams_df: pd.DataFrame
    ) -> go.Figure:
        """
        Create team strength comparison chart.
        
        Args:
            teams_df: DataFrame with team strength data
            
        Returns:
            Plotly figure object
        """
        fig = go.Figure()
        
        # Attack strength
        fig.add_trace(go.Bar(
            name='Home Attack',
            x=teams_df['name'],
            y=teams_df['strength_attack_home'],
            marker_color='#2ecc71'
        ))
        
        fig.add_trace(go.Bar(
            name='Away Attack',
            x=teams_df['name'],
            y=teams_df['strength_attack_away'],
            marker_color='#27ae60'
        ))
        
        # Defense strength
        fig.add_trace(go.Bar(
            name='Home Defense',
            x=teams_df['name'],
            y=teams_df['strength_defence_home'],
            marker_color='#3498db'
        ))
        
        fig.add_trace(go.Bar(
            name='Away Defense',
            x=teams_df['name'],
            y=teams_df['strength_defence_away'],
            marker_color='#2980b9'
        ))
        
        fig.update_layout(
            title="Team Strength Comparison",
            barmode='group',
            xaxis_title="Team",
            yaxis_title="Strength",
            template=self.theme,
            xaxis_tickangle=-45
        )
        
        return fig
