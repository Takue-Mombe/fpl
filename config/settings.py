"""
Core configuration settings for the FPL Manager Assistant.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"

# Create necessary directories
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)
(DATA_DIR / "raw").mkdir(exist_ok=True)
(DATA_DIR / "processed").mkdir(exist_ok=True)

# FPL API endpoints
FPL_API_BASE_URL = "https://fantasy.premierleague.com/api"
FPL_API_ENDPOINTS = {
    "bootstrap_static": f"{FPL_API_BASE_URL}/bootstrap-static/",
    "fixtures": f"{FPL_API_BASE_URL}/fixtures/",
    "player_summary": f"{FPL_API_BASE_URL}/element-summary/{{player_id}}/",
    "manager_info": f"{FPL_API_BASE_URL}/entry/{{manager_id}}/",
    "manager_team": f"{FPL_API_BASE_URL}/my-team/{{manager_id}}/",
    "league_standings": f"{FPL_API_BASE_URL}/leagues-classic/{{league_id}}/standings/",
}

# FPL Authentication
FPL_LOGIN_URL = "https://users.premierleague.com/accounts/login/"
FPL_EMAIL = os.getenv("FPL_EMAIL")
FPL_PASSWORD = os.getenv("FPL_PASSWORD")

# API Rate Limiting
RATE_LIMIT_CALLS = 20  # Number of calls
RATE_LIMIT_PERIOD = 60  # Period in seconds

# Cache settings
CACHE_EXPIRY = 1800  # 30 minutes in seconds
CACHE_DIR = BASE_DIR / ".cache"
CACHE_DIR.mkdir(exist_ok=True)

# Data processing settings
MIN_MINUTES_PLAYED = 60  # Minimum minutes played for form calculation
FORM_WEEKS = 6  # Number of weeks to consider for form calculation
FIXTURE_LOOKAHEAD = 5  # Number of future fixtures to analyze

# Team optimization settings
DEFAULT_BUDGET = 100.0
MAX_PLAYERS_PER_TEAM = 3
FORMATION_CONSTRAINTS = {
    "GK": (1, 1),  # (min, max)
    "DEF": (3, 5),
    "MID": (2, 5),
    "FWD": (1, 3),
}

# Model settings
MODEL_FEATURES = [
    "minutes",
    "goals_scored",
    "assists",
    "clean_sheets",
    "goals_conceded",
    "own_goals",
    "penalties_saved",
    "penalties_missed",
    "yellow_cards",
    "red_cards",
    "saves",
    "bonus",
    "bps",
    "influence",
    "creativity",
    "threat",
    "ict_index",
    "form",
    "points_per_game",
    "selected_by_percent",
    "now_cost",
]

# Visualization settings
TEAM_COLORS = {
    "Arsenal": "#EF0107",
    "Aston Villa": "#95BFE5",
    "Bournemouth": "#DA291C",
    "Brentford": "#e30613",
    "Brighton": "#0057B8",
    "Burnley": "#6C1D45",
    "Chelsea": "#034694",
    "Crystal Palace": "#1B458F",
    "Everton": "#003399",
    "Fulham": "#000000",
    "Liverpool": "#C8102E",
    "Luton": "#F78F1E",
    "Manchester City": "#6CABDD",
    "Manchester United": "#DA291C",
    "Newcastle": "#241F20",
    "Nottingham Forest": "#DD0000",
    "Sheffield United": "#EE2737",
    "Tottenham": "#132257",
    "West Ham": "#7A263A",
    "Wolves": "#FDB913",
}

# Logging settings
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "fpl_manager.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"
