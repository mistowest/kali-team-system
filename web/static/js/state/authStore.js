// Authentication store using EventTarget for state management
// web/static/js/state/authStore.js

import { getCurrentUser, login, logout } from '../api/auth.js';

class AuthStore extends EventTarget {
  constructor() {
    super();
    this.user = null;
    this.isAuthenticated = false;

    // Initialize by checking current user
    this._init();
  }

  async _init() {
    try {
      const userData = await getCurrentUser();
      this._setUser(userData);
    } catch (error) {
      // User not authenticated
      this._clearUser();
    }
  }

  _setUser(userData) {
    this.user = userData;
    this.isAuthenticated = !!userData;
    this.dispatchEvent(new CustomEvent('auth-change', { detail: this.user }));
  }

  _clearUser() {
    this.user = null;
    this.isAuthenticated = false;
    this.dispatchEvent(new CustomEvent('auth-change', { detail: null }));
  }

  async login(email, password) {
    try {
      const userData = await login(email, password);
      this._setUser(userData);
      return { success: true, user: userData };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async logout() {
    try {
      await logout();
      this._clearUser();
      return { success: true };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  getUser() {
    return this.user;
  }

  isLoggedIn() {
    return this.isAuthenticated;
  }
}

// Create and export singleton instance
export const authStore = new AuthStore();