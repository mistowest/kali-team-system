// Cookie utilities for non-sensitive, readable cookies only.
// JWT cookies are HttpOnly and must never be handled by this module.

const READABLE_COOKIE_ALLOWLIST = new Set(['__Host-csrf_token']);

export function getCookie(name) {
  if (!READABLE_COOKIE_ALLOWLIST.has(name)) throw new Error('Cookie name is not readable by frontend policy');
  if (!document.cookie) return null;

  const cookies = document.cookie.split(';');
  for (let cookie of cookies) {
    cookie = cookie.trim();
    if (cookie.startsWith(name + '=')) {
      return cookie.substring(name.length + 1);
    }
  }
  return null;
}

export function areCookiesEnabled() {
  return navigator.cookieEnabled;
}
