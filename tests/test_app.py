import os
import tempfile
import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app
from app.recommender import recommend

class MovieTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_db = os.environ.get("MOVIE_DB")
        os.environ["MOVIE_DB"] = self.temp.name + "/test.sqlite3"
        self.context = TestClient(app)
        self.client = self.context.__enter__()
        self.header = {"X-Profile-Id": str(uuid4())}

    def tearDown(self):
        self.context.__exit__(None, None, None)
        if self.old_db is None:
            os.environ.pop("MOVIE_DB", None)
        else:
            os.environ["MOVIE_DB"] = self.old_db
        self.temp.cleanup()

    def patch(self, movie_id, values):
        return self.client.patch(f"/api/movies/{movie_id}", headers=self.header, json=values)

    def recs(self):
        return self.client.get("/api/recommendations", headers=self.header).json()

    def test_catalog_and_frontend(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(len(self.client.get("/api/movies", headers=self.header).json()), 24)
        self.assertEqual(self.client.get("/api/movies/999", headers=self.header).status_code, 404)

    def test_rating_changes_recommendations(self):
        self.assertEqual(self.patch(1, {"rating": 5, "watched": True}).status_code, 200)
        data = self.recs()
        self.assertGreater(data["affinity"]["Science Fiction"], 0)
        self.assertNotIn(1, [m["id"] for m in data["movies"]])
        self.assertIn("Science Fiction", data["movies"][0]["genres"])
        self.assertEqual(self.patch(1, {"rating": 1}).status_code, 200)
        self.assertLess(self.recs()["affinity"]["Science Fiction"], 0)
        self.assertEqual(self.patch(1, {"rating": None, "watched": False}).status_code, 200)
        self.assertEqual(self.recs()["affinity"], {})

    def test_weak_watched_and_comment_sentiment(self):
        self.patch(1, {"watched": True, "comment": "I disliked it"})
        self.assertGreater(self.recs()["affinity"]["Science Fiction"], 0)
        self.assertLess(self.recs()["affinity"]["Science Fiction"], 0.1)
        self.assertNotIn(1, [m["id"] for m in self.recs()["movies"]])
        state = self.client.get("/api/movies/1", headers=self.header).json()["state"]
        self.assertEqual(state["comment"], "I disliked it")
        self.patch(1, {"comment_sentiment": "negative"})
        self.assertLess(self.recs()["affinity"]["Science Fiction"], 0)

    def test_dwell_is_weak_capped_and_idempotent(self):
        session = str(uuid4())
        event = {"event_id": str(uuid4()), "session_id": session, "seconds": 15}
        for _ in range(2):
            self.assertEqual(self.client.post("/api/movies/1/dwell", headers=self.header, json=event).status_code, 200)
        self.assertAlmostEqual(self.recs()["affinity"]["Science Fiction"], 0.021, places=3)
        for _ in range(25):
            self.client.post("/api/movies/1/dwell", headers=self.header,
                             json={**event, "event_id": str(uuid4())})
        self.assertAlmostEqual(self.recs()["affinity"]["Science Fiction"], 0.333, places=3)
        self.patch(1, {"rating": 1})
        self.assertLess(self.recs()["affinity"]["Science Fiction"], 0)
        self.assertEqual(self.client.delete("/api/dwell", headers=self.header).status_code, 200)

    def test_watchlist_profile_isolation_and_reset(self):
        self.patch(2, {"watchlist": True})
        self.assertGreater(self.recs()["affinity"]["Mystery"], 0)
        other = {"X-Profile-Id": str(uuid4())}
        self.assertEqual(self.client.get("/api/recommendations", headers=other).json()["affinity"], {})
        self.client.delete("/api/profile", headers=self.header)
        self.assertEqual(self.recs()["affinity"], {})

    def test_validation(self):
        self.assertEqual(self.patch(1, {"rating": 6}).status_code, 422)
        self.assertEqual(self.patch(1, {"comment": None}).status_code, 422)
        self.assertEqual(self.client.get("/api/movies").status_code, 422)

if __name__ == "__main__":
    unittest.main()
