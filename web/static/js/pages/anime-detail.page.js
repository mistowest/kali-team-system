// Anime detail page - View anime info and episodes

import { getAnime, getAnimeEpisodes } from '../api/animes.js';
import { getWatchUrl } from '../api/episodes.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';
import { setEpisode } from '../state/playerStore.js';

// DOM elements
const animeTitle = document.getElementById('anime-title');
const animePoster = document.getElementById('anime-poster');
const animeSynopsis = document.getElementById('anime-synopsis');
const animeTags = document.getElementById('anime-tags');
const animeStats = document.getElementById('anime-stats');
const episodesContainer = document.getElementById('episodes-container');
const loadingIndicator = document.getElementById('loading');
const errorMessage = document.getElementById('error-message');
const playButton = document.getElementById('play-button');
const addToListButton = document.getElementById('add-to-list-button');
const favoriteButton = document.getElementById('favorite-button');

// State
let currentAnime = null;
let currentEpisodes = [];
let userCanWatchPremium = false;

/**
 * Initialize the anime detail page
 */
async function initAnimeDetailPage() {
  // Get anime ID from URL
  const urlParams = new URLSearchParams(window.location.search);
  const animeId = urlParams.get('id');

  if (!animeId) {
    showError('ID do anime não fornecido');
    return;
  }

  showLoading();

  try {
    // Fetch anime data
    const animeResponse = await getAnime(animeId);
    currentAnime = animeResponse.data;

    if (!currentAnime) {
      showError('Anime não encontrado');
      return;
    }

    // Check if user can watch premium content
    const user = getUser();
    userCanWatchPremium = user && user.tipo_plano === 'premium';

    // Fetch episodes
    const episodesResponse = await getAnimeEpisodes(animeId);
    currentEpisodes = episodesResponse.data || [];

    // Update UI
    renderAnimeInfo();
    renderEpisodes();

    // Set up button listeners
    if (playButton) {
      playButton.addEventListener('click', () => playFirstAvailableEpisode());
    }

    if (addToListButton) {
      addToListButton.addEventListener('click', () => addToMyList());
    }

    if (favoriteButton) {
      favoriteButton.addEventListener('click', () => toggleFavorite());
    }
  } catch (error) {
    console.error('Error loading anime detail:', error);
    showError('Erro ao carregar detalhes do anime');
  } finally {
    hideLoading();
  }
}

/**
 * Render anime information
 */
function renderAnimeInfo() {
  if (!currentAnime) return;

  // Title
  if (animeTitle) animeTitle.textContent = currentAnime.titulo;

  // Poster
  if (animePoster) {
    animePoster.src = currentAnime.capa_url || '/media/default-cover.png';
    animePoster.alt = currentAnime.titulo;
  }

  // Synopsis
  if (animeSynopsis) {
    animeSynopsis.textContent = currentAnime.sinopse || 'Sinopse não disponível';
  }

  // Tags
  if (animeTags && currentAnime.tags) {
    animeTags.innerHTML = currentAnime.tags.map(tag => `
      <span class="tag">${escapeHtml(tag)}</span>
    `).join('');
  }

  // Stats
  if (animeStats) {
    const statsHtml = `
      <div class="stat">
        <span class="stat-label">Status:</span>
        <span class="stat-value">${getStatusText(currentAnime.status_disponibilidade)}</span>
      </div>
      <div class="stat">
        <span class="stat-label">Tags:</span>
        <span class="stat-value">${currentAnime.tags ? currentAnime.tags.length : 0}</span>
      </div>
      <div class="stat">
        <span class="stat-label">Episódios:</span>
        <span class="stat-value">${currentEpisodes.length}</span>
      </div>
    `;
    animeStats.innerHTML = statsHtml;
  }
}

/**
 * Get status text from status code
 * @param {string} status - Status code
 * @returns {string} Human readable status
 */
function getStatusText(status) {
  switch (status) {
    case 'available': return 'Disponível';
    case 'coming_soon': return 'Em Breve';
    case 'unavailable': return 'Indisponível';
    default: return status;
  }
}

/**
 * Render episodes list
 */
