import os
import random
import time
import httpx
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")


def run_simulator(interval_seconds: int = 20) -> None:
    """Send simulated intersection traffic telemetry in a continuous loop."""
    print(f"Starting SignalGrid traffic simulator -> {BASE_URL}")
    while True:
        if random.random() < 0.2:
            payload = {"north": 0, "south": 0, "east": 0, "west": 0}
        else:
            payload = {
                "north": random.randint(1, 35),
                "south": random.randint(1, 35),
                "east": random.randint(1, 35),
                "west": random.randint(1, 35),
            }

        try:
            res = httpx.post(
                f"{BASE_URL}/intersections/INT-01/telemetry",
                json=payload,
                timeout=10,
            )
            print(f"[{res.status_code}] payload={payload} -> {res.text[:120]}")
        except Exception as exc:
            print(f"Request error: {exc}")

        time.sleep(interval_seconds)


if __name__ == "__main__":
    run_simulator()
