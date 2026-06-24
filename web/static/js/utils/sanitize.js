// Sanitization utilities.

export function setTextSafely(element, text) {
  if (element) {
    element.textContent = text ?? '';
  }
}

export function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

export function createSafeElement(tag, { className, text, attrs = {} } = {}) {
  const el = document.createElement(tag);

  if (className) {
    el.className = className;
  }

  if (text !== undefined) {
    el.textContent = text;
  }

  for (const [key, value] of Object.entries(attrs)) {
    if (key.toLowerCase().startsWith('on')) {
      continue;
    }
    el.setAttribute(key, value);
  }

  return el;
}

export function sanitizeText(str) {
  return str ?? '';
}
