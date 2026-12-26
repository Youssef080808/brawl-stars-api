import unittest
import api
import os
import db
import tempfile
import shutil
from fastapi.testclient import TestClient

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

    

        
