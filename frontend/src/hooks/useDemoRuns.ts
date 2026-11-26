import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import type { RunDetail } from '../types';
import { useAsync } from './useAsync';

export function useDemoRuns() {
  const runs = useAsync(() => api.runs(), []);
  const [details, setDetails] = useState<Record<string, RunDetail>>({});

  useEffect(() => {
    const demoRuns = (runs.data ?? []).filter((run) =>
      run.run_dir.replace(/\\/g, '/').includes('/demos/'),
    );
    if (!demoRuns.length) return;
    let active = true;
    Promise.all(
      demoRuns.map(async (run) => {
        try {
          return [run.run_id, await api.run(run.run_id)] as const;
        } catch {
          return null;
        }
      }),
    ).then((entries) => {
      if (!active) return;
      const valid = entries.filter((entry): entry is readonly [string, RunDetail] => entry !== null);
      setDetails(Object.fromEntries(valid));
    });
    return () => {
      active = false;
    };
  }, [runs.data]);

  return { runs, details };
}
