export function cx(...values: Array<string | false | null | undefined>): string {
  return values.filter(Boolean).join(' ');
}

export function score(value: number | null | undefined): string {
  return typeof value === 'number' ? value.toFixed(3) : '—';
}

export function percent(value: number | null | undefined): string {
  return typeof value === 'number' ? `${Math.round(value * 100)}%` : '—';
}

export function bytes(value: number | undefined): string {
  if (!value && value !== 0) return '—';
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / (1024 * 1024)).toFixed(1)} MB`;
}

export function dateTime(value: string | undefined): string {
  if (!value) return '—';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function statusTone(status: string): 'success' | 'warning' | 'danger' | 'info' {
  const value = status.toUpperCase();
  if (['COMPLETED', 'SUPPORTED', 'PASS', 'OPEN'].includes(value)) return 'success';
  if (['PARTIAL', 'RUNNING', 'QUEUED', 'WARN'].includes(value)) return 'warning';
  if (['FAILED', 'BLOCKED', 'ERROR'].includes(value)) return 'danger';
  return 'info';
}
