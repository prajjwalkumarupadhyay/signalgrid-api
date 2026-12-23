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
    """Seeded Flaky Test: two concurrent updates race on the same intersection."""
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
            assert f1.result().status_code == 200
            assert f2.result().status_code == 200

        status = client.get("/intersections/INT-SHARED/status").json()
        # Race assumption
        assert status["green_lane"] == "W"


def test_telemetry_zero_lanes_no_division_by_zero():
    with TestClient(app) as client:
        res = client.post(
            "/intersections/INT-01/telemetry",
            json={"north": 0, "south": 0, "east": 0, "west": 0},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["green_lane"] == "N"
        assert data["timer_seconds"] == 15
        assert data["congestion_ratio"] == 0.0
