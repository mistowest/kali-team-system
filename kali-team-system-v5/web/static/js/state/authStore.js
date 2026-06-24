// Auth Store
// Manages authentication state using CustomEvent for pub/sub

let user = null;
let isAuthenticated = false;

// Event types
export const AUTH_EVENTS = {
  LOGIN: 'auth:login',
  LOGOUT: 'auth:logout',
  USER_UPDATE: 'auth:userUpdate'
};

/**
 * Set user data and authentication state
 * @param {Object} userData - User data from API
 */
export function setUser(userData) {
  user = userData;
  isAuthenticated = !!userData;

  // Dispatch event for listeners
  document.dispatchEvent(new CustomEvent(AUTH_EVENTS.USER_UPDATE, {
    detail: { user, isAuthenticated }
  }));

  if (isAuthenticated) {
    document.dispatchEvent(new CustomEvent(AUTH_EVENTS.LOGIN, {
      detail: { user }
    }));
  } else {
    document.dispatchEvent(new CustomEvent(AUTH_EVENTS.LOGOUT, {}));
  }
}

/**
 * Get current user data
 * @returns {Object|null} User data or null if not authenticated
 */
export function getUser() {
  return user;
}

/**
 * Check if user is authenticated
 * @returns {boolean} True if authenticated
 */
export function isUserAuthenticated() {
  return isAuthenticated;
}

/**
 * Clear user data and set unauthenticated state
 */
export function clearUser() {
  user = null;
  isAuthenticated = false;

  document.dispatchEvent(new CustomEvent(AUTH_EVENTS.LOGOUT, {}));
  document.dispatchEvent(new CustomEvent(AUTH_EVENTS.USER_UPDATE, {
    detail: { user, isAuthenticated }
  }));
}

/**
 * Subscribe to auth state changes
 * @param {string} eventType - One of AUTH_EVENTS
 * @param {Function} callback - Callback function
 * @returns {Function} Unsubscribe function
 */
export function onAuthChange(eventType, callback) {
  const handler = (e) => callback(e.detail);
  document.addEventListener(eventType, handler);

  // Return unsubscribe function
  return () => {
    document.removeEventListener(eventType, handler);
  };
}

/**
 * Initialize auth state from existing session (if any)
 * This would typically check for a session cookie or make an API call
 * For now, we'll leave it empty as the apiFetch client handles 401 responses
 */
export async function initAuthState() {
  try {
    // Try to get current user info
    const response = await fetch(`${API_BASE}/api/v1/auth/me`, {
      credentials: 'include'
    });

    if (response.ok) {
      const userData = await response.json();
      setUser(userData);
    } else {
      clearUser();
    }
  } catch (error) {
    clearUser();
  }
}