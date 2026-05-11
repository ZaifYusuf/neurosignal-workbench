import { useEffect, useMemo, useState } from "react";
import {
  downloadDefaultDataset,
  getDefaultDataset,
  getSignalWindow,
  type DatasetMetadata,
  type SignalWindow
} from "./api";
import { SignalPlot } from "./SignalPlot";

const DEFAULT_DURATION_SECONDS = 10;
const MOTOR_CHANNELS = ["C3", "CZ", "C4"];

function formatSeconds(value: number | null): string {
  if (value === null) {
    return "Not loaded";
  }
  return `${value.toFixed(2)}s`;
}

function chooseDefaultChannel(channelNames: string[]): string {
  return (
    MOTOR_CHANNELS.find((channel) => channelNames.includes(channel)) ??
    channelNames[0] ??
    ""
  );
}

export default function App() {
  const [metadata, setMetadata] = useState<DatasetMetadata | null>(null);
  const [signal, setSignal] = useState<SignalWindow | null>(null);
  const [selectedChannel, setSelectedChannel] = useState("");
  const [startSeconds, setStartSeconds] = useState(0);
  const [durationSeconds, setDurationSeconds] = useState(DEFAULT_DURATION_SECONDS);
  const [status, setStatus] = useState("Loading dataset status...");
  const [error, setError] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);

  async function refreshMetadata() {
    setError(null);
    const nextMetadata = await getDefaultDataset();
    setMetadata(nextMetadata);

    if (nextMetadata.channel_names.length > 0) {
      const nextChannel =
        selectedChannel && nextMetadata.channel_names.includes(selectedChannel)
          ? selectedChannel
          : chooseDefaultChannel(nextMetadata.channel_names);
      setSelectedChannel(nextChannel);
    }

    setStatus(nextMetadata.cached ? "EDF ready" : "EDF not downloaded");
    return nextMetadata;
  }

  useEffect(() => {
    refreshMetadata().catch((refreshError: unknown) => {
      setError(refreshError instanceof Error ? refreshError.message : String(refreshError));
      setStatus("Backend unavailable");
    });
  }, []);

  const canLoadSignal = Boolean(metadata?.cached && selectedChannel && !isBusy);
  const visibleAnnotations = useMemo(
    () => metadata?.annotations.slice(0, 6) ?? [],
    [metadata]
  );

  async function handleDownload() {
    setIsBusy(true);
    setError(null);
    setStatus("Downloading EDF...");

    try {
      const downloadStatus = await downloadDefaultDataset();
      setStatus(downloadStatus.downloaded ? "EDF downloaded" : "EDF already cached");
      const nextMetadata = await refreshMetadata();
      if (nextMetadata.channel_names.length > 0) {
        setSelectedChannel(chooseDefaultChannel(nextMetadata.channel_names));
      }
    } catch (downloadError: unknown) {
      setError(downloadError instanceof Error ? downloadError.message : String(downloadError));
      setStatus("Download failed");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleLoadSignal() {
    if (!selectedChannel) {
      return;
    }

    setIsBusy(true);
    setError(null);
    setStatus("Loading signal window...");

    try {
      const nextSignal = await getSignalWindow(
        selectedChannel,
        startSeconds,
        durationSeconds
      );
      setSignal(nextSignal);
      setStatus("Signal loaded");
    } catch (signalError: unknown) {
      setError(signalError instanceof Error ? signalError.message : String(signalError));
      setStatus("Signal load failed");
    } finally {
      setIsBusy(false);
    }
  }

  return (
    <main className="workbench">
      <header className="top-bar">
        <div>
          <h1>NeuroSignal Workbench</h1>
          <p>{metadata?.name ?? "PhysioNet EEG Motor Movement/Imagery Dataset"}</p>
        </div>
        <div className="status-pill">{status}</div>
      </header>

      <section className="summary-band" aria-label="Dataset summary">
        <div>
          <span>Subject</span>
          <strong>{metadata?.subject ?? "S001"}</strong>
        </div>
        <div>
          <span>Run</span>
          <strong>{metadata?.run ?? "R03"}</strong>
        </div>
        <div>
          <span>Sample rate</span>
          <strong>
            {metadata?.sample_rate_hz ? `${metadata.sample_rate_hz.toFixed(0)} Hz` : "Not loaded"}
          </strong>
        </div>
        <div>
          <span>Duration</span>
          <strong>{formatSeconds(metadata?.duration_seconds ?? null)}</strong>
        </div>
        <div>
          <span>Channels</span>
          <strong>{metadata?.channel_names.length ?? 0}</strong>
        </div>
      </section>

      <section className="control-row" aria-label="Signal controls">
        <button type="button" onClick={handleDownload} disabled={isBusy}>
          {metadata?.cached ? "Refresh EDF Metadata" : "Download EDF"}
        </button>

        <label>
          Channel
          <select
            value={selectedChannel}
            onChange={(event) => setSelectedChannel(event.target.value)}
            disabled={!metadata?.cached || isBusy}
          >
            {metadata?.channel_names.length ? (
              metadata.channel_names.map((channel) => (
                <option key={channel} value={channel}>
                  {channel}
                </option>
              ))
            ) : (
              <option value="">No channels</option>
            )}
          </select>
        </label>

        <label>
          Start
          <input
            type="number"
            min="0"
            step="1"
            value={startSeconds}
            onChange={(event) => setStartSeconds(Number(event.target.value))}
          />
        </label>

        <label>
          Duration
          <input
            type="number"
            min="0.25"
            max="30"
            step="0.25"
            value={durationSeconds}
            onChange={(event) => setDurationSeconds(Number(event.target.value))}
          />
        </label>

        <button type="button" onClick={handleLoadSignal} disabled={!canLoadSignal}>
          Plot Window
        </button>
      </section>

      {error ? <div className="error-banner">{error}</div> : null}

      <section className="plot-panel" aria-label="EEG plot">
        <SignalPlot signal={signal} />
      </section>

      <section className="annotation-band" aria-label="EDF annotations">
        <h2>EDF Annotations</h2>
        {metadata?.annotation_labels.length ? (
          <div className="annotation-labels">
            {metadata.annotation_labels.map((label) => (
              <span key={label}>{label}</span>
            ))}
          </div>
        ) : (
          <p>No annotations loaded.</p>
        )}
        {visibleAnnotations.length ? (
          <table>
            <thead>
              <tr>
                <th>Label</th>
                <th>Onset</th>
                <th>Duration</th>
              </tr>
            </thead>
            <tbody>
              {visibleAnnotations.map((annotation, index) => (
                <tr key={`${annotation.label}-${annotation.onset_seconds}-${index}`}>
                  <td>{annotation.label}</td>
                  <td>{annotation.onset_seconds.toFixed(2)}s</td>
                  <td>{annotation.duration_seconds.toFixed(2)}s</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
      </section>
    </main>
  );
}
