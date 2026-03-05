"""OCR utilities for extracting text from screenshots."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pytesseract


@dataclass
class OCRResult:
    """Simple OCR output with text and average confidence."""

    text: str
    confidence: float


class OCRProcessor:
    """Handles image preprocessing and text extraction with Tesseract."""

    def __init__(self, tesseract_cmd: str | None = None) -> None:
        # Allows overriding the Tesseract binary path on systems where it
        # is installed outside the default PATH.
        resolved_cmd = tesseract_cmd or os.getenv("TESSERACT_CMD")
        if resolved_cmd:
            pytesseract.pytesseract.tesseract_cmd = resolved_cmd

    @staticmethod
    def preprocess_for_ocr(image: np.ndarray) -> np.ndarray:
        """
        Improve OCR quality:
        1. Convert to grayscale
        2. Denoise text regions
        3. Apply adaptive threshold to increase text contrast
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        denoised = cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)
        thresholded = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            2,
        )
        return thresholded

    def extract_text(self, image_path: Path) -> OCRResult:
        """Extract text and average confidence score from one image."""
        image = cv2.imread(str(image_path))
        if image is None:
            return OCRResult(text="", confidence=0.0)

        processed = self.preprocess_for_ocr(image)
        config = "--oem 3 --psm 6"
        text = pytesseract.image_to_string(processed, config=config).strip()

        # image_to_data returns token-level confidences; we aggregate positive
        # values to get a rough quality signal for the entire screenshot.
        ocr_data = pytesseract.image_to_data(
            processed,
            config=config,
            output_type=pytesseract.Output.DICT,
        )

        confidences: list[float] = []
        for value in ocr_data.get("conf", []):
            try:
                parsed = float(value)
            except (TypeError, ValueError):
                continue
            if parsed >= 0:
                confidences.append(parsed)

        confidence = sum(confidences) / len(confidences) if confidences else 0.0
        return OCRResult(text=text, confidence=confidence)
