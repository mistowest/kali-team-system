import { verifyEmailToken } from '../api/auth.js';

function getFragmentToken() {
  const params = new URLSearchParams(window.location.hash.replace(/^#/, ''));
  const token = params.get('token');
  if (token) {
    history.replaceState(null, document.title, window.location.pathname);
  }
  return token;
}

function setMessage(kind, text) {
  const el = document.getElementById('account-token-message');
  if (!el) return;
  el.className = `alert alert-${kind}`;
  el.textContent = text;
}

document.addEventListener('DOMContentLoaded', async () => {
  const token = getFragmentToken();
  if (!token) {
    setMessage('error', 'Link de verificação inválido ou expirado.');
    return;
  }
  try {
    await verifyEmailToken(token);
    setMessage('success', 'Email verificado com sucesso. Você já pode entrar.');
  } catch (error) {
    setMessage('error', 'Não foi possível verificar o email. Solicite um novo link.');
  }
});
