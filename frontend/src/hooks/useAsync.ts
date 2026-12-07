import { useCallback, useEffect, useRef, useState } from 'react';
import { extractApiMessage } from '@/utils/errors';

interface AsyncOptions {
  immediate?: boolean;
}

export interface AsyncResult<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  reload: () => void;
  setData: (updater: T | null | ((current: T | null) => T | null)) => void;
}

/**
 * Small data-fetching helper used by the read-only pages. It guarantees that
 * every page has consistent loading / error state handling.
 */
export function useAsync<T>(
  fetcher: () => Promise<T>,
  deps: unknown[],
  options: AsyncOptions = {},
): AsyncResult<T> {
  const { immediate = true } = options;
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const [data, setDataRaw] = useState<T | null>(null);
  const [loading, setLoading] = useState(immediate);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    if (!immediate) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetcherRef
      .current()
      .then((result) => {
        if (cancelled || !mountedRef.current) return;
        setDataRaw(result);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (cancelled || !mountedRef.current) return;
        setError(extractApiMessage(err));
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tick, immediate, ...deps]);

  const reload = useCallback(() => setTick((value) => value + 1), []);

  const setData = useCallback((updater: T | null | ((current: T | null) => T | null)) => {
    setDataRaw((current) =>
      typeof updater === 'function' ? (updater as (value: T | null) => T | null)(current) : updater,
    );
  }, []);

  return { data, loading, error, reload, setData };
}
