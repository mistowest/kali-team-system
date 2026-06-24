// Login page - User authentication

import { login } from '../api/auth.js';
import { setUser } from '../state/authStore.js';
import { isAuthenticated, getUser } from '../state/authStore.js';

// DOM elements
const loginForm = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const submitButton = document.getElementById('submit-button');
const errorMessage = document.getElementById('error-message');
const successMessage = document.getElementById('success-message');
const rememberMeCheckbox = document.getElementById('remember-me');

/**
 * Initialize the login page
 */
function initLoginPage() {
  // Check if already authenticated
  if (isAuthenticated()) {
    window.location.href = '/';
    return;
  }

  // Set up form submission
  if (loginForm) {
    loginForm.addEventListener('submit', handleLogin);
  }

  // Set up input validation
  if (emailInput) emailInput.addEventListener('input', validateForm);
  if (passwordInput) passwordInput.addEventListener('input', validateForm);
}

/**
 * Handle login form submission
 * @param {Event} e - Form submit event
 */
async function handleLogin(e) {
  e.preventDefault();

  // Get form data
  const email = emailInput.value.trim();
  const password = passwordInput.value;
  const rememberMe = rememberMeCheckbox ? rememberMeCheckbox.checked : false;

  // Validate
  if (!email || !password) {
    showError('Por favor, preencha todos os campos');
    return;
  }

  // Disable form during submission
  setLoading(true);

  try {
    // Call login API
    const response = await login({ email, password });

    // Handle successful login
    if (response.success) {
      // Store user data
      setUser(response.data);

      // Show success message
      showSuccess('Login realizado com sucesso!');

      // Redirect to home after delay
      setTimeout(() => {
        window.location.href = '/';
      }, 1500);
    } else {
      showError(response.message || 'Erro ao fazer login');
    }
  } catch (error) {
    console.error('Login error:', error);
    showError(error.message || 'Erro ao fazer login');
  } finally {
    setLoading(false);
  }
}

/**
 * Set loading state
 * @param {boolean} isLoading - Whether to show loading state
 */
function setLoading(isLoading) {
  if (submitButton) {
    submitButton.disabled = isLoading;
    if (isLoading) {
      submitButton.innerHTML = '<span class="spinner"></span> Entrando...';
    } else {
      submitButton.textContent = 'Entrar';
    }
  }

  if (errorMessage) errorMessage.style.display = 'none';
  if (successMessage) successMessage.style.display = 'none';
}

/**
 * Show error message
 * @param {string} message - Error message
 */
function showError(message) {
  if (errorMessage) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
  }
  if (successMessage) successMessage.style.display = 'none';
}

/**
 * Show success message
 * @param {string} message - Success message
 */
function showSuccess(message) {
  if (successMessage) {
    successMessage.textContent = message;
    successMessage.style.display = 'block';
  }
  if (errorMessage) errorMessage.style.display = 'none';
}

/**
 * Validate form inputs
 */
function validateForm() {
  const email = emailInput ? emailInput.value.trim() : '';
  const password = passwordInput ? passwordInput.value : '';

  if (email && password) {
    setLoading(false); // Enable button if both fields have values
  } else {
    setLoading(true); // Disable button if either is empty
  }

  // Hide messages when user starts typing
  if (errorMessage) errorMessage.style.display = 'none';
  if (successMessage) successMessage.style.display = 'none';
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
document.addEventListener('DOMContentLoaded', initLoginPage);