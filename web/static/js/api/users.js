import apiFetch from './client.js';
// User API functions

/**
 * Get current user info
 * @returns {Promise<Object>} User data
 */
export async function getMe() {
  const response = await apiFetch('/api/v1/users/me');
  return response.json();
}

/**
 * Get user's watch history
 * @returns {Promise<Array>} List of history entries
 */
export async function getHistory() {
  const response = await apiFetch('/api/v1/users/me/history');
  return response.json();
}

/**
 * Update user's subscription plan
 * @param {string} userId - User ID
 * @param {string} plan - New plan (free or premium)
 * @returns {Promise<Object>} Updated user data
 */
export async function updateUserPlan(userId, plan) {
  const response = await apiFetch(`/api/v1/users/me/plan`, {
    method: 'PUT',
    body: JSON.stringify({ user_id: userId, novo_plano: plan })
  });

  return response.json();
}

/**
 * Update user's role
 * @param {string} userId - User ID
 * @param {string} roleId - New role ID
 * @returns {Promise<Object>} Updated user data
 */
export async function updateUserRole(userId, roleId) {
  const response = await apiFetch(`/api/v1/users/me/role`, {
    method: 'PUT',
    body: JSON.stringify({ user_id: userId, role_id: roleId })
  });

  return response.json();
}

// Note: Other user endpoints require super_admin role and would be in admin panel