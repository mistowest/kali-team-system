// Registration page logic
// web/static/js/pages/cadastro.page.js

import { authStore } from '../state/authStore.js';
import { setTextSafely } from '../utils/sanitize.js';

async function initPage() {
  // Load header and footer
  await loadHeader();
  await loadFooter();

  // Handle form submission
  const registerForm = document.getElementById('register-form');
  if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const email = document.getElementById('email').value.trim();
      const password = document.getElementById('password').value;
      const confirmPassword = document.getElementById('confirm-password').value;

      // Basic validation
      if (!email || !password || !confirmPassword) {
        showError('Por favor, preencha todos os campos');
        return;
      }

      if (password !== confirmPassword) {
        showError('As senhas não coincidem');
        return;
      }

      if (password.length < 8) {
        showError('A senha deve ter pelo menos 8 caracteres');
        return;
      }

      try {
        // Show loading state
        const submitBtn = registerForm.querySelector('button[type="submit"]');
        const originalText = submitBtn.textContent;
        submitBtn.textContent = 'Cadastrando...';
        submitBtn.disabled = true;

        // Attempt registration
        const result = await authStore.login(email, password); // TODO: Replace with actual register function

        if (result.success) {
          // Redirect to login page after successful registration
          window.location.href = '/login.html';
        } else {
          showError(result.error || 'Falha ao cadastrar');
        }
      } catch (error) {
        showError(error.message || 'Erro inesperado');
      } finally {
        // Reset button state
        const submitBtn = registerForm.querySelector('button[type="submit"]');
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;
      }
    });
  }
}

function showError(message) {
  let errorEl = document.getElementById('register-error');
  if (!errorEl) {
    errorEl = document.createElement('div');
    errorEl.id = 'register-error';
    errorEl.className = 'alert alert-error';
    const form = document.getElementById('register-form');
    form.insertBefore(errorEl, form.firstChild);
  }
  setTextSafely(errorEl, message);
  errorEl.style.display = 'block';
}

function hideError() {
  const errorEl = document.getElementById('register-error');
  if (errorEl) {
    errorEl.style.display = 'none';
  }
}

// Load header template
async function loadHeader() {
  try {
    const response = await fetch('/templates/partials/header.html');
    const headerHtml = await response.text();
    document.getElementById('header').innerHTML = headerHtml;
  } catch (error) {
    console.warn('Could not load header template:', error);
    // Fallback header
    document.getElementById('header').innerHTML = `
      <div class="container">
        <div class="header">
          <h1>CalangoTube</h1>
          <nav>
            <a href="/">Home</a>
            <a href="/login.html">Entrar</a>
            <a href="/cadastro.html">Cadastrar</a>
          </nav>
        </div>
      </div>
    `;
  }
}

// Load footer template
async function loadFooter() {
  try {
    const response = await fetch('/templates/partials/footer.html');
    const footerHtml = await response.text();
    document.getElementById('footer').innerHTML = footerHtml;
  } catch (error) {
    console.warn('Could not load footer template:', error);
    // Fallback footer
    document.getElementById('footer').innerHTML = `
      <div class="container">
        <div class="footer">
          <p>&copy; ${new Date().getFullYear()} CalangoTube. Todos os direitos reservados.</p>
        </div>
      </div>
    `;
  }
}

// Start initialization
initPage();