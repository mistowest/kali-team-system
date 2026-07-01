import apiFetch from './client.js';

function normalizeApiResponse(payload) {
  if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'data')) {
    return payload;
  }
  return { success: true, data: payload };
}

export async function register(userData) {
  const response = await apiFetch('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify(userData),
  });
  return normalizeApiResponse(await response.json());
}

export async function login(credentials) {
  const formData = new URLSearchParams();
  formData.append('username', credentials.email);
  formData.append('password', credentials.password);
  if (credentials.website_url) formData.append('website_url', credentials.website_url);
  for (const key of ['role_id', 'tipo_plano', 'client_price', 'premium_price', 'bait_item']) {
    if (Object.prototype.hasOwnProperty.call(credentials, key)) formData.append(key, credentials[key]);
  }

  const response = await apiFetch('/api/v1/auth/login', {
    method: 'POST',
    body: formData,
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  });
  return normalizeApiResponse(await response.json());
}

export async function logout() {
  await apiFetch('/api/v1/auth/logout', { method: 'POST' });
}

export async function refreshToken() {
  const response = await apiFetch('/api/v1/auth/refresh', { method: 'POST' });
  return normalizeApiResponse(await response.json());
}

export async function getCurrentUser() {
  const response = await apiFetch('/api/v1/auth/me');
  return normalizeApiResponse(await response.json());
}

export async function isAuthenticated() {
  try {
    await getCurrentUser();
    return true;
  } catch (error) {
    return false;
  }
}


export async function verifyEmailToken(token) {
  const response = await apiFetch('/api/v1/auth/verify-email', {
    method: 'POST',
    body: JSON.stringify({ token }),
  });
  return normalizeApiResponse(await response.json());
}

export async function requestPasswordReset(email) {
  const response = await apiFetch('/api/v1/auth/password/reset/request', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
  return normalizeApiResponse(await response.json());
}

export async function confirmPasswordReset(token, newPassword) {
  const response = await apiFetch('/api/v1/auth/password/reset/confirm', {
    method: 'POST',
    body: JSON.stringify({ token, new_password: newPassword }),
  });
  return normalizeApiResponse(await response.json());
}

export async function requestAdminMfaChallenge() {
  const response = await apiFetch('/api/v1/auth/admin/mfa/challenge', { method: 'POST' });
  return normalizeApiResponse(await response.json());
}

export async function verifyAdminMfaCode(code) {
  const response = await apiFetch('/api/v1/auth/admin/mfa/verify', {
    method: 'POST',
    body: JSON.stringify({ code }),
  });
  return normalizeApiResponse(await response.json());
}

export async function enrollAdminStrongMfa() {
  const response = await apiFetch('/api/v1/auth/admin/strong-mfa/enroll', { method: 'POST' });
  return normalizeApiResponse(await response.json());
}

export async function verifyAdminStrongMfa(code) {
  const response = await apiFetch('/api/v1/auth/admin/strong-mfa/verify', {
    method: 'POST',
    body: JSON.stringify({ code }),
  });
  return normalizeApiResponse(await response.json());
}

export async function resendEmailVerification(email) {
  const response = await apiFetch('/api/v1/auth/verify-email/resend', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
  return normalizeApiResponse(await response.json());
}
