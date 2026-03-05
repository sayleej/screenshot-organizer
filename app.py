"""Streamlit UI for the Screenshot Organizer MVP."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytesseract
import streamlit as st

from screenshot_organizer.constants import CATEGORY_CHOICES
from screenshot_organizer.file_organizer import FileOrganizer
from screenshot_organizer.models import ScreenshotRecord


def build_review_dataframe(records: list[ScreenshotRecord]) -> pd.DataFrame:
    """Convert records to a dataframe used by the review interface."""
    rows = [record.to_review_row() for record in records]
    return pd.DataFrame(rows)


st.set_page_config(page_title="Screenshot Organizer", layout="wide")
st.title("Screenshot Organizer")
st.caption("Organize screenshots by OCR + image signals (QR, faces, duplicates).")

project_root = Path(__file__).resolve().parent
default_db_path = project_root / "data" / "screenshot_metadata.db"

# Session state stores scan results between button clicks.
if "scan_records" not in st.session_state:
    st.session_state.scan_records = []
if "review_df" not in st.session_state:
    st.session_state.review_df = pd.DataFrame()

folder_input = st.text_input(
    "Screenshot folder path",
    placeholder="/absolute/path/to/screenshots",
)
destination_input = st.text_input(
    "Destination root folder for organized files",
    value="" if not folder_input else str(Path(folder_input).expanduser() / "organized"),
)

scan_button = st.button("Scan Folder", type="primary")

if scan_button:
    if not folder_input.strip():
        st.error("Enter a folder path before scanning.")
    else:
        source_folder = Path(folder_input).expanduser()
        if not source_folder.exists() or not source_folder.is_dir():
            st.error(f"Folder not found: {source_folder}")
        else:
            organizer = FileOrganizer(db_path=default_db_path)
            with st.spinner("Analyzing screenshots..."):
                try:
                    records = organizer.scan_folder(source_folder)
                except pytesseract.pytesseract.TesseractNotFoundError:
                    st.error(
                        "Tesseract OCR is not installed or not on PATH. "
                        "Install Tesseract and restart the app."
                    )
                    st.stop()

            st.session_state.scan_records = records
            st.session_state.review_df = build_review_dataframe(records)
            st.success(f"Scanned {len(records)} screenshot(s).")

records: list[ScreenshotRecord] = st.session_state.scan_records
if records:
    total_duplicates = sum(1 for record in records if record.duplicate_group)
    qr_count = sum(1 for record in records if record.has_qr_code)
    people_count = sum(1 for record in records if record.face_count > 0)

    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("QR detections", qr_count)
    metric2.metric("Face detections", people_count)
    metric3.metric("Possible duplicates", total_duplicates)

    st.subheader("Review Suggestions")
    st.write("Edit categories and uncheck files you do not want to move.")

    edited_df = st.data_editor(
        st.session_state.review_df,
        key="review_editor",
        use_container_width=True,
        hide_index=True,
        column_config={
            "approve_move": st.column_config.CheckboxColumn("Approve Move"),
            "final_category": st.column_config.SelectboxColumn(
                "Final Category",
                options=list(CATEGORY_CHOICES),
                required=True,
            ),
            "text_preview": st.column_config.TextColumn("OCR Preview", width="large"),
        },
        disabled=["file_path", "suggested_category", "has_qr_code", "face_count", "duplicate_group"],
    )

    move_button = st.button("Move Approved Files")
    if move_button:
        if not destination_input.strip():
            st.error("Enter a destination root folder before moving files.")
        else:
            organizer = FileOrganizer(db_path=default_db_path)
            destination_root = Path(destination_input).expanduser()

            approvals = {
                row["file_path"]: bool(row["approve_move"])
                for _, row in edited_df.iterrows()
            }
            category_overrides = {
                row["file_path"]: str(row["final_category"])
                for _, row in edited_df.iterrows()
            }

            with st.spinner("Moving approved files..."):
                moved = organizer.move_approved_files(
                    records=records,
                    destination_root=destination_root,
                    approvals=approvals,
                    category_overrides=category_overrides,
                )

            st.success(f"Moved {len(moved)} file(s).")
            if moved:
                st.dataframe(
                    pd.DataFrame(
                        [{"from": str(src), "to": str(dst)} for src, dst in moved]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
else:
    st.info("Scan a folder to preview screenshot categories and duplicate hints.")
