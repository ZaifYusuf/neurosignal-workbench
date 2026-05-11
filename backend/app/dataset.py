from __future__ import annotations

import os
import shutil
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from backend.app.config import (
    DATA_DIR,
    DEFAULT_DATASET_URL,
    DEFAULT_FILE_NAME,
    DEFAULT_RUN,
    DEFAULT_SUBJECT,
    MAX_WINDOW_SECONDS,
)
from backend.app.schemas import AnnotationEvent, DatasetMetadata, DownloadStatus, SignalWindow


DATASET_ID = "eegmmidb-default"
DATASET_NAME = "PhysioNet EEG Motor Movement/Imagery Dataset"


class DatasetError(RuntimeError):
    """Base class for dataset-related errors."""


class DatasetDownloadError(DatasetError):
    """Raised when the EDF file cannot be downloaded."""


class DatasetNotCachedError(DatasetError):
    """Raised when the caller asks for EDF data before downloading it."""


class EDFReadError(DatasetError):
    """Raised when MNE cannot open or read the EDF file."""


class UnknownChannelError(DatasetError):
    """Raised when a requested EEG channel is not present."""


class InvalidWindowError(DatasetError):
    """Raised when a requested signal window is outside the EDF bounds."""


def clean_channel_name(channel_name: str) -> str:
    cleaned = "".join(char for char in channel_name if char.isalnum())
    return cleaned.upper() or channel_name


def build_channel_lookup(channel_names: list[str]) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for channel_name in channel_names:
        lookup[channel_name] = channel_name
        lookup.setdefault(clean_channel_name(channel_name), channel_name)
    return lookup


class EEGDatasetService:
    def __init__(
        self,
        data_dir: Path = DATA_DIR,
        file_name: str = DEFAULT_FILE_NAME,
        source_url: str = DEFAULT_DATASET_URL,
    ) -> None:
        self.data_dir = data_dir
        self.file_name = file_name
        self.source_url = source_url

    @property
    def edf_path(self) -> Path:
        return self.data_dir / self.file_name

    def download(self) -> DownloadStatus:
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if self.edf_path.exists():
            return self._download_status(downloaded=False)

        temp_path = self.edf_path.with_suffix(self.edf_path.suffix + ".download")
        try:
            with urllib.request.urlopen(self.source_url, timeout=60) as response:
                with temp_path.open("wb") as output_file:
                    shutil.copyfileobj(response, output_file)
            os.replace(temp_path, self.edf_path)
        except (OSError, urllib.error.URLError) as exc:
            temp_path.unlink(missing_ok=True)
            raise DatasetDownloadError(f"Could not download EDF file: {exc}") from exc

        return self._download_status(downloaded=True)

    def metadata(self) -> DatasetMetadata:
        if not self.edf_path.exists():
            return self._uncached_metadata()

        raw = self._load_raw()
        try:
            sample_rate_hz = float(raw.info["sfreq"])
            duration_seconds = float(raw.n_times / sample_rate_hz)
            channel_names = [clean_channel_name(name) for name in raw.ch_names]
            annotations = self._annotation_events(raw)
            annotation_labels = sorted({event.label for event in annotations})

            return DatasetMetadata(
                dataset_id=DATASET_ID,
                name=DATASET_NAME,
                subject=DEFAULT_SUBJECT,
                run=DEFAULT_RUN,
                file_name=self.file_name,
                source_url=self.source_url,
                cached=True,
                sample_rate_hz=sample_rate_hz,
                duration_seconds=duration_seconds,
                channel_names=channel_names,
                annotation_labels=annotation_labels,
                annotations=annotations,
            )
        finally:
            raw.close()

    def signal_window(self, channel: str, start: float, duration: float) -> SignalWindow:
        if not self.edf_path.exists():
            raise DatasetNotCachedError(
                "Dataset is not downloaded. Call POST /api/datasets/default/download first."
            )

        if start < 0:
            raise InvalidWindowError("Start time must be zero or greater.")
        if duration <= 0:
            raise InvalidWindowError("Duration must be greater than zero.")
        if duration > MAX_WINDOW_SECONDS:
            raise InvalidWindowError(
                f"Duration must be {MAX_WINDOW_SECONDS:g} seconds or less."
            )

        raw = self._load_raw()
        try:
            lookup = build_channel_lookup(raw.ch_names)
            channel_key = clean_channel_name(channel)
            actual_channel = lookup.get(channel) or lookup.get(channel_key)
            if actual_channel is None:
                available = ", ".join(clean_channel_name(name) for name in raw.ch_names[:8])
                raise UnknownChannelError(
                    f"Unknown channel '{channel}'. Available examples: {available}"
                )

            sample_rate_hz = float(raw.info["sfreq"])
            total_duration = float(raw.n_times / sample_rate_hz)
            if start >= total_duration:
                raise InvalidWindowError(
                    f"Start time must be before {total_duration:.3f} seconds."
                )

            stop_time = min(start + duration, total_duration)
            start_sample = int(round(start * sample_rate_hz))
            stop_sample = int(round(stop_time * sample_rate_hz))
            if stop_sample <= start_sample:
                raise InvalidWindowError("Requested window contains no samples.")

            data = raw.get_data(
                picks=[actual_channel],
                start=start_sample,
                stop=stop_sample,
            )[0]
            values = [float(value * 1_000_000.0) for value in data]
            times = [
                round((start_sample + index) / sample_rate_hz, 6)
                for index in range(len(values))
            ]

            return SignalWindow(
                channel=clean_channel_name(actual_channel),
                original_channel=actual_channel,
                start_seconds=float(start),
                duration_seconds=float(stop_time - start),
                sample_rate_hz=sample_rate_hz,
                unit="uV",
                times=times,
                values=values,
            )
        finally:
            raw.close()

    def _download_status(self, downloaded: bool) -> DownloadStatus:
        return DownloadStatus(
            dataset_id=DATASET_ID,
            file_name=self.file_name,
            source_url=self.source_url,
            cached=True,
            downloaded=downloaded,
            cached_path=str(self.edf_path),
        )

    def _uncached_metadata(self) -> DatasetMetadata:
        return DatasetMetadata(
            dataset_id=DATASET_ID,
            name=DATASET_NAME,
            subject=DEFAULT_SUBJECT,
            run=DEFAULT_RUN,
            file_name=self.file_name,
            source_url=self.source_url,
            cached=False,
            sample_rate_hz=None,
            duration_seconds=None,
            channel_names=[],
            annotation_labels=[],
            annotations=[],
        )

    def _load_raw(self):
        cache_root = Path(tempfile.gettempdir()) / "neurosignal-workbench-cache"
        cache_root.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("MPLCONFIGDIR", str(cache_root / "matplotlib"))
        os.environ.setdefault("XDG_CACHE_HOME", str(cache_root / "xdg"))
        try:
            import mne
        except ImportError as exc:
            raise EDFReadError(
                "MNE is not installed. Install backend requirements before reading EDF files."
            ) from exc

        try:
            return mne.io.read_raw_edf(self.edf_path, preload=False, verbose="ERROR")
        except Exception as exc:
            raise EDFReadError(f"Could not read EDF file: {exc}") from exc

    def _annotation_events(self, raw) -> list[AnnotationEvent]:
        return [
            AnnotationEvent(
                label=str(label),
                onset_seconds=float(onset),
                duration_seconds=float(duration),
            )
            for label, onset, duration in zip(
                raw.annotations.description,
                raw.annotations.onset,
                raw.annotations.duration,
            )
        ]
