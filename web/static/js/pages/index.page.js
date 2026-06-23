// Index page logic
// web/static/js/pages/index.page.js

import { authStore } from '../state/authStore.js';

// Update UI based on auth state
function updateAuthUI() {
  const authButtons = document.getElementById('auth-buttons');
  const userGreeting = document.getElementById('user-greeting');

  if (authStore.isLoggedIn()) {
    const user = authStore.getUser();
    if (userGreeting) {
      userGreeting.innerHTML = '';
      userGreeting.append(createSafeHeading({ text: `Olá, ${user.email?.split('@')[0] || 'Usuário'}!`, level: 3 }));
    }
    if (authButtons) {
      authButtons.innerHTML = '';
      const logoutBtn = createSafeLink({
        href: '#',
        text: 'Sair',
        className: 'btn btn-secondary'
      });
      logoutBtn.addEventListener('click', async (e) => {
        e.preventDefault();
        const result = await authStore.logout();
        if (result.success) {
          window.location.href = '/';
        } else {
          alert('Erro ao sair: ' + result.error);
        }
      });
      authButtons.append(logoutBtn);
    }
  } else {
    if (userGreeting) {
      userGreeting.innerHTML = '';
    }
    if (authButtons) {
      authButtons.innerHTML = '';
      const loginBtn = createSafeLink({
        href: '/login.html',
        text: 'Entrar',
        className: 'btn btn-primary'
      });
      const registerBtn = createSafeLink({
        href: '/cadastro.html',
        text: 'Cadastrar',
        className: 'btn btn-secondary'
      });
      authButtons.append(loginBtn, registerBtn);
    }
  }
}

// Initialize page
async function initPage() {
  // Listen to auth changes
  authStore.addEventListener('auth-change', updateAuthUI);

  // Initial auth check
  await authStore._init();

  // Load header and footer
  await loadHeader();
  await loadFooter();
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