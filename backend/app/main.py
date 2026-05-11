from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import MAX_WINDOW_SECONDS
from backend.app.dataset import (
    DatasetDownloadError,
    DatasetNotCachedError,
    EDFReadError,
    EEGDatasetService,
    InvalidWindowError,
    UnknownChannelError,
)
from backend.app.schemas import DatasetMetadata, DownloadStatus, HealthResponse, SignalWindow

app = FastAPI(title="NeuroSignal Workbench API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

dataset_service = EEGDatasetService()


def get_dataset_service() -> EEGDatasetService:
    return dataset_service


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="neurosignal-workbench-api")


@app.post("/api/datasets/default/download", response_model=DownloadStatus)
def download_default_dataset(
    service: EEGDatasetService = Depends(get_dataset_service),
) -> DownloadStatus:
    try:
        return service.download()
    except DatasetDownloadError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/datasets/default", response_model=DatasetMetadata)
def get_default_dataset(
    service: EEGDatasetService = Depends(get_dataset_service),
) -> DatasetMetadata:
    try:
        return service.metadata()
    except EDFReadError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/signals/window", response_model=SignalWindow)
def get_signal_window(
    channel: str = Query(..., min_length=1),
    start: float = Query(0.0, ge=0.0),
    duration: float = Query(10.0, gt=0.0, le=MAX_WINDOW_SECONDS),
    service: EEGDatasetService = Depends(get_dataset_service),
) -> SignalWindow:
    try:
        return service.signal_window(channel=channel, start=start, duration=duration)
    except DatasetNotCachedError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UnknownChannelError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidWindowError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except EDFReadError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
