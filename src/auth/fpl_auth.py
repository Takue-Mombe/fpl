"""
FPL Authentication Module
Handles login and session management for Fantasy Premier League accounts
"""

import requests
import json
import logging
from typing import Dict, Optional, Any, Tuple
from dataclasses import dataclass
import pandas as pd

logger = logging.getLogger(__name__)

@dataclass
class FPLUser:
    """FPL User data structure"""
    user_id: int
    team_id: int
    team_name: str
    first_name: str
    last_name: str
    email: str
    current_event: int
    overall_points: int
    overall_rank: int
    session_cookies: dict[str, str]

class FPLAuthenticator:
    """Handles FPL authentication and user data retrieval"""
    
    def __init__(self):
        self.base_url = "https://fantasy.premierleague.com/api"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.current_user = None
        
    def login(self, email: str, password: str) -> tuple[bool, str]:
        """
        Authenticate with FPL using email and password.
        
        Args:
            email: FPL account email
            password: FPL account password
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            logger.info(f"🔐 Attempting FPL login for: {email}")
            
            # Step 1: Clear any existing cookies and start fresh
            self.session.cookies.clear()
            
            # Step 2: Set comprehensive browser headers
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'same-origin',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
                'DNT': '1',
                'Pragma': 'no-cache'
            })
            
            # Step 3: First visit the main FPL site to get initial cookies
            logger.info("📝 Getting FPL homepage...")
            home_response = self.session.get('https://fantasy.premierleague.com/', timeout=10)
            
            if home_response.status_code != 200:
                logger.error(f"Failed to access FPL homepage: {home_response.status_code}")
                return False, "Cannot access FPL website - please check your internet connection"
            
            # Step 4: Try the login page
            login_url = "https://users.premierleague.com/accounts/login/"
            logger.info("🔍 Accessing login page...")
            
            login_page_response = self.session.get(login_url, timeout=10)
            
            if login_page_response.status_code != 200:
                logger.error(f"Failed to access login page: {login_page_response.status_code}")
                return False, "Cannot access FPL login page - service may be down"
            
            # Step 5: Prepare comprehensive login data
            login_data = {
                'login': email.strip(),
                'password': password,
                'redirect_uri': 'https://fantasy.premierleague.com/a/login',
                'app': 'plfpl-web'
            }
            
            logger.info("🚀 Submitting login credentials...")
            
            # Step 6: Submit login with proper headers
            self.session.headers.update({
                'Content-Type': 'application/x-www-form-urlencoded',
                'Origin': 'https://users.premierleague.com',
                'Referer': login_url
            })
            
            login_response = self.session.post(
                login_url, 
                data=login_data, 
                allow_redirects=True,
                timeout=15
            )
            
            logger.info(f"Login response status: {login_response.status_code}")
            logger.info(f"Login response URL: {login_response.url}")
            
            # Step 7: Check for successful login by accessing FPL API
            me_url = f"{self.base_url}/me/"
            logger.info("🔍 Checking login status...")
            
            # Small delay to allow cookie propagation
            import time
            time.sleep(2)
            
            # Try to access user data with fresh headers
            self.session.headers.update({
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            })
            
            me_response = self.session.get(me_url, timeout=10)
            logger.info(f"User data response status: {me_response.status_code}")
            
            if me_response.status_code == 200:
                try:
                    user_data = me_response.json()
                    logger.info(f"User data structure: {list(user_data.keys()) if user_data else 'None'}")
                    
                    # Check if we have valid user data structure
                    if not user_data:
                        logger.error("Empty response from /me/ endpoint")
                        return False, "Login failed - empty response from FPL"
                    
                    if 'player' not in user_data:
                        logger.error(f"No 'player' field in response: {user_data}")
                        return False, "Login failed - invalid response format. Your credentials may be incorrect."
                    
                    if not user_data['player']:
                        logger.error("Player data is empty")
                        return False, "Login failed - no player data found. Check your FPL account status."
                    
                    player_data = user_data['player']
                    logger.info(f"Player data fields: {list(player_data.keys())}")
                    
                    # Extract user information with safe defaults
                    self.current_user = FPLUser(
                        user_id=player_data.get('id', 0),
                        team_id=player_data.get('entry', 0),
                        team_name=player_data.get('name', 'Unknown Team'),
                        first_name=player_data.get('player_first_name', 'User'),
                        last_name=player_data.get('player_last_name', ''),
                        email=email,
                        current_event=player_data.get('current_event', 1),
                        overall_points=player_data.get('summary_overall_points', 0),
                        overall_rank=player_data.get('summary_overall_rank', 0),
                        session_cookies=dict(self.session.cookies)
                    )
                    
                    logger.info(f"✅ Successfully logged in user: {self.current_user.team_name} (ID: {self.current_user.user_id})")
                    return True, f"Welcome back, {self.current_user.first_name}! Team: {self.current_user.team_name}"
                    
                except (KeyError, TypeError, ValueError) as e:
                    logger.error(f"Error parsing user data: {e}")
                    logger.error(f"Raw response: {me_response.text[:500]}...")
                    return False, "Login failed - data parsing error. Please verify your credentials."
                
            elif me_response.status_code == 403:
                logger.error("403 Forbidden - invalid credentials")
                return False, "❌ Invalid email or password. Please check your FPL login credentials."
            elif me_response.status_code == 429:
                logger.error("429 Too Many Requests - rate limited")
                return False, "⏰ Too many login attempts. Please wait 5-10 minutes and try again."
            elif me_response.status_code == 401:
                logger.error("401 Unauthorized - authentication failed")
                return False, "🔐 Authentication failed. Please verify your email and password."
            else:
                logger.error(f"Unexpected status code: {me_response.status_code}")
                logger.error(f"Response text: {me_response.text[:200]}...")
                return False, f"❌ Login failed (Error {me_response.status_code}). FPL may be experiencing issues."
                
        except requests.exceptions.Timeout:
            logger.error("Request timeout")
            return False, "⏰ Connection timeout. Please check your internet connection and try again."
        except requests.exceptions.ConnectionError:
            logger.error("Connection error")
            return False, "🌐 Cannot connect to FPL. Please check your internet connection."
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error during login: {e}")
            return False, f"🌐 Network error: {str(e)}"
        except Exception as e:
            logger.error(f"Unexpected login error: {e}")
            return False, f"❌ Unexpected error: {str(e)}"
    
    def get_user_team(self, gameweek: Optional[int] = None) -> dict[str, Any]:
        """
        Get user's current team for a specific gameweek.
        
        Args:
            gameweek: Specific gameweek (if None, gets current gameweek)
            
        Returns:
            Dictionary with team data
        """
        if not self.current_user:
            raise ValueError("User not logged in")
        
        try:
            # Get current gameweek if not specified
            if gameweek is None:
                gameweek = self.current_user.current_event
            
            # Get team data for the gameweek
            team_url = f"{self.base_url}/entry/{self.current_user.team_id}/event/{gameweek}/picks/"
            response = self.session.get(team_url)
            
            if response.status_code == 200:
                team_data = response.json()
                
                # Get general team info
                entry_url = f"{self.base_url}/entry/{self.current_user.team_id}/"
                entry_response = self.session.get(entry_url)
                entry_data = entry_response.json() if entry_response.status_code == 200 else {}
                
                return {
                    'picks': team_data.get('picks', []),
                    'active_chip': team_data.get('active_chip'),
                    'automatic_subs': team_data.get('automatic_subs', []),
                    'entry_history': team_data.get('entry_history', {}),
                    'entry_info': entry_data,
                    'gameweek': gameweek,
                    'user': self.current_user
                }
            else:
                raise Exception(f"Failed to get team data: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error getting user team: {e}")
            raise
    
    def get_user_transfers(self) -> list[dict[str, Any]]:
        """Get user's transfer history for current season."""
        if not self.current_user:
            raise ValueError("User not logged in")
        
        try:
            transfers_url = f"{self.base_url}/entry/{self.current_user.team_id}/transfers/"
            response = self.session.get(transfers_url)
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"Failed to get transfers: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error getting transfers: {e}")
            raise
    
    def get_user_history(self) -> dict[str, Any]:
        """Get user's season history and performance."""
        if not self.current_user:
            raise ValueError("User not logged in")
        
        try:
            history_url = f"{self.base_url}/entry/{self.current_user.team_id}/history/"
            response = self.session.get(history_url)
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"Failed to get history: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error getting user history: {e}")
            raise
    
    def get_available_transfers(self) -> dict[str, Any]:
        """Get information about available transfers and costs."""
        if not self.current_user:
            raise ValueError("User not logged in")
        
        try:
            # Get current team to check transfer status
            team_data = self.get_user_team()
            transfers = self.get_user_transfers()
            
            # Calculate free transfers available
            current_gw = self.current_user.current_event
            
            # Count transfers made this gameweek
            current_gw_transfers = [
                t for t in transfers 
                if t.get('event') == current_gw
            ]
            
            transfers_made = len(current_gw_transfers)
            free_transfers = max(0, 1 - transfers_made)  # Simplified - normally more complex
            
            return {
                'free_transfers': free_transfers,
                'transfers_made_this_gw': transfers_made,
                'transfer_cost': 4 if transfers_made >= 1 else 0,
                'bank': team_data.get('entry_history', {}).get('bank', 0) / 10,  # Convert to millions
                'total_value': team_data.get('entry_history', {}).get('value', 0) / 10
            }
            
        except Exception as e:
            logger.error(f"Error getting transfer info: {e}")
            raise
    
    def logout(self):
        """Logout and clear session."""
        self.current_user = None
        self.session.cookies.clear()
        logger.info("User logged out successfully")
    
    def is_logged_in(self) -> bool:
        """Check if user is currently logged in."""
        return self.current_user is not None
    
    def get_user_info(self) -> Optional[FPLUser]:
        """Get current user information."""
        return self.current_user
