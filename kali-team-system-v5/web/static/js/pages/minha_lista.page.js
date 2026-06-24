// Minha Lista page - User's anime list

import { getAnimes } from '../api/animes.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';

// DOM elements
const listEmpty = document.getElementById('list-empty');
const listContent = document.getElementById('list-content');

/**
 * Initialize the my list page
 */
async function initMyListPage() {
  // Check if user is authenticated
  if (!isUserAuthenticated()) {
    window.location.href = '/login';
    return;
  }

  showLoading();

  try {
    // In a real implementation, we would fetch the user's list from the API
    // For now, we'll just show some placeholder data or an empty state

    // Simulate loading user's list (placeholder)
    const userAnimes = await getUserListPlaceholder();

    if (userAnimes.length === 0) {
      showEmptyState();
    } else {
      showListContent(userAnimes);
    }
  } catch (error) {
    console.error('Error loading my list:', error);
    showErrorState();
  } finally {
    hideLoading();
  }
}

/**
 * Show loading state
 */
function showLoading() {
  if (listEmpty) listEmpty.style.display = 'flex';
  if (listContent) listContent.style.display = 'none';
}

/**
 * Hide loading state
 */
function hideLoading() {
  // Handled in show functions
}

/**
 * Show empty state
 */
function showEmptyState() {
  if (listEmpty) listEmpty.style.display = 'flex';
  if (listContent) listContent.style.display = 'none';
}

/**
 * Hide empty state
 */
function hideEmptyState() {
  if (listEmpty) listEmpty.style.display = 'none';
}

/**
 * Show list content
 * @param {Array} animes - Array of anime objects
 */
function showListContent(animes) {
  hideEmptyState();

  if (listContent) {
    listContent.innerHTML = animes.map(anime => `
      <anime-card
        titulo="${escapeHtml(anime.titulo)}"
        capa-url="${escapeHtml(anime.capa_url || '/media/default-cover.png')}"
        ${anime.premium_only ? 'premium' : ''}
        anime-id="${anime.id}"
      ></anime-card>
    `).join('');

    // Add click listeners to anime cards
    const cards = listContent.querySelectorAll('anime-card');
    cards.forEach(card => {
      card.addEventListener('anime-select', (e) => {
        const animeId = e.detail.animeId;
        window.location.href = `/anime?id=${animeId}`;
      });
    });
  }

  if (listContent) listContent.style.display = 'grid';
}

/**
 * Show error state
 */
function showErrorState() {
  hideLoading();
  if (listEmpty) {
    listEmpty.innerHTML = `
      <div class="empty-state-icon">⚠️</div>
      <h3 class="empty-state-title">Erro ao carregar sua lista</h3>
      <p class="empty-state-description">
        Não foi possível carregar sua lista. Por favor, tente novamente mais tarde.
      </p>
      <button class="btn btn-outline" id="retry-button">Tentar Novamente</button>
    `;

    const retryButton = listEmpty.querySelector('#retry-button');
    if (retryButton) {
      retryButton.addEventListener('click', initMyListPage);
    }

    listEmpty.style.display = 'flex';
  }

  if (listContent) listContent.style.display = 'none';
}

/**
 * Get placeholder data for user's anime list
 * In a real implementation, this would come from the API
 * @returns {Promise<Array>} Promise resolving to array of anime objects
 */
async function getUserListPlaceholder() {
  // Simulate API delay
  await new Promise(resolve => setTimeout(resolve, 500));

  // Return empty array for now - in a real app this would fetch from API
  return [];
}

/**
 * Escape HTML to prevent XSS
 * @param {string} str - String to escape
 * @returns {string} Escaped string
 */
function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// Initialize when DOM is loaded
document.addEventListener