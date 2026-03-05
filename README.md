# Screenshot Organizer (MVP)

Desktop MVP to organize screenshots into useful categories using OCR and image analysis.

## What it does

- Scans a folder of images (`.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`)
- Extracts text with Tesseract OCR
- Detects QR codes with OpenCV
- Detects faces for people screenshots
- Classifies screenshots into:
  - prescriptions
  - receipts
  - QR codes
  - social media screenshots
  - people screenshots
  - chats
  - other
- Detects duplicate/near-duplicate screenshots using perceptual hashing
- Shows a review UI to approve category moves
- Moves approved files into category folders
- Stores metadata in SQLite (`data/screenshot_metadata.db`)

## Tech stack

- Python
- Streamlit
- OpenCV
- pytesseract (Tesseract OCR)
- imagehash
- SQLite

## Project structure

```text
screenshot_organizer/
  app.py
  requirements.txt
  data/
  screenshot_organizer/
    __init__.py
    constants.py
    models.py
    ocr_processing.py
    classification.py
    duplicate_detection.py
    metadata_store.py
    file_organizer.py
```

## Setup

### 1) Python environment

```bash
cd "/Users/483314/Documents/New project/screenshot_organizer"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2) Install Tesseract OCR

Option A: with Homebrew (if admin access exists)

```bash
brew install tesseract
tesseract --version
```

Option B: no-admin install (Miniforge)

```bash
cd ~
curl -L -o Miniforge3.sh https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-MacOSX-arm64.sh
bash Miniforge3.sh -b -p "$HOME/miniforge3"
"$HOME/miniforge3/bin/conda" install -y -c conda-forge tesseract
"$HOME/miniforge3/bin/tesseract" --version
```

If using Option B, set:

```bash
export PATH="$HOME/miniforge3/bin:$PATH"
export TESSERACT_CMD="$HOME/miniforge3/bin/tesseract"
```

## Run the app

```bash
cd "/Users/483314/Documents/New project/screenshot_organizer"
source .venv/bin/activate
streamlit run app.py
```

Open `http://localhost:8501`.

## How to use

1. Enter the source folder path containing screenshots.
2. Enter destination root folder (for organized output).
3. Click `Scan Folder`.
4. Review suggestions in the table:
   - Edit `final_category` if needed.
   - Uncheck `approve_move` for files you do not want moved.
5. Click `Move Approved Files`.

## Quick test checklist

Use a small test set with:
- one receipt screenshot
- one chat screenshot
- one QR screenshot
- one face screenshot
- one duplicate image copy

Expected:
- categories are suggested
- duplicate group IDs (`dup-*`) appear for duplicates
- approved files move to `organized/<category>/`
- unapproved files stay in source

## Troubleshooting

### `TesseractNotFoundError`

Tesseract is missing from PATH. Install it and restart terminal/app.

If installed outside PATH, set:

```bash
export TESSERACT_CMD="/absolute/path/to/tesseract"
```

### `Folder not found`

Use an absolute path copied from Finder:
Right click folder, hold `Option`, click `Copy "<name>" as Pathname`.

### OpenCV/face/QR detection seems weak

This MVP uses lightweight heuristics. Accuracy can improve by adding:
- better OCR preprocessing per screenshot type
- trained classifiers (instead of only keyword rules)
- stronger face and scene models
