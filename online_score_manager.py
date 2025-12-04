import requests
import json
import time

class OnlineScoreManager:
    def __init__(self, url=None):
        """Initialize online score manager with Google Apps Script URL"""
        self.url = url or "https://script.google.com/macros/s/AKfycbwc-W8LzhZEsySWBSY-skmOaZ-173OLcsLg1PgGqsJA23L9GlahC6ykBbMG0t966MuhWw/exec"
        self.timeout = 10  # seconds
        
    def send_score(self, score_data):
        """
        Send score data to Google Apps Script via POST request
        
        Expected format:
        {
            "game": "Space Invaders",
            "nama": "Player Name",
            "wa": "08123456789",
            "skor": "1000",
            "sosmed1id": "instagram_id",
            "sosmed2id": "tiktok_id"
        }
        """
        try:
            # Prepare the data
            data = {
                "game": "Space Invaders",
                "nama": score_data.get("nama", "Anonymous"),
                "wa": score_data.get("wa", ""),
                "skor": str(score_data.get("skor", "0")),
                "sosmed1id": score_data.get("sosmed1id", ""),
                "sosmed2id": score_data.get("sosmed2id", "")
            }
            
            # Send POST request
            print(f"[ONLINE] Sending score to: {self.url}")
            print(f"[ONLINE] Data: {data}")
            
            response = requests.post(
                self.url,
                data=json.dumps(data),
                headers={'Content-Type': 'application/json'},
                timeout=self.timeout
            )
            
            # Check response
            if response.status_code == 200:
                print(f"[SUCCESS] Score sent successfully!")
                print(f"[RESPONSE] {response.text}")
                return True
            else:
                print(f"[ERROR] Failed to send score. Status: {response.status_code}")
                print(f"[RESPONSE] {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            print("[ERROR] Request timeout. Server took too long to respond.")
            return False
        except requests.exceptions.ConnectionError:
            print("[ERROR] Connection error. Check your internet connection.")
            return False
        except Exception as e:
            print(f"[ERROR] Failed to send score: {str(e)}")
            return False
    
    def test_connection(self):
        """Test if the server is reachable"""
        try:
            response = requests.get(self.url, timeout=5)
            return response.status_code == 200
        except:
            return False

# Global instance
online_score_manager = OnlineScoreManager()