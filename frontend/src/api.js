// Streams an investigation over Server-Sent Events.
// Returns the EventSource so the caller can close() it.
const BASE = import.meta.env.VITE_API_BASE || "/api";

export function streamResearch(query, { onProgress, onResult, onError }) {
  const url = `${BASE}/research/stream?query=${encodeURIComponent(query)}`;
  const es = new EventSource(url);
  let settled = false; // set once we get a terminal event

  es.addEventListener("progress", (e) => {
    try {
      onProgress?.(JSON.parse(e.data));
    } catch (_) {}
  });

  es.addEventListener("result", (e) => {
    settled = true;
    try {
      onResult?.(JSON.parse(e.data));
    } finally {
      es.close();
    }
  });

  es.addEventListener("error", (e) => {
    // A server-sent error carries data; a transport drop after we've already
    // settled is just the connection closing — ignore it.
    if (settled) return;
    if (e && e.data) {
      settled = true;
      let detail = "Something went wrong.";
      try {
        detail = JSON.parse(e.data).detail || detail;
      } catch (_) {}
      onError?.(detail);
      es.close();
      return;
    }
    settled = true;
    onError?.("Could not reach the research service.");
    es.close();
  });

  return es;
}
