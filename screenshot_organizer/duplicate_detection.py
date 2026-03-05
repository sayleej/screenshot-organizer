"""Duplicate/similar screenshot detection using perceptual hashing."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import imagehash
from PIL import Image


class DuplicateDetector:
    """Find duplicate or near-duplicate images based on perceptual hashes."""

    def __init__(self, hash_size: int = 16, similarity_threshold: int = 6) -> None:
        self.hash_size = hash_size
        self.similarity_threshold = similarity_threshold

    def compute_hash(self, image_path: Path) -> imagehash.ImageHash | None:
        """Compute a perceptual hash (pHash) for one file."""
        try:
            with Image.open(image_path) as image:
                return imagehash.phash(image, hash_size=self.hash_size)
        except OSError:
            return None

    def find_duplicate_groups(
        self,
        image_paths: Iterable[Path],
    ) -> tuple[dict[str, str], dict[str, str]]:
        """
        Return:
        - duplicate_map: file_path -> duplicate group id (only for 2+ member groups)
        - hash_map: file_path -> hash string
        """
        hash_map: dict[Path, imagehash.ImageHash] = {}
        for image_path in image_paths:
            computed = self.compute_hash(image_path)
            if computed is not None:
                hash_map[image_path] = computed

        groups: list[list[Path]] = []
        group_representatives: list[imagehash.ImageHash] = []

        for image_path, computed_hash in hash_map.items():
            assigned = False
            for index, representative_hash in enumerate(group_representatives):
                # Hamming distance between hashes measures visual similarity.
                if computed_hash - representative_hash <= self.similarity_threshold:
                    groups[index].append(image_path)
                    assigned = True
                    break

            if not assigned:
                groups.append([image_path])
                group_representatives.append(computed_hash)

        duplicate_map: dict[str, str] = {}
        for index, group in enumerate(groups, start=1):
            if len(group) < 2:
                continue
            group_id = f"dup-{index}"
            for file_path in group:
                duplicate_map[str(file_path)] = group_id

        serialized_hashes = {
            str(file_path): str(computed_hash)
            for file_path, computed_hash in hash_map.items()
        }
        return duplicate_map, serialized_hashes
