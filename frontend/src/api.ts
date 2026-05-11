const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export interface AnnotationEvent {
  label: string;
  onset_seconds: number;
  duration_seconds: number;
}

export interface DatasetMetadata {
  dataset_id: string;
  name: string;
  subject: string;
  run: string;
  file_name: string;
  source_url: string;
  cached: boolean;
  sample_rate_hz: number | null;
  duration_seconds: number | null;
  channel_names: string[];
  annotation_labels: string[];
  annotations: AnnotationEvent[];
}

export interface DownloadStatus {
  dataset_id: string;
  file_name: string;
  source_url: string;
  cached: boolean;
  downloaded: boolean;
  cached_path: string;
}

export interface SignalWindow {
  channel: string;
  original_channel: string;
  start_seconds: number;
  duration_seconds: number;
  sample_rate_hz: number;
  unit: string;
  times: number[];
  values: number[];
}

async function requestJson<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, options);
  if (!response.ok) {
    let message = `Request failed with ${response.status}`;
    try {
      const payload = await response.json();
      if (typeof payload.detail === "string") {
        message = payload.detail;
      }
    } catch {
      message = await response.text();
    }
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export function getDefaultDataset(): Promise<DatasetMetadata> {
  return requestJson<DatasetMetadata>("/api/datasets/default");
}

export function downloadDefaultDataset(): Promise<DownloadStatus> {
  return requestJson<DownloadStatus>("/api/datasets/default/download", {
    method: "POST"
  });
}

export function getSignalWindow(
  channel: string,
  start: number,
  duration: number
): Promise<SignalWindow> {
  const params = new URLSearchParams({
    channel,
    start: String(start),
    duration: String(duration)
  });

  return requestJson<SignalWindow>(`/api/signals/window?${params.toString()}`);
}
