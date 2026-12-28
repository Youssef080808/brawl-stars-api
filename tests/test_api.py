import unittest
import api
import os
import db
import tempfile
import shutil
from fastapi.testclient import TestClient
from unittest.mock import patch
import requests
from parser import parse_battle

# Builds one battle row. In soloShowdown: rank 1 = win, 5 = draw, 10 = loss
def make_row(time, rank=1, mode="soloShowdown", brawler="SIRIUS"):
    entry = {"battleTime": time, "event": {"map": "Ghost Point"},
             "battle": {"mode": mode, "type": "ranked", "rank": rank,
                        "players": [{"tag": "#ME", "brawler": {"name": brawler}}]}}
    return parse_battle("#ME", entry)

# Builds the error requests raises when Supercell answers with a bad status
def make_http_error(status):
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(response=response)

class TestApi(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(api.app)
        self.ogPath = db.DB_PATH
        self.folder = tempfile.mkdtemp()
        db.DB_PATH = os.path.join(self.folder, "test.db")
        db.db_init()

    def tearDown(self):
        db.DB_PATH = self.ogPath
        shutil.rmtree(self.folder)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_get_unknown_player(self):
        res = self.client.get("/players/ME")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json()["detail"], "player not tracked")

    def test_get_player(self):
        db.add_player("#ME", "You")
        res = self.client.get("/players/ME")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["tag"], "#ME")
        self.assertEqual(res.json()["name"], "You")
        self.assertIsNone(res.json()["latest"])

    def test_delete_player(self):
        db.add_player("#ME", "You")
        res = self.client.delete("/players/ME")
        self.assertEqual(res.status_code, 204)
        players = db.get_tracked_players()
        self.assertEqual(len(players), 0)

    def test_get_players(self):
        db.add_player("#ME", "You")
        db.add_player("#HIM", "Hey")
        res = self.client.get("/players")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 2)
        players = [(data[0]["tag"], data[0]["name"]), (data[1]["tag"], data[1]["name"])]
        self.assertCountEqual(players, [("#ME", "You"), ("#HIM", "Hey")])

        # /record 

    def test_record_counts(self):
        db.insert_battles([make_row("1", rank=1), make_row("2", rank=1),
                           make_row("3", rank=5), make_row("4", rank=10)])
        res = self.client.get("/players/ME/record")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"wins": 2, "draws": 1, "losses": 1, "total": 4})

    def test_record_no_battles(self):
        res = self.client.get("/players/ME/record")
        self.assertEqual(res.json(), {"wins": 0, "draws": 0, "losses": 0, "total": 0})

    def test_record_mode_filter(self):
        db.insert_battles([make_row("1", mode="soloShowdown"),
                           make_row("2", mode="duoShowdown")])
        res = self.client.get("/players/ME/record", params={"mode": "duoShowdown"})
        self.assertEqual(res.json()["total"], 1)

    # last takes the newest battles first, then filters them
    def test_record_last_applies_before_filter(self):
        db.insert_battles([make_row("1", mode="duoShowdown"),    # oldest
                           make_row("2", mode="soloShowdown"),
                           make_row("3", mode="soloShowdown")])  # newest
        res = self.client.get("/players/ME/record", params={"last": 2, "mode": "duoShowdown"})
        self.assertEqual(res.json()["total"], 0)

    # /brawlers 

    def test_brawlers_sorted_by_win_rate(self):
        db.insert_battles([make_row("1", rank=10, brawler="BO"),
                           make_row("2", rank=1, brawler="BO"),
                           make_row("3", rank=1, brawler="SIRIUS")])
        res = self.client.get("/players/ME/brawlers", params={"min_matches": 1})
        names = [b["brawler"] for b in res.json()]
        self.assertEqual(names, ["SIRIUS", "BO"])   # 100% before 50%

    def test_brawlers_min_matches(self):
        db.insert_battles([make_row("1", brawler="BO"), make_row("2", brawler="BO"),
                           make_row("3", brawler="SIRIUS")])
        res = self.client.get("/players/ME/brawlers", params={"min_matches": 2})
        names = [b["brawler"] for b in res.json()]
        self.assertEqual(names, ["BO"])

    # POST /players (Supercell is mocked)

    @patch("api.poller.fetch_player")
    def test_register_player(self, mock_fetch):
        mock_fetch.return_value = {"name": "You"}
        res = self.client.post("/players", json={"tag": "me"})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json(), {"tag": "#ME", "name": "You"})
        self.assertEqual(len(db.get_tracked_players()), 1)

    @patch("api.poller.fetch_player")
    def test_register_unknown_tag(self, mock_fetch):
        mock_fetch.side_effect = make_http_error(404)
        res = self.client.post("/players", json={"tag": "ME"})
        self.assertEqual(res.status_code, 404)
        self.assertEqual(len(db.get_tracked_players()), 0)

    @patch("api.poller.fetch_player")
    def test_register_supercell_down(self, mock_fetch):
        mock_fetch.side_effect = make_http_error(500)
        res = self.client.post("/players", json={"tag": "ME"})
        self.assertEqual(res.status_code, 502)
        self.assertEqual(len(db.get_tracked_players()), 0)

    

    

        
