// Authentication functions
// web/static/js/api/auth.js

import { apiFetch } from './client.js';

export async function login(email, password) {
  const formData = new FormData();
  formData.append('username', email);
  formData.append('password', password);

  const res = await apiFetch('/api/v1/auth/login', {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const errorData = await res.json();
    throw new Error(errorData.detail || 'Login failed');
  }

  return res.json();
}

export async function register(userData) {
  const res = await apiFetch('/api/v1/auth/register', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(userData),
  });

  if (!res.ok) {
    const errorData = await res.json();
    throw new Error(errorData.detail || 'Registration failed');
  }

  return res.json();
}

export async function refreshToken() {
  const res = await apiFetch('/api/v1/auth/refresh', {
    method: 'POST',
    credentials: 'include',
  });

  if (!res.ok) {
    throw new Error('Token refresh failed');
  }

  return res.json();
}

export async function logout() {
  const res = await apiFetch('/api/v1/auth/logout', {
    method: 'POST',
    credentials: 'include',
  });

  if (!res.ok) {
    throw new Error('Logout failed');
  }

  return res.json();
}

export async function forgotPassword(email) {
  const res = await apiFetch('/api/v1/auth/forgot-password', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ email }),
  });

  if (!res.ok) {
    const errorData = await res.json();
    throw new Error(errorData.detail || 'Forgot password failed');
  }

  return res.json();
}

export async function resetPassword(token, password) {
  const res = await apiFetch('/api/v1/auth/reset-password', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ token, password }),
  });

  if (!res.ok) {
    const errorData = await res.json();
    throw new Error(errorData.detail || 'Reset password failed');
  }

  return res.json();
}

export async function getCurrentUser() {
  const res = await apiFetch('/api/v1/users/me', {
    credentials: 'include',
  });

  if (!res.ok) {
    throw new Error('Failed to get current user');
  }

  return res.json();
}