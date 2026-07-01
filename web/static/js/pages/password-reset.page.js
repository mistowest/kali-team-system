import { confirmPasswordReset } from '../api/auth.js';

function getFragmentToken() {
  const params = new URLSearchParams(window.location.hash.replace(/^#/, ''));
  const token = params.get('token');
  if (token) {
    history.replaceState(null, document.title, window.location.pathname);
  }
  return token;
}

const token = getFragmentToken();
const form = document.getElementById('password-reset-form');
const passwordInput = document.getElementById('new-password');
const confirmInput = document.getElementById('confirm-password');
const message = document.getElementById('account-token-message');

function setMessage(kind, text) {
  if (!message) return;
  message.className = `alert alert-${kind}`;
  message.textContent = text;
}

if (!token) {
  setMessage('error', 'Link de redefinição inválido ou expirado.');
  if (form) form.classList.add('is-hidden');
}

if (form) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const password = passwordInput.value;
    const confirmation = confirmInput.value;
    if (!password || password.length < 12) {
      setMessage('error', 'A nova senha deve ter pelo menos 12 caracteres.');
      return;
    }
    if (password !== confirmation) {
      setMessage('error', 'As senhas não coincidem.');
      return;
    }
    try {
      await confirmPasswordReset(token, password);
      setMessage('success', 'Senha redefinida com sucesso. Você já pode entrar.');
      form.classList.add('is-hidden');
    } catch (error) {
      setMessage('error', 'Não foi possível redefinir a senha. Solicite um novo link.');
    }
  });
}