function renderEpisodes() {
  if (!episodesContainer) return;

  if (currentEpisodes.length === 0) {
    episodesContainer.innerHTML = '<p class="text-center">Nenhum episódio disponível</p>';
    return;
  }

  // Group episodes by season (simplified - assuming numero is episode number)
  // In a real implementation, we would have season/episode structure
  episodesContainer.innerHTML = `
    <div class="episodes-header">
      <h2>Episódios (${currentEpisodes.length})</h2>
      ${userCanWatchPremium ? '' : '<span class="premium-notice">* Alguns episódios podem requerer assinatura premium</span>'}
    </div>
    <div class="episodes-list">
      ${currentEpisodes.map((episode, index) => `
        <div class="episode-item" data-episode-id="${episode.id}" data-episode-num="${episode.numero}">
          <div class="episode-number">${episode.numero}</div>
          <div class="episode-info">
            <h3>Episódio ${episode.numero}</h3>
            <p>${episode.sinopse || 'Sinopse não disponível'}</p>
          </div>
          <div class="episode-actions">
            ${episode.premium_only && !userCanWatchPremium ?
              '<span class="premium-lock">🔒 Premium</span>' :
              `<button class="watch-btn" data-episode-id="${episode.id}">Assistir</button>`}
          </div>
        </div>
      `).join('')}
    </div>
  `;

  // Add event listeners to watch buttons
  const watchButtons = episodesContainer.querySelectorAll('.watch-btn');
  watchButtons.forEach(button => {
    button.addEventListener('click', (e) => {
      const episodeId = e.target.getAttribute('data-episode-id');
      watchEpisode(episodeId);
    });
  });

  // Also make entire episode item clickable for premium users or free episodes
  const episodeItems = episodesContainer.querySelectorAll('.episode-item');
  episodeItems.forEach(item => {
    item.addEventListener('click', (e) => {
      // Don't trigger if clicking the watch button directly
      if (e.target.classList.contains('watch-btn')) return;

      const episodeId = item.getAttribute('data-episode-id');
      const episodeNumber = item.getAttribute('data-episode-num');

      // Find the episode data
      const episode = currentEpisodes.find(ep => ep.id === episodeId);

      if (episode) {
        // Check if user can watch this episode
        if (episode.premium_only && !userCanWatchPremium) {
          showError('Este episodio requer assinatura premium');
          return;
        }

        watchEpisode(episodeId);
      }
    });
  });
}

/**
 * Watch an episode
 * @param {string} episodeId - Episode ID
 */
async function watchEpisode(episodeId) {
  try {
    // Get watch URL (signed URL)
    const response = await getWatchUrl(episodeId);

    if (response.success && response.data && response.data.signed_url) {
      // Set current episode in player store
      const episodeData = currentEpisodes.find(ep => ep.id === episodeId);
      setEpisode(episodeData);

      // In a real implementation, we would navigate to the player page
      // or open a modal player
      // For now, we'll just show an alert with the URL (for demo purposes)
      alert(`URL de acesso: ${response.data.signed_url}\n\nEm uma implementação real, isso abriria o player de vídeo.`);

      // Alternatively, we could redirect to a player page:
      // window.location.href = `/player?episode=${episodeId}`;
    } else {
      throw new Error('Não foi possível obter URL de acesso');
    }
  } catch (error) {
    console.error('Error watching episode:', error);
    showError(error.message || 'Erro ao acessar episódio');
  }
}

/**
 * Play first available episode (prioritizing free episodes)
 */
function playFirstAvailableEpisode() {
  // Find first episode that user can watch
  const firstAvailableEpisode = currentEpisodes.find(episode => {
    return !episode.premium_only || userCanWatchPremium;
  });

  if (firstAvailableEpisode) {
    watchEpisode(firstAvailableEpisode.id);
  } else {
    showError('Nenhum episodio disponivel para sua conta');
  }
}

/**
 * Add anime to my list (placeholder)
 */
function addToMyList() {
  showError('Funcionalidade "Minha Lista" ainda não implementada');
  // In a real implementation, this would call the API to add to user's list
}

/**
 * Toggle favorite (placeholder)
 */
function toggleFavorite() {
  showError('Funcionalidade "Favoritos" ainda não implementada');
  // In a real implementation, this would call the API to toggle favorite status
}

/**
 * Show loading indicator
 */
function showLoading() {
  if (loadingIndicator) loadingIndicator.style.display = 'block';
}

/**
 * Hide loading indicator
 */
function hideLoading() {
  if (loadingIndicator) loadingIndicator.style.display = 'none';
}

/**
 * Show error message
 * @param {string} message - Error message to show
 */
function showError(message) {
  if (errorMessage) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
  }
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
document.addEventListener('DOMContentLoaded', initAnimeDetailPage);