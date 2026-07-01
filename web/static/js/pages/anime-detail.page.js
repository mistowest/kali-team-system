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
  const animeId = urlParams.get('id') || window.location.pathname.split('/').filter(Boolean)[1];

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
    userCanWatchPremium = user && user.effective_plan === 'premium';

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

  if (animeTitle) animeTitle.textContent = currentAnime.titulo || '';

  if (animePoster) {
    animePoster.src = '/media/default-cover.png';
    animePoster.alt = currentAnime.titulo || '';
  }

  if (animeSynopsis) {
    animeSynopsis.textContent = currentAnime.sinopse || 'Sinopse não disponível';
  }

  if (animeTags) {
    animeTags.replaceChildren();
    (currentAnime.tags || []).forEach(tag => {
      const span = document.createElement('span');
      span.className = 'tag';
      span.textContent = tag;
      animeTags.appendChild(span);
    });
  }

  if (animeStats) {
    animeStats.replaceChildren();
    addStat(animeStats, 'Status:', getStatusText(currentAnime.status_disponibilidade));
    addStat(animeStats, 'Tags:', String((currentAnime.tags || []).length));
    addStat(animeStats, 'Episódios:', String(currentEpisodes.length));
  }
}

function addStat(container, label, value) {
  const stat = document.createElement('div');
  stat.className = 'stat';

  const labelEl = document.createElement('span');
  labelEl.className = 'stat-label';
  labelEl.textContent = label;

  const valueEl = document.createElement('span');
  valueEl.className = 'stat-value';
  valueEl.textContent = value;

  stat.append(labelEl, valueEl);
  container.appendChild(stat);
}

function sanitizeUrl(value) {
  try {
    const url = new URL(value, window.location.origin);
    if (url.origin !== window.location.origin) return '/media/default-cover.png';
    return url.href;
  } catch (error) {
    return '/media/default-cover.png';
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
  episodesContainer.replaceChildren();

  if (currentEpisodes.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'text-center';
    empty.textContent = 'Nenhum episódio disponível';
    episodesContainer.appendChild(empty);
    return;
  }

  const header = document.createElement('div');
  header.className = 'episodes-header';

  const title = document.createElement('h2');
  title.textContent = `Episódios (${currentEpisodes.length})`;
  header.appendChild(title);

  if (!userCanWatchPremium) {
    const notice = document.createElement('span');
    notice.className = 'premium-notice';
    notice.textContent = '* Alguns episódios podem requerer assinatura premium';
    header.appendChild(notice);
  }

  const list = document.createElement('div');
  list.className = 'episodes-list';

  currentEpisodes.forEach((episode) => {
    const item = document.createElement('div');
    item.className = 'episode-item';
    item.dataset.episodeId = episode.id;
    item.dataset.episodeNum = String(episode.numero);

    const number = document.createElement('div');
    number.className = 'episode-number';
    number.textContent = String(episode.numero);

    const info = document.createElement('div');
    info.className = 'episode-info';
    const h3 = document.createElement('h3');
    h3.textContent = `Episódio ${episode.numero}`;
    const p = document.createElement('p');
    p.textContent = episode.premium_only ? 'Episódio premium' : 'Episódio disponível';
    info.append(h3, p);

    const actions = document.createElement('div');
    actions.className = 'episode-actions';
    if (episode.premium_only && !userCanWatchPremium) {
      const lock = document.createElement('span');
      lock.className = 'premium-lock';
      lock.textContent = '🔒 Premium';
      actions.appendChild(lock);
    } else {
      const button = document.createElement('button');
      button.className = 'watch-btn';
      button.dataset.episodeId = episode.id;
      button.textContent = 'Assistir';
      button.addEventListener('click', (e) => {
        e.stopPropagation();
        watchEpisode(episode.id);
      });
      actions.appendChild(button);
    }

    item.append(number, info, actions);
    item.addEventListener('click', () => {
      if (episode.premium_only && !userCanWatchPremium) {
        showError('Este episódio requer assinatura premium');
        return;
      }
      watchEpisode(episode.id);
    });
    list.appendChild(item);
  });

  episodesContainer.append(header, list);
}

/**
 * Watch an episode
 * @param {string} episodeId - Episode ID
 */
async function watchEpisode(episodeId) {
  try {
    const response = await getWatchUrl(episodeId);

    if (response.success && response.data && response.data.stream_url) {
      const episodeData = currentEpisodes.find(ep => ep.id === episodeId);
      setEpisode(episodeData);
      window.location.href = `/player?episode=${encodeURIComponent(episodeId)}`;
    } else {
      throw new Error('Não foi possível obter acesso ao episódio');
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
 * Add anime to my list. Disabled until the server-side list API exists.
 */
function addToMyList() {
  showError('Funcionalidade "Minha Lista" indisponível nesta versão');
}

/**
 * Toggle favorite. Disabled until the server-side favorite API exists.
 */
function toggleFavorite() {
  showError('Funcionalidade "Favoritos" indisponível nesta versão');
}

/**
 * Show loading indicator
 */
function showLoading() {
  if (loadingIndicator) loadingIndicator.classList.remove('is-hidden');
}

/**
 * Hide loading indicator
 */
function hideLoading() {
  if (loadingIndicator) loadingIndicator.classList.add('is-hidden');
}

/**
 * Show error message
 * @param {string} message - Error message to show
 */
function showError(message) {
  if (errorMessage) {
    errorMessage.textContent = message;
    errorMessage.classList.remove('is-hidden');
  }
}

/**
 * Escape HTML to prevent XSS
 * @param {string} str - String to escape
 * @returns {string} Escaped string
 */
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('\"', '&quot;')
    .replaceAll("'", '&#39;');
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initAnimeDetailPage);