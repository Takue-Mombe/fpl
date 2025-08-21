"""
Transfer targets analysis page for FPL Manager Assistant.
"""
import streamlit as st
import pandas as pd
from typing import Dict, List, Optional

from src.data.api_client import FPLClient
from src.analysis.player_analyzer import PlayerAnalyzer
from src.analysis.form_analyzer import FormAnalyzer
from src.analysis.fixture_analyzer import FixtureAnalyzer
from src.visualization.charts import FPLCharts
from app.components.metrics import render_player_metrics
from app.components.filters import render_transfer_filters

def render_page():
    """Render transfer targets page."""
    st.title("🔄 Transfer Targets")
    
    # Initialize components
    if 'fpl_client' not in st.session_state:
        st.session_state.fpl_client = FPLClient()
    
    charts = FPLCharts()
    
    # Get data
    try:
        players_df = st.session_state.fpl_client.get_players_df()
        if not players_df.empty and 'position' not in players_df.columns:
            players_df['position'] = players_df['element_type'].map({1: 'GKP', 2: 'DEF', 3: 'MID', 4: 'FWD'})
    except Exception as e:
        st.error(f"Error loading player data: {e}")
        players_df = pd.DataFrame()
    
    try:
        fixtures = st.session_state.fpl_client.get_fixtures()
        fixtures_df = pd.DataFrame(fixtures) if isinstance(fixtures, list) else fixtures
    except Exception as e:
        st.error(f"Error loading fixtures data: {e}")
        fixtures_df = pd.DataFrame()
    
    if players_df.empty:
        st.error("Unable to fetch player data. Please try again.")
        return
    
    # Transfer analysis settings
    st.subheader("Transfer Analysis")
    
    if not st.session_state.get('is_authenticated'):
        st.warning(
            "Login to your FPL account to analyze transfers for your team. "
            "Currently showing general transfer recommendations."
        )
        current_team = None
    else:
        # TODO: Get user's current team
        current_team = None
    
    # Transfer filters
    filters = render_transfer_filters()
    
    # Run transfer analysis
    if st.button("Analyze Transfers"):
        with st.spinner("Analyzing transfer options..."):
            transfer_options = _analyze_transfers(
                players_df,
                fixtures_df,
                current_team,
                filters
            )
            
            if transfer_options:
                # Store in session state
                st.session_state.transfer_options = transfer_options
                st.success("Transfer analysis completed!")
            else:
                st.error("Unable to find suitable transfer options.")
                return
    
    # Display transfer suggestions
    if 'transfer_options' in st.session_state:
        options = st.session_state.transfer_options
        
        # Group transfers by position
        for position in ['GKP', 'DEF', 'MID', 'FWD']:
            pos_options = [
                opt for opt in options
                if opt['in']['position'] == position
            ]
            
            if pos_options:
                st.subheader(f"{position} Options")
                
                for option in pos_options:
                    with st.expander(
                        f"{option['out']['name']} ➡️ {option['in']['name']}",
                        expanded=False
                    ):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.subheader("Player Out")
                            render_player_metrics(option['out'])
                            
                            if 'history' in option['out']:
                                st.plotly_chart(
                                    charts.player_form_trend(
                                        option['out']['history'],
                                        f"{option['out']['name']} Form"
                                    ),
                                    use_container_width=True
                                )
                        
                        with col2:
                            st.subheader("Player In")
                            render_player_metrics(option['in'])
                            
                            if 'history' in option['in']:
                                st.plotly_chart(
                                    charts.player_form_trend(
                                        option['in']['history'],
                                        f"{option['in']['name']} Form"
                                    ),
                                    use_container_width=True
                                )
                        
                        # Transfer analysis
                        st.subheader("Transfer Analysis")
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            price_diff = (
                                option['in']['price'] -
                                option['out']['price']
                            )
                            st.metric(
                                "Price Change",
                                f"£{abs(price_diff):.1f}m",
                                f"{'Costs' if price_diff > 0 else 'Saves'}"
                            )
                        
                        with col2:
                            form_diff = (
                                float(option['in']['form']) -
                                float(option['out']['form'])
                            )
                            st.metric(
                                "Form Difference",
                                f"{form_diff:+.1f}",
                                "Better form" if form_diff > 0 else "Worse form"
                            )
                        
                        with col3:
                            fix_diff = (
                                option['in'].get('fixture_score', 0) -
                                option['out'].get('fixture_score', 0)
                            )
                            st.metric(
                                "Fixture Comparison",
                                f"{fix_diff:+.1f}",
                                "Better fixtures" if fix_diff > 0 else "Worse fixtures"
                            )
                        
                        # Recommendation
                        st.info(
                            f"**Transfer Analysis:** {option['recommendation']}\n\n"
                            f"Reasons:\n"
                            f"- {option['reasons']}"
                        )
    
    # Market trends
    st.subheader("Market Trends")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Price risers
        risers = players_df.nlargest(5, 'selected_by_percent')
        
        st.write("📈 Price Risers")
        for _, player in risers.iterrows():
            st.write(
                f"**{player['web_name']}** ({player['team_name']}) - "
                f"£{player['now_cost']/10:.1f}m"
            )
    
    with col2:
        # Price fallers
        fallers = players_df.nsmallest(5, 'selected_by_percent')
        
        st.write("📉 Price Fallers")
        for _, player in fallers.iterrows():
            st.write(
                f"**{player['web_name']}** ({player['team_name']}) - "
                f"£{player['now_cost']/10:.1f}m"
            )
    
    # Differential picks
    st.subheader("Differential Picks")
    
    differentials = players_df[
        (players_df['selected_by_percent'] < 10) &
        (players_df['form'].astype(float) > 4.5)
    ].nlargest(5, 'form')
    
    if not differentials.empty:
        for _, player in differentials.iterrows():
            col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
            
            with col1:
                st.write(f"**{player['web_name']}** ({player['team_name']})")
            
            with col2:
                st.write(f"£{player['now_cost']/10:.1f}m")
            
            with col3:
                st.write(f"Form: {player['form']}")
            
            with col4:
                st.write(f"Selected: {player['selected_by_percent']}%")
    
    # Transfer tips
    with st.expander("Transfer Strategy Tips", expanded=False):
        st.markdown("""
        ### Tips for Transfer Strategy
        
        1. **Value Changes**
            - Monitor price changes closely
            - Consider early transfers for price rises
            - Be cautious of price falls
        
        2. **Form vs Fixtures**
            - Balance current form with upcoming fixtures
            - Consider fixture difficulty swings
            - Look for teams with good fixture runs
        
        3. **Team Structure**
            - Maintain good team balance
            - Consider coverage of key teams
            - Keep some funds in reserve
        
        4. **Risk Management**
            - Avoid taking unnecessary hits
            - Consider rotation risks
            - Check injury news before transfers
        """)

