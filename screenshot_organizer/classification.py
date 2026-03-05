"""Rule-based screenshot classification logic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass
class ClassificationSignals:
    """Inputs used by the screenshot classifier."""

    extracted_text: str
    has_qr_code: bool
    face_count: int


class ScreenshotClassifier:
    """Classify screenshots using OCR keywords and image-derived signals."""

    KEYWORDS: dict[str, tuple[str, ...]] = {
        "prescriptions": (
            "rx",
            "prescription",
            "dosage",
            "tablet",
            "doctor",
            "mg",
            "pharmacy",
        ),
        "receipts": (
            "receipt",
            "invoice",
            "subtotal",
            "tax",
            "total",
            "payment",
            "order id",
        ),
        "social media screenshots": (
            "instagram",
            "facebook",
            "twitter",
            "x.com",
            "reel",
            "likes",
            "followers",
            "story",
        ),
        "chats": (
            "typing...",
            "online",
            "last seen",
            "sent",
            "delivered",
            "read",
            "whatsapp",
            "telegram",
            "messenger",
            "chat",
        ),
    }

    @staticmethod
    def _contains_any_keyword(text: str, keywords: Iterable[str]) -> bool:
        return any(keyword in text for keyword in keywords)

    def classify(self, signals: ClassificationSignals) -> str:
        """Return one of the supported category labels."""
        normalized_text = signals.extracted_text.lower()

        # QR is a strong visual signal, so prioritize it first.
        if signals.has_qr_code:
            return "QR codes"

        if self._contains_any_keyword(normalized_text, self.KEYWORDS["prescriptions"]):
            return "prescriptions"

        if self._contains_any_keyword(normalized_text, self.KEYWORDS["receipts"]):
            return "receipts"

        if self._contains_any_keyword(normalized_text, self.KEYWORDS["chats"]):
            return "chats"

        if self._contains_any_keyword(
            normalized_text,
            self.KEYWORDS["social media screenshots"],
        ):
            return "social media screenshots"

        # When text is weak/noisy, faces are a useful fallback for "people".
        if signals.face_count > 0:
            return "people screenshots"

        return "other"
