// Index page (home) - Home page with featured content

import { getAnimes } from '../api/animes.js';
import { logout } from '../api/auth.js';
import { onAuthChange, getUser, isUserAuthenticated, clearUser } from '../state/authStore.js';
import { clearElement, createElement } from '../utils/dom.js';

const featuredContainer = document.getElementById('featured-animes');
const categoriesContainer = document.getElementById('categories');
const loadingIndicator = document.getElementById('loading');
const authStatus = document.getElementById('auth-status');
const loginBtn = document.getElementById('login-btn');
const registerBtn = document.getElementById('register-btn');
const userInfo = document.getElementById('user-info');
const userAvatar = document.getElementById('user-avatar');
const userName = document.getElementById('user-name');
const logoutBtn = document.getElementById('logout-btn');

let featuredAnimes = [];
const categories = [
  { id: 'action', name: 'Ação', count: 0 },
  { id: 'adventure', name: 'Aventura', count: 0 },
  { id: 'comedy', name: 'Comédia', count: 0 },
  { id: 'drama', name: 'Drama', count: 0 },
  { id: 'fantasy', name: 'Fantasia', count: 0 },
  { id: 'romance', name: 'Romance', count: 0 }
];

async function initHomePage() {
  showLoading();
  try {
    const animesData = await getAnimes({ limit: 10 });
    featuredAnimes = Array.isArray(animesData.data) ? animesData.data : [];
    updateAuthStatus();
    renderFeaturedAnimes();
    renderCategories();
    onAuthChange('auth:userUpdate', updateAuthStatus);
    if (loginBtn) loginBtn.addEventListener('click', () => { window.location.href = '/login'; });
    if (registerBtn) registerBtn.addEventListener('click', () => { window.location.href = '/cadastro'; });
    if (logoutBtn) logoutBtn.addEventListener('click', handleLogout);
  } catch (error) {
    console.error('Error initializing home page:', error);
    showError('Erro ao carregar a página inicial');
  } finally {
    hideLoading();
  }
}

function updateAuthStatus() {
  const user = getUser();
  const isAuthenticated = isUserAuthenticated();

  if (isAuthenticated && user) {
    if (authStatus) authStatus.classList.add('is-hidden');
    if (userInfo) userInfo.classList.remove('is-hidden');
    if (userName) userName.textContent = String(user.email || '').split('@')[0] || 'Usuário';
    if (userAvatar) userAvatar.textContent = '👤';
    return;
  }

  if (authStatus) authStatus.classList.remove('is-hidden');
  if (userInfo) userInfo.classList.add('is-hidden');
}

async function handleLogout() {
  try {
    await logout();
  } catch (error) {
    console.error('Logout error:', error);
  } finally {
    clearUser();
    window.location.href = '/';
  }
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

function renderFeaturedAnimes() {
  if (!featuredContainer) return;
  clearElement(featuredContainer);
  if (featuredAnimes.length === 0) {
    featuredContainer.appendChild(createElement('p', { className: 'text-center', text: 'Nenhum anime disponível no momento' }));
    return;
  }
  for (const anime of featuredAnimes) {
    featuredContainer.appendChild(createAnimeCard(anime));
  }
}

function renderCategories() {
  if (!categoriesContainer) return;
  clearElement(categoriesContainer);
  for (const category of categories) {
    const card = createElement('div', { className: 'category-card' });
    card.appendChild(createElement('h3', { text: category.name }));
    card.appendChild(createElement('p', { text: `${category.count} animes` }));
    categoriesContainer.appendChild(card);
  }
}

function showLoading() { if (loadingIndicator) loadingIndicator.classList.remove('is-hidden'); }
function hideLoading() { if (loadingIndicator) loadingIndicator.classList.add('is-hidden'); }

function showError(message) {
  if (!featuredContainer) return;
  clearElement(featuredContainer);
  featuredContainer.appendChild(createElement('p', { className: 'error-message text-center', text: message }));
}

document.addEventListener('DOMContentLoaded', initHomePage);