def _analyze_transfers(
    players_df: pd.DataFrame,
    fixtures_df: pd.DataFrame,
    current_team: Optional[List[int]] = None,
    filters: Dict = None
) -> List[Dict]:
    """Analyze transfer options."""
    
    transfer_options = []
    
    if current_team:
        # Analyze transfers for user's team
        current_players = players_df[
            players_df['id'].isin(current_team)
        ]
        
        for _, player_out in current_players.iterrows():
            # Find replacement options
            replacements = _find_replacements(
                players_df,
                player_out,
                filters
            )
            
            for _, player_in in replacements.iterrows():
                transfer_options.append(
                    _create_transfer_option(
                        player_out,
                        player_in,
                        fixtures_df
                    )
                )
    else:
        # General transfer suggestions
        for position in ['GKP', 'DEF', 'MID', 'FWD']:
            # Find underperforming players
            underperforming = players_df[
                (players_df['position'] == position) &
                (players_df['selected_by_percent'] > 10) &
                (players_df['form'].astype(float) < 4.0)
            ].head(2)
            
            for _, player_out in underperforming.iterrows():
                # Find replacement options
                replacements = _find_replacements(
                    players_df,
                    player_out,
                    filters
                )
                
                for _, player_in in replacements.iterrows():
                    transfer_options.append(
                        _create_transfer_option(
                            player_out,
                            player_in,
                            fixtures_df
                        )
                    )
    
    return transfer_options

def _find_replacements(
    players_df: pd.DataFrame,
    player_out: pd.Series,
    filters: Dict
) -> pd.DataFrame:
    """Find replacement options for a player."""
    
    price_range = filters.get('price_range', (-0.5, 0.5))
    min_price = player_out['now_cost']/10 + price_range[0]
    max_price = player_out['now_cost']/10 + price_range[1]
    
    replacements = players_df[
        (players_df['position'] == player_out['position']) &
        (players_df['now_cost']/10 >= min_price) &
        (players_df['now_cost']/10 <= max_price) &
        (players_df['form'].astype(float) > player_out['form']) &
        (players_df['id'] != player_out['id'])
    ]
    
    return replacements.nlargest(3, 'form')

def _create_transfer_option(
    player_out: pd.Series,
    player_in: pd.Series,
    fixtures_df: pd.DataFrame
) -> Dict:
    """Create transfer option dictionary."""
    
    # Get fixture difficulty
    # Build minimal teams_df with id/name for fixture analyzer
    teams_df = pd.DataFrame({
        'id': players_df['team'].unique(),
        'name': players_df.drop_duplicates('team').set_index('team')['team_name']
    })
    fixture_analyzer = FixtureAnalyzer(fixtures_df, teams_df)
    out_fixture_score = fixture_analyzer.get_fixture_difficulty_score(player_out['id'])
    in_fixture_score = fixture_analyzer.get_fixture_difficulty_score(player_in['id'])
    
    # Calculate transfer metrics
    price_diff = player_in['now_cost']/10 - player_out['now_cost']/10
    form_diff = float(player_in['form']) - float(player_out['form'])
    fixture_diff = in_fixture_score - out_fixture_score
    
    # Generate recommendation
    reasons = []
    if form_diff > 1:
        reasons.append("Significantly better form")
    if fixture_diff < -0.5:
        reasons.append("Better upcoming fixtures")
    if price_diff < 0:
        reasons.append("Cheaper option")
    
    if form_diff > 0 and fixture_diff < 0:
        recommendation = "Strong transfer target"
    elif form_diff > 0 or fixture_diff < 0:
        recommendation = "Consider transferring"
    else:
        recommendation = "Monitor situation"
    
    return {
        'out': {
            'name': player_out['web_name'],
            'team': player_out['team_name'],
            'position': player_out['position'],
            'price': player_out['now_cost']/10,
            'form': player_out['form'],
            'fixture_score': out_fixture_score
        },
        'in': {
            'name': player_in['web_name'],
            'team': player_in['team_name'],
            'position': player_in['position'],
            'price': player_in['now_cost']/10,
            'form': player_in['form'],
            'fixture_score': in_fixture_score
        },
        'recommendation': recommendation,
        'reasons': "\n- ".join(reasons)
    }

# Render the page
render_page()
