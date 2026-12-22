import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()


def get_conn():
    """Return a PostgreSQL connection using DATABASE_URL from .env."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set in .env")
    return psycopg2.connect(database_url, cursor_factory=RealDictCursor)


def init_db() -> None:
    """Create the signal_logs table in PostgreSQL if it does not exist."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS signal_logs (
                    id SERIAL PRIMARY KEY,
                    intersection_id TEXT NOT NULL,
                    north_cars INTEGER NOT NULL,
                    south_cars INTEGER NOT NULL,
                    east_cars INTEGER NOT NULL,
                    west_cars INTEGER NOT NULL,
                    green_lane TEXT NOT NULL,
                    timer_seconds INTEGER NOT NULL,
                    congestion_ratio REAL NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT NOW()
                );
                """
            )
        conn.commit()
    finally:
        conn.close()
