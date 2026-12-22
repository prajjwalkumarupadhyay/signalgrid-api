import logging
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.db import get_conn, init_db
from app.scheduler import compute_signal_plan

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("signalgrid.log"),
        logging.StreamHandler(),
    ],
)


logger = logging.getLogger("signalgrid")

app = FastAPI(title="SignalGrid API")


class TelemetryPayload(BaseModel):
    north: int
    south: int
    east: int
    west: int
    emergency_lane: Optional[str] = None

@app.on_event("startup")
def on_startup() -> None:
    init_db()

@app.get("/health")
def health() -> dict:
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
        conn.close()
        return {"status": "ok"}
    except:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.post("/intersections/{intersection_id}/telemetry")
def ingest_telemetry(intersection_id: str, payload: TelemetryPayload) -> dict:
    try:
        lanes={
            "N": payload.north,
            "S": payload.south,
            "E": payload.east,
            "W": payload.west,
            }
        plan = compute_signal_plan(lanes, payload.emergency_lane)

        conn=get_conn()
        try:        
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO signal_logs (
                        intersection_id, north_cars, south_cars, east_cars, west_cars,
                        green_lane, timer_seconds, congestion_ratio
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id; 
                    """,
                    (
                        intersection_id,
                        payload.north,
                        payload.south,
                        payload.east,
                        payload.west,
                        plan["green_lane"],
                        plan["timer_seconds"],
                        plan["congestion_ratio"],
                        ),
                )
                row=cur.fetchone()
            conn.commit()
        finally:
            conn.close()
        return {"id": row["id"], "intersection_id": intersection_id, **plan}
    except Exception as exc:
        logger.exception("Telemetry failed for %s: %s", intersection_id, exc)
        raise HTTPException(status_code=500, detail=str(exc))

@app.get("/intersections/{intersection_id}/status")
def get_status(intersection_id: str) -> dict:
    conn=get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT intersection_id, green_lane, timer_seconds, congestion_ratio, created_at
                FROM signal_logs
                WHERE intersection_id = %s
                ORDER BY id DESC
                LIMIT 1;
                """,
                (intersection_id,),
            )
            row = cur.fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Intersection not found")
    return dict(row)
