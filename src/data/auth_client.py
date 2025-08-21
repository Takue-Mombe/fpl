"""
FPL authentication client for user login and session management.
"""
import requests
import logging
from typing import Dict, Optional, Tuple
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
from datetime import datetime, timedelta

from config.settings import (
    FPL_LOGIN_URL,
    FPL_API_BASE_URL,
    RATE_LIMIT_CALLS,
    RATE_LIMIT_PERIOD
)

logger = logging.getLogger(__name__)

class FPLAuthClient:
    """Client for FPL authentication and user data management."""
    
    def __init__(self):
        """Initialize the auth client."""
        self.session = self._create_session()
        self.user_id = None
        self.team_id = None
        self.is_authenticated = False
        self.last_sync = None
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry logic."""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        return session
    
    def login(self, email: str, password: str) -> bool:
        """
        Authenticate with FPL using email and password.
        
        Args:
            email: FPL account email
            password: FPL account password
            
        Returns:
            bool: True if login successful, False otherwise
        """
        try:
            # Get CSRF token
            response = self.session.get(FPL_LOGIN_URL)
            if 'csrftoken' in response.cookies:
                csrf_token = response.cookies['csrftoken']
            else:
                logger.error("Could not retrieve CSRF token")
                return False
            
            # Prepare login payload
            payload = {
                'login': email,
                'password': password,
                'redirect_uri': 'https://fantasy.premierleague.com/',
                'app': 'plfpl-web'
            }
            
            headers = {
                'Referer': 'https://fantasy.premierleague.com/',
                'X-CSRFToken': csrf_token
            }
            
            # Attempt login
            response = self.session.post(
                FPL_LOGIN_URL,
                data=payload,
                headers=headers
            )
            
            if response.status_code == 200 and response.url.endswith('fantasy.premierleague.com/'):
                # Get user data
                user_data = self._get_user_data()
                if user_data and 'player' in user_data:
                    self.user_id = user_data['player']['id']
                    self.team_id = user_data['player']['team']
                    self.is_authenticated = True
                    self.last_sync = datetime.now()
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return False
    
    def _get_user_data(self) -> Optional[Dict]:
        """Get basic user data after authentication."""
        try:
            response = self.session.get(f"{FPL_API_BASE_URL}/me/")
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Error getting user data: {e}")
            return None
    
    def get_user_team(self, gameweek: Optional[int] = None) -> Optional[Dict]:
        """
        Get the user's current team selection.
        
        Args:
            gameweek: Optional gameweek number
            
        Returns:
            Dictionary containing team data or None
        """
        if not self.is_authenticated or not self.team_id:
            return None
        
        try:
            endpoint = f"{FPL_API_BASE_URL}/my-team/{self.team_id}/"
            if gameweek:
                endpoint += f"?event={gameweek}"
            
            response = self.session.get(endpoint)
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Error getting user team: {e}")
            return None
    
    def get_user_history(self) -> Optional[Dict]:
        """Get user's season history."""
        if not self.is_authenticated or not self.user_id:
            return None
        
        try:
            response = self.session.get(
                f"{FPL_API_BASE_URL}/entry/{self.user_id}/history/"
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Error getting user history: {e}")
            return None
    
    def get_user_leagues(self) -> Optional[Dict]:
        """Get user's league information."""
        if not self.is_authenticated or not self.user_id:
            return None
        
        try:
            response = self.session.get(
                f"{FPL_API_BASE_URL}/entry/{self.user_id}/leagues/"
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Error getting user leagues: {e}")
            return None
    
    def get_user_transfers(self) -> Optional[Dict]:
        """Get user's transfer history."""
        if not self.is_authenticated or not self.user_id:
            return None
        
        try:
            response = self.session.get(
                f"{FPL_API_BASE_URL}/entry/{self.user_id}/transfers/"
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Error getting user transfers: {e}")
            return None
    
    def make_transfer(
        self,
        players_out: list[int],
        players_in: list[int]
    ) -> Tuple[bool, str]:
        """
        Make transfers in the user's team.
        
        Args:
            players_out: List of player IDs to transfer out
            players_in: List of player IDs to transfer in
            
        Returns:
            Tuple of (success, message)
        """
        if not self.is_authenticated or not self.team_id:
            return False, "Not authenticated"
        
        if len(players_out) != len(players_in):
            return False, "Mismatched number of transfers"
        
        try:
            # Get current team first
            current_team = self.get_user_team()
            if not current_team:
                return False, "Could not get current team"
            
            # Prepare transfer payload
            transfers = []
            for player_out, player_in in zip(players_out, players_in):
                transfers.append({
                    "element_out": player_out,
                    "element_in": player_in,
                    "purchase": player_in,
                    "selling": player_out
                })
            
            payload = {
                "transfers": transfers,
                "chip": None,
                "entry": self.team_id,
                "event": current_team.get("event")
            }
            
            # Make transfer request
            response = self.session.post(
                f"{FPL_API_BASE_URL}/transfers/",
                json=payload
            )
            
            if response.status_code == 200:
                return True, "Transfers completed successfully"
            else:
                return False, f"Transfer failed: {response.text}"
            
        except Exception as e:
            logger.error(f"Error making transfers: {e}")
            return False, str(e)
    
    def set_captain(
        self,
        captain_id: int,
        vice_captain_id: int
    ) -> Tuple[bool, str]:
        """
        Set team captain and vice captain.
        
        Args:
            captain_id: Player ID for captain
            vice_captain_id: Player ID for vice captain
            
        Returns:
            Tuple of (success, message)
        """
        if not self.is_authenticated or not self.team_id:
            return False, "Not authenticated"
        
        try:
            # Get current team
            current_team = self.get_user_team()
            if not current_team:
                return False, "Could not get current team"
            
            # Update picks with new captain selections
            picks = current_team.get("picks", [])
            for pick in picks:
                if pick["element"] == captain_id:
                    pick["is_captain"] = True
                    pick["is_vice_captain"] = False
                elif pick["element"] == vice_captain_id:
                    pick["is_captain"] = False
                    pick["is_vice_captain"] = True
                else:
                    pick["is_captain"] = False
                    pick["is_vice_captain"] = False
            
            # Submit team selection
            payload = {
                "picks": picks,
                "chip": None
            }
            
            response = self.session.post(
                f"{FPL_API_BASE_URL}/my-team/{self.team_id}/",
                json=payload
            )
            
            if response.status_code == 200:
                return True, "Captain selection updated"
            else:
                return False, f"Captain update failed: {response.text}"
            
        except Exception as e:
            logger.error(f"Error setting captain: {e}")
            return False, str(e)
    
    def play_chip(self, chip_name: str) -> Tuple[bool, str]:
        """
        Play a chip for the current gameweek.
        
        Args:
            chip_name: Name of the chip to play
            
        Returns:
            Tuple of (success, message)
        """
        if not self.is_authenticated or not self.team_id:
            return False, "Not authenticated"
        
        valid_chips = ["wildcard", "freehit", "bboost", "3xc"]
        if chip_name not in valid_chips:
            return False, f"Invalid chip name. Must be one of: {valid_chips}"
        
        try:
            # Get current team
            current_team = self.get_user_team()
            if not current_team:
                return False, "Could not get current team"
            
            # Submit chip selection
            payload = {
                "active_chip": chip_name
            }
            
            response = self.session.post(
                f"{FPL_API_BASE_URL}/my-team/{self.team_id}/chip/",
                json=payload
            )
            
            if response.status_code == 200:
                return True, f"{chip_name} chip played successfully"
            else:
                return False, f"Chip activation failed: {response.text}"
            
        except Exception as e:
            logger.error(f"Error playing chip: {e}")
            return False, str(e)
    
    def logout(self):
        """Log out and clear session data."""
        self.session = self._create_session()
        self.user_id = None
        self.team_id = None
        self.is_authenticated = False
        self.last_sync = None
