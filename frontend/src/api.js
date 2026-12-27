const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

export async function api(path, { method = "GET", form } = {}) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, { method, body: form });
  } catch {
    throw new ApiError("Cannot reach the server. Is the backend running?", 0);
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    /* empty or non-JSON body */
  }

  if (!res.ok) {
    throw new ApiError(
      data?.error || `Request failed (${res.status})`,
      res.status
    );
  }

  return data;
}
