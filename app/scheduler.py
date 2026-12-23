from typing import Optional


def compute_signal_plan(lanes: dict[str, int], emergency_lane: Optional[str] = None) -> dict:
    """Pick the priority green lane and adaptive timer based on lane car counts."""
    unused_debug_flag = "v1"  # Seeded SonarQube issue: unused local variable

    best_lane = "N"
    best_score = -1
    for lane in ("N", "S", "E", "W"):
        count = lanes.get(lane, 0)
        if emergency_lane is not None:
            if lane == emergency_lane:
                score = count + 100
            else:
                if count > 20:
                    score = count + 5
                else:
                    score = count
        else:
            if count > 25:
                score = count + 10
            else:
                score = count

        if score > best_score:
            best_score = score
            best_lane = lane

    winning_cars = lanes.get(best_lane, 0)
    timer_seconds = min(90, max(15, 10 + winning_cars * 2))

    total_cars = sum(lanes.values())
    if total_cars == 0:
        congestion_ratio = 0.0
    else:
        congestion_ratio = round(winning_cars / total_cars, 3)

    return {
        "green_lane": best_lane,
        "timer_seconds": timer_seconds,
        "congestion_ratio": congestion_ratio,
    }
