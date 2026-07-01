import { getCookie } from '../utils/cookie.js';

const API_BASE = window.location.origin;

let refreshPromise = null;

function csrfCookie() {
  return getCookie('__Host-csrf_token');
}

function isUnsafe(method) {
  return ['POST', 'PUT', 'PATCH', 'DELETE'].includes(String(method || 'GET').toUpperCase());
}

function buildHeaders(options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (isUnsafe(options.method) && !headers['X-CSRF-Token']) {
    const csrfToken = csrfCookie();
    if (csrfToken) headers['X-CSRF-Token'] = csrfToken;
  }
  return headers;
}

function safeError(status, statusText, requestPath) {
  return new Error(`API request failed: ${status} ${statusText || ''} ${requestPath}`.trim());
}

async function apiFetch(path, options = {}) {
  const requestPath = path.startsWith('/') ? path : `/${path}`;
  const headers = buildHeaders(options);

  const res = await fetch(`${API_BASE}${requestPath}`, {
    ...options,
    credentials: 'include',
    headers,
  });

  if (res.status !== 401) {
    if (!res.ok) {
      throw safeError(res.status, res.statusText, requestPath);
    }
    return res;
  }

  if (requestPath.startsWith('/api/v1/auth/login') || requestPath.startsWith('/api/v1/auth/register') || requestPath.startsWith('/api/v1/auth/refresh')) {
    throw new Error('Unauthorized');
  }

  refreshPromise ??= fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
    headers: buildHeaders({ method: 'POST' }),
  }).finally(() => {
    refreshPromise = null;
  });

  const refreshRes = await refreshPromise;
  if (!refreshRes.ok && refreshRes.status !== 409) {
    window.location.href = '/login';
    throw new Error('Session expired');
  }
  // 409 means another tab/request already rotated the refresh token within
  // the benign race window. Keep the browser cookies intact and retry the
  // original request instead of treating the session as expired.

  const retry = await fetch(`${API_BASE}${requestPath}`, {
    ...options,
    credentials: 'include',
    headers: buildHeaders(options),
  });

  if (!retry.ok) {
    throw safeError(retry.status, retry.statusText, requestPath);
  }

  return retry;
}

export default apiFetch;
