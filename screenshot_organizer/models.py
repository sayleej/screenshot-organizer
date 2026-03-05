"""Data models shared between modules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ScreenshotRecord:
    """Represents extracted metadata and decisions for one screenshot."""

    file_path: Path
    extracted_text: str
    text_confidence: float
    has_qr_code: bool
    face_count: int
    category: str
    duplicate_group: str | None = None
    image_hash: str | None = None

    def to_review_row(self) -> dict[str, Any]:
        """Return a row format suited for the Streamlit review table."""
        return {
            "file_path": str(self.file_path),
            "suggested_category": self.category,
            "final_category": self.category,
            "approve_move": True,
            "has_qr_code": self.has_qr_code,
            "face_count": self.face_count,
            "duplicate_group": self.duplicate_group or "",
            "text_preview": self.extracted_text[:120].replace("\n", " "),
        }
