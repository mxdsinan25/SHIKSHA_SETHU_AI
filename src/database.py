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
    """Create users, topics_studied, quiz_attempts, and uploaded_notes tables."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                security_question TEXT NOT NULL,
                security_answer_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS topics_studied (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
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
                user_id INTEGER NOT NULL DEFAULT 1,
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
                user_id INTEGER NOT NULL DEFAULT 1,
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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id INTEGER PRIMARY KEY,
                preset_name TEXT NOT NULL,
                primary_color TEXT NOT NULL,
                secondary_color TEXT NOT NULL,
                bg_color TEXT NOT NULL,
                sidebar_color TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        # Safe schema migration for pre-existing databases without user_id.
        for table in ("topics_studied", "quiz_attempts", "uploaded_notes"):
            cols = {
                row["name"]
                for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
            }
            if "user_id" not in cols:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1"
                )
        # Clean up any legacy duplicate saved-note rows per user and filename.
        conn.execute(
            """
            DELETE FROM uploaded_notes
            WHERE id NOT IN (
                SELECT MAX(id)
                FROM uploaded_notes
                GROUP BY user_id, LOWER(TRIM(filename))
            )
            """
        )


# ---------------------------------------------------------------------------
# User Accounts CRUD
# ---------------------------------------------------------------------------

def create_user_record(
    *,
    full_name: str,
    username: str,
    password_hash: str,
    security_question: str,
    security_answer_hash: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Insert a new end-user account and return its user id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (
                full_name, username, password_hash,
                security_question, security_answer_hash, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                full_name.strip(),
                username.strip().lower(),
                password_hash,
                security_question.strip(),
                security_answer_hash,
                _utc_now(),
            ),
        )
        return int(cursor.lastrowid or 0)


def find_user_by_identifier(
    identifier: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    """Look up a user by case-insensitive username or exact full name."""
    init_db(db_path)
    cleaned = identifier.strip().lower()
    if not cleaned:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM users
            WHERE LOWER(username) = ? OR LOWER(full_name) = ?
            LIMIT 1
            """,
            (cleaned, cleaned),
        ).fetchone()
    return dict(row) if row is not None else None


