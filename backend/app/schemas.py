from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str


class DownloadStatus(BaseModel):
    dataset_id: str
    file_name: str
    source_url: str
    cached: bool
    downloaded: bool
    cached_path: str


class AnnotationEvent(BaseModel):
    label: str
    onset_seconds: float
    duration_seconds: float


class DatasetMetadata(BaseModel):
    dataset_id: str
    name: str
    subject: str
    run: str
    file_name: str
    source_url: str
    cached: bool
    sample_rate_hz: float | None
    duration_seconds: float | None
    channel_names: list[str]
    annotation_labels: list[str]
    annotations: list[AnnotationEvent]


class SignalWindow(BaseModel):
    channel: str
    original_channel: str
    start_seconds: float
    duration_seconds: float
    sample_rate_hz: float
    unit: str
    times: list[float]
    values: list[float]
