const BASE_URL = "http://localhost:3002";

export function runPipeline(topic, callbacks, options = {}) {
  const params = new URLSearchParams({ topic });
  if (options.builderMode) params.set("builder_mode", "true");
  const url = `${BASE_URL}/api/run?${params.toString()}`;
  return consumeSse(url, callbacks);
}

function consumeSse(url, callbacks) {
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

async function requestJson(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail || `Request failed: ${response.status}`);
  }

  return response.json();
}

async function postJson(path, body, token) {
  return requestJson(path, { method: "POST", body: JSON.stringify(body), token });
}

async function getJson(path, token) {
  return requestJson(path, { method: "GET", token });
}

async function deleteJson(path, token) {
  return requestJson(path, { method: "DELETE", token });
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

export function runGapFinder(topic, papers, landscape) {
  return postJson("/api/gaps", { topic, papers, landscape });
}

export function runCollision(topicA, topicB, callbacks) {
  const params = new URLSearchParams({ topic_a: topicA, topic_b: topicB });
  return consumeSse(`${BASE_URL}/api/collision/run?${params.toString()}`, callbacks);
}

export function runDiff(topic, windowA, windowB, callbacks) {
  const params = new URLSearchParams({ topic, window_a: String(windowA), window_b: String(windowB) });
  return consumeSse(`${BASE_URL}/api/diff/run?${params.toString()}`, callbacks);
}

export function runBuilderMode(topic, landscape, gaps) {
  return postJson("/api/build", { topic, landscape, gaps });
}

export function fetchVelocity(topic, themes = [], months = 24) {
  const params = new URLSearchParams({ topic, months: String(months) });
  if (themes.length) params.set("themes", themes.join(","));
  return getJson(`/api/velocity?${params.toString()}`);
}

export function saveWorkspace(topic, resultJson, isShared, token) {
  return postJson("/api/workspaces", { topic, result_json: resultJson, is_shared: isShared }, token);
}

export function listWorkspaces(token) {
  return getJson("/api/workspaces", token);
}

export function getWorkspace(id, token) {
  return getJson(`/api/workspaces/${id}`, token);
}

export function deleteWorkspace(id, token) {
  return deleteJson(`/api/workspaces/${id}`, token);
}

export function addAnnotation(workspaceId, paperTitle, note, token) {
  return postJson(`/api/workspaces/${workspaceId}/annotations`, { paper_title: paperTitle, note }, token);
}

export function listAnnotations(workspaceId, token) {
  return getJson(`/api/workspaces/${workspaceId}/annotations`, token);
}

export function createOrg(name, token) {
  return postJson("/api/orgs", { name }, token);
}

export function listOrgs(token) {
  return getJson("/api/orgs", token);
}

export function inviteMember(orgId, email, token) {
  return postJson(`/api/orgs/${orgId}/members`, { email }, token);
}

export function shareWorkspace(workspaceId, orgId, token) {
  return postJson(`/api/workspaces/${workspaceId}/share`, { org_id: orgId }, token);
}

export function listOrgWorkspaces(orgId, token) {
  return getJson(`/api/orgs/${orgId}/workspaces`, token);
}

export function createDigest(topic, email, frequency, token) {
  return postJson("/api/digests", { topic, email, frequency }, token);
}

export function listDigests(token) {
  return getJson("/api/digests", token);
}

export function deleteDigest(id, token) {
  return deleteJson(`/api/digests/${id}`, token);
}
