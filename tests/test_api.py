from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient

from app.main import app


def test_health():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"


def test_priority_lane_gets_green():
    with TestClient(app) as client:
        res = client.post(
            "/intersections/INT-MAIN/telemetry",
            json={"north": 4, "south": 8, "east": 22, "west": 3},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["green_lane"] == "E"
        assert data["timer_seconds"] == 54


def test_parallel_telemetry_latest_status():
    """Concurrent updates should result in status matching one of the ingested payloads."""
    with TestClient(app) as client:
        def send_north():
            return client.post(
                "/intersections/INT-SHARED/telemetry",
                json={"north": 30, "south": 2, "east": 1, "west": 1},
            )

        def send_west():
            return client.post(
                "/intersections/INT-SHARED/telemetry",
                json={"north": 1, "south": 2, "east": 1, "west": 40},
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(send_north)
            f2 = pool.submit(send_west)
            res1 = f1.result()
            res2 = f2.result()
            assert res1.status_code == 200
            assert res2.status_code == 200

        status = client.get("/intersections/INT-SHARED/status").json()
        assert status["green_lane"] in {res1.json()["green_lane"], res2.json()["green_lane"]}


def test_latest_status_reflects_last_sequential_update():
    with TestClient(app) as client:
        res_north = client.post(
            "/intersections/INT-SEQ/telemetry",
            json={"north": 30, "south": 2, "east": 1, "west": 1},
        )
        assert res_north.status_code == 200

        res_west = client.post(
            "/intersections/INT-SEQ/telemetry",
            json={"north": 1, "south": 2, "east": 1, "west": 40},
        )
        assert res_west.status_code == 200

        status = client.get("/intersections/INT-SEQ/status").json()
        assert status["green_lane"] == "W"
