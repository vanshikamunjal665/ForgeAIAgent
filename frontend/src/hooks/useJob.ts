import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import type { JobStatus } from '../types';

export function useJob(jobId: string | null) {
  const [job, setJob] = useState<JobStatus | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!jobId) return;
    let active = true;
    const poll = () => {
      api.job(jobId)
        .then((status) => {
          if (!active) return;
          setJob(status);
          setError('');
          if (status.status === 'completed' || status.status === 'failed') active = false;
        })
        .catch((reason: unknown) => {
          if (active) setError(reason instanceof Error ? reason.message : String(reason));
        });
    };
    poll();
    const timer = window.setInterval(() => {
      if (active) poll();
    }, 900);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [jobId]);

  return { job, error };
}
