// Login page - User authentication

import { login } from '../api/auth.js';
import { setUser } from '../state/authStore.js';
import { isUserAuthenticated as isAuthenticated } from '../state/authStore.js';

// DOM elements
const loginForm = document.getElementById('login-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const submitButton = document.getElementById('submit-button');
const errorMessage = document.getElementById('error-message');
const successMessage = document.getElementById('success-message');
const rememberMeCheckbox = document.getElementById('remember-me');
const websiteUrlInput = document.getElementById('website_url');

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
  const websiteUrl = websiteUrlInput ? websiteUrlInput.value.trim() : '';

  // Validate
  if (!email || !password) {
    showError('Por favor, preencha todos os campos');
    return;
  }

  // Disable form during submission
  setLoading(true);

  try {
    // Call login API
    const payload = { email, password };
    if (websiteUrl) payload.website_url = websiteUrl;
    const response = await login(payload);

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
      submitButton.replaceChildren();
      const spinner = document.createElement('span');
      spinner.className = 'spinner';
      submitButton.appendChild(spinner);
      submitButton.appendChild(document.createTextNode(' Entrando...'));
    } else {
      submitButton.textContent = 'Entrar';
    }
  }

  if (errorMessage) errorMessage.classList.add('is-hidden');
  if (successMessage) successMessage.classList.add('is-hidden');
}

/**
 * Show error message
 * @param {string} message - Error message
 */
function showError(message) {
  if (errorMessage) {
    errorMessage.textContent = message;
    errorMessage.classList.remove('is-hidden');
  }
  if (successMessage) successMessage.classList.add('is-hidden');
}

/**
 * Show success message
 * @param {string} message - Success message
 */
function showSuccess(message) {
  if (successMessage) {
    successMessage.textContent = message;
    successMessage.classList.remove('is-hidden');
  }
  if (errorMessage) errorMessage.classList.add('is-hidden');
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
  if (errorMessage) errorMessage.classList.add('is-hidden');
  if (successMessage) successMessage.classList.add('is-hidden');
}


// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initLoginPage);