"""SQLite storage for screenshot metadata."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .models import ScreenshotRecord


class MetadataStore:
    """Persist extracted screenshot metadata in SQLite."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _ensure_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS screenshot_metadata (
                    file_path TEXT PRIMARY KEY,
                    file_name TEXT NOT NULL,
                    extracted_text TEXT NOT NULL,
                    text_confidence REAL NOT NULL,
                    has_qr_code INTEGER NOT NULL,
                    face_count INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    duplicate_group TEXT,
                    image_hash TEXT,
                    scanned_at_utc TEXT NOT NULL
                )
                """
            )

    def save_record(self, record: ScreenshotRecord) -> None:
        """Upsert one scan result by file path."""
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO screenshot_metadata (
                    file_path,
                    file_name,
                    extracted_text,
                    text_confidence,
                    has_qr_code,
                    face_count,
                    category,
                    duplicate_group,
                    image_hash,
                    scanned_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(file_path) DO UPDATE SET
                    file_name = excluded.file_name,
                    extracted_text = excluded.extracted_text,
                    text_confidence = excluded.text_confidence,
                    has_qr_code = excluded.has_qr_code,
                    face_count = excluded.face_count,
                    category = excluded.category,
                    duplicate_group = excluded.duplicate_group,
                    image_hash = excluded.image_hash,
                    scanned_at_utc = excluded.scanned_at_utc
                """,
                (
                    str(record.file_path),
                    record.file_path.name,
                    record.extracted_text,
                    record.text_confidence,
                    int(record.has_qr_code),
                    record.face_count,
                    record.category,
                    record.duplicate_group,
                    record.image_hash,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
