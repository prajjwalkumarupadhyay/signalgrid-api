from app.scheduler import compute_signal_plan


def test_congestion_ratio_zero_total_lanes():
    plan = compute_signal_plan({"N": 0, "S": 0, "E": 0, "W": 0})
    assert plan["green_lane"] == "N"  # stable default
    assert plan["timer_seconds"] == 15
    assert plan["congestion_ratio"] == 0.0
