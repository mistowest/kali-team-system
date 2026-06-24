// Cookie utilities
// Note: For security, we only handle non-sensitive cookies here
// JWT tokens are handled automatically by the browser via credentials: 'include'

/**
 * Get cookie value by name
 * @param {string} name - Cookie name
 * @returns {string|null} Cookie value or null if not found
 */
export function getCookie(name) {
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

/**
 * Set cookie
 * @param {string} name - Cookie name
 * @param {string} value - Cookie value
 * @param {Object} options - { days, path, domain, secure, sameSite }
 */
export function setCookie(name, value, options = {}) {
  let cookie = `${name}=${encodeURIComponent(value)}`;

  if (options.days) {
    const date = new Date();
    date.setTime(date.getTime() + (options.days * 24 * 60 * 60 * 1000));
    cookie += `; expires=${date.toUTCString()}`;
  }

  if (options.path) cookie += `; path=${options.path}`;
  if (options.domain) cookie += `; domain=${options.domain}`;
  if (options.secure) cookie += `; secure`;
  if (options.sameSite) cookie += `; samesite=${options.sameSite}`;

  document.cookie = cookie;
}

/**
 * Delete cookie by name
 * @param {string} name - Cookie name
 * @param {Object} options - { path, domain }
 */
export function deleteCookie(name, options = {}) {
  options = { ...options, expires: 'Thu, 01 Jan 1970 00:00:00 GMT' };
  setCookie(name, '', options);
}

/**
 * Check if cookies are enabled
 * @returns {boolean} True if cookies are enabled
 */
export function areCookiesEnabled() {
  return navigator.cookieEnabled;
}

/**
 * Get all cookies as object
 * @returns {Object} Object with cookie names as keys and values as values
 */
export function getAllCookies() {
  const cookies = {};
  if (!document.cookie) return cookies;

  document.cookie.split(';').forEach(cookie => {
    cookie = cookie.trim();
    const [name, ...valueParts] = cookie.split('=');
    if (name) {
      cookies[name.trim()] = decodeURIComponent(valueParts.join('='));
    }
  });
  return cookies;
}