from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "raw" / "eegmmidb"
DEFAULT_SUBJECT = "S001"
DEFAULT_RUN = "R03"
DEFAULT_FILE_NAME = f"{DEFAULT_SUBJECT}{DEFAULT_RUN}.edf"
DEFAULT_DATASET_URL = (
    "https://physionet.org/files/eegmmidb/1.0.0/"
    f"{DEFAULT_SUBJECT}/{DEFAULT_FILE_NAME}"
)

MAX_WINDOW_SECONDS = 30.0
