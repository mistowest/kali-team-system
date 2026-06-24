// Index page (home) - Home page with featured content

import { getAnimes } from '../api/animes.js';
import { onAuthChange } from '../state/authStore.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';

// DOM elements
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
let categories = [
  { id: 'action', name: 'Ação', count: 0 },
  { id: 'adventure', name: 'Aventura', count: 0 },
  { id: 'comedy', name: 'Comédia', count: 0 },
  { id: 'drama', name: 'Drama', count: 0 },
  { id: 'fantasy', name: 'Fantasia', count: 0 },
  { id: 'romance', name: 'Romance', count: 0 }
];

/**
 * Initialize the home page
 */
async function initHomePage() {
  showLoading();

  try {
    // Fetch featured animes
    const animesData = await getAnimes({ limit: 10 });
    featuredAnimes = animesData.data || [];

    // Update auth status
    updateAuthStatus();

    // Render UI
    renderFeaturedAnimes();
    renderCategories();

    // Set up auth listener
    onAuthChange('auth:userUpdate', updateAuthStatus);

    // Set up button listeners
    if (loginBtn) loginBtn.addEventListener('click', () => {
      window.location.href = '/login';
    });

    if (registerBtn) registerBtn.addEventListener('click', () => {
      window.location.href = '/cadastro';
    });

    if (logoutBtn) logoutBtn.addEventListener('click', handleLogout);
  } catch (error) {
    console.error('Error initializing home page:', error);
    showError('Erro ao carregar a página inicial');
  } finally {
    hideLoading();
  }
}

/**
 * Update authentication status UI
 */
function updateAuthStatus() {
  const user = getUser();
  const isAuthenticated = isUserAuthenticated();

  if (isAuthenticated && user) {
    // Show user info
    if (authStatus) authStatus.style.display = 'none';
    if (userInfo) {
      userInfo.style.display = 'flex';
      if (userName) userName.textContent = user.email.split('@')[0]; // Just username part
      // In a real app, we might have avatar URL
      if (userAvatar) userAvatar.innerHTML = '👤'; // Placeholder
    }
  } else {
    // Show auth buttons
    if (authStatus) authStatus.style.display = 'flex';
    if (userInfo) userInfo.style.display = 'none';
  }
}

/**
 * Handle logout
 */
async function handleLogout() {
  try {
    const user = getUser();
    if (user) {
      // In a real app, we would call the logout API
      // For now, we'll just clear the store
      // await logout(); // This would come from auth API
    }

    // Clear auth state
    // clearUser(); // Would come from authStore

    // Redirect to home
    window.location.href = '/';
  } catch (error) {
    console.error('Logout error:', error);
    showError('Erro ao sair');
  }
}

/**
 * Render featured animes section
 */
function renderFeaturedAnimes() {
  if (!featuredContainer) return;

  if (featuredAnimes.length === 0) {
    featuredContainer.innerHTML = '<p class="text-center">Nenhum anime disponível no momento</p>';
    return;
  }

  featuredContainer.innerHTML = featuredAnimes.map(anime => `
    <anime-card
      titulo="${escapeHtml(anime.titulo)}"
      capa-url="${escapeHtml(anime.capa_url || '/media/default-cover.png')}"
      ${anime.premium_only ? 'premium' : ''}
      anime-id="${anime.id}"
    ></anime-card>
  `).join('');

  // Add event listeners to anime cards
  const cards = featuredContainer.querySelectorAll('anime-card');
  cards.forEach(card => {
    card.addEventListener('anime-select', (e) => {
      const animeId = e.detail.animeId;
      window.location.href = `/anime/${animeId}`;
    });
  });
}

/**
 * Render categories section
 */
function renderCategories() {
  if (!categoriesContainer) return;

  categoriesContainer.innerHTML = categories.map(category => `
    <div class="category-card">
      <h3>${escapeHtml(category.name)}</h3>
      <p>${category.count} animes</p>
    </div>
  `).join('');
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
  // Fixed the syntax error
  if (featuredContainer) {
    featuredContainer.innerHTML = `<p class="error-message text-center">${escapeHtml(message)}</p>`;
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
document.addEventListener('DOMContentLoaded', initHomePage);