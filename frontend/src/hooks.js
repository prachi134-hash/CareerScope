import { useEffect, useState } from "react";
import { api } from "./api";

const TTL = 10 * 60 * 1000;
const cache = new Map();
const inflight = new Map();

const fresh = (path) => {
  const hit = cache.get(path);
  return hit && Date.now() - hit.at < TTL;
};

function load(path) {
  if (!inflight.has(path)) {
    inflight.set(
      path,
      api(path)
        .then((data) => {
          cache.set(path, { data, at: Date.now() });
          return data;
        })
        .finally(() => inflight.delete(path))
    );
  }
  return inflight.get(path);
}

export function useFetch(path) {
  const [, rerender] = useState(0);
  const [err, setErr] = useState({ path: "", message: "" });
  const hit = fresh(path) ? cache.get(path) : null;

  useEffect(() => {
    if (fresh(path)) return;

    let cancelled = false;

    load(path)
      .then(() => !cancelled && rerender((n) => n + 1))
      .catch((e) => !cancelled && setErr({ path, message: e.message }));

    return () => {
      cancelled = true;
    };
  }, [path]);

  if (hit) return { data: hit.data, error: "", loading: false };

  const error = err.path === path ? err.message : "";
  return { data: null, error, loading: !error };
}
