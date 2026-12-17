import { useEffect, useState } from 'react';

export type Load<T> = { status: 'loading' } | { status: 'error'; error: string } | { status: 'ready'; data: T };

const cache = new Map<string, Promise<unknown>>();

export function getJson<T>(path: string): Promise<T> {
  const hit = cache.get(path);
  if (hit) return hit as Promise<T>;
  const p = fetch(import.meta.env.BASE_URL + 'data/site/' + path).then((r) => {
    if (!r.ok) throw new Error(path + ': HTTP ' + r.status);
    return r.json() as Promise<T>;
  });
  cache.set(path, p);
  p.catch(() => {
    cache.delete(path);
  });
  return p;
}

export function useJson<T>(path: string | null): Load<T> {
  const [state, setState] = useState<Load<T>>({ status: 'loading' });
  useEffect(() => {
    if (path === null) return undefined;
    let live = true;
    setState({ status: 'loading' });
    getJson<T>(path)
      .then((data) => {
        if (live) setState({ status: 'ready', data });
      })
      .catch((e: unknown) => {
        if (live) setState({ status: 'error', error: e instanceof Error ? e.message : String(e) });
      });
    return () => {
      live = false;
    };
  }, [path]);
  return state;
}
