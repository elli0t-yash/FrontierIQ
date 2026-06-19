const BASE_URL = "http://localhost:3002";

export function runPipeline(topic, callbacks) {
  const url = `${BASE_URL}/api/run?topic=${encodeURIComponent(topic)}`;
  const source = new EventSource(url);

  source.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data);

      if (payload.status === "running") {
        callbacks.onStageStart?.(payload.stage);
      } else if (payload.status === "done") {
        callbacks.onStageData?.(payload.stage, payload.data);
      } else if (payload.status === "complete") {
        callbacks.onComplete?.();
        source.close();
      } else if (payload.status === "error") {
        callbacks.onError?.(payload.error || "Pipeline failed");
        source.close();
      }
    } catch (error) {
      callbacks.onError?.(error.message);
      source.close();
    }
  };

  source.onerror = () => {
    callbacks.onError?.("SSE connection failed");
    source.close();
  };

  return () => source.close();
}

async function postJson(path, body) {
  const response = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail || `Request failed: ${response.status}`);
  }

  return response.json();
}

export function searchPapers(topic, maxResults = 12) {
  return postJson("/api/search", { topic, max_results: maxResults });
}

export function rerankPapers(topic, papers) {
  return postJson("/api/rerank", { topic, papers });
}

export function extractPapers(topic, papers) {
  return postJson("/api/extract", { topic, papers });
}

export function synthesizeLandscape(topic, papers) {
  return postJson("/api/synthesize", { topic, papers });
}
