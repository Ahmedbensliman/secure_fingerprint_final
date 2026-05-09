"""
Storage Manager for Fingerprint Templates - SQLite

Role: Persist encrypted templates in SQLite database
Technology: Python sqlite3 + SQLite
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path


class StorageManager:
    """Manages CRUD operations for encrypted fingerprint templates in SQLite."""

    def __init__(self, db_path: str = "secure_fingerprint/database/fingerprints.db"):
        """Initialize storage manager and create tables if needed."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_tables()

    def _get_connection(self) -> sqlite3.Connection:
        """Open and return a SQLite connection with row_factory set."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _create_tables(self) -> None:
        """Create fingerprint_templates table and indexes if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fingerprint_templates (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id            TEXT NOT NULL UNIQUE,
                encrypted_template TEXT NOT NULL,
                n_minutiae         INTEGER,
                kind_ratio         REAL,
                template_version   TEXT DEFAULT '1.0',
                created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                metadata           TEXT
            )
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_user_id
            ON fingerprint_templates(user_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at
            ON fingerprint_templates(created_at)
        """)
        conn.commit()
        conn.close()

    # ── CREATE ───────────────────────────────────────────────────────────────

    def save_template(
        self,
        user_id: str,
        encrypted_template: str,
        n_minutiae: int | None = None,
        kind_ratio: float | None = None,
        template_version: str = "1.0",
        metadata: dict | None = None,
    ) -> int:
        """Insert a new encrypted template; raises ValueError if user_id exists."""
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO fingerprint_templates
                    (user_id, encrypted_template, n_minutiae, kind_ratio,
                     template_version, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    encrypted_template,
                    n_minutiae,
                    kind_ratio,
                    template_version,
                    json.dumps(metadata) if metadata else None,
                ),
            )
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError(f"User '{user_id}' already exists. Use update_template().")
        finally:
            conn.close()

    # ── READ ─────────────────────────────────────────────────────────────────

    def get_template(self, user_id: str) -> dict | None:
        """Return template dict for user_id, or None if not found."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM fingerprint_templates WHERE user_id = ?", (user_id,)
        )
        row = cursor.fetchone()
        conn.close()
        return self._row_to_dict(row) if row else None

    def get_template_by_id(self, record_id: int) -> dict | None:
        """Return template dict by database record ID, or None if not found."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fingerprint_templates WHERE id = ?", (record_id,))
        row = cursor.fetchone()
        conn.close()
        return self._row_to_dict(row) if row else None

    def get_all_templates(self) -> list[dict]:
        """Return all templates ordered by creation date descending."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fingerprint_templates ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def search_templates(self, **filters) -> list[dict]:
        """Filter templates by user_id, min/max minutiae, after/before date."""
        conn = self._get_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM fingerprint_templates WHERE 1=1"
        params = []

        if filters.get("user_id"):
            query += " AND user_id LIKE ?"
            params.append(f"%{filters['user_id']}%")
        if "min_minutiae" in filters:
            query += " AND n_minutiae >= ?"
            params.append(filters["min_minutiae"])
        if "max_minutiae" in filters:
            query += " AND n_minutiae <= ?"
            params.append(filters["max_minutiae"])
        if "after_date" in filters:
            query += " AND created_at > ?"
            params.append(filters["after_date"])
        if "before_date" in filters:
            query += " AND created_at < ?"
            params.append(filters["before_date"])

        query += " ORDER BY created_at DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    # ── UPDATE ────────────────────────────────────────────────────────────────

    def update_template(
        self,
        user_id: str,
        encrypted_template: str,
        n_minutiae: int | None = None,
        kind_ratio: float | None = None,
        metadata: dict | None = None,
    ) -> bool:
        """Update an existing template; returns True if found and updated."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE fingerprint_templates
            SET encrypted_template = ?,
                n_minutiae         = ?,
                kind_ratio         = ?,
                metadata           = ?,
                updated_at         = ?
            WHERE user_id = ?
            """,
            (
                encrypted_template,
                n_minutiae,
                kind_ratio,
                json.dumps(metadata) if metadata else None,
                datetime.now().isoformat(),
                user_id,
            ),
        )
        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()
        return updated

    # ── DELETE ────────────────────────────────────────────────────────────────

    def delete_template(self, user_id: str) -> bool:
        """Delete template by user_id; returns True if found and deleted."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM fingerprint_templates WHERE user_id = ?", (user_id,)
        )
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted

    def delete_all_templates(self) -> int:
        """Delete every template row; returns count deleted."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM fingerprint_templates")
        conn.commit()
        count = cursor.rowcount
        conn.close()
        return count

    # ── UTILITY ───────────────────────────────────────────────────────────────

    def template_exists(self, user_id: str) -> bool:
        """Return True if a template for user_id exists in the database."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) as count FROM fingerprint_templates WHERE user_id = ?",
            (user_id,),
        )
        exists = cursor.fetchone()["count"] > 0
        conn.close()
        return exists

    def get_stats(self) -> dict:
        """Return aggregate statistics over all stored templates."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM fingerprint_templates")
        total = cursor.fetchone()["count"]

        cursor.execute(
            "SELECT AVG(n_minutiae) as avg, MIN(kind_ratio) as mn, "
            "MAX(kind_ratio) as mx, AVG(kind_ratio) as av "
            "FROM fingerprint_templates"
        )
        row = cursor.fetchone()
        conn.close()

        return {
            "total_templates": total,
            "avg_minutiae": row["avg"],
            "min_kind_ratio": row["mn"],
            "max_kind_ratio": row["mx"],
            "avg_kind_ratio": row["av"],
        }

    def _row_to_dict(self, row: sqlite3.Row) -> dict:
        """Convert sqlite3.Row to plain dict, parsing JSON metadata field."""
        d = dict(row)
        if d.get("metadata"):
            try:
                d["metadata"] = json.loads(d["metadata"])
            except json.JSONDecodeError:
                d["metadata"] = {}
        return d
