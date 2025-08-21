"""
FPL API Client for data fetching and management.
"""
import logging
import time
from typing import Dict, List, Optional, Union
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import pandas as pd
# Removed cachetools dependency
from datetime import datetime
from functools import lru_cache

from config.settings import (
    FPL_API_ENDPOINTS,
    FPL_API_BASE_URL,
    CACHE_EXPIRY,
    RATE_LIMIT_CALLS,
    RATE_LIMIT_PERIOD
)

logger = logging.getLogger(__name__)

class RateLimiter:
    """Rate limiter for API calls"""
    
    def __init__(self, calls: int, period: int):
        self.calls = calls
        self.period = period
        self.timestamps = []
    
    def __call__(self):
        now = time.time()
        self.timestamps = [ts for ts in self.timestamps if now - ts < self.period]
        
        if len(self.timestamps) >= self.calls:
            sleep_time = self.timestamps[0] + self.period - now
            if sleep_time > 0:
                time.sleep(sleep_time)
            self.timestamps = self.timestamps[1:]
        
        self.timestamps.append(now)

class FPLClient:
    """Client for interacting with the FPL API"""
    
    def __init__(self):
        self.session = self._create_session()
        self.rate_limiter = RateLimiter(RATE_LIMIT_CALLS, RATE_LIMIT_PERIOD)
        self._bootstrap_cache = None
        self._fixtures_cache = None
        self._last_bootstrap_fetch = None
        self._last_fixtures_fetch = None
        self.timeout = 30  # Add timeout attribute
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry logic"""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        return session
    
    def _should_refresh_cache(self, last_fetch: Optional[datetime]) -> bool:
        """Check if cache should be refreshed."""
        if last_fetch is None:
            return True
        return (datetime.now() - last_fetch).total_seconds() > CACHE_EXPIRY
    
    def get_bootstrap_static(self) -> Dict:
        """Get static FPL data including players, teams, and rules"""
        if self._should_refresh_cache(self._last_bootstrap_fetch):
            self.rate_limiter()
            try:
                response = self.session.get(FPL_API_ENDPOINTS["bootstrap_static"])
                response.raise_for_status()
                self._bootstrap_cache = response.json()
                self._last_bootstrap_fetch = datetime.now()
            except Exception as e:
                logger.error(f"Error fetching bootstrap static data: {e}")
                if self._bootstrap_cache is None:
                    self._bootstrap_cache = {}
        return self._bootstrap_cache
    
    def get_fixtures(self) -> List[Dict]:
        """Get all fixtures data"""
        if self._should_refresh_cache(self._last_fixtures_fetch):
            self.rate_limiter()
            try:
                response = self.session.get(FPL_API_ENDPOINTS["fixtures"])
                response.raise_for_status()
                self._fixtures_cache = response.json()
                self._last_fixtures_fetch = datetime.now()
            except Exception as e:
                logger.error(f"Error fetching fixtures: {e}")
                if self._fixtures_cache is None:
                    self._fixtures_cache = []
        return self._fixtures_cache
    
    @lru_cache(maxsize=1000)
    def get_player_summary(self, player_id: int) -> Dict:
        """Get detailed data for a specific player"""
        self.rate_limiter()
        try:
            url = FPL_API_ENDPOINTS["player_summary"].format(player_id=player_id)
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching player {player_id} summary: {e}")
            return {}
    
    def get_players_df(self) -> pd.DataFrame:
        """Get all players data as a DataFrame with additional metrics"""
        try:
            data = self.get_bootstrap_static()
            if not data or "elements" not in data:
                return pd.DataFrame()
            
            # Create DataFrame
            df = pd.DataFrame(data["elements"])
            
            # Add team names
            teams = {t["id"]: t["name"] for t in data["teams"]}
            df["team_name"] = df["team"].map(teams)
            
            # Convert numeric columns properly
            numeric_cols = [
                "total_points", "now_cost", "points_per_game", "form", 
                "selected_by_percent", "minutes", "goals_scored", "assists",
                "clean_sheets", "bonus", "bps", "influence", "creativity", 
                "threat", "ict_index"
            ]
            
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Calculate additional metrics
            df["value"] = df["total_points"] / df["now_cost"]
            
            # Calculate expected points (simple model)
            df["xP"] = (
                df["form"].astype(float) * 0.3 +
                df["points_per_game"].astype(float) * 0.7
            ) * 2
            
            return df
        except Exception as e:
            logger.error(f"Error creating players DataFrame: {e}")
            return pd.DataFrame()
    
    def get_fixture_difficulty(self, team_id: Optional[int] = None) -> pd.DataFrame:
        """Get fixture difficulty ratings for all teams or a specific team"""
        try:
            fixtures = self.get_fixtures()
            if not fixtures:
                return pd.DataFrame()
            
            # Create DataFrame
            df = pd.DataFrame(fixtures)
            
            # Filter future fixtures
            df["kickoff_time"] = pd.to_datetime(df["kickoff_time"])
            df = df[df["kickoff_time"] > pd.Timestamp.now(tz='UTC')]
            
            if team_id:
                df = df[(df["team_h"] == team_id) | (df["team_a"] == team_id)]
            
            # Add team names
            teams = {t["id"]: t["name"] for t in self.get_bootstrap_static()["teams"]}
            df["team_h_name"] = df["team_h"].map(teams)
            df["team_a_name"] = df["team_a"].map(teams)
            
            return df
        except Exception as e:
            logger.error(f"Error getting fixture difficulty: {e}")
            return pd.DataFrame()
    
    def get_player_form_analysis(self, player_id: int) -> Dict[str, Union[float, List]]:
        """Get detailed form analysis for a player"""
        try:
            history = self.get_player_summary(player_id)
            if not history or "history" not in history:
                return {}
            
            history_df = pd.DataFrame(history["history"])
            if history_df.empty:
                return {}
            
            # Calculate recent form (last 6 games)
            recent_games = history_df.tail(6)
            
            analysis = {
                "recent_points_mean": recent_games["total_points"].mean(),
                "recent_points_trend": recent_games["total_points"].tolist(),
                "minutes_played": recent_games["minutes"].mean(),
                "goals": recent_games["goals_scored"].sum(),
                "assists": recent_games["assists"].sum(),
                "clean_sheets": recent_games["clean_sheets"].sum(),
                "bonus": recent_games["bonus"].sum(),
                "bps_mean": recent_games["bps"].mean(),
                "influence_mean": float(recent_games["influence"].mean()),
                "creativity_mean": float(recent_games["creativity"].mean()),
                "threat_mean": float(recent_games["threat"].mean()),
            }
            
            return analysis
        except Exception as e:
            logger.error(f"Error analyzing player {player_id} form: {e}")
            return {}
    
    def get_player_history(self, element_id: int) -> Dict:
        """
        Fetch detailed player history from element-summary endpoint.
        
        Args:
            element_id: Player's element ID
            
        Returns:
            Dictionary containing player's detailed data
        """
        url = f"{FPL_API_BASE_URL}/element-summary/{element_id}/"
        
        try:
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Error fetching player history for {element_id}: {e}")
            return {}
    
    def get_player_gameweek_history(self, element_id: int) -> pd.DataFrame:
        """
        Get player's gameweek history as DataFrame.
        
        Args:
            element_id: Player's element ID
            
        Returns:
            DataFrame containing gameweek history
        """
        data = self.get_player_history(element_id)
        
        if not data or 'history' not in data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data['history'])
        
        if not df.empty:
            # Convert relevant columns to numeric
            numeric_cols = [
                'total_points', 'minutes', 'goals_scored', 'assists', 
                'clean_sheets', 'goals_conceded', 'own_goals', 'penalties_saved',
                'penalties_missed', 'yellow_cards', 'red_cards', 'saves',
                'bonus', 'bps', 'influence', 'creativity', 'threat', 'ict_index',
                'value', 'transfers_balance', 'selected', 'transfers_in', 'transfers_out'
            ]
            
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Convert kickoff_time to datetime
            if 'kickoff_time' in df.columns:
                df['kickoff_time'] = pd.to_datetime(df['kickoff_time'])
        
        return df
    
    def get_player_season_history(self, element_id: int) -> pd.DataFrame:
        """
        Get player's season history as DataFrame.
        
        Args:
            element_id: Player's element ID
            
        Returns:
            DataFrame containing season history
        """
        data = self.get_player_history(element_id)
        
        if not data or 'history_past' not in data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data['history_past'])
        
        if not df.empty:
            # Convert relevant columns to numeric
            numeric_cols = [
                'total_points', 'minutes', 'goals_scored', 'assists',
                'clean_sheets', 'goals_conceded', 'own_goals', 'penalties_saved',
                'penalties_missed', 'yellow_cards', 'red_cards', 'saves',
                'bonus', 'bps', 'influence', 'creativity', 'threat', 'ict_index',
                'start_cost', 'end_cost'
            ]
            
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df