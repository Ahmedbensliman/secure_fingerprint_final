"""
Storage Manager for Fingerprint Templates - MariaDB

Role: Persist encrypted templates in MariaDB database
Technology: Python pymysql + MariaDB
"""

import json
import pymysql
from datetime import datetime


class StorageManager:
    """Manages CRUD operations for encrypted fingerprint templates in MariaDB."""

    def __init__(
        self,
        host: str = "localhost",
        user: str = "root",
        password: str = "",
        port: int = 3306,
        database: str = "secure_fingerprint",
    ):
        """Initialize storage manager and create database/tables if needed."""
        self.host = host
        self.user = user
        self.password = password
        self.port = port
        self.database = database
        
        # Create database if it doesn't exist
        self._create_database()
        # Create tables
        self._create_tables()

    def _get_connection(self) -> pymysql.Connection:
        """Open and return a MariaDB connection."""
        return pymysql.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            port=self.port,
            database=self.database,
            charset="utf8mb4",
        )

    def _create_database(self) -> None:
        """Create the database if it doesn't exist."""
        try:
            conn = pymysql.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                port=self.port,
                charset="utf8mb4",
            )
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            raise RuntimeError(f"Failed to create database: {e}")

    def _create_tables(self) -> None:
        """Create users and fingerprint_templates tables with proper relationships."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Create users table first (security: username → user ID mapping)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id                 INT AUTO_INCREMENT PRIMARY KEY,
                    username           VARCHAR(255) NOT NULL UNIQUE,
                    display_name       VARCHAR(255),
                    created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_username (username)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)

            # Create fingerprint_templates with FK to users (security: templates → user ID)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fingerprint_templates (
                    id                 INT AUTO_INCREMENT PRIMARY KEY,
                    user_id            INT NOT NULL,
                    encrypted_template LONGTEXT NOT NULL,
                    n_minutiae         INT,
                    kind_ratio         FLOAT,
                    finger_label       VARCHAR(50) DEFAULT 'unknown',
                    template_version   VARCHAR(10) DEFAULT '1.0',
                    created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at         DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    metadata           JSON,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_created_at (created_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)

            conn.commit()
        finally:
            cursor.close()
            conn.close()

    # ── USER MANAGEMENT ──────────────────────────────────────────────────────

    def _get_or_create_user(self, username: str, display_name: str | None = None) -> int:
        """Get or create a user by username; returns numeric user_id."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Check if user exists
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            row = cursor.fetchone()
            if row:
                return row[0]

            # Create new user
            cursor.execute(
                "INSERT INTO users (username, display_name) VALUES (%s, %s)",
                (username, display_name or username),
            )
            conn.commit()
            user_id = cursor.lastrowid
            return user_id
        finally:
            cursor.close()
            conn.close()

    def get_user_by_username(self, username: str) -> dict | None:
        """Return user record (id, username, display_name, created_at) or None."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT id, username, display_name, created_at FROM users WHERE username = %s", (username,))
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "username": row[1],
                    "display_name": row[2],
                    "created_at": row[3],
                }
            return None
        finally:
            cursor.close()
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
        finger_label: str | None = None,
    ) -> int:
        """Insert a new encrypted template for a username; auto-creates user if needed."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Convert username to numeric user_id
            numeric_user_id = self._get_or_create_user(user_id)

            cursor.execute(
                """
                INSERT INTO fingerprint_templates
                    (user_id, encrypted_template, n_minutiae, kind_ratio,
                     template_version, metadata, finger_label)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    numeric_user_id,
                    encrypted_template,
                    n_minutiae,
                    kind_ratio,
                    template_version,
                    json.dumps(metadata) if metadata else None,
                    finger_label or "unknown",
                ),
            )
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            raise ValueError(f"Error saving template for user '{user_id}': {e}")
        finally:
            cursor.close()
            conn.close()

    # ── READ ─────────────────────────────────────────────────────────────────

    def get_template(self, user_id: str) -> dict | None:
        """Return template dict for username, or None if not found."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Get numeric user_id from username
            cursor.execute("SELECT id FROM users WHERE username = %s", (user_id,))
            user_row = cursor.fetchone()
            if not user_row:
                return None

            numeric_user_id = user_row[0]
            cursor.execute(
                "SELECT * FROM fingerprint_templates WHERE user_id = %s ORDER BY created_at DESC LIMIT 1",
                (numeric_user_id,),
            )
            row = cursor.fetchone()
            return self._row_to_dict(row, cursor) if row else None
        finally:
            cursor.close()
            conn.close()

    def get_template_by_id(self, record_id: int) -> dict | None:
        """Return template dict by database record ID, or None if not found."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT * FROM fingerprint_templates WHERE id = %s", (record_id,))
            row = cursor.fetchone()
            return self._row_to_dict(row, cursor) if row else None
        finally:
            cursor.close()
            conn.close()

    def get_all_templates(self) -> list[dict]:
        """Return all templates ordered by creation date descending."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT * FROM fingerprint_templates ORDER BY created_at DESC")
            rows = cursor.fetchall()
            return [self._row_to_dict(r, cursor) for r in rows]
        finally:
            cursor.close()
            conn.close()

    def search_templates(self, **filters) -> list[dict]:
        """Filter templates by user_id, min/max minutiae, after/before date."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            query = "SELECT * FROM fingerprint_templates WHERE 1=1"
            params = []

            if filters.get("user_id"):
                query += " AND user_id LIKE %s"
                params.append(f"%{filters['user_id']}%")
            if "min_minutiae" in filters:
                query += " AND n_minutiae >= %s"
                params.append(filters["min_minutiae"])
            if "max_minutiae" in filters:
                query += " AND n_minutiae <= %s"
                params.append(filters["max_minutiae"])
            if "after_date" in filters:
                query += " AND created_at > %s"
                params.append(filters["after_date"])
            if "before_date" in filters:
                query += " AND created_at < %s"
                params.append(filters["before_date"])

            query += " ORDER BY created_at DESC"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_dict(r, cursor) for r in rows]
        finally:
            cursor.close()
            conn.close()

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

        try:
            # Get numeric user_id from username
            cursor.execute("SELECT id FROM users WHERE username = %s", (user_id,))
            user_row = cursor.fetchone()
            if not user_row:
                return False

            numeric_user_id = user_row[0]
            cursor.execute(
                """
                UPDATE fingerprint_templates
                SET encrypted_template = %s,
                    n_minutiae         = %s,
                    kind_ratio         = %s,
                    metadata           = %s,
                    updated_at         = %s
                WHERE user_id = %s
                """,
                (
                    encrypted_template,
                    n_minutiae,
                    kind_ratio,
                    json.dumps(metadata) if metadata else None,
                    datetime.now().isoformat(),
                    numeric_user_id,
                ),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()
            conn.close()

    # ── DELETE ────────────────────────────────────────────────────────────────

    def delete_template(self, user_id: str) -> bool:
        """Delete all templates for username; returns True if any found and deleted."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Get numeric user_id from username
            cursor.execute("SELECT id FROM users WHERE username = %s", (user_id,))
            user_row = cursor.fetchone()
            if not user_row:
                return False

            numeric_user_id = user_row[0]
            cursor.execute(
                "DELETE FROM fingerprint_templates WHERE user_id = %s", (numeric_user_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()
            conn.close()

    def delete_all_templates(self) -> int:
        """Delete every template row; returns count deleted."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("DELETE FROM fingerprint_templates")
            conn.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conn.close()

    # ── UTILITY ───────────────────────────────────────────────────────────────

    def template_exists(self, user_id: str) -> bool:
        """Return True if a template exists for username."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Get numeric user_id from username
            cursor.execute("SELECT id FROM users WHERE username = %s", (user_id,))
            user_row = cursor.fetchone()
            if not user_row:
                return False

            numeric_user_id = user_row[0]
            cursor.execute(
                "SELECT COUNT(*) as count FROM fingerprint_templates WHERE user_id = %s",
                (numeric_user_id,),
            )
            result = cursor.fetchone()
            return result[0] > 0 if result else False
        finally:
            cursor.close()
            conn.close()

    def get_stats(self) -> dict:
        """Return aggregate statistics over all stored templates."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT COUNT(*) as count FROM fingerprint_templates")
            total = cursor.fetchone()[0]

            cursor.execute(
                "SELECT AVG(n_minutiae) as avg, MIN(kind_ratio) as mn, "
                "MAX(kind_ratio) as mx, AVG(kind_ratio) as av "
                "FROM fingerprint_templates"
            )
            row = cursor.fetchone()
            conn.commit()

            return {
                "total_templates": total,
                "avg_minutiae": row[0],
                "min_kind_ratio": row[1],
                "max_kind_ratio": row[2],
                "avg_kind_ratio": row[3],
            }
        finally:
            cursor.close()
            conn.close()

    def _row_to_dict(self, row: tuple, cursor) -> dict:
        """Convert pymysql row (tuple) to plain dict using cursor description."""
        if not row:
            return None
        
        columns = [desc[0] for desc in cursor.description]
        d = dict(zip(columns, row))
        
        # Parse JSON metadata field if present
        if d.get("metadata"):
            try:
                if isinstance(d["metadata"], str):
                    d["metadata"] = json.loads(d["metadata"])
            except (json.JSONDecodeError, TypeError):
                d["metadata"] = {}
        return d
