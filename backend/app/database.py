"""Local SQLite storage for scripts, approvals, and rendered videos."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

from script_generator import Scene, VideoScript


DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "agent.db"


def get_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS scripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                script_json TEXT NOT NULL,
                brand_approved INTEGER NOT NULL,
                approval_status TEXT NOT NULL,
                video_path TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS script_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                script_id INTEGER NOT NULL,
                feedback TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (script_id) REFERENCES scripts(id)
            )
            """
        )


def save_script(script: VideoScript, brand_approved: bool) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO scripts
                (topic, script_json, brand_approved, approval_status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                script.topic,
                json.dumps(script, default=lambda item: item.__dict__),
                int(brand_approved),
                "PENDING_APPROVAL" if brand_approved else "NEEDS_REVIEW",
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        return int(cursor.lastrowid)


def update_script_status(
    script_id: int,
    status: str,
    video_path: Path | None = None,
) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE scripts
            SET approval_status = ?, video_path = COALESCE(?, video_path)
            WHERE id = ?
            """,
            (status, str(video_path) if video_path else None, script_id),
        )


def get_script(script_id: int) -> tuple[VideoScript, bool, str] | None:
    """Load a stored script and its approval metadata from SQLite."""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT script_json, brand_approved, approval_status
            FROM scripts
            WHERE id = ?
            """,
            (script_id,),
        ).fetchone()

    if row is None:
        return None

    data = json.loads(row["script_json"])
    script = VideoScript(
        topic=data["topic"],
        title=data["title"],
        hook=data["hook"],
        scenes=[Scene(**scene) for scene in data["scenes"]],
        call_to_action=data["call_to_action"],
    )
    return script, bool(row["brand_approved"]), row["approval_status"]


def save_feedback(script_id: int, feedback: str) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO script_feedback (script_id, feedback, created_at)
            VALUES (?, ?, ?)
            """,
            (script_id, feedback, datetime.now(timezone.utc).isoformat()),
        )


def count_scripts() -> int:
    with get_connection() as connection:
        row = connection.execute("SELECT COUNT(*) AS total FROM scripts").fetchone()
        return int(row["total"])


def recent_scripts(limit: int = 10) -> list[sqlite3.Row]:
    with get_connection() as connection:
        return list(
            connection.execute(
                """
                SELECT id, topic, approval_status, video_path, created_at
                FROM scripts
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        )


def topic_already_used(topic: str) -> bool:
    normalized = re.sub(r"\s+", " ", topic.strip().lower())
    with get_connection() as connection:
        rows = connection.execute("SELECT topic FROM scripts").fetchall()
    return any(
        re.sub(r"\s+", " ", row["topic"].strip().lower()) == normalized
        for row in rows
    )
