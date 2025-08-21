"""
Test script to verify FPL API connection.
"""
import requests
import json

def test_fpl_api():
    """Test basic FPL API connectivity."""
    
    # Test bootstrap-static endpoint (main data)
    url = "https://fantasy.premierleague.com/api/bootstrap-static/"
    
    try:
        print("Testing FPL API connection...")
        response = requests.get(url, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            # Check what data we get
            print(f"✅ API Connection Successful!")
            print(f"📊 Players found: {len(data.get('elements', []))}")
            print(f"🏆 Teams found: {len(data.get('teams', []))}")
            print(f"📅 Events found: {len(data.get('events', []))}")
            
            # Show sample player
            if data.get('elements'):
                sample_player = data['elements'][0]
                print(f"\n📝 Sample Player: {sample_player.get('web_name')} - £{sample_player.get('now_cost', 0)/10}m")
                
            # Show sample team
            if data.get('teams'):
                sample_team = data['teams'][0]
                print(f"🏟️ Sample Team: {sample_team.get('name')}")
                
            return True
        else:
            print(f"❌ API Error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        return False

if __name__ == "__main__":
    test_fpl_api()
