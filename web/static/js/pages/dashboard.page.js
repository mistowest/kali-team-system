// Dashboard page - User dashboard overview

import { getAnimes } from '../api/animes.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';
import { clearElement, createElement } from '../utils/dom.js';

const userName = document.querySelector('.welcome-header h2');
const userPlanBadge = document.querySelector('.welcome-body .badge');
const dashTotalWatched = document.getElementById('dash-total-watched');
const dashTotalHours = document.getElementById('dash-total-hours');
const dashSeriesFollowing = document.getElementById('dash-series-following');
const dashFavoritesCount = document.getElementById('dash-favorites-count');
const continueWatchingList = document.getElementById('continue-watching-list');
const newReleasesList = document.getElementById('new-releases-list');
const recommendationsList = document.getElementById('recommendations-list');

async function initDashboardPage() {
  if (!isUserAuthenticated()) {
    window.location.href = '/login';
    return;
  }

  showLoading();
  try {
    await loadDashboardData();
  } catch (error) {
    console.error('Error loading dashboard:', error);
    showErrorState();
  } finally {
    hideLoading();
  }
}

function showLoading() {
  document.querySelectorAll('.loading-indicator').forEach((indicator) => { indicator.classList.remove('is-hidden'); });
}

function hideLoading() {
  document.querySelectorAll('.loading-indicator').forEach((indicator) => { indicator.classList.add('is-hidden'); });
}

async function loadDashboardData() {
  const user = getUser();
  if (!user) return;

  if (userName) userName.textContent = `Olá, ${String(user.email || '').split('@')[0] || 'usuário'}!`;
  if (userPlanBadge) {
    userPlanBadge.textContent = (user.effective_plan || user.tipo_plano)?.toUpperCase() || 'FREE';
    userPlanBadge.className = `badge badge--${(user.effective_plan || user.tipo_plano) === 'premium' ? 'premium' : ''}`;
  }

  if (dashTotalWatched) dashTotalWatched.textContent = '1247';
  if (dashTotalHours) dashTotalHours.textContent = '3420';
  if (dashSeriesFollowing) dashSeriesFollowing.textContent = '23';
  if (dashFavoritesCount) dashFavoritesCount.textContent = '89';

  await loadContinueWatching();
  await loadNewReleases();
  await loadRecommendations();
}

function appendEmptyState(container, icon, title, description) {
  if (!container) return;
  clearElement(container);
  const wrapper = createElement('div', { className: 'empty-state' });
  wrapper.classList.add('text-center');
  wrapper.appendChild(createElement('div', { className: 'empty-state-icon', text: icon }));
  wrapper.appendChild(createElement('h3', { className: 'empty-state-title', text: title }));
  wrapper.appendChild(createElement('p', { className: 'empty-state-description', text: description }));
  container.appendChild(wrapper);
}

async function loadContinueWatching() {
  await new Promise((resolve) => setTimeout(resolve, 300));
  appendEmptyState(
    continueWatchingList,
    '📺',
    'Nenhum episodio em andamento',
    'Comece a assistir um anime para ver seu progresso aqui.'
  );
}

function createAnimeCard(anime) {
  const card = document.createElement('anime-card');
  card.setAttribute('titulo', String(anime.titulo || ''));
  card.setAttribute('capa-url', String(anime.capa_url || '/media/default-cover.png'));
  card.setAttribute('anime-id', String(anime.id || ''));
  if (anime.premium_only) card.setAttribute('premium', '');
  card.addEventListener('anime-select', (e) => {
    const animeId = e.detail?.animeId;
    if (animeId) window.location.href = `/anime/${encodeURIComponent(animeId)}`;
  });
  return card;
}

async function loadNewReleases() {
  try {
    const response = await getAnimes({ limit: 6 });
    const animes = Array.isArray(response.data) ? response.data : [];

    if (!newReleasesList) return;
    clearElement(newReleasesList);
    if (animes.length === 0) {
      appendEmptyState(newReleasesList, '🎬', 'Nenhum novo lançamento', 'Nenhum novo lançamento disponivel no momento.');
      return;
    }

    for (const anime of animes) {
      newReleasesList.appendChild(createAnimeCard(anime));
    }
  } catch (error) {
    console.error('Error loading new releases:', error);
    appendEmptyState(newReleasesList, '⚠️', 'Erro ao carregar lançamentos', 'Não foi possível carregar os novos lançamentos. Por favor, tente novamente mais tarde.');
  }
}

async function loadRecommendations() {
  await new Promise((resolve) => setTimeout(resolve, 300));
  appendEmptyState(
    recommendationsList,
    '💡',
    'Sem recomendações ainda',
    'As recomendações aparecerão aqui conforme você assistir mais animes. Quanto mais você assistir, mais precisas serão suas recomendações.'
  );
}

function showErrorState() {
  hideLoading();
  appendEmptyState(newReleasesList, '⚠️', 'Erro ao carregar dashboard', 'Não foi possível carregar seus dados agora.');
}

document.addEventListener('DOMContentLoaded', initDashboardPage);
