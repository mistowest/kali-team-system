// API client with automatic token refresh
// web/static/js/api/client.js/api/client.js

let refreshPromise = null;
const API_BASE = document.querySelector('meta[name="api-base"]')?.content ?? 'http://localhost:8000';

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: 'include', // envia cookies HttpOnly automaticamente
    headers: { 'Content-Type': 'application/json', ...options.headers },
  });

  if (res.status !== 401) return res;

  // Evita múltiplos refreshes simultâneos (fila implícita via promise compartilhada)
  refreshPromise ??= fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
  }).finally(() => { refreshPromise = null; });

  const refreshRes = await refreshPromise;
  if (!refreshRes.ok) {
    window.location.href = '/login';
    throw new Error('Session expired');
  }

  return fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...options.headers },
  });
}

export { apiFetch };