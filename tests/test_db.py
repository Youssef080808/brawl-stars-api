import db
import unittest
import tempfile
import os
import shutil
from parser import parse_battle

# Builds one valid battle row for insert_battles
def make_row(battle_time="20260825T174003.000Z"):
    entry = {"battleTime": battle_time, "event": {"map": "Ghost Point"},
             "battle": {"mode": "soloShowdown", "type": "ranked", "rank": 1,
                        "players": [{"tag": "#ME", "brawler": {"name": "SIRIUS"}}]}}
    return parse_battle("#ME", entry)

class TestDatabase(unittest.TestCase):

    # creates an empty database in a temp folder
    def setUp(self):
        self.ogPath = db.DB_PATH
        self.folder = tempfile.mkdtemp()
        db.DB_PATH = os.path.join(self.folder, "test.db")
        db.db_init()

    # delete db folder return path to og
    def tearDown(self):
        db.DB_PATH = self.ogPath
        shutil.rmtree(self.folder)

    
    def test_insert_snapshot(self):
        db.insert_snapshot("#ME", {"trophies": 10000, "rankedElo": 1000, "rankedRankName": "Master"})

        conn = db.get_connection()
        rows = conn.execute("SELECT * FROM snapshots WHERE player_tag = ?", ("#ME",)).fetchall()
        conn.close()

        self.assertEqual(rows, 1)
        self.assertEqual(rows["trophies"], 10000)
        self.assertEqual(rows["rankedElo"], 1000)
        self.assertEqual(rows["rankedRankName"], "Master")
