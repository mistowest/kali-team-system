// Registration page - User registration

import { register } from '../api/auth.js';
import { setUser } from '../state/authStore.js';
import { isUserAuthenticated as isAuthenticated } from '../state/authStore.js';

// DOM elements
const registerForm = document.getElementById('register-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const confirmPasswordInput = document.getElementById('confirm-password');
const websiteUrlInput = document.getElementById('website_url');
const submitButton = document.getElementById('submit-button');
const errorMessage = document.getElementById('error-message');
const successMessage = document.getElementById('success-message');

/**
 * Initialize the registration page
 */
function initRegisterPage() {
  // Check if already authenticated
  if (isAuthenticated()) {
    window.location.href = '/';
    return;
  }

  // Set up form submission
  if (registerForm) {
    registerForm.addEventListener('submit', handleRegister);
  }

  // Set up input validation
  if (emailInput) emailInput.addEventListener('input', validateForm);
  if (passwordInput) passwordInput.addEventListener('input', validateForm);
  if (confirmPasswordInput) confirmPasswordInput.addEventListener('input', validateForm);
}

/**
 * Handle registration form submission
 * @param {Event} e - Form submit event
 */
async function handleRegister(e) {
  e.preventDefault();

  // Get form data
  const email = emailInput.value.trim();
  const password = passwordInput.value;
  const confirmPassword = confirmPasswordInput.value;

  // Validate
  if (!email || !password || !confirmPassword) {
    showError('Por favor, preencha todos os campos');
    return;
  }

  if (password !== confirmPassword) {
    showError('As senhas não coincidem');
    return;
  }

  if (password.length < 12) {
    showError('A senha deve ter pelo menos 12 caracteres');
    return;
  }

  // Disable form during submission
  setLoading(true);

  try {
    // Call registration API
    const payload = { email, password };
    if (websiteUrlInput && websiteUrlInput.value.trim()) {
      payload.website_url = websiteUrlInput.value.trim();
    }
    const response = await register(payload);

    // Handle successful registration
    if (response.success) {
      // Optionally log in the user automatically
      // setUser(response.data); // Uncomment if you want to auto-login after registration

      // Show success message
      showSuccess('Conta criada com sucesso! Você pode agora fazer login.');

      // Reset form
      registerForm.reset();

      // Redirect to login after delay
      setTimeout(() => {
        window.location.href = '/login';
      }, 2000);
    } else {
      showError(response.message || 'Erro ao criar conta');
    }
  } catch (error) {
    console.error('Registration error:', error);
    showError(error.message || 'Erro ao criar conta');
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
      submitButton.appendChild(document.createTextNode(' Criando conta...'));
    } else {
      submitButton.textContent = 'Criar Conta';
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
  const confirmPassword = confirmPasswordInput ? confirmPasswordInput.value : '';

  const isValid = email && password && confirmPassword && password === confirmPassword && password.length >= 12;

  if (isValid) {
    setLoading(false); // Enable button if form is valid
  } else {
    setLoading(true); // Disable button if form is invalid
  }

  // Hide messages when user starts typing
  if (errorMessage) errorMessage.classList.add('is-hidden');
  if (successMessage) successMessage.classList.add('is-hidden');
}


// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initRegisterPage);