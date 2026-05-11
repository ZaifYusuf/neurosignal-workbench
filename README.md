# NeuroSignal Workbench

NeuroSignal Workbench is an app for loading, plotting, annotating, preprocessing, and analyzing neurophysiology signals such as EEG.

Phase 1: a FastAPI backend downloads one EDF+ file from the PhysioNet EEG Motor Movement/Imagery Dataset, reads it with MNE, and a TypeScript React frontend plots one EEG channel.

## Dataset

Phase 1 uses `S001R03.edf` from the PhysioNet EEG Motor Movement/Imagery Dataset:

https://physionet.org/content/eegmmidb/1.0.0/

The app downloads only this single EDF file and stores it under `data/raw/eegmmidb/`.

## Backend

Create and activate a virtual environment, then install backend dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
```

Run the API:

```bash
python -m uvicorn backend.app.main:app --reload
```

## Frontend

Install Node.js 18 or newer. Then install and run the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL, usually `http://127.0.0.1:5173`.

## Tests

Run backend tests from the repository root:

```bash
python -m unittest
```

## Phase 1 Scope

Included:

- Download one public EDF+ file.
- Read EDF metadata and annotations.
- Return one time-windowed EEG signal through the API.
- Plot one channel in the browser.

Not included yet:

- User annotations.
- Database storage.
- Filtering, segmentation, or artifact marking.
- ML models or signal-quality metrics.
- Deployment and architecture diagrams.