def update_user_password(
    user_id: int,
    new_password_hash: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> bool:
    """Update a user's hashed password."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_password_hash, user_id),
        )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# User Theme Preferences CRUD
# ---------------------------------------------------------------------------

def save_user_theme(
    *,
    user_id: int,
    preset_name: str,
    primary_color: str,
    secondary_color: str,
    bg_color: str,
    sidebar_color: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    """Persist an end-user's custom colour theme in SQLite."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO user_preferences (
                user_id, preset_name, primary_color, secondary_color,
                bg_color, sidebar_color, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                preset_name = excluded.preset_name,
                primary_color = excluded.primary_color,
                secondary_color = excluded.secondary_color,
                bg_color = excluded.bg_color,
                sidebar_color = excluded.sidebar_color,
                updated_at = excluded.updated_at
            """,
            (user_id, preset_name, primary_color, secondary_color, bg_color, sidebar_color, _utc_now()),
        )


def get_user_theme(
    user_id: int,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, str] | None:
    """Fetch saved theme colours for a user, if any."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT preset_name, primary_color, secondary_color, bg_color, sidebar_color "
            "FROM user_preferences WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row is not None else None


# ---------------------------------------------------------------------------
# Topics Studied CRUD
# ---------------------------------------------------------------------------

def log_topic_studied(
    topic: str,
    difficulty: str,
    language: str,
    summary_notes: str = "",
    user_id: int = 1,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Insert a studied topic record into SQLite and return its row id."""
    init_db(db_path)
    timestamp = _utc_now()
    preview = summary_notes.strip()[:400]
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO topics_studied (user_id, topic, difficulty, language, summary_notes, studied_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, topic.strip(), difficulty, language, preview, timestamp),
        )
        return int(cursor.lastrowid or 0)


def get_topics_studied(
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """Return studied topics ordered newest-first as a Pandas DataFrame."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            return pd.read_sql_query(
                "SELECT id, user_id, topic, difficulty, language, summary_notes, studied_at "
                "FROM topics_studied ORDER BY id DESC",
                conn,
            )
        return pd.read_sql_query(
            "SELECT id, user_id, topic, difficulty, language, summary_notes, studied_at "
            "FROM topics_studied WHERE user_id = ? ORDER BY id DESC",
            conn,
            params=(user_id,),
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


def delete_topic_studied(
    topic_id: int,
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> bool:
    """Delete a studied topic entry by id (optionally scoped to user_id)."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            cursor = conn.execute("DELETE FROM topics_studied WHERE id = ?", (topic_id,))
        else:
            cursor = conn.execute(
                "DELETE FROM topics_studied WHERE id = ? AND user_id = ?",
                (topic_id, user_id),
            )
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
    user_id: int = 1,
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
                user_id, topic, difficulty, language, score, total_questions,
                percentage, weak_concepts_json, attempted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, topic.strip(), difficulty, language, score, total_questions, pct, weak_json, timestamp),
        )
        return int(cursor.lastrowid or 0)


def get_quiz_attempts(
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """Return quiz attempts ordered newest-first as a Pandas DataFrame."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            df = pd.read_sql_query(
                "SELECT id, user_id, topic, difficulty, language, score, total_questions, "
                "percentage, weak_concepts_json, attempted_at "
                "FROM quiz_attempts ORDER BY id DESC",
                conn,
            )
        else:
            df = pd.read_sql_query(
                "SELECT id, user_id, topic, difficulty, language, score, total_questions, "
                "percentage, weak_concepts_json, attempted_at "
                "FROM quiz_attempts WHERE user_id = ? ORDER BY id DESC",
                conn,
                params=(user_id,),
            )
    if not df.empty:
        df["weak_concepts"] = df["weak_concepts_json"].apply(_decode_json_list)
    return df


def delete_quiz_attempt(
    attempt_id: int,
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> bool:
    """Delete a quiz attempt by id (optionally scoped to user_id)."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            cursor = conn.execute("DELETE FROM quiz_attempts WHERE id = ?", (attempt_id,))
        else:
            cursor = conn.execute(
                "DELETE FROM quiz_attempts WHERE id = ? AND user_id = ?",
                (attempt_id, user_id),
            )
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
    user_id: int = 1,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Persist an uploaded study-notes document once per user (updating if re-uploaded)."""
    init_db(db_path)
    timestamp = _utc_now()
    clean_name = filename.strip()
    with get_connection(db_path) as conn:
        existing = conn.execute(
            """
            SELECT id FROM uploaded_notes
            WHERE user_id = ? AND LOWER(TRIM(filename)) = LOWER(?)
            ORDER BY id DESC LIMIT 1
            """,
            (user_id, clean_name),
        ).fetchone()

        if existing is not None:
            note_id = int(existing["id"])
            conn.execute(
                """
                UPDATE uploaded_notes
                SET filename = ?, file_type = ?, unit_count = ?, unit_label = ?,
                    char_count = ?, content = ?, uploaded_at = ?
                WHERE id = ?
                """,
                (
                    clean_name,
                    file_type,
                    int(unit_count),
                    unit_label,
                    int(char_count),
                    content,
                    timestamp,
                    note_id,
                ),
            )
            return note_id

        cursor = conn.execute(
            """
            INSERT INTO uploaded_notes (
                user_id, filename, file_type, unit_count, unit_label,
                char_count, content, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                clean_name,
                file_type,
                int(unit_count),
                unit_label,
                int(char_count),
                content,
                timestamp,
            ),
        )
        return int(cursor.lastrowid or 0)


def get_uploaded_notes(
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """Return uploaded study notes ordered newest-first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            return pd.read_sql_query(
                "SELECT id, user_id, filename, file_type, unit_count, unit_label, "
                "char_count, content, uploaded_at FROM uploaded_notes ORDER BY id DESC",
                conn,
            )
        return pd.read_sql_query(
            "SELECT id, user_id, filename, file_type, unit_count, unit_label, "
            "char_count, content, uploaded_at FROM uploaded_notes "
            "WHERE user_id = ? ORDER BY id DESC",
            conn,
            params=(user_id,),
        )


def get_note_by_id(
    note_id: int,
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, object] | None:
    """Fetch a single uploaded note by id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            row = conn.execute(
                "SELECT * FROM uploaded_notes WHERE id = ?", (note_id,)
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM uploaded_notes WHERE id = ? AND user_id = ?",
                (note_id, user_id),
            ).fetchone()
    return dict(row) if row is not None else None


def delete_uploaded_note(
    note_id: int,
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> bool:
    """Delete an uploaded note by id."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if user_id is None:
            cursor = conn.execute("DELETE FROM uploaded_notes WHERE id = ?", (note_id,))
        else:
            cursor = conn.execute(
                "DELETE FROM uploaded_notes WHERE id = ? AND user_id = ?",
                (note_id, user_id),
            )
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Dashboard Aggregations & Reset
# ---------------------------------------------------------------------------

def get_dashboard_summary(
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, object]:
    """Compute aggregate metrics and weak topics needing review."""
    topics_df = get_topics_studied(user_id=user_id, db_path=db_path)
    quizzes_df = get_quiz_attempts(user_id=user_id, db_path=db_path)
    notes_df = get_uploaded_notes(user_id=user_id, db_path=db_path)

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


def reset_all_progress(
    user_id: int | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    """Clear topics_studied, quiz_attempts, and uploaded_notes (for a user or all)."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        for table in ("topics_studied", "quiz_attempts", "uploaded_notes"):
            if user_id is None:
                conn.execute(f"DELETE FROM {table}")
            else:
                conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))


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
