import { getCurrentUser } from '../api/auth.js';

let user = null;
let isAuthenticated = false;

export const AUTH_EVENTS = {
  LOGIN: 'auth:login',
  LOGOUT: 'auth:logout',
  USER_UPDATE: 'auth:userUpdate'
};

function normalizeUserProfile(userData) {
  if (!userData || typeof userData !== 'object') return null;
  return {
    id: String(userData.id || userData.user_id || ''),
    email: String(userData.email || ''),
    tipo_plano: String(userData.tipo_plano || 'free'),
    effective_plan: String(userData.effective_plan || userData.tipo_plano || 'free'),
    plan_status: String(userData.plan_status || 'free'),
  };
}

export function setUser(userData) {
  user = normalizeUserProfile(userData);
  isAuthenticated = !!(user && user.id);

  const safeDetail = { user, isAuthenticated };
  document.dispatchEvent(new CustomEvent(AUTH_EVENTS.USER_UPDATE, { detail: safeDetail }));
  document.dispatchEvent(new CustomEvent(isAuthenticated ? AUTH_EVENTS.LOGIN : AUTH_EVENTS.LOGOUT, {
    detail: isAuthenticated ? safeDetail : {}
  }));
}

export function getUser() {
  return user;
}

export function isUserAuthenticated() {
  return isAuthenticated;
}

export const isAuthenticatedUser = isUserAuthenticated;

export function clearUser() {
  user = null;
  isAuthenticated = false;
  document.dispatchEvent(new CustomEvent(AUTH_EVENTS.LOGOUT, {}));
  document.dispatchEvent(new CustomEvent(AUTH_EVENTS.USER_UPDATE, { detail: { user, isAuthenticated } }));
}

export function onAuthChange(eventType, callback) {
  const handler = (e) => callback(e.detail);
  document.addEventListener(eventType, handler);
  return () => document.removeEventListener(eventType, handler);
}

export async function initAuthState() {
  try {
    const response = await getCurrentUser();
    setUser(response.data || response);
  } catch (error) {
    clearUser();
  }
}
