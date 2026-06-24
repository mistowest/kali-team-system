// API Base URL configuration.
// Use same-origin so both deployments work:
// - http://localhost:4321 -> Nginx proxies /api/* to the backend
// - http://localhost:8000 -> FastAPI serves /api/* directly
const API_BASE = window.location.origin;

let refreshPromise = null;

async function apiFetch(path, options = {}) {
  const requestPath = path.startsWith('/') ? path : `/${path}`;
  const headers = { ...(options.headers || {}) };

  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${requestPath}`, {
    ...options,
    credentials: 'include',
    headers,
  });

  if (res.status !== 401) {
    if (!res.ok) {
      const body = await res.text().catch(() => '');
      throw new Error(`API request failed: ${res.status} ${res.statusText} ${requestPath} ${body}`);
    }
    return res;
  }

  refreshPromise ??= fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
  }).finally(() => {
    refreshPromise = null;
  });

  const refreshRes = await refreshPromise;
  if (!refreshRes.ok) {
    window.location.href = '/login';
    throw new Error('Session expired');
  }

  const retry = await fetch(`${API_BASE}${requestPath}`, {
    ...options,
    credentials: 'include',
    headers,
  });

  if (!retry.ok) {
    const body = await retry.text().catch(() => '');
    throw new Error(`API request failed after refresh: ${retry.status} ${retry.statusText} ${requestPath} ${body}`);
  }

  return retry;
}

window.apiFetch = apiFetch;
export default apiFetch;
