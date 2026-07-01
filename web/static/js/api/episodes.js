import apiFetch from './client.js';

function normalizeApiResponse(payload) {
  if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'data')) {
    return payload;
  }
  return { success: true, data: payload };
}

// Episode API functions

/**
 * Get list of episodes
 * @param {Object} params - { skip, limit }
 * @returns {Promise<Array>} List of episodes
 */
export async function getEpisodes(params = {}) {
  const queryString = new URLSearchParams(params).toString();
  const path = queryString ? `/api/v1/episodes?${queryString}` : '/api/v1/episodes';

  const response = await apiFetch(path);
  return normalizeApiResponse(await response.json());
}

/**
 * Get episode by ID
 * @param {string} episodeId - Episode ID
 * @returns {Promise<Object>} Episode data
 */
export async function getEpisode(episodeId) {
  const response = await apiFetch(`/api/v1/episodes/${encodeURIComponent(episodeId)}`);
  return normalizeApiResponse(await response.json());
}

/**
 * Create a new episode
 * @param {Object} episodeData - Episode data
 * @returns {Promise<Object>} Created episode
 */
export async function createEpisode(episodeData) {
  const response = await apiFetch('/api/v1/episodes', {
    method: 'POST',
    body: JSON.stringify(episodeData)
  });

  return normalizeApiResponse(await response.json());
}

/**
 * Update an existing episode
 * @param {string} episodeId - Episode ID
 * @param {Object} episodeData - Update data
 * @returns {Promise<Object>} Updated episode
 */
export async function updateEpisode(episodeId, episodeData) {
  const response = await apiFetch(`/api/v1/episodes/${encodeURIComponent(episodeId)}`, {
    method: 'PUT',
    body: JSON.stringify(episodeData)
  });

  return normalizeApiResponse(await response.json());
}

/**
 * Delete an episode
 * @param {string} episodeId - Episode ID
 * @returns {Promise<void>}
 */
export async function deleteEpisode(episodeId) {
  await apiFetch(`/api/v1/episodes/${encodeURIComponent(episodeId)}`, {
    method: 'DELETE'
  });
}

/**
 * Get watch URL for an episode (signed URL)
 * @param {string} episodeId - Episode ID
 * @returns {Promise<Object>} Signed URL and expiration
 */
export async function getWatchUrl(episodeId) {
  const response = await apiFetch(`/api/v1/episodes/${encodeURIComponent(episodeId)}/watch`);
  return normalizeApiResponse(await response.json());
}

/**
 * Get comments for an episode
 * @param {string} episodeId - Episode ID
 * @param {Object} params - { skip, limit, approved_only }
 * @returns {Promise<Array>} List of comments
 */
export async function getEpisodeComments(episodeId, params = {}) {
  const queryString = new URLSearchParams(params).toString();
  const path = queryString ? `/api/v1/comments/${encodeURIComponent(episodeId)}?${queryString}` : `/api/v1/comments/${encodeURIComponent(episodeId)}`;

  const response = await apiFetch(path);
  return normalizeApiResponse(await response.json());
}

/**
 * Post a comment on an episode
 * @param {string} episodeId - Episode ID
 * @param {Object} commentData - Comment data
 * @returns {Promise<Object>} Created comment
 */
export async function postEpisodeComment(episodeId, commentData) {
  const response = await apiFetch(`/api/v1/comments/${encodeURIComponent(episodeId)}`, {
    method: 'POST',
    body: JSON.stringify(commentData)
  });

  return normalizeApiResponse(await response.json());
}

/**
 * Get free episodes (non-premium)
 * @param {Object} params - { skip, limit }
 * @returns {Promise<Array>} List of free episodes
 */
export async function getFreeEpisodes(params = {}) {
  const queryString = new URLSearchParams(params).toString();
  const path = queryString ? `/api/v1/episodes/free?${queryString}` : '/api/v1/episodes/free';

  const response = await apiFetch(path);
  return normalizeApiResponse(await response.json());
}

/**
 * Get premium episodes (requires auth)
 * @param {Object} params - { skip, limit }
 * @returns {Promise<Array>} List of premium episodes
 */
export async function getPremiumEpisodes(params = {}) {
  const queryString = new URLSearchParams(params).toString();
  const path = queryString ? `/api/v1/episodes/premium?${queryString}` : '/api/v1/episodes/premium';

  const response = await apiFetch(path);
  return normalizeApiResponse(await response.json());
}