import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from '../lib/api';

export type DataOrigin = 'live' | 'bundled' | 'loading';

export interface ApiResource<T> {
  data: T;
  /** Where `data` came from. "bundled" means the backend could not be reached. */
  origin: DataOrigin;
  error: string | null;
  refresh: () => void;
}

/**
 * Fetch from the backend, fall back to bundled data.
 *
 * `fallback` is returned immediately so a screen paints before the network
 * settles and keeps painting if the backend is unavailable. `origin` reports
 * which of the two is currently displayed.
 */
export function useApiResource<T>(
  fetcher: () => Promise<T>,
  fallback: T,
  deps: unknown[],
): ApiResource<T> {
  const [data, setData] = useState<T>(fallback);
  const [origin, setOrigin] = useState<DataOrigin>('loading');
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const fetcherRef = useRef(fetcher);
  const fallbackRef = useRef(fallback);
  useEffect(() => {
    fetcherRef.current = fetcher;
    fallbackRef.current = fallback;
  });

  useEffect(() => {
    let cancelled = false;
    Promise.resolve()
      .then(() => {
        if (!cancelled) setOrigin('loading');
        return fetcherRef.current();
      })
      .then((result) => {
        if (cancelled) return;
        setData(result);
        setOrigin('live');
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setData(fallbackRef.current);
        setOrigin('bundled');
        setError(err instanceof ApiError ? err.message : String(err));
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  const refresh = useCallback(() => setTick((t) => t + 1), []);
  return { data, origin, error, refresh };
}
