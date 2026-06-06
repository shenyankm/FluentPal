"use client";

import { useEffect, useRef, useState } from "react";

import { getToken } from "@/lib/api";

export type AsyncResource<T> = {
  data: T | null;
  loading: boolean;
  error: string | null;
};

/**
 * Loads a single async data source independently of any other source.
 *
 * Each dashboard/shell section uses its own resource so that one failing
 * endpoint never blocks rendering of the rest of the page. When the user is
 * not authenticated the fetch is skipped and the resource resolves to an
 * empty (data === null, loading === false) state instead of erroring.
 *
 * The loader is read from a ref so it only runs once on mount; callers should
 * pass a module-level api wrapper (e.g. `learningPath`) as the loader.
 */
export function useAsyncResource<T>(loader: () => Promise<T>): AsyncResource<T> {
  const [state, setState] = useState<AsyncResource<T>>({
    data: null,
    loading: true,
    error: null,
  });

  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  useEffect(() => {
    if (!getToken()) {
      setState({ data: null, loading: false, error: null });
      return;
    }

    let active = true;
    setState({ data: null, loading: true, error: null });

    loaderRef
      .current()
      .then((data) => {
        if (active) {
          setState({ data, loading: false, error: null });
        }
      })
      .catch((err) => {
        if (active) {
          setState({
            data: null,
            loading: false,
            error: err instanceof Error ? err.message : "request_failed",
          });
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return state;
}
