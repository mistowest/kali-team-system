// Dashboard page - User dashboard overview

import { getAnimes } from '../api/animes.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';

// DOM elements
const userName = document.querySelector('.welcome-header h2');
const userPlanBadge = document.querySelector('.welcome-body .badge');
const dashTotalWatched = document.getElementById('dash-total-watched');
const dashTotalHours = document.getElementById('dash-total-hours');
const dashSeriesFollowing = document.getElementById('dash-series-following');
const dashFavoritesCount = document.getElementById('dash-favorites-count');
const continueWatchingList = document.getElementById('continue-watching-list');
const newReleasesList = document.getElementById('new-releases-list');
const recommendationsList = document.getElementById('recommendations-list');

/**
 * Initialize the dashboard page
 */
async function initDashboardPage() {
  // Check if user is authenticated
  if (!isUserAuthenticated()) {
    window.location.href = '/login';
    return;
  }

  showLoading();

  try {
    // Load dashboard data
    await loadDashboardData();
  } catch (error) {
    console.error('Error loading dashboard:', error);
    showErrorState();
  } finally {
    hideLoading();
  }
}

/**
 * Show loading state
 */
function showLoading() {
  // Show loading indicators in each section
  const loadingIndicators = document.querySelectorAll('.loading-indicator');
  loadingIndicators.forEach(indicator => {
    indicator.style.display = 'flex';
  });
}

/**
 * Hide loading state
 */
function hideLoading() {
  // Hide loading indicators in each section
  const loadingIndicators = document.querySelectorAll('.loading-indicator');
  loadingIndicators.forEach(indicator => {
    indicator.style.display = 'none';
  });
}

/**
 * Load dashboard data
 */
async function loadDashboardData() {
  const user = getUser();

  if (user) {
    // Update welcome section
    if (userName) {
      userName.textContent = `Olá, ${user.email.split('@')[0]}!`;
    }
    if (userPlanBadge) {
      userPlanBadge.textContent = user.tipo_plano?.toUpperCase() || 'FREE';
      userPlanBadge.className = `badge badge--${user.tipo_plano === 'premium' ? 'premium' : ''}`;
    }

    // Update stats (in a real implementation, these would come from API)
    if (dashTotalWatched) dashTotalWatched.textContent = '1247';
    if (dashTotalHours) dashTotalHours.textContent = '3420';
    if (dashSeriesFollowing) dashSeriesFollowing.textContent = '23';
    if (dashFavoritesCount) dashFavoritesCount.textContent = '89';

    // Load continue watching
    await loadContinueWatching();

    // Load new releases
    await loadNewReleases();

    // Load recommendations
    await loadRecommendations();
  }
}

/**
 * Load continue watching list
 */
async function loadContinueWatching() {
  // In a real implementation, this would fetch from the API
  // For now, we'll show placeholder content or empty state

  // Simulate API delay
  await new Promise(resolve => setTimeout(resolve, 300));

  // Placeholder: empty state
  if (continueWatchingList) {
    continueWatchingList.innerHTML = `
      <div class="empty-state" style="text-align: center;">
        <div class="empty-state-icon">📺</div>
        <h3 class="empty-state-title">Nenhum episodio em andamento</h3>
        <p class="empty-state-description">
          Comece a assistir um anime para ver seu progresso aqui.
        </p>
      </div>
    `;
  }
}

/**
 * Load new releases
 */
async function loadNewReleases() {
  try {
    // In a real implementation, this would fetch new releases from the API
    // For now, we'll get some animes from the catalog
    const response = await getAnimes({ limit: 6 });
    const animes = response.data || [];

    if (newReleasesList) {
      if (animes.length === 0) {
        newReleasesList.innerHTML = `
          <div class="empty-state" style="text-align: center;">
            <div class="empty-state-icon">🎬</div>
            <h3 class="empty-state-title">Nenhum novo lançamento</h3>
            <p class="empty-state-description">
              Nenhum novo lançamento disponivel no momento.
            </p>
          </div>
        `;
      } else {
        newReleasesList.innerHTML = animes.map(anime => `
          <anime-card
            titulo="${escapeHtml(anime.titulo)}"
            capa-url="${escapeHtml(anime.capa_url || '/media/default-cover.png')}"
            ${anime.premium_only ? 'premium' : ''}
            anime-id="${anime.id}"
          ></anime-card>
        `).join('');

        // Add click listeners to anime cards
        const cards = newReleasesList.querySelectorAll('anime-card');
        cards.forEach(card => {
          card.addEventListener('anime-select', (e) => {
            const animeId = e.detail.animeId;
            window.location.href = `/anime?id=${animeId}`;
          });
        });
      }
    }
  } catch (error) {
    console.error('Error loading new releases:', error);
    if (newReleasesList) {
      newReleasesList.innerHTML = `
        <div class="empty-state" style="text-align: center;">
          <div class="empty-state-icon">⚠️</div>
          <h3 class="empty-state-title">Erro ao carregar lançamentos</h3>
          <p class="empty-state-description">
            Não foi possível carregar os novos lançamentos. Por favor, tente novamente mais tarde.
          </p>
        </div>
      `;
    }
  }
}

/**
 * Load recommendations
 */
async function loadRecommendations() {
  // In a real implementation, this would fetch personalized recommendations from the API
  // For now, we'll show placeholder content

  // Simulate API delay
  await new Promise(resolve => setTimeout(resolve, 300));

  // Placeholder: empty state
  if (recommendationsList) {
    recommendationsList.innerHTML = `
      <div class="empty-state" style="text-align: center;">
        <div class="empty-state-icon">💡</div>
        <h3 class="empty-state-title">Sem recomendações ainda</h3>
        <p class="empty-state-description">
          As recomendações aparecerão aqui conforme você assistir mais animes.
          Quanto mais você assistir, mais precisas serão suas recomendações!
        </p>
      </div>
    `;
  }
}

/**
 * Show error state
 */
function showErrorState() {
  hideLoading();
  // Show error messages in each section as needed
  // For simplicity, we'll just log the error
  console.error('Dashboard error state');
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
document.addEventListener('DOMContentLoaded', initDashboardPage);