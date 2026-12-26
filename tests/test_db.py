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

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["trophies"], 10000)
        self.assertEqual(rows[0]["ranked_elo"], 1000)
        self.assertEqual(rows[0]["rank_name"], "Master")
        self.assertIsNone(rows[0]["ranked_season_id"])

    def test_add_player(self):
        db.add_player("#ME", "You")

        players = db.get_tracked_players()
        
        self.assertEqual(len(players), 1)
        self.assertEqual(players[0]["name"], "You")
        self.assertEqual(players[0]["tag"], "#ME")

    def test_insert_battle_twice(self):
        row = make_row()
        # insert battles return count of how many rows added to db
        self.assertEqual(db.insert_battles([row]), 1)
        self.assertEqual(db.insert_battles([row]), 0)

    def test_insert_empty_battle(self):
        row = []
        self.assertEqual(db.insert_battles(row), 0)

    def test_two_battles(self):
        row1 = make_row("20250825T174003.000Z")
        row2 = make_row()
        rows = [row1, row2]
        self.assertEqual(db.insert_battles(rows), 2)

    def test_insert_player_twice(self):
        # check same name added twice
        db.add_player("#ME", "You")
        db.add_player("#ME", "You")
        players = db.get_tracked_players()
        self.assertEqual(len(players), 1)
        self.assertEqual(players[0]["tag"], "#ME")
        self.assertEqual(players[0]["name"], "You")

        # check different names added, same tag
        db.add_player("#ME", "You")
        db.add_player("#ME", "Youssef")
        players = db.get_tracked_players()
        self.assertEqual(len(players), 1)
        self.assertEqual(players[0]["tag"], "#ME")
        self.assertEqual(players[0]["name"], "Youssef")

    def test_remove_player(self):
        db.add_player("#ME", "You")

        # remove non existent player
        db.remove_player("#OTHER")
        players = db.get_tracked_players()
        self.assertEqual(len(players), 1)

        # remove current player
        db.remove_player("#ME")
        players = db.get_tracked_players()
        self.assertEqual(len(players), 0)

    def test_mark_polled(self):
        db.add_player("#ME", "You")
        players = db.get_tracked_players()
        self.assertIsNone(players[0]["last_polled"])
        db.mark_polled("#ME")
        players = db.get_tracked_players()
        self.assertIsNotNone(players[0]["last_polled"])


    

        
