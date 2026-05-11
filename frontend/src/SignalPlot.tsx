import type { SignalWindow } from "./api";

interface SignalPlotProps {
  signal: SignalWindow | null;
}

const WIDTH = 900;
const HEIGHT = 320;
const PADDING_LEFT = 72;
const PADDING_RIGHT = 24;
const PADDING_TOP = 24;
const PADDING_BOTTOM = 48;

function formatValue(value: number): string {
  if (Math.abs(value) >= 100) {
    return value.toFixed(0);
  }
  if (Math.abs(value) >= 10) {
    return value.toFixed(1);
  }
  return value.toFixed(2);
}

function buildPath(values: number[]): string {
  if (values.length === 0) {
    return "";
  }

  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);
  const valueRange = maxValue - minValue || 1;
  const plotWidth = WIDTH - PADDING_LEFT - PADDING_RIGHT;
  const plotHeight = HEIGHT - PADDING_TOP - PADDING_BOTTOM;

  return values
    .map((value, index) => {
      const x =
        PADDING_LEFT +
        (values.length === 1 ? 0 : (index / (values.length - 1)) * plotWidth);
      const y =
        PADDING_TOP +
        plotHeight -
        ((value - minValue) / valueRange) * plotHeight;
      return `${index === 0 ? "M" : "L"} ${x.toFixed(2)} ${y.toFixed(2)}`;
    })
    .join(" ");
}

export function SignalPlot({ signal }: SignalPlotProps) {
  const values = signal?.values ?? [];
  const path = buildPath(values);
  const minValue = values.length > 0 ? Math.min(...values) : 0;
  const maxValue = values.length > 0 ? Math.max(...values) : 0;
  const startTime = signal && signal.times.length > 0 ? signal.times[0] : 0;
  const endTime =
    signal && signal.times.length > 0 ? signal.times[signal.times.length - 1] : 0;

  return (
    <svg
      className="signal-plot"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      role="img"
      aria-label="EEG signal plot"
    >
      <rect className="plot-background" width={WIDTH} height={HEIGHT} />
      <line
        className="axis"
        x1={PADDING_LEFT}
        y1={PADDING_TOP}
        x2={PADDING_LEFT}
        y2={HEIGHT - PADDING_BOTTOM}
      />
      <line
        className="axis"
        x1={PADDING_LEFT}
        y1={HEIGHT - PADDING_BOTTOM}
        x2={WIDTH - PADDING_RIGHT}
        y2={HEIGHT - PADDING_BOTTOM}
      />
      {[0.25, 0.5, 0.75].map((ratio) => {
        const y = PADDING_TOP + ratio * (HEIGHT - PADDING_TOP - PADDING_BOTTOM);
        return (
          <line
            key={ratio}
            className="grid-line"
            x1={PADDING_LEFT}
            y1={y}
            x2={WIDTH - PADDING_RIGHT}
            y2={y}
          />
        );
      })}
      {path ? <path className="signal-path" d={path} /> : null}
      <text className="axis-label" x={PADDING_LEFT} y={HEIGHT - 14}>
        {startTime.toFixed(2)}s
      </text>
      <text className="axis-label" x={WIDTH - PADDING_RIGHT - 64} y={HEIGHT - 14}>
        {endTime.toFixed(2)}s
      </text>
      <text className="axis-label" x={12} y={PADDING_TOP + 8}>
        {formatValue(maxValue)}
      </text>
      <text className="axis-label" x={12} y={HEIGHT - PADDING_BOTTOM}>
        {formatValue(minValue)}
      </text>
      <text className="plot-title" x={PADDING_LEFT} y={20}>
        {signal
          ? `${signal.channel} (${signal.unit})`
          : "No signal window loaded"}
      </text>
    </svg>
  );
}
