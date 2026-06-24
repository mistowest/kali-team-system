import apiFetch from './client.js';

export async function register(userData) {
  const response = await apiFetch('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify(userData),
  });

  return response.json();
}

export async function login(credentials) {
  const formData = new URLSearchParams();
  formData.append('username', credentials.email);
  formData.append('password', credentials.password);

  const response = await apiFetch('/api/v1/auth/login', {
    method: 'POST',
    body: formData,
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  });

  return response.json();
}

export async function logout(refreshToken = null) {
  await apiFetch('/api/v1/auth/logout', {
    method: 'POST',
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
}

export async function refreshToken(refreshTokenValue = null) {
  const response = await apiFetch('/api/v1/auth/refresh', {
    method: 'POST',
    body: JSON.stringify({ refresh_token: refreshTokenValue }),
  });

  return response.json();
}

export async function getCurrentUser() {
  const response = await apiFetch('/api/v1/auth/me');
  return response.json();
}

export async function isAuthenticated() {
  try {
    await getCurrentUser();
    return true;
  } catch (error) {
    return false;
  }
}
