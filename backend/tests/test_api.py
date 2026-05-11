from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from backend.app.dataset import InvalidWindowError, UnknownChannelError
from backend.app.main import app, get_dataset_service
from backend.app.schemas import AnnotationEvent, DatasetMetadata, DownloadStatus, SignalWindow


class FakeDatasetService:
    def download(self) -> DownloadStatus:
        return DownloadStatus(
            dataset_id="eegmmidb-default",
            file_name="S001R03.edf",
            source_url="https://example.test/S001R03.edf",
            cached=True,
            downloaded=False,
            cached_path="/tmp/S001R03.edf",
        )

    def metadata(self) -> DatasetMetadata:
        return DatasetMetadata(
            dataset_id="eegmmidb-default",
            name="PhysioNet EEG Motor Movement/Imagery Dataset",
            subject="S001",
            run="R03",
            file_name="S001R03.edf",
            source_url="https://example.test/S001R03.edf",
            cached=True,
            sample_rate_hz=160.0,
            duration_seconds=124.0,
            channel_names=["C3", "CZ", "C4"],
            annotation_labels=["T0", "T1"],
            annotations=[
                AnnotationEvent(
                    label="T0",
                    onset_seconds=0.0,
                    duration_seconds=4.2,
                )
            ],
        )

    def signal_window(self, channel: str, start: float, duration: float) -> SignalWindow:
        if channel != "C3":
            raise UnknownChannelError(f"Unknown channel '{channel}'.")
        if start >= 124.0:
            raise InvalidWindowError("Start time must be before 124 seconds.")

        return SignalWindow(
            channel="C3",
            original_channel="C3..",
            start_seconds=start,
            duration_seconds=duration,
            sample_rate_hz=160.0,
            unit="uV",
            times=[start, start + 0.00625],
            values=[1.0, -1.0],
        )


class ApiTests(unittest.TestCase):
    def setUp(self) -> None:
        app.dependency_overrides[get_dataset_service] = lambda: FakeDatasetService()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_metadata_endpoint_shape(self) -> None:
        response = self.client.get("/api/datasets/default")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["subject"], "S001")
        self.assertEqual(payload["run"], "R03")
        self.assertEqual(payload["sample_rate_hz"], 160.0)
        self.assertIn("C3", payload["channel_names"])
        self.assertEqual(payload["annotation_labels"], ["T0", "T1"])

    def test_signal_window_endpoint(self) -> None:
        response = self.client.get(
            "/api/signals/window",
            params={"channel": "C3", "start": 0, "duration": 10},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["channel"], "C3")
        self.assertEqual(payload["unit"], "uV")
        self.assertEqual(len(payload["values"]), 2)

    def test_unknown_channel_is_rejected(self) -> None:
        response = self.client.get(
            "/api/signals/window",
            params={"channel": "BAD", "start": 0, "duration": 10},
        )

        self.assertEqual(response.status_code, 404)

    def test_invalid_window_is_rejected(self) -> None:
        response = self.client.get(
            "/api/signals/window",
            params={"channel": "C3", "start": 200, "duration": 10},
        )

        self.assertEqual(response.status_code, 400)

    def test_too_large_duration_is_rejected_by_api_validation(self) -> None:
        response = self.client.get(
            "/api/signals/window",
            params={"channel": "C3", "start": 0, "duration": 120},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
