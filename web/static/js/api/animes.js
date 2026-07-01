import apiFetch from './client.js';

function normalizeApiResponse(payload) {
  if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'data')) {
    return payload;
  }
  return { success: true, data: payload };
}

/**
 * Get list of animes
 * @param {Object} params - { skip, limit, status }
 * @returns {Promise<Object>} Normalized API response with data array
 */
export async function getAnimes(params = {}) {
  const queryString = new URLSearchParams(params).toString();
  const path = queryString ? `/api/v1/animes/?${queryString}` : '/api/v1/animes/';

  const response = await apiFetch(path);
  const payload = await response.json();
  return normalizeApiResponse(payload);
}

/**
 * Get anime by ID
 * @param {string} animeId - Anime ID
 * @returns {Promise<Object>} Normalized API response with anime data
 */
export async function getAnime(animeId) {
  const response = await apiFetch(`/api/v1/animes/${encodeURIComponent(animeId)}`);
  const payload = await response.json();
  return normalizeApiResponse(payload);
}

/**
 * Create a new anime
 * @param {Object} animeData - Anime data
 * @returns {Promise<Object>} Normalized API response with created anime
 */
export async function createAnime(animeData) {
  const response = await apiFetch('/api/v1/animes/', {
    method: 'POST',
    body: JSON.stringify(animeData)
  });

  const payload = await response.json();
  return normalizeApiResponse(payload);
}

/**
 * Update an existing anime
 * @param {string} animeId - Anime ID
 * @param {Object} animeData - Update data
 * @returns {Promise<Object>} Normalized API response with updated anime
 */
export async function updateAnime(animeId, animeData) {
  const response = await apiFetch(`/api/v1/animes/${encodeURIComponent(animeId)}`, {
    method: 'PUT',
    body: JSON.stringify(animeData)
  });

  const payload = await response.json();
  return normalizeApiResponse(payload);
}

/**
 * Delete an anime
 * @param {string} animeId - Anime ID
 * @returns {Promise<void>}
 */
export async function deleteAnime(animeId) {
  await apiFetch(`/api/v1/animes/${encodeURIComponent(animeId)}`, {
    method: 'DELETE'
  });
}

/**
 * Get episodes for an anime
 * @param {string} animeId - Anime ID
 * @param {Object} params - { skip, limit }
 * @returns {Promise<Object>} Normalized API response with episode list
 */
export async function getAnimeEpisodes(animeId, params = {}) {
  const queryString = new URLSearchParams(params).toString();
  const path = queryString ? `/api/v1/animes/${encodeURIComponent(animeId)}/episodes?${queryString}` : `/api/v1/animes/${encodeURIComponent(animeId)}/episodes`;

  const response = await apiFetch(path);
  const payload = await response.json();
  return normalizeApiResponse(payload);
}
