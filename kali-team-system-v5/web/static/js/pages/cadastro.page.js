// Registration page - User registration

import { register } from '../api/auth.js';
import { setUser } from '../state/authStore.js';
import { isAuthenticated, getUser } from '../state/authStore.js';

// DOM elements
const registerForm = document.getElementById('register-form');
const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const confirmPasswordInput = document.getElementById('confirm-password');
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

  if (password.length < 6) {
    showError('A senha deve ter pelo menos 6 caracteres');
    return;
  }

  // Disable form during submission
  setLoading(true);

  try {
    // Call registration API
    const response = await register({ email, password });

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
      submitButton.innerHTML = '<span class="spinner"></span> Criando conta...';
    } else {
      submitButton.textContent = 'Criar Conta';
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
  const confirmPassword = confirmPasswordInput ? confirmPasswordInput.value : '';

  const isValid = email && password && confirmPassword && password === confirmPassword && password.length >= 6;

  if (isValid) {
    setLoading(false); // Enable button if form is valid
  } else {
    setLoading(true); // Disable button if form is invalid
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
document.addEventListener('DOMContentLoaded', initRegisterPage);