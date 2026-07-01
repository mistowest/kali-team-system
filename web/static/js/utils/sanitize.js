// Sanitization utilities. Prefer utils/dom.js for new DOM construction.

import { createElement as createDomElement } from './dom.js';

export function setTextSafely(element, text) {
  if (element) {
    element.textContent = text ?? '';
  }
}

export function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function createSafeElement(tag, { className, text, attrs = {} } = {}) {
  return createDomElement(tag, { className, text, attrs });
}

export function sanitizeText(str) {
  return str ?? '';
}
