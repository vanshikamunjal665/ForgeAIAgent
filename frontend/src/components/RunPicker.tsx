import { useAsync } from '../hooks/useAsync';
import { api } from '../lib/api';

export function RunPicker({
  value,
  onChange,
  label = 'Run',
}: {
  value: string;
  onChange: (runId: string) => void;
  label?: string;
}) {
  const runs = useAsync(() => api.runs(), []);
  const options = runs.data ?? [];

  return (
    <label className="block min-w-[220px]">
      <span className="mono-label">{label}</span>
      <select
        className="control mt-1.5"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-label={label}
      >
        <option value="">Select a persisted run…</option>
        {options.map((run) => (
          <option key={run.run_id} value={run.run_id}>
            {run.run_id} · {run.status}
            {typeof run.score === 'number' ? ` · ${run.score.toFixed(3)}` : ''}
          </option>
        ))}
      </select>
      {runs.error ? (
        <span className="mt-1 block text-[11px] text-red-300">{runs.error}</span>
      ) : null}
    </label>
  );
}
