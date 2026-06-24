// Sanitization utilities
// web/static/js/utils/sanitize.js

/** Define texto de forma segura, sem interpretar HTML. Use sempre no lugar de innerHTML. */
export function setTextSafely(element, text) {
  element.textContent = text ?? '';
}

/** Escapa HTML para os raros casos em que texto formatado precisa ser montado como string. */
export function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str ?? '';
  return div.innerHTML;
}

/** Cria um elemento com atributos e texto seguros, sem nunca passar por innerHTML. */
export function createSafeElement(tag, { className, text, attrs = {} } = {}) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  for (const [key, value] of Object.entries(attrs)) {
    if (key.startsWith('on')) continue; // nunca aceitar handlers vindos de dados externos
    el.setAttribute(key, value);
  }
  return el;
}

export { setTextSafely, escapeHtml, createSafeElement };