"""SQLite database setup and CRUD operations for Shiksha Setu AI 2.0."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import pandas as pd

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "shiksha_setu.db"


@contextmanager
def get_connection(db_path: Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row access and automatic commit/close."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create topics_studied and quiz_attempts tables if they do not exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS topics_studied (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                language TEXT NOT NULL,
                summary_notes TEXT NOT NULL DEFAULT '',
                studied_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                language TEXT NOT NULL,
                score INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                percentage REAL NOT NULL,
                weak_concepts_json TEXT NOT NULL DEFAULT '[]',
                attempted_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS uploaded_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                unit_count INTEGER NOT NULL,
                unit_label TEXT NOT NULL,
                char_count INTEGER NOT NULL,
                content TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
            """
        )


# ---------------------------------------------------------------------------
# Topics Studied CRUD
# ---------------------------------------------------------------------------

def log_topic_studied(
    topic: str,
    difficulty: str,
    language: str,
    summary_notes: str = "",
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Insert a studied topic record into SQLite and return its row id."""
    init_db(db_path)
    timestamp = _utc_now()
    preview = summary_notes.strip()[:400]
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO topics_studied (topic, difficulty, language, summary_notes, studied_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (topic.strip(), difficulty, language, preview, timestamp),
        )
        return int(cursor.lastrowid or 0)


def get_topics_studied(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Return all studied topics ordered newest-first as a Pandas DataFrame."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        return pd.read_sql_query(
            "SELECT id, topic, difficulty, language, summary_notes, studied_at "
            "FROM topics_studied ORDER BY id DESC",
            conn,
        )


def update_topic_notes(
    topic_id: int,
    summary_notes: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> bool:
    """Update notes for a studied topic entry."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE topics_studied SET summary_notes = ? WHERE id = ?",
            (summary_notes.strip()[:400], topic_id),
        )
        return cursor.rowcount > 0


def delete_topic_studied(topic_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Delete a studied topic entry by id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM topics_studied WHERE id = ?", (topic_id,))
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Quiz Attempts CRUD
# ---------------------------------------------------------------------------

def save_quiz_attempt(
    topic: str,
    difficulty: str,
    language: str,
    score: int,
    total_questions: int,
    weak_concepts: list[str] | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Insert a completed quiz attempt and return its row id."""
    init_db(db_path)
    pct = round((score / max(total_questions, 1)) * 100.0, 1)
    timestamp = _utc_now()
    weak_json = json.dumps(weak_concepts or [], ensure_ascii=False)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO quiz_attempts (
                topic, difficulty, language, score, total_questions,
                percentage, weak_concepts_json, attempted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (topic.strip(), difficulty, language, score, total_questions, pct, weak_json, timestamp),
        )
        return int(cursor.lastrowid or 0)


def get_quiz_attempts(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Return all quiz attempts ordered newest-first as a Pandas DataFrame."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        df = pd.read_sql_query(
            "SELECT id, topic, difficulty, language, score, total_questions, "
            "percentage, weak_concepts_json, attempted_at "
            "FROM quiz_attempts ORDER BY id DESC",
            conn,
        )
    if not df.empty:
        df["weak_concepts"] = df["weak_concepts_json"].apply(_decode_json_list)
    return df


def delete_quiz_attempt(attempt_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Delete a quiz attempt by id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM quiz_attempts WHERE id = ?", (attempt_id,))
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Uploaded Study Notes CRUD
# ---------------------------------------------------------------------------

def save_uploaded_note(
    filename: str,
    file_type: str,
    unit_count: int,
    unit_label: str,
    char_count: int,
    content: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Persist an uploaded study-notes document to SQLite."""
    init_db(db_path)
    timestamp = _utc_now()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO uploaded_notes (
                filename, file_type, unit_count, unit_label,
                char_count, content, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (filename.strip(), file_type, int(unit_count), unit_label, int(char_count), content, timestamp),
        )
        return int(cursor.lastrowid or 0)


def get_uploaded_notes(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Return all uploaded study notes ordered newest-first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        return pd.read_sql_query(
            "SELECT id, filename, file_type, unit_count, unit_label, "
            "char_count, content, uploaded_at FROM uploaded_notes ORDER BY id DESC",
            conn,
        )


def get_note_by_id(note_id: int, db_path: Path = DEFAULT_DB_PATH) -> dict[str, object] | None:
    """Fetch a single uploaded note by id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM uploaded_notes WHERE id = ?", (note_id,)
        ).fetchone()
    return dict(row) if row is not None else None


def delete_uploaded_note(note_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Delete an uploaded note by id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM uploaded_notes WHERE id = ?", (note_id,))
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Dashboard Aggregations & Reset
# ---------------------------------------------------------------------------

def get_dashboard_summary(db_path: Path = DEFAULT_DB_PATH) -> dict[str, object]:
    """Compute aggregate metrics and weak topics needing review."""
    topics_df = get_topics_studied(db_path)
    quizzes_df = get_quiz_attempts(db_path)
    notes_df = get_uploaded_notes(db_path)

    total_topics = int(topics_df["topic"].nunique()) if not topics_df.empty else 0
    total_quizzes = int(len(quizzes_df))
    avg_score = round(float(quizzes_df["percentage"].mean()), 1) if not quizzes_df.empty else 0.0

    languages_set: set[str] = set()
    if not topics_df.empty:
        languages_set.update(topics_df["language"].dropna().tolist())
    if not quizzes_df.empty:
        languages_set.update(quizzes_df["language"].dropna().tolist())

    weak_topics_df = pd.DataFrame()
    if not quizzes_df.empty:
        weak_topics_df = (
            quizzes_df.groupby(["topic", "language"], as_index=False)
            .agg(
                attempts=("id", "count"),
                avg_pct=("percentage", "mean"),
                latest_pct=("percentage", "first"),
            )
            .round(1)
        )
        weak_topics_df = weak_topics_df[weak_topics_df["avg_pct"] < 80.0].sort_values(
            "avg_pct", ascending=True
        )

    return {
        "total_topics_learned": total_topics,
        "total_study_logs": int(len(topics_df)),
        "quizzes_taken": total_quizzes,
        "average_score": avg_score,
        "languages_practiced": len(languages_set),
        "notes_uploaded": int(len(notes_df)),
        "weak_topics_df": weak_topics_df,
    }


def reset_all_progress(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Clear topics_studied, quiz_attempts, and uploaded_notes tables."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM topics_studied")
        conn.execute("DELETE FROM quiz_attempts")
        conn.execute("DELETE FROM uploaded_notes")


def _utc_now() -> str:
    """Return formatted UTC timestamp string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _decode_json_list(raw: str) -> list[str]:
    """Safely parse a JSON array string."""
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []
