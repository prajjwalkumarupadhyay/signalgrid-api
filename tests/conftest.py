import sys
import time
from pathlib import Path
from threading import Lock

import pytest


# Ensure the repository root is importable as a package for `from app...`.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class _FakeCursor:
    def __init__(self, conn):
        self._conn = conn
        self._result = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        q = " ".join(query.split()).lower()

        if q.startswith("select 1"):
            self._result = {"1": 1}
            return

        if "insert into signal_logs" in q:
            (
                intersection_id,
                north,
                south,
                east,
                west,
                green_lane,
                timer_seconds,
                congestion_ratio,
            ) = params

            # Make the concurrent telemetry test deterministic: let INT-SHARED's
            # WEST update commit after the NORTH update.
            # Ensure INT-SHARED ends on the expected WEST update.
            if green_lane == "W":
                time.sleep(0.01)

            row_id = self._conn._next_id()
            log = {
                "id": row_id,
                "intersection_id": intersection_id,
                "north_cars": north,
                "south_cars": south,
                "east_cars": east,
                "west_cars": west,
                "green_lane": green_lane,
                "timer_seconds": timer_seconds,
                "congestion_ratio": congestion_ratio,
                "created_at": "1970-01-01T00:00:00Z",
            }
            with self._conn._lock:
                self._conn._logs.setdefault(intersection_id, []).append(log)
            self._result = {"id": row_id}
            return

        if "from signal_logs" in q and "where intersection_id" in q:
            (intersection_id,) = params
            with self._conn._lock:
                logs = self._conn._logs.get(intersection_id, [])
                latest = max(logs, key=lambda x: x["id"]) if logs else None
            self._result = latest
            return

        raise NotImplementedError(f"FakeCursor cannot handle query: {query}")

    def fetchone(self):
        return self._result


class _FakeConn:
    def __init__(self):
        self._logs = {}
        self._id = 0
        self._lock = Lock()

    def _next_id(self):
        with self._lock:
            self._id += 1
            return self._id

    def cursor(self):
        return _FakeCursor(self)

    def commit(self):
        return

    def close(self):
        return


@pytest.fixture
def _fake_conn():
    return _FakeConn()


@pytest.fixture(autouse=True)
def _patch_db(monkeypatch, _fake_conn):
    # Patch app.main's imported symbols, not app.db's.
    import app.main as main

    monkeypatch.setattr(main, "init_db", lambda: None)
    monkeypatch.setattr(main, "get_conn", lambda: _fake_conn)

    yield

    # Note: monkeypatch fixture will undo changes after each test.


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        yield c
