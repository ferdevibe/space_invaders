import csv
import os
from datetime import datetime

class LocalScoreManager:
    def __init__(self, filename='space_invaders_backup.csv'):
        """Initialize local backup manager"""
        self.filename = filename
        self.backup_dir = "scores_backup"
        self.filepath = os.path.join(self.backup_dir, filename)
        
        # Create backup directory if it doesn't exist
        os.makedirs(self.backup_dir, exist_ok=True)
        
        # Initialize CSV file
        self._init_file()
    
    def _init_file(self):
        """Create CSV file with headers if it doesn't exist"""
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Game', 'Nama', 'WA', 'Skor', 
                                'Sosmed1ID', 'Sosmed2ID', 'Status', 'Online_Sent'])
    
    def save_backup(self, score_data, online_sent=False):
        """Save score to local CSV backup"""
        try:
            # Prepare data for CSV
            csv_data = {
                'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'Game': "Space Invaders",
                'Nama': score_data.get("nama", ""),
                'WA': score_data.get("wa", ""),
                'Skor': score_data.get("skor", "0"),
                'Sosmed1ID': score_data.get("sosmed1id", ""),
                'Sosmed2ID': score_data.get("sosmed2id", ""),
                'Status': score_data.get("status", "UNKNOWN"),
                'Online_Sent': "YES" if online_sent else "NO"
            }
            
            # Append to CSV
            with open(self.filepath, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data.keys())
                writer.writerow(csv_data)
            
            print(f"[BACKUP] Score backed up locally: {score_data.get('nama')} - {score_data.get('skor')}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to backup score: {e}")
            return False
    
    def get_backup_scores(self, limit=50):
        """Get backup scores from CSV"""
        try:
            scores = []
            if os.path.exists(self.filepath):
                with open(self.filepath, 'r', newline='', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        scores.append(row)
            return scores[:limit]
        except:
            return []

# Global instance
local_score_manager = LocalScoreManager()