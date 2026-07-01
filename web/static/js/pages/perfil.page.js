// Perfil page - User profile management

import { getUser, isUserAuthenticated, clearUser } from '../state/authStore.js';
import { revokeMySessions } from '../api/users.js';

// DOM elements
const profileName = document.getElementById('profile-name');
const profileEmail = document.getElementById('profile-email');
const profilePlan = document.getElementById('profile-plan');
const profileAvatar = document.getElementById('profile-avatar');
const totalWatched = document.getElementById('total-watched');
const totalHours = document.getElementById('total-hours');
const seriesFollowing = document.getElementById('series-following');
const favoritesCount = document.getElementById('favorites-count');
const accountPlan = document.getElementById('account-plan');
const defaultQuality = document.getElementById('default-quality');
const defaultSubtitles = document.getElementById('default-subtitles');
const autoplay = document.getElementById('autoplay');
const newEpisodeNotify = document.getElementById('new-episode-notify');
const emailNotify = document.getElementById('email-notify');
const pushNotify = document.getElementById('push-notify');
const recommendNotify = document.getElementById('recommend-notify');
const changePasswordBtn = document.getElementById('change-password-btn');
const activeSessions = document.getElementById('active-sessions');
const logoutAllSessionsBtn = document.getElementById('logout-all-sessions');
const deleteAccountBtn = document.getElementById('delete-account');

// Tab navigation
const tabItems = document.querySelectorAll('.nav-item');
const tabPanels = document.querySelectorAll('.tab-panel');

/**
 * Initialize the profile page
 */
async function initProfilePage() {
  // Check if user is authenticated
  if (!isUserAuthenticated()) {
    window.location.href = '/login';
    return;
  }

  // Load user data
  await loadUserData();

  // Set up tab navigation
  setupTabNavigation();

  // Set up form submissions
  setupForms();
}

/**
 * Load user data from auth store and potentially API
 */
async function loadUserData() {
  const user = getUser();

  if (user) {
    // Update profile info
    if (profileName) profileName.textContent = user.email.split('@')[0]; // Just username for now
    if (profileEmail) profileEmail.textContent = user.email;
    if (profilePlan) profilePlan.textContent = (user.effective_plan || user.tipo_plano)?.toUpperCase() || 'FREE';
    if (accountPlan) accountPlan.textContent = (user.effective_plan || user.tipo_plano)?.toUpperCase() || 'FREE';

    if (totalWatched) totalWatched.textContent = '1247';
    if (totalHours) totalHours.textContent = '3420';
    if (seriesFollowing) seriesFollowing.textContent = '23';
    if (favoritesCount) favoritesCount.textContent = '89';
  }
}

/**
 * Set up tab navigation
 */
function setupTabNavigation() {
  tabItems.forEach(item => {
    item.addEventListener('click', () => {
      // Remove active class from all tabs and panels
      tabItems.forEach(tab => tab.classList.remove('active'));
      tabPanels.forEach(panel => panel.classList.remove('active'));

      // Add active class to clicked tab
      item.classList.add('active');

      // Show corresponding panel
      const tabName = item.getAttribute('data-tab');
      const panel = document.querySelector(`.tab-panel[data-tab="${tabName}"]`);
      if (panel) {
        panel.classList.add('active');
      }
    });
  });
}

/**
 * Set up form submissions and event listeners
 */
function setupForms() {
  const settingsForms = document.querySelectorAll('.settings-form');
  settingsForms.forEach(form => {
    form.addEventListener('change', (e) => {
      showMessage('Configuração local alterada. A persistência no servidor ainda não está disponível.', 'info');
    });
  });

  // Change password button
  if (changePasswordBtn) {
    changePasswordBtn.addEventListener('click', () => {
      showMessage('Funcionalidade de alteração de senha ainda não implementada', 'info');
    });
  }

  // Logout all sessions button
  if (logoutAllSessionsBtn) {
    logoutAllSessionsBtn.addEventListener('click', async () => {
      try {
        await revokeMySessions();
        clearUser();
        showMessage('Todas as sessões foram encerradas. Faça login novamente.', 'success');
        setTimeout(() => { window.location.href = '/login'; }, 1200);
      } catch (error) {
        showMessage('Não foi possível encerrar as sessões agora', 'error');
      }
    });
  }
}

/**
 * Show a temporary message
 * @param {string} message - Message to show
 * @param {string} type - Message type (success, error, info)
 */
function showMessage(message, type = 'success') {
  // Create message element
  const messageEl = document.createElement('div');
  messageEl.className = `message message-${type}`;
  messageEl.textContent = message;

  // Add to page
  const container = document.querySelector('.profile-container');
  if (container) {
    container.insertBefore(messageEl, container.firstChild);

    // Remove after 3 seconds
    setTimeout(() => {
      messageEl.remove();
    }, 3000);
  }
}

/**
 * Show settings saved message
 */
function showSettingsSaved() {
  showMessage('Configurações salvas com sucesso!', 'success');
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initProfilePage);