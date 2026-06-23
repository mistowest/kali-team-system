// Cookie utilities for non-sensitive data
// web/static/js/utils/cookie.js

/** Lê cookies não-sensíveis (tokens NUNCA passam por aqui) */
export function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

/** Define um cookie não-sensível */
export function setCookie(name, value, options = {}) {
  let cookie = `${name}=${encodeURIComponent(value)}`;

  if (options.expires instanceof Date) {
    cookie += `; expires=${options.expires.toUTCString()}`;
  }

  if (options.path) {
    cookie += `; path=${options.path}`;
  }

  if (options.domain) {
    cookie += `; domain=${options.domain}`;
  }

  if (options.secure) {
    cookie += `; secure`;
  }

  if (options.sameSite) {
    cookie += `; samesite=${options.sameSite}`;
  }

  document.cookie = cookie;
}

/** Remove um cookie */
export function deleteCookie(name, options = {}) {
  setCookie(name, '', {
    expires: new Date(0),
    ...options
  });
}

export { getCookie, setCookie, deleteCookie };