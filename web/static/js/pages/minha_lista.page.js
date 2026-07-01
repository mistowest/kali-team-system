// Minha Lista page - User's anime list

import { isUserAuthenticated } from '../state/authStore.js';
import { clearElement, createElement } from '../utils/dom.js';

const listEmpty = document.getElementById('list-empty');
const listContent = document.getElementById('list-content');

async function initMyListPage() {
  if (!isUserAuthenticated()) {
    window.location.href = '/login';
    return;
  }

  showLoading();
  try {
    showEmptyState();
  } catch (error) {
    console.error('Error loading my list:', error);
    showErrorState();
  }
}

function showLoading() {
  if (listEmpty) listEmpty.classList.remove('is-hidden');
  if (listContent) listContent.classList.add('is-hidden');
}

function showEmptyState() {
  if (listEmpty) listEmpty.classList.remove('is-hidden');
  if (listContent) listContent.classList.add('is-hidden');
}

function hideEmptyState() {
  if (listEmpty) listEmpty.classList.add('is-hidden');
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

function showListContent(animes) {
  hideEmptyState();
  if (!listContent) return;
  clearElement(listContent);
  for (const anime of animes) {
    listContent.appendChild(createAnimeCard(anime));
  }
  listContent.classList.remove('is-hidden');
}

function showErrorState() {
  if (listEmpty) {
    clearElement(listEmpty);
    listEmpty.appendChild(createElement('div', { className: 'empty-state-icon', text: '⚠️' }));
    listEmpty.appendChild(createElement('h3', { className: 'empty-state-title', text: 'Erro ao carregar sua lista' }));
    listEmpty.appendChild(createElement('p', { className: 'empty-state-description', text: 'Não foi possível carregar sua lista. Por favor, tente novamente mais tarde.' }));
    const retryButton = createElement('button', { className: 'btn btn-outline', id: 'retry-button', text: 'Tentar Novamente' });
    retryButton.addEventListener('click', initMyListPage);
    listEmpty.appendChild(retryButton);
    listEmpty.classList.remove('is-hidden');
  }
  if (listContent) listContent.classList.add('is-hidden');
}


document.addEventListener('DOMContentLoaded', initMyListPage);
