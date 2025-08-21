"""
Session management for FPL Manager Assistant.
"""
import streamlit as st
from typing import Dict, Optional
from datetime import datetime, timedelta

from src.data.auth_client import FPLAuthClient
from src.data.api_client import FPLClient

class SessionManager:
    """Manages user session and data synchronization."""
    
    def __init__(self):
        """Initialize session manager."""
        if 'auth_client' not in st.session_state:
            st.session_state.auth_client = FPLAuthClient()
        
        if 'fpl_client' not in st.session_state:
            st.session_state.fpl_client = FPLClient()
        
        if 'user_data' not in st.session_state:
            st.session_state.user_data = {}
        
        if 'last_sync' not in st.session_state:
            st.session_state.last_sync = None
    
    def login(self, email: str, password: str) -> bool:
        """
        Log in user and initialize session.
        
        Args:
            email: User's FPL email
            password: User's FPL password
            
        Returns:
            bool: True if login successful
        """
        if st.session_state.auth_client.login(email, password):
            # Get initial user data
            self._sync_user_data()
            return True
        return False
    
    def logout(self):
        """Log out user and clear session data."""
        st.session_state.auth_client.logout()
        st.session_state.user_data = {}
        st.session_state.last_sync = None
    
    def is_authenticated(self) -> bool:
        """Check if user is authenticated."""
        return st.session_state.auth_client.is_authenticated
    
    def get_user_data(self) -> Dict:
        """Get current user data."""
        # Check if sync needed
        if self._needs_sync():
            self._sync_user_data()
        
        return st.session_state.user_data
    
    def _needs_sync(self) -> bool:
        """Check if data needs synchronization."""
        if not st.session_state.last_sync:
            return True
        
        # Sync every 5 minutes
        sync_interval = timedelta(minutes=5)
        return datetime.now() - st.session_state.last_sync > sync_interval
    
    def _sync_user_data(self):
        """Synchronize user data from FPL."""
        if not self.is_authenticated():
            return
        
        auth_client = st.session_state.auth_client
        
        # Get user data
        team_data = auth_client.get_user_team()
        history_data = auth_client.get_user_history()
        leagues_data = auth_client.get_user_leagues()
        transfers_data = auth_client.get_user_transfers()
        
        if team_data:
            # Process and store user data
            st.session_state.user_data = {
                "team": self._process_team_data(team_data),
                "history": self._process_history_data(history_data),
                "leagues": self._process_leagues_data(leagues_data),
                "transfers": self._process_transfers_data(transfers_data)
            }
            
            st.session_state.last_sync = datetime.now()
    
    def _process_team_data(self, team_data: Dict) -> Dict:
        """Process team data for storage."""
        if not team_data:
            return {}
            
        return {
            "picks": team_data.get("picks", []),
            "chips": team_data.get("chips", []),
            "transfers": {
                "bank": team_data.get("transfers", {}).get("bank"),
                "value": team_data.get("transfers", {}).get("value"),
                "limit": team_data.get("transfers", {}).get("limit"),
                "cost": team_data.get("transfers", {}).get("cost")
            }
        }
    
    def _process_history_data(self, history_data: Dict) -> Dict:
        """Process history data for storage."""
        if not history_data:
            return {}
            
        return {
            "current": history_data.get("current", []),
            "past": history_data.get("past", []),
            "chips": history_data.get("chips", [])
        }
    
    def _process_leagues_data(self, leagues_data: Dict) -> Dict:
        """Process leagues data for storage."""
        if not leagues_data:
            return {}
            
        return {
            "classic": leagues_data.get("classic", []),
            "h2h": leagues_data.get("h2h", []),
            "cup": leagues_data.get("cup", {})
        }
    
    def _process_transfers_data(self, transfers_data: Dict) -> Dict:
        """Process transfers data for storage."""
        if not transfers_data:
            return {}
            
        return {
            "history": transfers_data.get("history", []),
            "wildcards": transfers_data.get("wildcards", [])
        }
    
    def make_transfer(
        self,
        players_out: list[int],
        players_in: list[int]
    ) -> tuple[bool, str]:
        """
        Make transfers and update session data.
        
        Args:
            players_out: List of player IDs to transfer out
            players_in: List of player IDs to transfer in
            
        Returns:
            Tuple of (success, message)
        """
        if not self.is_authenticated():
            return False, "Not authenticated"
        
        success, message = st.session_state.auth_client.make_transfer(
            players_out,
            players_in
        )
        
        if success:
            # Force data sync
            self._sync_user_data()
        
        return success, message
    
    def set_captain(
        self,
        captain_id: int,
        vice_captain_id: int
    ) -> tuple[bool, str]:
        """
        Set team captain and update session data.
        
        Args:
            captain_id: Player ID for captain
            vice_captain_id: Player ID for vice captain
            
        Returns:
            Tuple of (success, message)
        """
        if not self.is_authenticated():
            return False, "Not authenticated"
        
        success, message = st.session_state.auth_client.set_captain(
            captain_id,
            vice_captain_id
        )
        
        if success:
            # Force data sync
            self._sync_user_data()
        
        return success, message
    
    def play_chip(self, chip_name: str) -> tuple[bool, str]:
        """
        Play chip and update session data.
        
        Args:
            chip_name: Name of the chip to play
            
        Returns:
            Tuple of (success, message)
        """
        if not self.is_authenticated():
            return False, "Not authenticated"
        
        success, message = st.session_state.auth_client.play_chip(chip_name)
        
        if success:
            # Force data sync
            self._sync_user_data()
        
        return success, message
