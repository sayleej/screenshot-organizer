"""High-level workflow for scanning and organizing screenshots."""

from __future__ import annotations

import shutil
from pathlib import Path

import cv2

from .classification import ClassificationSignals, ScreenshotClassifier
from .constants import IMAGE_EXTENSIONS
from .duplicate_detection import DuplicateDetector
from .metadata_store import MetadataStore
from .models import ScreenshotRecord
from .ocr_processing import OCRProcessor


class FileOrganizer:
    """Coordinates OCR, image analysis, classification, and file moves."""

    def __init__(self, db_path: Path) -> None:
        self.ocr_processor = OCRProcessor()
        self.classifier = ScreenshotClassifier()
        self.duplicate_detector = DuplicateDetector()
        self.metadata_store = MetadataStore(db_path)

        # Haar cascade is lightweight and works well enough for MVP face checks.
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    @staticmethod
    def list_image_files(folder: Path) -> list[Path]:
        """Recursively collect image files, skipping hidden and organized dirs."""
        if not folder.exists() or not folder.is_dir():
            return []

        files: list[Path] = []
        for file_path in folder.rglob("*"):
            if not file_path.is_file():
                continue
            if file_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue

            relative_parts = file_path.relative_to(folder).parts
            if any(part.startswith(".") for part in relative_parts):
                continue
            if "organized" in relative_parts:
                continue

            files.append(file_path)

        return sorted(files)

    @staticmethod
    def detect_qr_code(image_path: Path) -> bool:
        """Detect whether an image contains at least one QR code."""
        image = cv2.imread(str(image_path))
        if image is None:
            return False

        detector = cv2.QRCodeDetector()

        # Try multi-code detection first; if unavailable/fails, fallback to single.
        has_qr = False
        try:
            retval, decoded_info, points, _ = detector.detectAndDecodeMulti(image)
            has_qr = bool(retval and points is not None and len(decoded_info) > 0)
        except cv2.error:
            has_qr = False

        if has_qr:
            return True

        data, points, _ = detector.detectAndDecode(image)
        return bool(data) or points is not None

    def detect_faces(self, image_path: Path) -> int:
        """Return number of detected faces in the image."""
        image = cv2.imread(str(image_path))
        if image is None:
            return 0

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(36, 36),
        )
        return int(len(faces))

    def scan_folder(self, folder: Path) -> list[ScreenshotRecord]:
        """Scan all screenshots in a folder and return extracted metadata."""
        image_paths = self.list_image_files(folder)
        duplicate_map, hash_map = self.duplicate_detector.find_duplicate_groups(
            image_paths
        )

        records: list[ScreenshotRecord] = []
        for image_path in image_paths:
            ocr_result = self.ocr_processor.extract_text(image_path)
            has_qr_code = self.detect_qr_code(image_path)
            face_count = self.detect_faces(image_path)

            category = self.classifier.classify(
                ClassificationSignals(
                    extracted_text=ocr_result.text,
                    has_qr_code=has_qr_code,
                    face_count=face_count,
                )
            )

            record = ScreenshotRecord(
                file_path=image_path,
                extracted_text=ocr_result.text,
                text_confidence=ocr_result.confidence,
                has_qr_code=has_qr_code,
                face_count=face_count,
                category=category,
                duplicate_group=duplicate_map.get(str(image_path)),
                image_hash=hash_map.get(str(image_path)),
            )
            self.metadata_store.save_record(record)
            records.append(record)

        return records

    @staticmethod
    def _unique_target_path(target_path: Path) -> Path:
        """Avoid overwriting files by appending a numeric suffix when needed."""
        if not target_path.exists():
            return target_path

        stem = target_path.stem
        suffix = target_path.suffix
        parent = target_path.parent

        counter = 1
        while True:
            candidate = parent / f"{stem}_{counter}{suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def move_approved_files(
        self,
        records: list[ScreenshotRecord],
        destination_root: Path,
        approvals: dict[str, bool],
        category_overrides: dict[str, str],
    ) -> list[tuple[Path, Path]]:
        """Move only approved files into category folders and return move results."""
        destination_root.mkdir(parents=True, exist_ok=True)
        moved: list[tuple[Path, Path]] = []

        for record in records:
            source = record.file_path
            source_key = str(source)
            if not approvals.get(source_key, True):
                continue
            if not source.exists():
                continue

            final_category = category_overrides.get(source_key, record.category)
            target_dir = destination_root / final_category
            target_dir.mkdir(parents=True, exist_ok=True)

            target_path = self._unique_target_path(target_dir / source.name)
            shutil.move(str(source), str(target_path))
            moved.append((source, target_path))

        return moved
