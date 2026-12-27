import { useEffect, useState } from "react";
import { api } from "./api";

export function useFetch(path) {
  const [state, setState] = useState({
    data: null,
    error: "",
    loading: true,
  });

  useEffect(() => {
    let cancelled = false;
    setState({ data: null, error: "", loading: true });

    api(path)
      .then((data) =>
        !cancelled && setState({ data, error: "", loading: false })
      )
      .catch(
        (e) =>
          !cancelled &&
          setState({ data: null, error: e.message, loading: false })
      );

    return () => {
      cancelled = true;
    };
  }, [path]);

  return state;
}
